# Review Summariser: hotel reviews to themes and approved replies

A tool that groups **100 public hotel reviews** into **10 themes**, shows what guests praise and complain about, and drafts a **polite reply to every review**. Nothing is published until a person **approves, edits or rejects** each reply.

Built as the *Review summariser* exercise from the 17 October session on AI-agent skills (KJSIT, Department of IT). The exercise tests **prompt design, evaluation and human-in-the-loop**.

**Demo video (2 min):** _add your screen-recording link here_

| | |
|---|---|
| Data | 100 public TripAdvisor hotel reviews (Apache-2.0 dataset, [details](data/SOURCE.md)) |
| Themes | Cleanliness, Staff & service, Check-in & booking, Noise & sleep, Room & comfort, Building condition, Facilities & amenities, Food & drink, Value for money, Location |
| Human-in-the-loop | Approval screen: every reply must be approved by a person, and edits are re-checked before approval |
| Safety checks | No refund or compensation promises, no blaming the guest, no personal data, no copying, responds to every complaint |
| Test results | Themes F1 **0.88**, complaints F1 **0.67** on 60 held-out reviews ([full results](eval/results.md)) |
| Install | Nothing to install. Python 3.8+ standard library only |

![Approval screen](docs/approval_screen.png)

---

## Quick start

```bash
git clone <your-repo-url>
cd review-summariser

# Step 1: analyse the reviews and draft replies (use "python3" on Mac/Linux)
python summarise.py
#   -> output/summary.html   theme summary (open it in a browser)
#   -> output/drafts.json    100 draft replies waiting for approval

# Step 2: approve, edit or reject each reply
python review_app.py
#   then open http://127.0.0.1:8000
#   "Export approved" saves output/approved_responses.csv
```

Your own reviews: a CSV with columns `review_id, rating, title, text`, then `python summarise.py --input my_reviews.csv --signature "Front Office Team, Hotel Name"`.

## How it works

```
reviews.csv
   │
   ▼
1. Redact         remove staff/reviewer names, emails, links, phone numbers
   │
   ▼
2. Find themes    split each review into clauses ("clean room | but rude staff"),
   │              match each clause to themes with word lists (themes.py),
   │              score it positive or negative (handles "not clean", "no elevator")
   ▼
3. Summarise      output/summary.html: themes ranked by complaints, quoted evidence,
   │              and the 1-2 star reviews to answer first
   ▼
4. Draft reply    built from pre-checked sentences for each theme, or by an LLM (optional)
   │
   ▼
5. Check          8 automatic checks; a failing draft cannot be approved
   │
   ▼
6. Person         approves / edits / rejects in the approval screen; edits are re-checked
   │
   ▼
approved_responses.csv   (only approved replies; a person posts them)
```

![Theme summary](docs/theme_summary.png)

### The automatic checks on every reply

| Check | Why |
|---|---|
| No promises of refunds or compensation | Only a manager can offer compensation, and never in a public reply |
| Does not blame or argue with the guest | Public replies are read by future guests |
| No personal data | No staff names, emails or phone numbers |
| Does not copy the review word for word | 8+ identical words in a row are flagged |
| Responds to every complaint | Each detected complaint must be named in the reply |
| Thanks the guest | Basic courtesy |
| 20-200 words | Not curt, not an essay |
| No unfilled placeholders | Catches `[Manager name]` and similar |

## Evaluation

```bash
python eval/run_eval.py                    # -> eval/results.md, eval/results_reviews.csv
python -m unittest discover -s tests -v    # 18 unit tests
```

| What | Result |
|---|---|
| Themes mentioned, test set (60 reviews) | Precision 0.85, Recall 0.91, **F1 0.88** |
| Complaints, test set | Precision 0.64, Recall 0.70, **F1 0.67** |
| Same, development set (used to write the rules) | Themes F1 0.92, complaints F1 0.86 |
| Low guest sub-rating (1-2) for rooms → tool flags a room complaint | 22/26 (85%) |
| Drafts passing all automatic checks | 100/100 |
| Hand-labelled complaints that the draft responds to | 83/111 (75%) |
| Deliberately bad replies caught by the checks | 12/14 caught; 2/2 good replies passed |
| Names leaked into any output | 0 |

The gap between development (0.86) and test (0.67) complaint F1 shows the word lists over-fit the reviews they were written on. This is reported, not hidden, and is why a person approves every reply. Details and the reasons for each miss are in [WRITEUP.md](WRITEUP.md).

## Responsible use

- **No personal data:** names of staff and reviewers are removed before anything is shown or drafted (`data/redact_names.txt`, checked by reading all 100 reviews), plus automatic removal of emails, links and phone numbers. The server does not log review text.
- **Human approval before publishing:** the tool never posts anything. A reply that fails a check cannot be approved, even after editing.
- **Sources cited:** the dataset, its licence and the original paper are credited in [data/SOURCE.md](data/SOURCE.md).
- **Honest evaluation:** test labels were written before the tool was run on the test reviews, and the rules were not changed afterwards.

## Optional LLM drafting

The prompt is in [prompts/reply_prompt.md](prompts/reply_prompt.md). Any OpenAI-compatible endpoint works (Gemini, Groq, OpenAI, or Ollama running locally):

```bash
# Mac/Linux (Windows PowerShell: $env:LLM_BASE_URL="...")
export LLM_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai"
export LLM_API_KEY="your-key"     # never commit this
export LLM_MODEL="model-name"     # a chat model your provider lists
python summarise.py --llm --force
```

Every LLM draft goes through the same checks. If it fails, the template draft is used instead and the reason is shown in the approval screen. **The evaluation above is for template mode**; LLM mode is tested in the unit tests with a simulated LLM only.

## Project structure

```
review-summariser/
├── summarise.py              step 1: themes, summary report, draft replies
├── review_app.py             step 2: approval screen (approve / edit / reject / export)
├── review_summariser/
│   ├── themes.py             the 10 themes and their word lists
│   ├── analyse.py            clauses, sentiment, praise vs complaint
│   ├── redact.py             removes personal data
│   ├── drafting.py           reply sentences for each theme
│   ├── guardrails.py         the 8 automatic checks
│   ├── llm.py                optional LLM drafting
│   ├── report.py             output/summary.html
│   ├── pipeline.py           runs the steps in order
│   └── static/app.html       the approval screen
├── prompts/reply_prompt.md   the LLM prompt
├── data/                     reviews.csv, source and licence, names to redact
├── eval/                     hand labels, bad-reply cases, evaluation script, results
├── output/                   generated summary and drafts
├── tests/                    unit tests
├── docs/                     screenshots
└── WRITEUP.md                problem, approach, what failed, how it was measured
```

## Known limitations

See [WRITEUP.md, section 5](WRITEUP.md#5-known-limitations). In short: the word lists miss complaints worded in unusual ways ("scuff marks", "walls peeling"), flag false complaints in very negative reviews, and are written for hotels only.
