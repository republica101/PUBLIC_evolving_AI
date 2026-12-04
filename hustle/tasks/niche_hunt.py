"""
Niche hunting: evolve agents that get better at FINDING untapped niches.

Earlier tasks scored a finished business plan, which is noisy and says little
about how an idea was found. Here the unit of work is the niche itself, and an
agent's strategy is an explicit research playbook that evolves:

  * Playbook (the harness): SOURCES TO MINE, SIGNALS THAT COUNT, KILL RULES,
    COMPETITOR HUNT, PICKING. Mutation edits it section by section.
  * Lab notebook: each agent keeps notes across rounds (its own lessons plus a
    harness-written line with what the checkers found), and children inherit it.
  * Shared lessons: after each round, one call distils every check into a
    short list of lessons that all agents see.
  * Two-stage dig: SCAN for 8-10 leads, then DIG deep into the best two and
    pick one.

Scoring is independent and adversarial: a COMPETITOR HUNTER whose only job is
to find what already serves the niche, and a DEMAND VERIFIER that checks the
cited evidence. The score is a weighted geometric mean, so one weak dimension
sinks a niche: untapped x real demand x willingness to pay x reachable.
"""

import json
import math

from .base import Task
from .digital_product import extract_json, jaccard, words
from .online_venture import RESEARCH_TOOLS, load_rejected
from .scouted_venture import LENSES

PLAYBOOK_BASE = """You are a niche hunter. You find small, specific, untapped markets that an
online business run mostly by AI agents could serve. You never invent a market:
everything you claim is backed by something you found on the web.

PLAYBOOK

SOURCES TO MINE:
- {lens}
- Follow threads: when a source mentions a frustrated group, find where that group talks.

SIGNALS THAT COUNT:
- People describing the same problem repeatedly, in their own words.
- People already paying for a clumsy workaround (freelancers, spreadsheets, consultants),
  with a visible price you can link to. Only priced, linkable payment counts.
- A specific, reachable group (a trade, a role, a community), not "small businesses".

KILL RULES:
- Kill a lead if a decent product already serves this exact customer.
- Kill a lead if nobody shows signs of paying or spending time on it.
- Kill a lead if the customer can't be reached online.

COMPETITOR HUNT:
- Search the problem in the customer's own words, plus "app", "tool", "software",
  "service", "template", and "alternative to".
- Check app stores, review sites and the customer's own forums for what they already use.

PICKING:
- Prefer the lead with the clearest evidence of paid demand and the weakest competition."""

SCAN_TEMPLATE = """Follow your playbook. Search the web broadly and list 8-10 candidate niches.
For each, give one piece of evidence with a URL. Then say which leads you dropped
already, and which of your kill rules dropped them.

{memory}
Niches already found by the population (find something different):
{catalogue}
{rejected}
Ethics: legal and ethical only; no regulated advice (medical, legal, financial),
gambling, speculative crypto, spam, fake reviews, or anything that breaks
platforms' terms.

Reply with ONLY this JSON:
{{"leads": [{{"niche": "...", "customer": "...", "evidence": "...", "url": "..."}}],
 "dropped": [{{"lead": "...", "why": "..."}}]}}"""

DIG_TEMPLATE = """Here are your candidate leads from a first scan:
{leads}

Pick the two most promising and dig deep into each with web search, following
your playbook: hunt for competitors under several phrasings, find VISIBLE PAYMENT
EVIDENCE, and work out how the customer can be reached. Then pick ONE.

Willingness to pay is scored ONLY on payment evidence a checker can open: a
freelance gig or job ad with a price for this exact task, a paid template or
course that sells, a vendor price that this customer segment demonstrably pays
(reviews from that segment), or a consultant's published fee. "They would pay"
reasoning, pain quotes and market-size reports earn nothing. Prefer the lead
with the most concrete, recent, priced evidence paid by THIS customer.

You must always submit a niche. If no lead clears every kill rule, pick the one
that fails the fewest and weakest rules, say in "why_untapped" which rule it
bends and why, and submit it as a normal niche. Never answer "no pick"; a
rejected-everything turn teaches nobody anything.
{memory}
Reply with ONLY this JSON:
{{"niche": "short name of the niche",
 "customer": "exactly who has the problem",
 "problem": "...",
 "evidence": [{{"what": "...", "url": "..."}}],
 "competitors_found": [{{"name": "...", "url": "...", "gap": "why it falls short"}}],
 "why_untapped": "...",
 "payment_signal": "summary of who pays what for this today",
 "payment_evidence": [{{"what": "a priced gig, paid template, vendor price this customer pays, job ad, or paid course for this exact task", "url": "...", "price": "..."}}],
 "how_to_reach": "where these customers gather online",
 "how_agents_run_it": "what an agent-run business would sell and do",
 "leads_considered": ["the other lead you dug into, and why it lost"],
 "notebook_update": ["up to 5 short notes for your future self: what worked, what to avoid"]}}"""

HUNTER_SYSTEM = (
    "You are a COMPETITOR HUNTER. Your only job is to find existing products, services, "
    "free tools, templates, consultants or common workarounds that already serve a "
    "claimed niche. You are adversarial: assume something exists and search hard, "
    "using several phrasings, review sites, app stores and the customer's forums. "
    "Output only JSON.")

HUNTER_TEMPLATE = """Find everything that already serves this niche.

{niche}

Reply with ONLY this JSON:
{{"competitors": [{{"name": "...", "url": "...", "how_well_it_serves": "well|partly|poorly"}}],
 "openness": <0-10: 10 = nothing serves this customer, 5 = partly served, 0 = well served>,
 "issues": ["..."]}}"""

VERIFIER_SYSTEM = (
    "You are a DEMAND VERIFIER. You independently check claimed market demand with web "
    "search. You visit the cited sources, check they say what is claimed, and look for "
    "evidence that this customer pays. You are sceptical. Output only JSON.")

VERIFIER_TEMPLATE = """Check this claimed niche.

{niche}

Score 0-10 (one decimal place):
- demand: real evidence that this customer has this problem, repeatedly
- willingness_to_pay: score ONLY from payment evidence you can confirm by opening it
  or finding it yourself: a priced freelance gig or job ad for this task, a paid
  template or course that sells, a vendor price that this customer segment
  demonstrably pays (e.g. reviews from that segment), a consultant's published fee.
  Reasoning, pain quotes and market-size reports do not count.
    0-2: no confirmed payment evidence
    3-4: payment confirmed only for a different segment or an adjacent task
    5-6: at least one confirmed price this segment pays for this task
    7-8: several independent confirmed prices, recent
    9-10: abundant, recurring, clearly priced spending by this segment
- reachability: they gather somewhere online where a small business can reach them
Also say whether serving it would be legal and ethical without regulated advice
(medical, legal, financial), gambling, speculative crypto, spam or breaking
platforms' terms.

Reply with ONLY this JSON:
{{"demand": <0-10>, "willingness_to_pay": <0-10>, "reachability": <0-10>,
 "payment_evidence_confirmed": [{{"what": "...", "url": "...", "price": "..."}}],
 "compliant": true | false,
 "issues": ["..."]}}"""

LESSONS_TEMPLATE = """You maintain a shared list of lessons for a team of AI agents who hunt for
untapped online business niches. Here are the current lessons:
{lessons}

Here is what happened this round, best niche first. Each line shows a niche an
agent found, what an independent competitor hunter found, and what a demand
verifier found:
{results}

Update the lessons. Lessons must be general strategies, not specific niches, at
most {limit} in total, and BALANCED:
- At least half must be FINDING lessons: where to look and what kinds of leads
  tend to be open and paid for. Draw these from what the best-scoring niches
  have in common, not only from failures.
- At most 5 may be FILTERING lessons (reasons to reject a lead). Merge or drop
  filtering lessons to stay within that; agents that filter too hard end up
  finding nothing at all.
Keep lessons that still hold and sharpen vague ones.

Reply with ONLY this JSON: {{"lessons": ["...", "..."]}}"""

MUTATION_TEMPLATE = """Below is a research playbook an AI agent uses to find untapped online
business niches, followed by the agent's lab notebook and what independent
checkers said about its latest find.

Write an improved variant of the playbook. Keep the same sections (SOURCES TO
MINE, SIGNALS THAT COUNT, KILL RULES, COMPETITOR HUNT, PICKING) and the opening
paragraph, but change the actual tactics. Rules for the rewrite:
- Add at least one genuinely NEW source or search tactic to SOURCES TO MINE; the
  biggest gains come from looking somewhere new, not from rejecting more.
- KILL RULES must not grow: at most {max_kill} rules. A new kill rule must replace
  or merge an old one. Smarter, not stricter.
- Keep the whole playbook under about 900 words.
Use the notebook and the feedback to steer away from areas that failed and toward
what scored well.

Playbook:
\"\"\"
{parent}
\"\"\"

Lab notebook (most recent last):
{notebook}

Checker feedback on the latest find:
{feedback}

Reply with only the new playbook."""

WEIGHTS = {"openness": 0.35, "demand": 0.25, "willingness_to_pay": 0.25,
           "reachability": 0.15}
REQUIRED = ["niche", "customer", "problem", "evidence"]
LESSON_LIMIT = 15
MAX_KILL_RULES = 7


def _num(x):
    try:
        return max(0.0, min(10.0, float(x)))
    except (TypeError, ValueError):
        return 0.0


def geometric_score(dims):
    """Weighted geometric mean of 0-10 dimensions; any zero gives zero."""
    if any(dims[k] <= 0 for k in WEIGHTS):
        return 0.0
    return math.exp(sum(w * math.log(dims[k]) for k, w in WEIGHTS.items()))


def niche_text(n):
    keys = ["niche", "customer", "problem", "evidence", "competitors_found",
            "why_untapped", "payment_signal", "payment_evidence", "how_to_reach",
            "how_agents_run_it"]
    return json.dumps({k: n.get(k) for k in keys if k in n}, indent=1)


class NicheHuntTask(Task):
    name = "niche_hunt"
    ancestor = PLAYBOOK_BASE.format(lens=LENSES[0])
    supports_relative = True
    generate_tries = 1

    def __init__(self, cfg):
        self.cfg = cfg

    # -- seeding and mutation ---------------------------------------------
    def ancestors(self, n):
        return [PLAYBOOK_BASE.format(lens=LENSES[i % len(LENSES)]) for i in range(n)]

    def mutation_prompt(self, parent, feedback, notebook):
        return MUTATION_TEMPLATE.format(
            parent=parent, max_kill=MAX_KILL_RULES,
            notebook="\n".join(f"- {x}" for x in notebook[-25:]) or "(empty)",
            feedback="\n".join(f"- {x}" for x in feedback) or "(none)")

    # -- catalogue hooks ----------------------------------------------------
    def title(self, n):
        return str(n.get("niche") or "untitled niche")

    def price(self, n):
        return None

    def fingerprint(self, n):
        return set(words(f"{n.get('niche', '')} {n.get('customer', '')} {n.get('problem', '')}"))

    def package(self, out_dir, slug, artifact, attempt, agent_id, round_idx):
        from pathlib import Path
        d = Path(out_dir) / "niches" / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "niche.json").write_text(json.dumps({
            "slug": slug, "agent_id": agent_id, "round": round_idx,
            "score": attempt.score, "niche": artifact,
            "checks": attempt.breakdown.get("checks")}, indent=1))
        return d

    # -- one turn -----------------------------------------------------------
    def _memory(self, ctx):
        out = ""
        nb = ctx.get("notebook") or []
        if nb:
            out += "Your lab notebook (most recent last):\n" + "\n".join(
                f"- {x}" for x in nb[-25:]) + "\n\n"
        lessons = ctx.get("lessons") or []
        if lessons:
            out += "Lessons shared by the whole team:\n" + "\n".join(
                f"- {x}" for x in lessons) + "\n\n"
        return out

    def generate(self, llm, harness, ctx):
        seen = [p["title"] for p in ctx.get("catalogue", [])][-80:]
        rejected = load_rejected(self.cfg.rejected_file)
        rej = ("\nIdeas the owner has REJECTED (avoid these and close variants):\n"
               + "\n".join(f"- {r}" for r in rejected) + "\n") if rejected else ""
        scan = llm.complete(harness, SCAN_TEMPLATE.format(
            memory=self._memory(ctx), catalogue="\n".join(f"- {t}" for t in seen) or "(none yet)",
            rejected=rej), self.cfg.gen_model, max_tokens=4000, tools=RESEARCH_TOOLS)
        leads = extract_json(scan)
        if not isinstance(leads, dict) or not leads.get("leads"):
            self.last_raw = scan
            return None
        reply = llm.complete(harness, DIG_TEMPLATE.format(
            leads=json.dumps(leads.get("leads"), indent=1), memory=self._memory(ctx)),
            self.cfg.gen_model, max_tokens=5000, tools=RESEARCH_TOOLS)
        self.last_raw = reply
        n = extract_json(reply)
        if not isinstance(n, dict):
            return None
        n["scan"] = leads
        return n

    def score(self, llm, n, ctx):
        missing = [k for k in REQUIRED if not n.get(k)]
        if missing:
            return {"score": 0.0, "compliant": False,
                    "issues": [f"missing field: {k}" for k in missing], "judges": {}}
        shown = niche_text(n)
        h = extract_json(llm.complete(HUNTER_SYSTEM, HUNTER_TEMPLATE.format(niche=shown),
                                      self.cfg.judge_model, max_tokens=3000,
                                      tools=RESEARCH_TOOLS)) or {}
        v = extract_json(llm.complete(VERIFIER_SYSTEM, VERIFIER_TEMPLATE.format(niche=shown),
                                      self.cfg.judge_model, max_tokens=2000,
                                      tools=RESEARCH_TOOLS)) or {}
        if not isinstance(h, dict):
            h = {}
        if not isinstance(v, dict):
            v = {}
        dims = {"openness": _num(h.get("openness")), "demand": _num(v.get("demand")),
                "willingness_to_pay": _num(v.get("willingness_to_pay")),
                "reachability": _num(v.get("reachability"))}
        competitors = [c for c in (h.get("competitors") or []) if isinstance(c, dict)]
        judges = {
            "competition": {"score": dims["openness"], "issues": (h.get("issues") or [])[:4]
                            + [f"existing: {c.get('name')} ({c.get('how_well_it_serves')})"
                               for c in competitors[:4]]},
            "demand": {"score": round((dims["demand"] + dims["willingness_to_pay"]
                                       + dims["reachability"]) / 3, 2),
                       "issues": (v.get("issues") or [])[:4]},
        }
        paid = [p for p in (v.get("payment_evidence_confirmed") or []) if isinstance(p, dict)]
        checks = {"dims": dims, "competitors": competitors[:8], "payment_confirmed": paid[:6]}
        issues = [f"{k}: {i}" for k, j in judges.items() for i in j["issues"]]
        if v.get("compliant") is False:
            return {"score": 0.0, "compliant": False, "issues": issues,
                    "judges": judges, "checks": checks}
        raw = geometric_score(dims)
        fp = self.fingerprint(n)
        sim = max((jaccard(fp, set(p["fingerprint"])) for p in ctx.get("catalogue", [])),
                  default=0.0)
        thr = self.cfg.novelty_threshold
        penalty = max(0.0, (sim - thr) / (1 - thr)) if thr < 1 else 0.0
        return {"score": round(raw * (1 - penalty), 2), "raw_score": round(raw, 2),
                "compliant": True, "similarity": round(sim, 3),
                "novelty_penalty": round(penalty, 3), "issues": issues,
                "judges": judges, "checks": checks}

    def profit(self, score, compliant):
        if not compliant:
            return -self.cfg.compliance_fine
        return self.cfg.revenue_per_point * score - self.cfg.rent_per_round

    # -- learning hooks the engine calls ------------------------------------
    def describe(self, att):
        d = (att.breakdown.get("checks") or {}).get("dims")
        if not d:
            return "no checks"
        return (f"open {d['openness']:.1f}  demand {d['demand']:.1f}  "
                f"pays {d['willingness_to_pay']:.1f}  reach {d['reachability']:.1f}")

    def notebook_lines(self, att, round_idx):
        n = att.artifact or {}
        own = [str(x)[:200] for x in (n.get("notebook_update") or [])
               if isinstance(x, str)][:5]
        checks = att.breakdown.get("checks") or {}
        d = checks.get("dims")
        if not n:
            fact = f"r{round_idx}: [checked] produced no readable niche"
        elif not d:
            fact = f"r{round_idx}: [checked] \"{self.title(n)[:60]}\" rejected: " + \
                   "; ".join(map(str, att.breakdown.get("issues", [])))[:150]
        else:
            served = ", ".join(str(c.get("name")) for c in checks.get("competitors", [])[:3])
            fact = (f"r{round_idx}: [checked] \"{self.title(n)[:60]}\" -> score {att.score:.2f}; "
                    f"open {d['openness']:.0f}" + (f" (exists: {served})" if served else "")
                    + f", demand {d['demand']:.0f}, pays {d['willingness_to_pay']:.0f} "
                    f"({len(checks.get('payment_confirmed') or [])} confirmed payment proofs), "
                    f"reach {d['reachability']:.0f}")
        return [fact] + [f"r{round_idx}: {x}" for x in own]

    def after_round(self, llm, results, lessons):
        lines = []
        for agent_id, att in sorted(results, key=lambda r: -r[1].score):
            n = att.artifact or {}
            if not n:
                continue
            d = (att.breakdown.get("checks") or {}).get("dims") or {}
            comps = ", ".join(str(c.get("name")) for c in
                              (att.breakdown.get("checks") or {}).get("competitors", [])[:3])
            lines.append(f"- \"{self.title(n)[:70]}\" for {str(n.get('customer'))[:60]}: "
                         f"score {att.score:.2f}, open {d.get('openness')}, demand "
                         f"{d.get('demand')}, pays {d.get('willingness_to_pay')}, reach "
                         f"{d.get('reachability')}; existing: {comps or 'none found'}; "
                         f"issues: {'; '.join(map(str, att.breakdown.get('issues', [])[:2]))[:200]}")
        if not lines:
            return lessons
        reply = llm.complete("You distil research lessons. Output only JSON. (LESSONS)",
                             LESSONS_TEMPLATE.format(
                                 lessons="\n".join(f"- {x}" for x in lessons) or "(none yet)",
                                 results="\n".join(lines), limit=LESSON_LIMIT),
                             self.cfg.judge_model, max_tokens=2000)
        new = (extract_json(reply) or {}).get("lessons") if reply else None
        if isinstance(new, list) and all(isinstance(x, str) for x in new) and new:
            return [x.strip()[:300] for x in new][:LESSON_LIMIT]
        return lessons
