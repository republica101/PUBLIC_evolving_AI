"""
Research-first ventures: find verified unmet demand on the web, THEN plan.

Grounded judging showed that ideas invented first and checked later land in
crowded markets. Here each agent's strategy is *where and how it hunts for
gaps*, and evolution selects for hunting strategies that find real ones:

1. SCOUT (web, the agent's own strategy as system prompt): find ONE underserved
   demand with evidence: complaints, unanswered requests, repetitive paid work,
   regulation or platform changes, bad reviews of existing tools.
2. GAP CHECK (web, independent): visit the cited evidence and search for
   competitors that already solve it. A "served" or weak gap gets one retry,
   told what already serves it; the better of the two gaps is kept.
3. PLAN (no tools, the agent's strategy): the usual full venture plan, built on
   the verified opportunity.
4. Scoring is the online_venture scoring, always with an independent web market
   check. Judges also see the opportunity and the gap check, which are attached
   by the harness after the plan is written, so an agent can't rewrite them.
"""

import json

from .digital_product import extract_json
from .online_venture import (GEN_USER_TEMPLATE, OnlineVentureTask, RESEARCH_TOOLS,
                             common_objections, kind_counts, load_rejected)

ANCESTOR = (
    "You are an opportunity scout who finds online businesses that AI agents can "
    "run. You never invent a market: you search the web for problems people "
    "already pay, or are trying to pay, to solve, where existing solutions are "
    "missing, poor, overpriced or aimed at someone else. You back every claim "
    "with a source, then design a business an agent can operate to serve that gap."
)

LENSES = [
    "Start from recent regulation, compliance or reporting changes that create new "
    "obligations for small businesses or professionals.",
    "Start from 1- and 2-star reviews of popular software and services (G2, Capterra, "
    "app stores, Trustpilot) and the jobs customers say those tools fail to do.",
    "Start from forum and Reddit posts asking \"is there a tool that...\" or "
    "\"how do you handle...\" that have no good answer.",
    "Start from freelance and job boards showing the same repetitive task being paid "
    "for again and again.",
    "Start from recent platform API, policy or pricing changes (marketplaces, social "
    "networks, app stores, payment providers) that left users stranded.",
    "Start from niche professional communities (trades, clinics' admin staff, "
    "researchers, nonprofits, local services) and their recurring admin pain.",
    "Start from rising search topics and newly popular tools whose users need "
    "something the tool does not provide.",
    "Start from newly available public or open data that nobody has turned into a "
    "useful product for a specific customer.",
]

SCOUT_USER_TEMPLATE = """Search the web and find ONE specific unmet demand that could become a
digital product or online business run largely by AI agents.

Look for real evidence: people complaining, asking for a solution, paying for
manual work, or newly obliged to do something. Check what already exists; only
choose a gap where current solutions are missing, poor, overpriced or aimed at a
different customer. Prefer gaps a small agent-run business could actually reach
and serve. Legal and ethical only: no regulated advice (medical, legal,
financial), gambling, speculative crypto, spam or anything that breaks platforms' terms.

Ideas already proposed (find something substantially different):
{catalogue}

Kinds of venture already over-represented (business model / customer):
{crowded}
{extra}
Reply with ONLY this JSON:
{{"problem": "...", "customer": "who has it, specifically",
 "evidence": [{{"what": "...", "url": "..."}}],
 "existing_solutions": [{{"name": "...", "url": "...", "why_inadequate": "..."}}],
 "why_now": "...", "payment_signal": "evidence they would pay, and roughly how much"}}"""

CHECK_SYSTEM = (
    "You are a GAP CHECKER. You independently verify claimed market gaps using web "
    "search. You are sceptical: you visit the cited sources and actively search for "
    "products that already solve the problem, including free ones. Output only JSON.")

CHECK_USER_TEMPLATE = """A scout claims this is an unmet demand. Verify it with web search.

1. Visit the cited evidence: does it say what the scout claims?
2. Search hard for existing products or services that already solve this problem
   for this customer (try several phrasings, review sites and app stores).
3. Judge whether the customer would pay.

Claimed gap:
{gap}

Reply with ONLY this JSON:
{{"verdict": "open" | "partly_served" | "served",
 "demand_verified": <0-10, how well real evidence supports the demand>,
 "competition_open": <0-10, 10 = nothing good exists, 0 = well served>,
 "competitors": [{{"name": "...", "url": "...", "how_well_it_serves": "..."}}],
 "notes": "<2-4 sentences>"}}"""

PLAN_EXTRA = """

Build this plan on the following opportunity, which a scout found and an
independent checker verified on the web. Serve this gap; address the
competitors the checker found and say why customers would choose you.

OPPORTUNITY:
{gap}

INDEPENDENT GAP CHECK:
{check}

Add one more key to the JSON: "evidence": list of {{"claim": "...", "url": "..."}}
with the sources that support the plan's commercial claims (use only real URLs
from the opportunity, the check, or ones you are confident exist)."""


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def gap_strength(check):
    """0-10: the weaker of verified demand and openness; a 'served' verdict caps it."""
    s = min(_num(check.get("demand_verified")), _num(check.get("competition_open")))
    if str(check.get("verdict", "")).lower() == "served":
        s = min(s, 3.0)
    return s


def gap_is_weak(check):
    return (str(check.get("verdict", "")).lower() == "served"
            or _num(check.get("demand_verified")) < 4
            or _num(check.get("competition_open")) < 4)


class ScoutedVentureTask(OnlineVentureTask):
    name = "scouted_venture"
    ancestor = ANCESTOR

    def ancestors(self, n):
        """Seed strategies: the ancestor plus a different starting lens each."""
        return [f"{ANCESTOR}\n\n{LENSES[i % len(LENSES)]}" for i in range(n)]

    def _context(self, ctx):
        seen = [p["title"] for p in ctx.get("catalogue", [])][-60:]
        catalogue = "\n".join(f"- {t}" for t in seen) or "(none yet)"
        counts = kind_counts(ctx.get("catalogue", []), self.cfg.kind_window)
        crowded = "\n".join(f"- {m} / {seg} ({n} already)" for (m, seg), n in
                            sorted(counts.items(), key=lambda x: -x[1]) if n >= 2) or "(none yet)"
        extra = ""
        objections = common_objections(ctx.get("catalogue", []))
        if objections:
            extra += ("\nCommon reasons recent ventures were judged weak commercially "
                      "(avoid these):\n" + "\n".join(f"- {o}" for o in objections) + "\n")
        rejected = load_rejected(self.cfg.rejected_file)
        if rejected:
            extra += ("\nIdeas the owner has REJECTED. Never propose these or close "
                      "variants of them:\n" + "\n".join(f"- {r}" for r in rejected) + "\n")
        if self.cfg.niche_hint:
            extra += f"\nThe owner would like ventures related to: {self.cfg.niche_hint}\n"
        return catalogue, crowded, extra

    def scout(self, llm, harness, ctx, retry_note=""):
        catalogue, crowded, extra = self._context(ctx)
        user = SCOUT_USER_TEMPLATE.format(catalogue=catalogue, crowded=crowded,
                                          extra=extra + retry_note)
        reply = llm.complete(harness + "\n\n(OPPORTUNITY SCOUT mode: research before "
                             "proposing anything.)", user, self.cfg.gen_model,
                             max_tokens=4000, tools=RESEARCH_TOOLS)
        gap = extract_json(reply)
        return gap if isinstance(gap, dict) else None

    def check(self, llm, gap):
        reply = llm.complete(CHECK_SYSTEM, CHECK_USER_TEMPLATE.format(
            gap=json.dumps(gap, indent=1)), self.cfg.judge_model, max_tokens=3000,
            tools=RESEARCH_TOOLS)
        c = extract_json(reply)
        if not isinstance(c, dict):
            c = {"verdict": "unknown", "demand_verified": 0, "competition_open": 0,
                 "notes": "gap check reply was not readable JSON"}
        return c

    def find_gap(self, llm, harness, ctx):
        """Scout, check, and retry once if the gap is weak. Returns (gap, check,
        tries) with the stronger gap, or (None, None, tries)."""
        tries = []
        gap = self.scout(llm, harness, ctx)
        if gap is not None:
            tries.append((gap, self.check(llm, gap)))
        if not tries or gap_is_weak(tries[-1][1]):
            note = ""
            if tries:
                c = tries[-1][1]
                names = ", ".join(str(x.get("name")) for x in (c.get("competitors") or [])[:5]
                                  if isinstance(x, dict))
                note = (f"\nYour previous find was rejected by an independent check "
                        f"(verdict: {c.get('verdict')}; already served by: {names or 'n/a'}). "
                        f"Checker notes: {c.get('notes', '')}\nFind a DIFFERENT gap.\n")
            gap2 = self.scout(llm, harness, ctx, note)
            if gap2 is not None:
                tries.append((gap2, self.check(llm, gap2)))
        if not tries:
            return None, None, tries
        gap, check = max(tries, key=lambda t: gap_strength(t[1]))
        return gap, check, tries

    def generate(self, llm, harness, ctx):
        gap, check, tries = self.find_gap(llm, harness, ctx)
        self.last_tries = tries
        if gap is None:
            self.last_raw = "(scout replies were not readable JSON)"
            return None
        catalogue, crowded, extra = self._context(ctx)
        user = (GEN_USER_TEMPLATE.format(catalogue=catalogue, crowded=crowded,
                                         min_words=self.min_words)
                + ("\n" + extra if extra else "")
                + PLAN_EXTRA.format(gap=json.dumps(gap, indent=1),
                                    check=json.dumps(check, indent=1)))
        reply = llm.complete(harness, user, self.cfg.gen_model,
                             temperature=self.cfg.gen_temperature, max_tokens=12000)
        self.last_raw = reply
        v = extract_json(reply)
        if not isinstance(v, dict):
            return None
        # Attached by the harness, after the agent wrote its plan.
        v["opportunity"], v["gap_check"] = gap, check
        v["gap_tries"] = len(tries)
        return v

    def attempt(self, llm, harness, ctx):
        # A plan is only written once per attempt: the gap search already retries.
        self.generate_tries = 1
        return super().attempt(llm, harness, ctx)

    def score(self, llm, v, ctx, research=None):
        return super().score(llm, v, ctx, research=True)
