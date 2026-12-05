# Niche hunt results — 4 Dec 2026

The output of one `hustle` run with `--task niche_hunt`: 6 agents over 6 rounds on Claude Sonnet, using about 230 model calls. Each agent's strategy is an evolving research playbook. Agents keep lab notebooks that their replacements inherit, and a shared lessons list is updated after every round.

Each niche was scored by two independent web researchers. A competitor hunter tried to find whatever already serves it, and a demand verifier checked the evidence. The score is a weighted geometric mean: openness 35%, demand 25%, willingness to pay 25% and reachability 15%. The full plans for the top niches were then judged as `online_venture` plans, with independent market research.

## Contents
- `niches.md`: all 36 niches found, with sub-scores and the competitors the checkers found.
- `plans/`: full plans (`plan.md`, `plan.pdf`, `meta.json`) for the top 3 niches. The matching `*.json` files hold the judges' notes and market research.
- `lessons.md`: the shared lessons at the end of the run.
- `playbooks/`: the six surviving agents' playbooks and the last lines of their notebooks. a008 and a009 are playbooks rewritten by evolution.

## Scores by round

The run continued overnight past round 6. See `progress.md` for the live per-round table and the run status.

| Round | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Median niche score | 5.03 | 4.97 | 4.88 | 4.54 | 5.06 | 4.98 |
| Best niche score | 6.00 | 6.24 | 5.87 | 5.49 | 6.05 | 5.94 |

In round 4, agents learned only *what to reject*: two agents returned "no lead survived", and the median fell to 4.54. After that round the learning loop was rebalanced:
- At least half the lessons must be about *where to look*, drawn from the best niches.
- Playbook rewrites must add a new source and keep at most 7 rules for dropping a lead.
- Agents must always submit their best lead.

After the fix, the median recovered, nobody gave up, and the lessons began pointing *toward* kinds of opportunity. Examples:
- rejection-prone "gate" reviews where failure costs revenue
- rules spread across many cities or agencies
- customers too small for enterprise tools
- tasks with no freelancer supply

## Top niches and their plans

| Niche (niche score) | Plan | Plan score | Why it fell short |
|---|---|---|---|
| Pre-checking veteran-owned businesses' VetCert application documents (6.05) | VetCert PreCheck, $149 per packet | 5.65 | Nobody shown to pay $149. The government says it processes applications in about 12 days with no backlog, so there's little urgency. |
| Low-cost renewal prep across many US states for small nonprofits that must register to fundraise (6.24) | RenewalDesk, subscription | 5.53 | The price advantage was overstated: renewal-only services already charge about $125–200 per state. The forum demand evidence was unverified. |
| Evidence packs for appealing Google Merchant Center "misrepresentation" suspensions (6.03) | AppealPack for Shopify, $99 / $179 | 5.54 | ShieldKit Pro and GMCSuspension already offer this, including a $99 audit. |

## Takeaways
- **Strategy formation works.** Playbooks gained concrete, learned tactics: GitHub feature requests, public-records counts to size a market, "no gig supply" checks, and do-not-revisit lists built from notebooks.
- **The scores didn't rise.** Every niche got stuck on willingness to pay (about 3.5–5). Web research can confirm that a gap and real pain exist, but rarely that small customers will pay.
- **Next directions:**
  1. Require and score only *visible* payment evidence, such as priced gigs, paid templates, or vendors that customers complain about but keep paying.
  2. Run longer and bigger, for example 10 agents for 20 rounds. Six rounds of six agents is a small sample, and repeat scores of the same plan vary by about ±0.3.

Resume the run with:

```bash
python -m hustle.run --task niche_hunt --resume --state-dir <state-dir>
```

The full state directory wasn't saved here.

## Overnight continuation (rounds 7–19)

The run continued overnight with 6 agents. From round 9 on, willingness to pay was scored only on payment evidence the checker could open. A watchdog stopped it after round 19 on a plateau: the best 3-round median (5.11, rounds 12–14) wasn't beaten for 5 rounds, and no niche reached 6.5. `progress.md` has the per-round table.

**Why it plateaued:**
- **One pattern took over.** The shared lessons converged on "rejection-prone gate tasks", and by the end every agent hunted platform suspension and rejection fixes (Amazon, KDP, Google Ads, Apple, Chrome, Microsoft). These have real demand but are already served by gigs, attorneys and dedicated services. Openness fell to 3.7 in round 19.
- **Open niches lacked direct payment proof,** so willingness to pay scored 3–4 there.
- **Replacements came mostly from one or two parents.**

**Best new finds:**
- Microsoft Partner Center verification fix: 6.08
- KDP suspension appeal pack: 6.06, with 2 confirmed payment proofs
- GSA Schedule offer pre-check: 6.00

The next run (`results/niche_hunt_2026-12-05/`) adds three fixes: sector territories, a spread rule for lessons with diverse parents, and capped credit for adjacent payment evidence.
