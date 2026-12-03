"""
Feed real sales back into evolution.

    python -m hustle.sales import sales.csv [--state-dir hustle_state]

Reads a sales export (Gumroad, Etsy "Sold Order Items", or any CSV with a
product-title column and an amount column), matches each row to a product in
the shop catalogue by title, and credits the revenue to the agent that made it.
On the next run those agents rank higher as parents (fitness includes
sales_weight x real revenue), and an agent whose product sold can be chosen as
a parent even if it went bankrupt on judge scores alone.

Column names are auto-detected; override with --title-col / --amount-col.
"""

import argparse
import csv
import re
import sys
from pathlib import Path

from .evolve import State
from .package import write_index
from .tasks.digital_product import jaccard, words

TITLE_COLS = ["item name", "product", "product name", "product title", "title",
              "item title", "listing title"]
AMOUNT_COLS = ["item total", "sale price ($)", "sale price", "price", "net total",
               "order value", "amount", "total", "net"]


def _find(header, wanted, override):
    if override:
        if override not in header:
            raise SystemExit(f"Column {override!r} not in CSV. Columns: {header}")
        return override
    low = {h.lower().strip(): h for h in header}
    for w in wanted:
        if w in low:
            return low[w]
    raise SystemExit(f"Could not detect a column for {wanted[0]!r}. "
                     f"Columns: {header}. Use --title-col/--amount-col.")


def _money(v):
    v = re.sub(r"[^0-9.\-]", "", str(v or ""))
    try:
        return float(v)
    except ValueError:
        return 0.0


def match_product(title, catalogue, threshold=0.8):
    t = title.strip().lower()
    for p in catalogue:
        if p["title"].strip().lower() == t:
            return p
    tw = set(words(title))
    best = max(catalogue, key=lambda p: jaccard(tw, set(words(p["title"]))), default=None)
    if best and jaccard(tw, set(words(best["title"]))) >= threshold:
        return best
    return None


def import_sales(state_dir, csv_path, out_dir="out", title_col=None, amount_col=None,
                 log=print):
    state = State.load(state_dir)
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        tcol = _find(reader.fieldnames, TITLE_COLS, title_col)
        acol = _find(reader.fieldnames, AMOUNT_COLS, amount_col)
        rows = list(reader)

    # Recompute from scratch so re-importing the same file is idempotent.
    by_slug = {}
    unmatched = {}
    for row in rows:
        p = match_product(row.get(tcol, ""), state.catalogue)
        amt = _money(row.get(acol))
        if p:
            by_slug[p["slug"]] = by_slug.get(p["slug"], 0.0) + amt
        else:
            unmatched[row.get(tcol, "")] = unmatched.get(row.get(tcol, ""), 0.0) + amt

    agents = {a.id: a for a in state.agents}
    for a in agents.values():
        a.real_revenue = 0.0
    for p in state.catalogue:
        p["sales_usd"] = round(by_slug.get(p["slug"], 0.0), 2)
        if p["sales_usd"] and p["agent_id"] in agents:
            agents[p["agent_id"]].real_revenue += p["sales_usd"]

    state.save(state_dir)
    write_index(out_dir, state.catalogue)
    log(f"Matched ${sum(by_slug.values()):.2f} across {len(by_slug)} products.")
    for slug, amt in sorted(by_slug.items(), key=lambda x: -x[1]):
        log(f"  ${amt:8.2f}  {slug}")
    if unmatched:
        log(f"Unmatched titles ({len(unmatched)}): " +
            "; ".join(list(unmatched)[:10]))
    return by_slug, unmatched


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hustle.sales")
    sub = ap.add_subparsers(dest="cmd", required=True)
    imp = sub.add_parser("import", help="import a sales CSV export")
    imp.add_argument("csv")
    imp.add_argument("--state-dir", default="hustle_state")
    imp.add_argument("--out-dir", default="out")
    imp.add_argument("--title-col")
    imp.add_argument("--amount-col")
    args = ap.parse_args(argv)
    if not (Path(args.state_dir) / "state.json").exists():
        sys.exit(f"No run found in {args.state_dir}/")
    import_sales(args.state_dir, args.csv, args.out_dir, args.title_col, args.amount_col)


if __name__ == "__main__":
    main()
