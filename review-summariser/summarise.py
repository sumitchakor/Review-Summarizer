"""Step 1: group the reviews into themes and draft a reply to each one.

    python summarise.py                      # uses data/reviews.csv
    python summarise.py --input my.csv       # your own reviews (columns: review_id, rating, title, text)
    python summarise.py --signature "Front Office Team, Hotel Name"
    python summarise.py --llm                # optional: LLM drafts (see README)

Writes:
    output/summary.html   theme summary to read and share
    output/drafts.json    draft replies waiting for a person to approve (step 2: python review_app.py)
"""

import argparse
import json
import os
import sys

from review_summariser.pipeline import DEFAULT_INPUT, DEFAULT_NAMES, ROOT, load_inputs, process
from review_summariser.report import build_report
from review_summariser.themes import label

OUT = os.path.join(ROOT, "output")


def main():
    ap = argparse.ArgumentParser(description="Group hotel reviews into themes and draft replies for approval.")
    ap.add_argument("--input", default=DEFAULT_INPUT, help="CSV with review_id, rating, title, text")
    ap.add_argument("--names", default=DEFAULT_NAMES, help="file of people's names to remove")
    ap.add_argument("--signature", default="Guest Relations Team", help="how replies are signed")
    ap.add_argument("--llm", action="store_true", help="draft replies with an LLM (needs LLM_* env vars)")
    ap.add_argument("--force", action="store_true", help="overwrite drafts that already have approvals")
    args = ap.parse_args()

    drafts_path = os.path.join(OUT, "drafts.json")
    if os.path.exists(drafts_path) and not args.force:
        with open(drafts_path, encoding="utf-8") as fh:
            decided = sum(1 for d in json.load(fh) if d.get("status") != "pending")
        if decided:
            sys.exit(f"output/drafts.json already has {decided} approved or rejected replies. "
                     "Export them first (python review_app.py), then run again with --force to start over.")

    llm = None
    if args.llm:
        from review_summariser.llm import LLMError, OpenAICompatibleLLM
        try:
            llm = OpenAICompatibleLLM()
        except LLMError as exc:
            sys.exit(f"Cannot use --llm: {exc}. See README.md, section 'Optional LLM drafting'.")

    rows, names = load_inputs(args.input, args.names)
    records = process(rows, names, args.signature, llm)

    os.makedirs(OUT, exist_ok=True)
    with open(drafts_path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, indent=1, ensure_ascii=False)
    with open(os.path.join(OUT, "summary.html"), "w", encoding="utf-8") as fh:
        fh.write(build_report(records))

    complaints = {}
    for r in records:
        for t in r["complaints"]:
            complaints[t] = complaints.get(t, 0) + 1
    top = sorted(complaints.items(), key=lambda x: -x[1])[:3]
    print(f"Analysed {len(records)} reviews.")
    print("Most complained about: " + ", ".join(f"{label(t)} ({n})" for t, n in top))
    print(f"Drafts passing all checks: {sum(r['checks_passed'] for r in records)}/{len(records)}"
          + (f"  (LLM drafts used: {sum(r['draft_source'] == 'llm' for r in records)})" if llm else ""))
    print("Saved output/summary.html and output/drafts.json")
    print("Next: python review_app.py   (approve or edit each reply)")


if __name__ == "__main__":
    main()
