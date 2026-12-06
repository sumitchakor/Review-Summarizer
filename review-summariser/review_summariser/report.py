"""Builds the theme summary as one self-contained HTML page."""

import html
from collections import Counter

from .themes import THEME_ORDER, label

CSS = """
body{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1d2330;background:#f6f7f9;margin:0}
main{max-width:980px;margin:0 auto;padding:32px 20px 60px}
h1{font-size:1.6rem;margin:0 0 4px}h2{font-size:1.2rem;margin:36px 0 12px}h3{font-size:1rem;margin:18px 0 6px}
.sub{color:#5d6678;margin:0 0 20px}
.cards{display:flex;gap:12px;flex-wrap:wrap}.card{background:#fff;border:1px solid #dfe3ea;border-radius:10px;padding:14px 18px;min-width:150px}
.big{font-size:1.6rem;font-weight:600}.muted{color:#5d6678;font-size:.85rem}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #dfe3ea;border-radius:10px;overflow:hidden}
th,td{padding:9px 12px;text-align:left;border-bottom:1px solid #eef0f4;font-size:.92rem;vertical-align:top}
th{background:#f0f2f6;font-weight:600}
.bar{display:inline-block;height:10px;border-radius:5px;vertical-align:middle}
.neg{background:#c8553d}.pos{background:#3b7d5c}.mid{background:#a0a7b4}
.quote{background:#fff;border-left:3px solid #c8553d;padding:6px 12px;margin:6px 0;font-size:.92rem}
.quote.p{border-color:#3b7d5c}.rid{color:#5d6678;font-size:.8rem;margin-left:6px}
.note{background:#fff8e6;border:1px solid #f0dca8;border-radius:8px;padding:10px 14px;font-size:.9rem;margin-top:16px}
"""


def _e(x):
    return html.escape(str(x))


def build_report(records, title="Guest review summary"):
    n = len(records)
    avg = sum(r["rating"] for r in records) / n if n else 0
    stars = Counter(r["rating"] for r in records)
    mentions = Counter(t for r in records for t in r["themes"])
    complaints = Counter(t for r in records for t in r["complaints"])
    praise = Counter(t for r in records for t in r["praise"])
    order = sorted(THEME_ORDER, key=lambda t: (-complaints[t], -mentions[t]))

    out = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{_e(title)}</title><style>{CSS}</style></head><body><main>",
           f"<h1>{_e(title)}</h1><p class='sub'>{n} reviews grouped into {len(THEME_ORDER)} themes. "
           "Themes are found by keyword rules and can be wrong; check the quoted evidence before acting.</p>",
           "<div class='cards'>",
           f"<div class='card'><div class='big'>{n}</div><div class='muted'>reviews</div></div>",
           f"<div class='card'><div class='big'>{avg:.1f} / 5</div><div class='muted'>average rating</div></div>",
           f"<div class='card'><div class='big'>{sum(1 for r in records if r['complaints'])}</div><div class='muted'>reviews with at least one complaint</div></div>",
           f"<div class='card'><div class='big'>{sum(1 for r in records if r['rating'] <= 2)}</div><div class='muted'>reviews of 1-2 stars</div></div>",
           "</div>",
           "<h2>Ratings</h2><table><tr><th>Stars</th><th>Reviews</th><th></th></tr>"]
    for s in (5, 4, 3, 2, 1):
        out.append(f"<tr><td>{s}</td><td>{stars[s]}</td><td><span class='bar {'pos' if s >= 4 else 'neg' if s <= 2 else 'mid'}' style='width:{stars[s] * 4}px'></span></td></tr>")
    out.append("</table>")

    out.append("<h2>Themes, most complained about first</h2><table><tr><th>Theme</th><th>Reviews mentioning</th>"
               "<th>Praised</th><th>Complained about</th><th>Complaint share</th></tr>")
    for t in order:
        share = complaints[t] / mentions[t] if mentions[t] else 0
        out.append(f"<tr><td>{_e(label(t))}</td><td>{mentions[t]}</td><td>{praise[t]}</td><td>{complaints[t]}</td>"
                   f"<td><span class='bar neg' style='width:{int(share * 120)}px'></span> {share:.0%}</td></tr>")
    out.append("</table>")

    out.append("<h2>What guests said, by theme</h2>")
    for t in order:
        if not mentions[t]:
            continue
        out.append(f"<h3>{_e(label(t))} <span class='muted'>({complaints[t]} complaints, {praise[t]} praise)</span></h3>")
        neg, pos = [], []
        for r in records:
            # One quote per review, the longest clause, so the examples come from different guests.
            for want, bucket, limit, kind in ((-1, neg, 3, "complaints"), (1, pos, 2, "praise")):
                if len(bucket) >= limit or t not in r[kind]:
                    continue
                quotes = [ev["text"] for ev in r["evidence"] if ev["sentiment"].get(t) == want and len(ev["text"].split()) >= 4]
                if quotes:
                    bucket.append((max(quotes, key=len), r["review_id"]))
        for txt, rid in neg:
            out.append(f"<div class='quote'>{_e(txt)}<span class='rid'>{_e(rid)}</span></div>")
        for txt, rid in pos:
            out.append(f"<div class='quote p'>{_e(txt)}<span class='rid'>{_e(rid)}</span></div>")

    urgent = sorted((r for r in records if r["rating"] <= 2), key=lambda r: (r["rating"], -len(r["complaints"])))
    out.append("<h2>Answer these first (1-2 stars)</h2><table><tr><th>Review</th><th>Stars</th><th>Title</th><th>Complaints</th></tr>")
    for r in urgent:
        out.append(f"<tr><td>{_e(r['review_id'])}</td><td>{r['rating']}</td><td>{_e(r['title'])}</td>"
                   f"<td>{_e(', '.join(label(t) for t in r['complaints']) or '-')}</td></tr>")
    out.append("</table>")
    out.append("<div class='note'>Personal details (names of staff and reviewers, emails, links, phone numbers) were removed before this report was made. "
               "Draft replies are not published automatically: each one must be approved by a person in the approval screen.</div>")
    out.append("</main></body></html>")
    return "\n".join(out)
