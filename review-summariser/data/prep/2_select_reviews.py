"""Step 2 of how data/reviews.csv was made (kept for transparency).

Usage: python 2_select_reviews.py data1000.json ../reviews.csv

Source: jniimi/tripadvisor_dataset (Apache-2.0), data1000.pkl, a 1,000-review English
sample of the TripAdvisor hotel review data published by Li, Ott & Cardie (2013).
Steps: keep reviews of 200-1200 characters; draw a fixed number per star rating
(seed 42); shuffle; first 40 = development set, last 60 = test set.
"""
import csv, json, random, re, sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))
quota = {1: 15, 2: 15, 3: 20, 4: 25, 5: 25}
rng = random.Random(42)
picked = []
for stars, n in quota.items():
    pool = [r for r in rows if r["overall"] == stars and 200 <= len(r["text"]) <= 1200]
    pool.sort(key=lambda r: str(r["hotel_id"]))
    picked += rng.sample(pool, n)
rng.shuffle(picked)
with open(sys.argv[2], "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["review_id", "split", "rating", "title", "text", "cleanliness", "value", "location", "rooms", "sleep_quality", "posted"])
    for i, r in enumerate(picked, 1):
        text = re.sub(r"\s*\n\s*", " ", r["text"]).strip()
        w.writerow([f"R{i:03d}", "dev" if i <= 40 else "test", int(r["overall"]), r["title"].strip(), text,
                    int(r["cleanliness"]), int(r["value"]), int(r["location"]), int(r["rooms"]), int(r["sleep_quality"]),
                    r["post_date"][:10]])
print(len(picked), "reviews written")
