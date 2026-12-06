"""Runs the whole process on a CSV of reviews: redact, analyse, draft, check."""

import csv
import os

from .analyse import analyse_review
from .drafting import addressed, draft_reply
from .guardrails import check_reply, passed
from .redact import load_names, redact

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INPUT = os.path.join(ROOT, "data", "reviews.csv")
DEFAULT_NAMES = os.path.join(ROOT, "data", "redact_names.txt")
REQUIRED_COLUMNS = ("review_id", "rating", "title", "text")


def load_reviews(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path} is missing column(s): {', '.join(missing)}")
        rows = list(reader)
    for r in rows:
        try:
            rating = int(float(r["rating"]))
        except ValueError:
            raise ValueError(f"Review {r['review_id']}: rating '{r['rating']}' is not a number")
        if not 1 <= rating <= 5:
            raise ValueError(f"Review {r['review_id']}: rating must be 1-5")
        r["rating"] = rating
    return rows


def process(rows, names, signature="Guest Relations Team", llm=None):
    """Return one record per review, ready to save as output/drafts.json."""
    records = []
    for r in rows:
        title = redact(r["title"], names)
        text = redact(r["text"], names)
        a = analyse_review(r["review_id"], r["rating"], title, text)
        draft = draft_reply(r["review_id"], r["rating"], a.praise, a.complaints, signature)
        source, note = "template", ""
        if llm is not None:
            draft, source, note = _llm_draft(llm, r, title, text, a, signature, names, draft)
        checks = check_reply(draft, title + " " + text, addressed(a.complaints), names)
        records.append({
            "review_id": r["review_id"],
            "rating": r["rating"],
            "title": title,
            "text": text,
            "themes": a.themes,
            "complaints": a.complaints,
            "praise": a.praise,
            "evidence": a.to_dict()["evidence"],
            "draft": draft,
            "draft_source": source,
            "note": note,
            "checks": checks,
            "checks_passed": passed(checks),
            "status": "pending",      # pending -> approved / rejected, set by a person
            "final_reply": "",
        })
    return records


def _llm_draft(llm, r, title, text, a, signature, names, template_draft):
    from .llm import LLMError, build_prompt
    prompt = build_prompt(title + "\n" + text, r["rating"], a.praise, a.complaints, signature)
    try:
        reply = llm.complete(prompt)
    except LLMError as exc:
        return template_draft, "template", f"LLM unavailable ({exc}); template draft used."
    checks = check_reply(reply, title + " " + text, a.complaints, names)
    if passed(checks):
        return reply, "llm", ""
    failed = "; ".join(c["check"] for c in checks if not c["passed"])
    return template_draft, "template", f"LLM draft failed checks ({failed}); template draft used."


def load_inputs(input_path=DEFAULT_INPUT, names_path=DEFAULT_NAMES):
    return load_reviews(input_path), load_names(names_path)
