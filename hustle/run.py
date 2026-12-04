"""
Run (or resume) a product-evolution run.

    python -m hustle.run                         # new run on your Claude subscription
    python -m hustle.run --resume                # continue after a limit/budget stop
    python -m hustle.run --resume --rounds 20    # extend a finished run
    python -m hustle.run --backend mock          # free offline dry run
    python -m hustle.run --rounds 0 --keep-going --max-calls 40 --wait-min 60
                                                 # run indefinitely, <= ~40 calls/hour
"""

import argparse
import shutil
import sys
import time
from dataclasses import fields, replace
from pathlib import Path

from .evolve import Config, Engine, State
from .llm import make_backend
from .tasks import TASKS


def _bool(v):
    if str(v).lower() in ("1", "true", "yes", "on"):
        return True
    if str(v).lower() in ("0", "false", "no", "off"):
        return False
    raise argparse.ArgumentTypeError(f"expected true/false, got {v!r}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hustle.run",
                                 description="Evolve digital-product strategies.")
    ap.add_argument("--resume", action="store_true", help="continue the run in --state-dir")
    ap.add_argument("--fresh", action="store_true",
                    help="delete an existing run in --state-dir and start over")
    ap.add_argument("--state-dir", default="hustle_state")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--backend", choices=["claude_code", "api", "mock"])
    ap.add_argument("--model", help="set gen, judge and mutation model at once")
    ap.add_argument("--max-calls", type=int,
                    help="hard cap on LLM calls per session (with --keep-going: per stretch)")
    ap.add_argument("--keep-going", action="store_true",
                    help="on a usage limit or call budget, wait --wait-min then continue "
                         "instead of exiting (use with --rounds 0 to run indefinitely)")
    ap.add_argument("--backup-dir",
                    help="copy the run state here after every round (a second location)")
    ap.add_argument("--wait-min", type=float, default=60,
                    help="minutes to pause with --keep-going (default 60)")
    for f in fields(Config):
        if f.name in ("backend", "max_calls"):
            continue
        flag = "--" + f.name.replace("_", "-")
        typ = type(f.default) if f.default is not None else str
        if typ is bool:   # bool("False") is True, so parse the words ourselves
            typ = _bool
        extra = {"choices": sorted(TASKS)} if f.name == "task" else {}
        ap.add_argument(flag, type=typ, default=None, help=f"(default {f.default!r})", **extra)
    args = ap.parse_args(argv)

    state_dir = Path(args.state_dir)
    exists = (state_dir / "state.json").exists()
    overrides = {f.name: getattr(args, f.name) for f in fields(Config)
                 if getattr(args, f.name, None) is not None}
    if args.model:
        overrides.update(gen_model=args.model, judge_model=args.model,
                         mutation_model=args.model)

    if exists and args.fresh:
        shutil.rmtree(state_dir)
        exists = False
    if exists and not args.resume:
        sys.exit(f"A run already exists in {state_dir}/. Use --resume to continue it, "
                 "--fresh to discard it, or --state-dir for a separate run.")
    if args.resume and not exists:
        sys.exit(f"Nothing to resume in {state_dir}/.")

    if exists:
        state = State.load(state_dir)
        state.cfg = replace(state.cfg, **overrides)
    else:
        state_dir.mkdir(parents=True, exist_ok=True)
        state = State(cfg=Config(**overrides))
        state.save(state_dir)

    while True:
        cfg = state.cfg
        llm = make_backend(cfg.backend, max_calls=cfg.max_calls, seed=cfg.seed) \
            if cfg.backend == "mock" else make_backend(cfg.backend, max_calls=cfg.max_calls)
        task = TASKS[cfg.task](cfg)
        print(f"task={cfg.task} backend={cfg.backend} models={cfg.gen_model}/"
              f"{cfg.judge_model} population={cfg.population} "
              f"rounds={cfg.rounds if cfg.rounds > 0 else 'unlimited'} "
              f"max_calls={cfg.max_calls} (previous calls: {state.calls_total})", flush=True)
        engine = Engine(state, task, llm, state_dir, args.out_dir)
        engine.backup_dir = args.backup_dir
        try:
            ok = engine.run()
        except KeyboardInterrupt:
            engine._checkpoint()
            sys.exit("\nInterrupted; progress saved. Continue with --resume.")
        if ok or not args.keep_going:
            sys.exit(0 if ok else 3)
        why = "usage limit" if getattr(engine, "stop_kind", "") == "limit" else "call budget"
        print(f"\n[{time.strftime('%Y-%m-%d %H:%M')}] Paused ({why}). "
              f"Continuing in {args.wait_min} min...", flush=True)
        try:
            time.sleep(args.wait_min * 60)
        except KeyboardInterrupt:
            sys.exit("\nStopped while paused; progress saved. Continue with --resume.")
        state = State.load(state_dir)  # picks up any sales/build results added meanwhile

if __name__ == "__main__":
    main()
