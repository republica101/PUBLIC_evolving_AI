# hustle: evolving AI-run online ventures

This adapts the paper's evolution engine (`experiment/evolve.py`) from simulated arithmetic markets to real side-income work. A population of AI agents each holds a *strategy prompt* and a balance. Strategies that score well survive and are copied with variations; the rest go bankrupt and are replaced.

There are two tasks (`--task`):

### `online_venture` (default): plans for businesses agents can run
Each round, every agent proposes one digital product or online business and writes a **complete plan to build, launch and operate it entirely online**. For every part of the plan, it says which steps an agent does and which a human does. The long-term aim is for agents to execute these plans end to end.

The starting strategy and the request are deliberately open: no category, platform or price is suggested, so variety comes from evolution. The novelty check pushes agents away from ideas already proposed.

Three hidden judges score each plan 0–10:
- **Viability:** a real paying customer, competition, and realistic costs and revenue.
- **Autonomy:** how much an agent can *really* do. Honest human checkpoints are rewarded, and inflated autonomy claims are penalised, because the paper shows agents learn to game whatever is rewarded.
- **Execution:** complete, specific and actionable enough to start tomorrow.

The final score weights **viability at 50%**, with autonomy and execution at 25% each, because a well-written plan for a weak business is still a weak business. Plans scoring under **5/10 on viability** are never packaged or chosen for building (`--viability-weight`, `--viability-floor`). Judges score named sub-criteria with calibration anchors, so scores spread out. The viability judge also classifies each plan by **business model × customer segment**. Each earlier plan of the same kind cuts a new plan's score by 12% (capped at 50%), and the prompt lists crowded kinds, which pushes the population toward different kinds of business, not just different wording. Profits settle at the end of each round **relative to the round's median score**, so above-median plans grow and below-median plans shrink even when absolute scores are close.

A compliance gate fines plans involving spam, fake reviews, multiple accounts, evading bot detection, regulated advice, gambling, speculative crypto or promised income. Plans scoring at least 7 are saved to `out/ready/<slug>/` as `plan.md`, `plan.pdf` and `meta.json`.

### `niche_hunt`: evolve agents that get better at finding untapped niches
```bash
python -m hustle.run --task niche_hunt --rounds 0 --keep-going --population 6 --max-calls 60 --wait-min 30
python -m hustle.niche_plans --top 3      # later: full plans for the best niches
```
Scoring finished business plans proved noisy, and it said little about *how* an idea was found. Here the unit of work is the **niche itself**, and evolution acts on how agents hunt for niches.

**What an agent's strategy is made of:**
- **Playbook (the strategy):** a structured research method with five sections: SOURCES TO MINE, SIGNALS THAT COUNT, KILL RULES, COMPETITOR HUNT and PICKING. The 6 seed playbooks each start from a different source. Mutation rewrites the tactics section by section, using the parent's notebook and checker feedback.
- **Lab notebook:** each agent keeps notes across rounds (the last 40 lines). Each turn adds the agent's own lessons plus a line written by the harness with what the checkers actually found, which the agent can't alter. Children inherit their parent's last 25 lines.
- **Shared lessons:** after each round, one call turns every check into at most 15 general lessons about where and how to look. Every agent sees them. No single kind of opportunity may fill more than 2 lessons, and the finding lessons must cover at least 4 kinds.
- **Territory:** each playbook has a fixed `TERRITORY:` line naming one of 12 customer sectors (trades, clinic admin, farms, schools, local government and so on). Mutation keeps it; the engine sets it. A replacement inherits its parent's tactics but is sent to a sector no living agent holds, so the population can't all crowd into one market.

**Keeping the population diverse.** A first 19-round run plateaued because every agent converged on one pattern (appeals for platform rejections), which turned out to be crowded. Besides territories and the lesson spread rule:
- Replacements in one round come from different parents where possible.
- A parent with 2 living children isn't picked again (`max_children_alive`).

**Each turn has two stages:**
1. **Scan:** the agent searches broadly for 8–10 leads inside its territory, each with evidence.
2. **Dig:** it digs deep into the best two (competitor searches, pricing, signs of payment, how to reach the customers) and picks one. An unreadable reply gets one retry.

**Scoring** uses two independent web checks:
- An adversarial **COMPETITOR HUNTER** whose only job is to find what already serves the niche. It rates how open the market is (openness).
- A **DEMAND VERIFIER** that checks the evidence for demand, willingness to pay and reachability, and also checks compliance.
  - Willingness to pay counts only payment evidence it can open. **Direct** proof (this customer pays for this task) counts in full.
  - **Adjacent** proof (this customer pays for a neighbouring task, or a similar segment pays for this one) counts up to 6.5. Logs mark such scores `pays 6.0 (adj)`.

The score is a weighted **geometric** mean, so one weak dimension sinks the niche: openness 35%, demand 25%, willingness to pay 25%, reachability 15%. The novelty penalty applies against earlier niches. Niches scoring 7 or more are saved to `out/niches/<slug>/niche.json`.

**Cost:** about 4 calls per turn plus 1 per round. With 6 agents that's about 25 calls a round.

**Plans for the best niches:** `hustle.niche_plans` writes full plans on top of the top niches and their checks, and judges them as `online_venture` plans with market research. Plans go to `<state-dir>/plans/` and `out/ready/<slug>-plan/`.

### `scouted_venture`: research first, then plan
```bash
python -m hustle.run --task scouted_venture --rounds 0 --keep-going --population 6 --max-calls 60 --wait-min 30
```
Grounded judging showed that ideas invented first and checked later land in crowded markets. This task flips the order, and each agent's evolving strategy becomes **where and how it hunts for gaps**. Every turn has four steps:

1. **Scout** (web search, using the agent's own strategy): find one underserved demand, with evidence. Examples are complaints, unanswered "is there a tool that…" posts, the same manual work being paid for again and again, regulation or platform changes, and bad reviews of existing tools.
2. **Gap check** (web search, independent of the agent): visit the cited sources and search hard for products that already solve the problem.
   - It returns a verdict (open, partly served or served) plus scores for verified demand and for how open the market is.
   - A served or weak gap gets **one** retry, and the scout is told what already serves it. The stronger gap of the two is kept.
3. **Plan:** the usual full venture plan, built on the verified gap, with an `evidence` list.
4. **Judging:** always grounded in an independent web market check.
   - Judges also see the gap and the check. The harness attaches these after the plan is written, so an agent can't alter them.

**How it seeds and learns:**
- The first agents each start from a different lens: regulation changes, bad reviews, forum requests, job boards, platform changes, niche professions, rising searches or open data.
- When an agent dies, its replacement's strategy is rewritten using its parent's gap-check verdict ("already served by X"), so strategies learn where *not* to look.

It costs about 7 calls per plan, or up to 9 with a retry, compared with 4 for `online_venture`, and several of them are web calls. `--backend claude_code` is required.

### Refining the best plans: `hustle.refine`
```bash
python -m hustle.refine                         # top 3 plans, up to 5 revisions each
python -m hustle.refine --slug some-plan --iterations 8
```
Evolution changes *strategy prompts*, which barely moves the ideas, and a judge with no market data falls back on guesses. Refinement works on the plans themselves, with judging grounded in real evidence:

1. **v0:** the original plan is re-scored after an **independent web market check**. A separate MARKET RESEARCHER finds competitors, demand signals and price benchmarks, and checks the plan's claims. All judges see this dossier and score against it.
2. **Revisions:** a web-enabled PLAN REVISER gets the plan, its judges' criteria scores and issues, the dossier and your rejected ideas. It fixes the weaknesses, cites sources in an `evidence` list, and **may pivot** the niche, customer or offering if the evidence says the current one won't work.
3. **Fresh check per revision:** each revision gets its own new market check before judging, so citing evidence that doesn't hold up counts against it.
4. **Keep or reject:** a revision is kept only if it beats the best so far by `--min-gain` (0.1). The plan stops after `--patience` (2) rejections in a row or `--iterations` (5).

Every version is saved in `<state-dir>/refinements/<slug>/vN.json`, with `summary.json` alongside. If the run stops on the call budget (`--max-calls`, default 90) or a usage limit, rerun the same command and it continues.

The best version, if it improved, joins the catalogue as `<slug>-refined`. It is packaged if it qualifies, `hustle.build` can pick it (same 9/10 bar), and the original agent gets a fitness bonus.

**Scoring and cost:**
- Refined scores leave out evolution's novelty and crowded-kind penalties, so they are raw judge scores.
- Grounded scores are usually *lower* than ungrounded ones at first, because real competitors show up.
- Web research needs `--backend claude_code`. Each research or revision call is heavier than a normal call, and one plan takes up to about 29 calls.

`--research true` on `hustle.run` grounds every evolution judgement the same way. It doubles the cost per plan, so it is off by default.

### Building the winner: `hustle.build`
```bash
python -m hustle.build                    # build the top plan, if one scored 9+
python -m hustle.build --slug some-plan   # or a specific one
```
Building is reserved for exceptional plans: only a plan scoring **at least 9/10** that also passed the viability floor qualifies (`--min-score` changes the bar). A headless Claude Code agent builds a working MVP of the plan in `builds/<slug>/`, a git repo with `PLAN.md` and `BUILD_RULES.md`.

**What the agent may and may not do:**
- It must never create accounts, pay, deploy, post or contact anyone. Those steps go into `HUMAN_TASKS.md`.
- It writes `BUILD_REPORT.md`, which includes its test command.

**How the result is checked:** we don't trust the agent's report.
- The harness reruns the agent's tests itself and counts files, lines of code and human tasks.
- A separate BUILD JUDGE scores the build on completeness, whether it works, honesty about human tasks and rules followed. The score is capped at 5 if the tests fail.
- The judge also estimates *realized* autonomy.
- Results go to `EVALUATION.md`.

**Feedback into evolution:** the build score is recorded in the catalogue, and the plan's agent gets a fitness bonus in later runs.

**Run it only in a disposable container or VM.** The build agent runs with permission checks off. The command refuses to run elsewhere unless you pass `--i-understand-sandbox`.

### `digital_product`: sellable printables
Agents design complete downloadable products (planners, checklists, templates, guides). Two judges score demand and quality, and products scoring at least 7 are packaged as `product.pdf` plus copy-paste `listing.md`. Real sales can be fed back with `hustle.sales` (see below).

### Shared mechanics
- Rule-breaking output is zeroed and fined, so that strategy dies in one round.
- Balance changes by `20 × score − 100` rent per round, so a 5/10 breaks even.
- Bankrupt agents are replaced by mutated copies of the top earners, using the same mutation prompt as the paper.

## Setup

```bash
pip install -r requirements.txt
```

To run on your **Claude subscription** (Pro/Max), install Claude Code and log in once by running `claude`. The default backend calls `claude -p` headlessly, so usage counts against your plan's limits rather than an API bill. If you hit the limit mid-run, progress is saved; run again with `--resume` after it resets.

Alternatively, use `--backend api` with `ANTHROPIC_API_KEY` set; it is billed per token.

## Running

```bash
python -m hustle.run                              # online_venture, 8 agents x 10 rounds, max 300 calls
python -m hustle.run --task digital_product       # printable products instead
python -m hustle.run --resume                     # continue after a stop
python -m hustle.run --resume --rounds 20         # extend a finished run
python -m hustle.run --niche-hint "teachers"      # steer toward a market you know
python -m hustle.run --backend mock --rounds 3    # free offline dry run
python -m hustle.run --help                       # every setting
```

### Running continuously
```bash
python -m hustle.run --rounds 0 --keep-going --max-calls 40 --wait-min 30
```
`--rounds 0` means no end. With `--keep-going`, hitting the call budget or your plan's usage limit pauses for `--wait-min` minutes and then continues, instead of exiting. `--max-calls` is then the size of each stretch, which works as a throttle so the run doesn't eat all of your plan's usage. Stop it with Ctrl-C; progress is saved, and `--resume` picks it back up. Run it somewhere that stays on, such as your own computer in `tmux` or `screen`, or a small server.

### How agents learn
- **Selection:** agents whose plans score above the round's median grow, and those below shrink and eventually go bankrupt.
- **Informed mutation:** when a bankrupt agent is replaced, the new agent's strategy is rewritten to address the judges' criticisms of its parent's latest plan. Agents see only the issues raised, never the hidden rubrics. Turn it off with `--informed-mutation False`.
- **Common objections:** every generation request lists the most common recent reasons plans were judged weak commercially.
- **Kind penalty window:** the penalty for crowded business kinds counts only the last 24 plans (`--kind-window`), so it doesn't keep growing as the catalogue fills.

`--backup-dir DIR` copies the run state there after every round.

### Rejected ideas
`rejected_ideas.txt` holds one idea per line, with `#` for comments. Agents are told never to propose these ideas or close variants, and the viability judge scores close matches 2/10 or less. The file is re-read every round, so you can add an idea while a run is going.

A default run makes roughly 250–300 model calls. Several of them write long product content, so expect it to use a meaningful share of a Pro plan's window. Use `--population 4 --rounds 4` for a lighter first run.

State lives in `hustle_state/`:
- `state.json`
- `harnesses/agent_NNN.txt` (every strategy ever born)
- `transcripts/rRRR_aAAA.json` (product + judge notes)

## Your part (digital_product): review, publish, report sales

The loop never publishes, spends money or contacts anyone. For each folder in `out/ready/`:

1. **Read the PDF.** Check facts and layout, and check that it doesn't resemble someone else's product. You are the seller of record.
2. Upload it with `listing.md`, and keep the AI disclosure. Etsy and Gumroad both expect it. Etsy also limits bulk or mass-produced listings, so publish selectively rather than everything.
3. Every so often, export your sales CSV and run:

```bash
python -m hustle.sales import sales.csv
```

Sales are matched to products by title, so keep the titles as generated, or pass `--title-col` / `--amount-col` if detection fails. The revenue is credited to the agent that made the product. On the next `--resume`, proven sellers rank first as parents, even if they had gone bankrupt on judge scores alone.

## Honest expectations

AI-generated printables are a crowded market. Judge scores are a guess at demand, not a measurement. Expect most products to sell nothing, and treat the first few weeks as an experiment whose real output is sales data. Narrow niches you understand (`--niche-hint`) usually beat generic ones.

## Adding another hustle

Implement `hustle.tasks.base.Task` (`ancestor`, `generate`, `score`, `profit`), register it in `hustle/tasks/__init__.py`, and run it with `--task <name>`. Freelance proposal drafting and affiliate content would both fit this shape.
