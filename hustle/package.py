"""
Turn a high-scoring product into a ready-to-upload folder:

  out/ready/<slug>/product.pdf   the sellable file (cover page + content)
  out/ready/<slug>/listing.md    title, price, description, tags, AI disclosure
  out/ready/<slug>/meta.json     scores, judge notes, which agent made it
  out/ready/index.md             leaderboard of everything packaged

Uses fpdf2's built-in Helvetica so it runs anywhere with no system libraries;
text is folded to Latin-1 (smart quotes, dashes and bullets are mapped, other
symbols dropped).
"""

import json
import re
import unicodedata
from pathlib import Path

import markdown
from fpdf import FPDF

AI_DISCLOSURE = ("This product was created with the help of AI tools and is "
                 "provided for general informational and personal use.")

_FOLD = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-",
         "—": " - ", "…": "...", "•": "-", " ": " ",
         "☐": "[ ]", "☑": "[x]", "✓": "x", "✔": "x", "→": "->"}


def to_latin1(text):
    text = "".join(_FOLD.get(ch, ch) for ch in str(text))
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"(?<=\S)  +", " ", text)  # collapse doubles, keep indentation
    return text.encode("latin-1", "ignore").decode("latin-1")


def slugify(title, taken=()):
    base = re.sub(r"[^a-z0-9]+", "-", to_latin1(title).lower()).strip("-")[:60] or "product"
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    return slug


def render_document(path, title, subtitle, body_md, footer=AI_DISCLOSURE):
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_margins(20, 20, 20)

    # Cover page.
    pdf.add_page()
    pdf.set_y(90)
    pdf.set_font("helvetica", "B", 26)
    pdf.multi_cell(0, 12, to_latin1(title), align="C")
    if subtitle:
        pdf.ln(4)
        pdf.set_font("helvetica", "", 14)
        pdf.multi_cell(0, 8, to_latin1(subtitle), align="C")
    if footer:
        pdf.set_y(-40)
        pdf.set_font("helvetica", "I", 8)
        pdf.multi_cell(0, 4, to_latin1(footer), align="C")

    # Content. Checkbox lists from Markdown ("- [ ] item") render as brackets.
    pdf.add_page()
    html = markdown.markdown(to_latin1(body_md), extensions=["tables", "sane_lists"])
    pdf.set_font("helvetica", "", 11)
    pdf.write_html(html, font_family="helvetica", warn_on_tags_not_matching=False,
                   table_line_separators=True)
    pdf.output(str(path))


def render_pdf(product, path):
    render_document(path, product.get("title", ""), product.get("subtitle"),
                    product.get("content_markdown", ""))


def listing_markdown(product, score):
    tags = ", ".join(product.get("tags", []) or [])
    return f"""# {product.get('title', '')}

**Price:** ${product.get('price_usd', '')}  |  **Format:** {product.get('format', '')}  |  **Judge score:** {score}/10

## Listing description

{product.get('listing_description', '').strip()}

{AI_DISCLOSURE}

## Tags

{tags}

## Who it's for

{product.get('target_buyer', '')}

---
Before uploading: open product.pdf and read it through. Check facts, layout and
that nothing resembles someone else's product. You are the seller of record.
"""


def package_product(out_dir, slug, product, attempt, agent_id, round_idx):
    d = Path(out_dir) / "ready" / slug
    d.mkdir(parents=True, exist_ok=True)
    render_pdf(product, d / "product.pdf")
    (d / "listing.md").write_text(listing_markdown(product, attempt.score))
    (d / "product.md").write_text(product.get("content_markdown", ""))
    (d / "meta.json").write_text(json.dumps({
        "slug": slug, "agent_id": agent_id, "round": round_idx,
        "score": attempt.score, "breakdown": attempt.breakdown,
        "niche": product.get("niche"), "price_usd": product.get("price_usd"),
    }, indent=1))
    return d


def write_index(out_dir, catalogue):
    rows = sorted((p for p in catalogue if p.get("packaged")),
                  key=lambda p: (p.get("sales_usd", 0), p["score"]), reverse=True)
    lines = ["# Ready for review", "",
             "Review each one before acting on it. Sorted by real sales, then judge score.", "",
             "| Score | Sales $ | Price | Title | Folder | Agent | Round |",
             "|---|---|---|---|---|---|---|"]
    lines += [f"| {p['score']} | {p.get('sales_usd', 0):.2f} | ${p.get('price_usd')} | "
              f"{p['title']} | `{p['slug']}/` | a{p['agent_id']:03d} | {p['round']} |"
              for p in rows]
    d = Path(out_dir) / "ready"
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("\n".join(lines) + "\n")
