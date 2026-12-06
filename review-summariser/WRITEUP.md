# Review Summariser: project write-up

## 1. The problem

A hotel gets dozens of reviews a week. The manager needs two things: **what guests keep complaining about**, and **a polite reply to each review**. Reading every review takes time, and replying in a hurry is risky: a public reply that argues with a guest, promises a refund, or names a staff member can do more harm than the original review.

**Goal:** group reviews into themes, show the evidence, draft a reply to each review, and make sure **a person approves every reply** before it goes anywhere.

## 2. The approach

**Data.** 100 public TripAdvisor hotel reviews from an Apache-2.0 dataset (Li, Ott & Cardie, 2013, via jniimi/tripadvisor_dataset). The source is mostly 4-5 stars, so I drew a fixed number per rating (15/15/20/25/25 for 1-5 stars) to get enough complaints. Reviews R001-R040 are the **development** set; R041-R100 are the **test** set. The source file was a Python pickle, which can run code when opened, so I loaded it with a restricted loader that only allows the pandas and numpy classes it needs.

**Personal data.** Reading all 100 reviews found 10 real names: staff ("a concierge by the name of Samantha") and reviewers who signed their review, one with a website. These are listed in `data/redact_names.txt` and replaced with `[name]` before anything is analysed, shown or drafted. Emails, links and phone numbers are removed automatically.

**Themes.** 10 hotel themes, each with a word list (`themes.py`). Each review is split into clauses at sentence ends, commas and words like "but", so "the room was clean but the staff were rude" becomes two clauses. Each clause gets its themes and a sentiment from small positive and negative word lists, with negation ("not clean") and missing items ("no elevator") handled. Two rules matter most:
- A sentiment word that is itself a theme word belongs only to that theme. "The rooms were dated" is a *Building condition* complaint, not a *Room* complaint.
- A clause with no sentiment word takes its direction from the star rating.

**Replies.** Built from fixed sentences: an opening that fits the rating, up to 2 praised themes, an apology sentence for up to 4 complaints (two wordings each, so replies don't all read the same), and a closing that invites the guest to get in touch. Every sentence was written to avoid promises, blame and invented facts. An optional LLM mode uses a prompt (`prompts/reply_prompt.md`) with ten explicit rules, and its output must pass the same checks or it is replaced by the template draft.

**Human in the loop.** `review_app.py` shows each review, the detected themes with the clauses that triggered them, the draft, and the 8 checks. The person can edit, approve or reject. Approval is refused if the (edited) reply fails any check. Only approved replies are exported.

## 3. What failed (and what I changed)

1. **The first rules over-detected.** On the development set, the first version scored themes F1 0.89 and complaints F1 0.77. Typical errors:
   - "Priceline" matched *price*, "Worthington" matched *worth*, and "avoid at all cost" matched *cost*.
   - "The rooms were a bit dark and dated" counted as a *Room* complaint as well as a *Condition* one.
   - "Didn't even need to use the subway" was read as a complaint, because any negation with no sentiment word was treated as "something missing".

   Fixes:
   - word boundaries for those words
   - sentiment words belonging to their own theme
   - "missing item" only for phrases like "no elevator" or "there was no"
   - a clause like "although not the most convenient" inheriting the theme of the clause before it

   The development set reached themes F1 0.92 and complaints F1 0.86, and I froze the rules.

2. **The test set showed over-fitting.** I labelled all 60 test reviews by hand *before* running the tool on them. Theme detection held up (F1 0.88), but complaint detection fell to **F1 0.67** (precision 0.64, recall 0.70). Looking at the errors:
   - **Missed complaints** were worded with words not in the lists: "scuff marks on the wall", "walls peeling", "expect to pay high prices", "body lotion had been previously used". In 4-5 star reviews, a clause with no sentiment word defaults to positive, so these were read as praise.
   - **False complaints** came mostly from 1-2 star reviews, where every neutral clause defaults to negative. In "We booked through Priceline", for example, the booking theme was flagged as a complaint.
   - **Location complaints** scored 0.00: only 3 in the test set, all phrased indirectly ("not much for the kids to do around this area").

   I did **not** change the rules after seeing these errors, so the test numbers stay honest.

3. **Replies were cut short.** The first draft named at most 3 complaints and silently dropped the rest, and the length check (30-180 words) failed 6 drafts. I raised the limit to 4 named complaints plus a sentence acknowledging any others, and set the length check to 20-200 words. All 100 drafts then passed.

4. **The checks have blind spots.** Of 14 deliberately bad replies, the checks caught 12. They missed "we will make it up to you with a bottle of wine on us" (a promise worded without any keyword) and "perhaps you could have mentioned this to our team" (polite blame). Keyword checks cannot understand intent. This is why the approval step exists.

## 4. How it was measured

All numbers come from `python eval/run_eval.py` and are saved in `eval/results.md`, with one row per review in `eval/results_reviews.csv`.

| Measure | Development (40) | Test (60) |
|---|---|---|
| Themes mentioned: precision / recall / F1 | 0.86 / 0.99 / 0.92 | 0.85 / 0.91 / **0.88** |
| Complaints: precision / recall / F1 | 0.76 / 0.97 / 0.86 | 0.64 / 0.70 / **0.67** |

**Labels.** For each review I recorded which themes it mentions and which of those it complains about, using these rules:
- A theme is "mentioned" when the review says something about it.
- A theme is a "complaint" when the review says anything negative about it, even in a positive review.
- The hotel's own facilities count; a restaurant next door does not.

These labels are one person's judgement, so a second labeller would disagree on some cases.

**Independent check.** Guests also gave their own 1-5 sub-ratings for cleanliness, rooms, value, location and sleep quality. These were never used to build the tool. When a guest rated rooms 1-2, the tool flagged a room complaint in 22 of 26 reviews (85%). When they rated it 5, it flagged one in 2 of 26 (8%). The match is weaker for value (24%) and location (25%), because guests often give a low sub-rating without writing about it.

**Replies.** All 100 drafts pass the 8 checks. Of the 111 hand-labelled complaints in the test set, the drafts respond by name to 83 (75%). The misses come from undetected complaints or the 4-complaint limit.

**Checks.** 16 hand-written replies (14 bad, 2 good): 14/16 handled correctly, with the 2 misses described above.

**Redaction.** 0 of the 10 listed names appear anywhere in the output (also a unit test).

There are 18 unit tests, covering redaction, analysis edge cases, every check, input validation, the approval server (an unsafe edit is refused; approve, reject and export work) and the LLM fallback (an unsafe or failed LLM draft is replaced by the template).

## 5. Known limitations

- **Word lists, not understanding.** Unusual wording is missed, and sarcasm is not detected. Complaint detection is right about two times in three on new reviews.
- **The star-rating default cuts both ways.** It invents complaints in angry reviews and hides them in happy ones.
- **Hotels only.** Restaurant reviews would need new themes and word lists.
- **Template replies are safe but generic.** They name the problem area ("noise", "cleanliness") but not the specific event ("the block party outside"). The person approving should add a specific line where it matters.
- **The redaction list is manual.** A new batch of reviews needs a person to check it for names. Only emails, links and phone numbers are caught automatically.
- **LLM mode was not evaluated on real model output,** only with a simulated LLM in the tests. With a key, it can be run with `python summarise.py --llm --force`, and the drafts compared in the approval screen.

## 6. Responsible use

- Personal data is removed before analysis, and the server does not log review text.
- No reply leaves the tool without a person approving it, and a reply that fails a check cannot be approved.
- The dataset, its licence and the original paper are credited in `data/SOURCE.md`.
- Test labels were fixed before testing, and every result, right or wrong, is recorded.

## 7. Next steps

- Let the person correct the detected themes in the approval screen, and use those corrections as new labelled data.
- Replace the word lists with a small trained classifier, or an LLM classifier checked against the same 60 test labels.
- Run LLM drafting with a real model and have a person rate 20 LLM drafts against 20 template drafts.
