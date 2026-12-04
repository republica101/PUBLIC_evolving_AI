"""
Write full business plans for the best niches a niche_hunt run found.

    python -m hustle.niche_plans --state-dir hustle_state --top 3

For each top niche, a plan is written on top of the niche and its independent
checks (scouted_venture's plan step), then judged like any online_venture plan
with an independent web market check. Plans are saved to
<state-dir>/plans/<slug>.json and rendered to <out-dir>/ready/<slug>-plan/.
They are kept out of the niche catalogue, because niche and plan scores are on
different scales.
"""

import argparse
import json
import sys
from pathlib import Path

from .evolve import State
from .llm import StopRun, make_backend
from .tasks.base import Attempt
from .tasks.digital_product import extract_json
from .tasks.online_venture import GEN_USER_TEMPLATE, OnlineVentureTask
from .tasks.scouted_venture import PLAN_EXTRA

PLANNER_SYSTEM = (
    "You are an entrepreneur who designs online businesses that AI agents can run. "
    "You build on verified research and are honest about what needs a human.")


def niche_record(state_dir, entry):
    path = Path(state_dir) / "transcripts" / f"r{entry['round']:03d}_a{entry['agent_id']:03d}.json"
    d = json.loads(path.read_text())
    return d.get("artifact") or {}, (d.get("breakdown") or {}).get("checks") or {}


def write_plan(llm, task, niche, checks, model):
    gap = {k: niche.get(k) for k in ("niche", "customer", "problem", "evidence",
                                     "competitors_found", "why_untapped", "payment_signal",
                                     "how_to_reach", "how_agents_run_it")}
    user = (GEN_USER_TEMPLATE.format(catalogue="(none)", crowded="(none)",
                                     min_words=task.min_words)
            + PLAN_EXTRA.format(gap=json.dumps(gap, indent=1),
                                check=json.dumps(checks, indent=1)))
    v = extract_json(llm.complete(PLANNER_SYSTEM, user, model, max_tokens=12000))
    if isinstance(v, dict):
        v["opportunity"], v["gap_check"] = gap, checks
    return v if isinstance(v, dict) else None


def niche_plans(state_dir, out_dir="out", top=3, slug=None, backend=None, max_calls=30,
                llm=None, log=print):
    state = State.load(state_dir)
    if state.cfg.task != "niche_hunt":
        raise SystemExit("hustle.niche_plans works on niche_hunt runs.")
    task = OnlineVentureTask(state.cfg)
    llm = llm or make_backend(backend or state.cfg.backend, max_calls=max_calls)
    entries = sorted((p for p in state.catalogue if p.get("score") is not None),
                     key=lambda p: p["score"], reverse=True)
    if slug:
        entries = [p for p in entries if p["slug"] == slug]
        if not entries:
            raise SystemExit(f"No niche with slug {slug!r}.")
    plans_dir = Path(state_dir) / "plans"
    plans_dir.mkdir(exist_ok=True)
    results = []
    try:
        for e in entries[:top]:
            dest = plans_dir / f"{e['slug']}.json"
            if dest.exists():
                results.append(json.loads(dest.read_text()))
                continue
            niche, checks = niche_record(state_dir, e)
            log(f"\n=== {e['title']} (niche score {e['score']:.2f}) ===")
            plan = write_plan(llm, task, niche, checks, state.cfg.gen_model)
            if plan is None:
                log("  plan reply was not valid JSON; skipped")
                continue
            b = task.score(llm, plan, {"catalogue": []}, research=True)
            rec = {"niche_slug": e["slug"], "niche_score": e["score"], "plan": plan,
                   "score": b["score"], "compliant": b["compliant"], "breakdown": b}
            dest.write_text(json.dumps(rec, indent=1))
            if b["compliant"]:
                task.package(out_dir, f"{e['slug']}-plan", plan,
                             Attempt(plan, b["score"], True, 0.0, b), e["agent_id"], e["round"])
            log(f"  plan '{task.title(plan)}' scored {b['score']:.2f}"
                + ("" if b["compliant"] else " (not compliant)"))
            results.append(rec)
    except StopRun as e:
        log(f"\nStopped: {e}. Rerun the same command to continue.")
        return results, False
    return results, True


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hustle.niche_plans",
                                 description="Write and judge plans for the best niches.")
    ap.add_argument("--state-dir", default="hustle_state")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--slug")
    ap.add_argument("--backend", choices=["claude_code", "api", "mock"])
    ap.add_argument("--max-calls", type=int, default=30)
    args = ap.parse_args(argv)
    if not (Path(args.state_dir) / "state.json").exists():
        sys.exit(f"No run found in {args.state_dir}/")
    _, ok = niche_plans(args.state_dir, args.out_dir, args.top, args.slug, args.backend,
                        args.max_calls)
    sys.exit(0 if ok else 3)


if __name__ == "__main__":
    main()
