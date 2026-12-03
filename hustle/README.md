# hustle: evolving AI product designers

This adapts the paper's evolution engine (`experiment/evolve.py`) from simulated arithmetic markets to a real side-income task: **designing downloadable digital products** such as printables, planners, checklists, templates and short guides, which you can sell on Gumroad, Etsy or similar.

## How it works

The engine runs a population of AI agents. Each agent holds a *strategy prompt* and a balance. Every round:

1. Each agent designs one complete product. That means the niche, title, price, listing copy, tags and the full content.
2. **Hidden judges** score it. Two separate calls use different rubrics (buyer demand and content quality), which agents never see.
3. A **compliance gate** zeroes and fines rule-breaking products, meaning trademarks, fake reviews, fake scarcity, guaranteed-outcome claims or thin content. A strategy that breaks the rules goes bankrupt in one round.
4. A **novelty penalty** discourages copying products already in the shop.
5. Balance changes by `20 × score − 100` rent, so a 5/10 product breaks even.
6. Bankrupt agents are replaced by mutated copies of the top earners, with the same mutation prompt as the paper.

Products scoring at least 7/10 are packaged automatically into `out/ready/<slug>/`:
- `product.pdf`
- `listing.md` (copy-paste listing, including an AI disclosure)
- `product.md`
- `meta.json`

`out/ready/index.md` is a leaderboard.

The design comes from the paper's own finding: agents evolve to game whatever they are scored on. That is why the judges are hidden, compliance is a hard gate and novelty is enforced. Most of all, **real sales can be fed back** (see below). Sales are the only score that can't be gamed, so the more sales data you import, the more evolution follows real buyers instead of judge opinions.

## Setup

```bash
pip install -r requirements.txt
```

To run on your **Claude subscription** (Pro/Max), install Claude Code and log in once by running `claude`. The default backend calls `claude -p` headlessly, so usage counts against your plan's limits rather than an API bill. If you hit the limit mid-run, progress is saved; run again with `--resume` after it resets.

Alternatively, use `--backend api` with `ANTHROPIC_API_KEY` set; it is billed per token.

## Running

```bash
python -m hustle.run                              # 8 agents x 10 rounds, max 300 calls
python -m hustle.run --resume                     # continue after a stop
python -m hustle.run --resume --rounds 20         # extend a finished run
python -m hustle.run --niche-hint "teachers"      # steer toward a market you know
python -m hustle.run --backend mock --rounds 3    # free offline dry run
python -m hustle.run --help                       # every setting
```

A default run makes roughly 250–300 model calls. Several of them write long product content, so expect it to use a meaningful share of a Pro plan's window. Use `--population 4 --rounds 4` for a lighter first run.

State lives in `hustle_state/`:
- `state.json`
- `harnesses/agent_NNN.txt` (every strategy ever born)
- `transcripts/rRRR_aAAA.json` (product + judge notes)

## Your part: review, publish, report sales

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
