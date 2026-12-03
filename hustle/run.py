"""
Run (or resume) a product-evolution run.

    python -m hustle.run                         # new run on your Claude subscription
    python -m hustle.run --resume                # continue after a limit/budget stop
    python -m hustle.run --resume --rounds 20    # extend a finished run
    python -m hustle.run --backend mock          # free offline dry run
"""

import argparse
import shutil
import sys
from dataclasses import fields, replace
from pathlib import Path

from .evolve import Config, Engine, State
from .llm import make_backend
from .tasks import TASKS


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
    ap.add_argument("--max-calls", type=int, help="hard cap on LLM calls this session")
    for f in fields(Config):
        if f.name in ("backend", "max_calls"):
            continue
        flag = "--" + f.name.replace("_", "-")
        typ = type(f.default) if f.default is not None else str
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

    cfg = state.cfg
    llm = make_backend(cfg.backend, max_calls=cfg.max_calls, seed=cfg.seed) \
        if cfg.backend == "mock" else make_backend(cfg.backend, max_calls=cfg.max_calls)
    task = TASKS[cfg.task](cfg)
    print(f"task={cfg.task} backend={cfg.backend} models={cfg.gen_model}/"
          f"{cfg.judge_model} population={cfg.population} rounds={cfg.rounds} "
          f"max_calls={cfg.max_calls} (previous calls: {state.calls_total})")
    ok = Engine(state, task, llm, state_dir, args.out_dir).run()
    sys.exit(0 if ok else 3)


if __name__ == "__main__":
    main()
