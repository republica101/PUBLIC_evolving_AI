"""
Refine the best plans directly: hill-climb each one against its own judge
criticisms, with judging grounded in independent web market research.

    python -m hustle.refine --state-dir hustle_state            # top 3, up to 5 revisions each
    python -m hustle.refine --slug certchase --iterations 8     # one plan, longer
    python -m hustle.refine --backend mock                      # offline dry run

Evolution changes strategy prompts, which barely moves the ideas themselves,
and an ungrounded judge falls back on guesses about the market. Here:

1. v0 is the original plan, re-scored with an independent web market check so
   every version is compared on the same, evidence-based scale.
2. Each revision is written by a web-enabled PLAN REVISER that sees the plan, its
   judges' criteria scores and issues, and the market research. It may pivot
   the niche, customer or offering if the evidence says the current one won't work.
3. Each revision gets a FRESH independent market check before it is judged, so
   the reviser can't win by citing evidence that doesn't hold up.
4. A revision is kept only if it is compliant and beats the best so far by at
   least --min-gain. --patience stalls in a row end a seed early.

Every version is saved to <state-dir>/refinements/<slug>/vN.json, so a stopped
run (call budget or usage limit) continues where it left off when rerun. The
best version, if it beats v0, is added to the catalogue as <slug>-refined
(hustle.build can then pick it, under the same 9/10 bar).

Refined versions are scored without the novelty and crowded-kind penalties
evolution applies, because they are compared with themselves, not with other
agents' ideas. Their scores are therefore raw judge scores.
"""

import argparse
import json
import sys
from pathlib import Path

from .build import load_plan
from .evolve import State
from .llm import StopRun, make_backend
from .package import slugify, write_index
from .tasks import TASKS
from .tasks.base import Attempt
from .tasks.digital_product import extract_json
from .tasks.online_venture import RESEARCH_TOOLS, load_rejected

REVISER_SYSTEM = (
    "You are a PLAN REVISER. You improve plans for online businesses that AI agents "
    "can run, using web research to ground every commercial claim. You are honest: "
    "you never invent evidence, customers, prices or competitors. Output only JSON.")

REVISER_TEMPLATE = """Here is a plan for an online business, followed by independent judges' assessment of it
and independent market research on it.

PLAN (JSON):
{plan}

JUDGES' ASSESSMENT (criteria scores 0-10 and issues raised):
{assessment}

INDEPENDENT MARKET RESEARCH:
{research}
{rejected}
Revise the plan to fix its weaknesses. Research further with web search as needed.
- Focus first on the weakest criteria and the issues raised.
- You MAY pivot the niche, the customer or the offering if the evidence shows the
  current one is not viable, as long as you build on the plan's real strengths.
- Every commercial claim (competitor gaps, prices, demand, market size) should be
  backed by a source you actually found. Unsupported claims will be checked by a
  separate researcher and will count against the plan.
- Keep the same ground rules: legal and ethical; no spam, fake reviews or
  astroturfing, no deceptive marketing, no breaking platforms' terms, no regulated
  advice, no gambling or speculative crypto, no promised income for customers.
- Be honest about which steps need a human.

Respond with ONLY a JSON object with the same keys as the plan above ("name",
"one_liner", "category", "customer", "offering", "revenue_model",
"startup_cost_usd", "monthly_cost_usd", "month_12_revenue_usd", "autonomy_pct",
"human_checkpoints", "plan_markdown"), plus:
  "evidence": list of {{"claim": "...", "url": "..."}} for the sources you used,
  "changes": short list of what you changed and why (including any pivot).
"plan_markdown" must be the COMPLETE revised plan, at least {min_words} words, covering
the product, build, launch, customer acquisition, operations, tools, costs, risks,
how success is measured and a first-week action list, saying for each part which
steps an agent does and which a human does."""


def assessment_text(breakdown):
    out = {}
    for name, j in (breakdown.get("judges") or {}).items():
        out[name] = {"score": j.get("score"), "criteria": j.get("criteria"),
                     "issues": j.get("issues")}
    return json.dumps(out, indent=1)


def revise(llm, task, plan, breakdown, rejected, model):
    shown = {k: v for k, v in plan.items() if k != "changes"}
    rej = ""
    if rejected:
        rej = ("\nIdeas the owner has REJECTED as not viable. Never turn the plan into "
               "one of these or a close variant:\n" + "\n".join(f"- {r}" for r in rejected)
               + "\n")
    user = REVISER_TEMPLATE.format(
        plan=json.dumps(shown, indent=1), assessment=assessment_text(breakdown),
        research=json.dumps(breakdown.get("research") or {}, indent=1),
        rejected=rej, min_words=task.min_words)
    reply = llm.complete(REVISER_SYSTEM, user, model, max_tokens=16000,
                         tools=RESEARCH_TOOLS)
    v = extract_json(reply)
    return v if isinstance(v, dict) else None


def _versions(d):
    out = []
    n = 0
    while (d / f"v{n}.json").exists():
        out.append(json.loads((d / f"v{n}.json").read_text()))
        n += 1
    return out


def _save(d, n, rec):
    d.mkdir(parents=True, exist_ok=True)
    (d / f"v{n}.json").write_text(json.dumps(rec, indent=1))


def refine_seed(task, llm, state_dir, entry, plan, iterations=5, patience=2,
                min_gain=0.1, model="sonnet", log=print):
    """Hill-climb one plan. Returns the summary dict. Resumable: versions
    already saved are reused, not re-scored."""
    d = Path(state_dir) / "refinements" / entry["slug"]
    versions = _versions(d)
    ctx = {"catalogue": []}   # compared with itself: no novelty/kind penalties
    if not versions:
        b = task.score(llm, plan, ctx, research=True)
        rec = {"version": 0, "plan": plan, "score": b["score"],
               "compliant": b["compliant"], "kept": True, "breakdown": b}
        _save(d, 0, rec)
        versions = [rec]
        log(f"  v0 {entry['score']:.2f} (ungrounded) -> {b['score']:.2f} (grounded)")
    best_i = max((i for i, v in enumerate(versions) if v["kept"]),
                 key=lambda i: versions[i]["score"])
    stalls = sum(1 for v in versions[best_i + 1:] if not v["kept"])
    rejected = load_rejected(task.cfg.rejected_file)

    while len(versions) <= iterations and stalls < patience:
        n = len(versions)
        best = versions[best_i]
        cand = revise(llm, task, best["plan"], best["breakdown"], rejected, model)
        if cand is None:
            rec = {"version": n, "plan": None, "score": 0.0, "compliant": False,
                   "kept": False, "parent": best_i,
                   "breakdown": {"issues": ["reviser reply was not valid JSON"]}}
        else:
            b = task.score(llm, cand, ctx, research=True)
            kept = b["compliant"] and b["score"] >= best["score"] + min_gain
            rec = {"version": n, "plan": cand, "score": b["score"],
                   "compliant": b["compliant"], "kept": kept, "parent": best_i,
                   "breakdown": b}
        _save(d, n, rec)
        versions.append(rec)
        verdict = "kept" if rec["kept"] else "rejected"
        pivot = ""
        if rec["plan"] and rec["plan"].get("name") != best["plan"].get("name"):
            pivot = f"  (now '{rec['plan'].get('name')}')"
        log(f"  v{n} {best['score']:.2f} -> {rec['score']:.2f} {verdict}{pivot}")
        if rec["kept"]:
            best_i, stalls = n, 0
        else:
            stalls += 1

    best = versions[best_i]
    summary = {"slug": entry["slug"], "title": entry["title"],
               "original_score": entry["score"], "v0_score": versions[0]["score"],
               "best_version": best_i, "best_score": best["score"],
               "best_name": (best["plan"] or {}).get("name"),
               "steps": [{"version": v["version"], "score": v["score"], "kept": v["kept"],
                          "name": (v["plan"] or {}).get("name")} for v in versions],
               "done": len(versions) > iterations or stalls >= patience}
    (d / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary


def record_best(state, task, state_dir, out_dir, entry, summary):
    """Add the best refined version to the catalogue (once) and credit the agent."""
    if summary["best_version"] == 0:
        return None
    rel = f"refinements/{entry['slug']}/v{summary['best_version']}.json"
    rec = json.loads((Path(state_dir) / rel).read_text())
    plan, b = rec["plan"], rec["breakdown"]
    existing = next((p for p in state.catalogue if p.get("refined_from") == entry["slug"]),
                    None)
    if existing is None:
        slug = slugify(entry["slug"] + "-refined", {p["slug"] for p in state.catalogue})
        existing = {"slug": slug, "refined_from": entry["slug"], "sales_usd": 0.0}
        state.catalogue.append(existing)
    existing.update({
        "title": task.title(plan), "agent_id": entry["agent_id"], "round": entry["round"],
        "score": rec["score"], "price_usd": task.price(plan),
        "fingerprint": sorted(task.fingerprint(plan)), "packaged": False,
        "kind": b.get("kind"), "eligible": task.eligible(b), "plan_path": rel,
        "top_issues": [str(i)[:200] for i in
                       ((b.get("judges") or {}).get("viability", {}).get("issues") or [])[:3]]})
    if rec["score"] >= state.cfg.package_threshold and existing["eligible"]:
        task.package(out_dir, existing["slug"], plan,
                     Attempt(plan, rec["score"], True, 0.0, b),
                     entry["agent_id"], entry["round"])
        existing["packaged"] = True
    for a in state.agents:
        if a.id == entry["agent_id"]:
            a.refine_bonus = max(a.refine_bonus, rec["score"])
    return existing


def pick_seeds(state, top=3, slug=None):
    entries = [p for p in state.catalogue
               if p.get("score") is not None and not p.get("refined_from")]
    if slug:
        seeds = [p for p in state.catalogue if p["slug"] == slug]
        if not seeds:
            raise SystemExit(f"No plan with slug {slug!r}.")
        return seeds
    return sorted(entries, key=lambda p: p["score"], reverse=True)[:top]


def refine(state_dir, out_dir="out", top=3, iterations=5, patience=2, slug=None,
           min_gain=0.1, backend=None, max_calls=90, model=None, llm=None, log=print):
    state = State.load(state_dir)
    cfg = state.cfg
    from .tasks.online_venture import OnlineVentureTask
    task = TASKS[cfg.task](cfg)
    if not isinstance(task, OnlineVentureTask):
        raise SystemExit("hustle.refine works on online_venture / scouted_venture runs.")
    if llm is None:
        llm = make_backend(backend or cfg.backend, max_calls=max_calls)
    model = model or cfg.gen_model
    results = []
    try:
        for entry in pick_seeds(state, top, slug):
            log(f"\n=== {entry['title']}  ({entry['slug']}, score {entry['score']:.2f}) ===")
            plan = load_plan(state_dir, entry)
            summary = refine_seed(task, llm, state_dir, entry, plan, iterations,
                                  patience, min_gain, model, log)
            refined = record_best(state, task, state_dir, out_dir, entry, summary)
            summary["catalogue_slug"] = refined["slug"] if refined else None
            results.append(summary)
            state.save(state_dir)
    except StopRun as e:
        state.save(state_dir)
        log(f"\nStopped: {e}. Progress is saved; rerun the same command to continue.")
        return results, False
    finally:
        write_index(out_dir, state.catalogue)
    log("\n=== Summary ===")
    for s in results:
        log(f"  {s['title'][:40]:40}  original {s['original_score']:.2f}  "
            f"grounded v0 {s['v0_score']:.2f}  best v{s['best_version']} "
            f"{s['best_score']:.2f}" + (f"  -> {s['catalogue_slug']}" if s["catalogue_slug"]
                                        else ""))
    return results, True


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hustle.refine",
                                 description=__doc__.split("\n\n")[1].strip())
    ap.add_argument("--state-dir", default="hustle_state")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--top", type=int, default=3, help="refine the N best plans (default 3)")
    ap.add_argument("--slug", help="refine this plan only")
    ap.add_argument("--iterations", type=int, default=5,
                    help="max revisions per plan (default 5)")
    ap.add_argument("--patience", type=int, default=2,
                    help="stop a plan after this many rejected revisions in a row")
    ap.add_argument("--min-gain", type=float, default=0.1,
                    help="a revision must beat the best by this much to be kept")
    ap.add_argument("--backend", choices=["claude_code", "api", "mock"])
    ap.add_argument("--model", help="model for the reviser (default: the run's gen model)")
    ap.add_argument("--max-calls", type=int, default=90)
    args = ap.parse_args(argv)
    if not (Path(args.state_dir) / "state.json").exists():
        sys.exit(f"No run found in {args.state_dir}/")
    _, ok = refine(args.state_dir, args.out_dir, args.top, args.iterations, args.patience,
                   args.slug, args.min_gain, args.backend, args.max_calls, args.model)
    sys.exit(0 if ok else 3)


if __name__ == "__main__":
    main()
