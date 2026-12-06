# Where the reviews come from

`reviews.csv` holds 100 public TripAdvisor hotel reviews written in English (hotel stays in 2012).

- **Source:** the 1,000-review sample `data1000.pkl` from [jniimi/tripadvisor_dataset](https://github.com/jniimi/tripadvisor_dataset), released under the Apache License 2.0 (copy in `LICENSE-dataset.txt`).
- **Original data:** Li, J., Ott, M. and Cardie, C. (2013). *Identifying Manipulated Offerings on Review Portals.* Proceedings of EMNLP 2013, pp. 1933-1942. https://aclanthology.org/D13-1199/
- **Changes made here:** 100 reviews selected, line breaks in the text replaced by spaces, columns renamed. The reviews were not edited otherwise. Personal names are removed at run time by the tool (see `redact_names.txt`), not in this file.

## How the 100 were chosen

`prep/1_load_source.py` and `prep/2_select_reviews.py` (kept for transparency; you don't need them to run the tool):

1. Keep reviews between 200 and 1,200 characters, so each one is readable in the approval screen.
2. Draw a fixed number per star rating with random seed 42: 15 one-star, 15 two-star, 20 three-star, 25 four-star, 25 five-star. The source is mostly 4-5 stars; this gives enough complaints to test reply drafting.
3. Shuffle. Reviews R001-R040 are the **development** set (used to write the theme rules); R041-R100 are the **test** set (used only to measure them).

Each review is about a different hotel. The source has no reviewer names, only anonymous user IDs, which were dropped.

## Columns

| Column | Meaning |
|---|---|
| review_id | R001 to R100 |
| split | dev or test |
| rating | overall star rating, 1-5 |
| title, text | the review |
| cleanliness, value, location, rooms, sleep_quality | the guest's own 1-5 sub-ratings, used only as an independent check in the evaluation |
| posted | date the review was posted |

To use your own reviews, make a CSV with at least `review_id, rating, title, text` and run `python summarise.py --input your_file.csv`.
