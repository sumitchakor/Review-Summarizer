"""Finds the themes in a review and whether each one is praised or complained about.

Method (no machine-learning libraries needed):
1. Split the review into sentences, then into clauses at commas and words like
   "but" / "however", so "clean room but rude staff" becomes two clauses.
2. Find the themes in each clause with the word lists in themes.py.
3. Score each theme in the clause as positive or negative with a small sentiment
   word list. A negation ("not", "wasn't") just before a sentiment word flips it.
   A sentiment word that itself signals another theme ("dated" -> condition,
   "dirty" -> cleanliness) only counts for that theme, so "the rooms were dated"
   is a condition complaint, not a room complaint.
4. A clause with sentiment but no theme ("although not the most convenient")
   belongs to the themes of the clause before it in the same sentence.
5. A theme with no sentiment word takes its direction from the star rating
   (4-5 stars: positive, 1-2 stars: negative, 3 stars: neutral).
6. A theme is a complaint if at least one of its clauses is negative.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List

from .themes import THEME_ORDER, themes_in

POSITIVE = set("""
good great excellent amazing wonderful nice friendly helpful clean cleaned comfortable comfy quiet spacious large
perfect convenient love loved lovely enjoy enjoyed best fantastic pleasant beautiful impeccable attentive delicious
free easy polite efficient modern updated immaculate spotless fresh reasonable reasonably affordable bonus handy
unbeatable recommend superb gorgeous delightful peaceful cozy cosy awesome outstanding exceptional courteous
accommodating safe smooth quick fast plenty elegant luxurious posh hip relaxing relax spectacular remodeled
modernized happy pleased impressive impressed fine decent acceptable acceptably adequate generous professional
welcoming welcomed tasty yummy brilliant ideal neat stylish charming cute sorted complimentary upgraded
eager
""".split())

NEGATIVE = set("""
bad poor dirty filthy rude noisy loud small tiny cramped old dated outdated worn broken slow terrible horrible
awful worst disgusting stink stank smelled smelly stain stained dust dusty mold mould mildew cockroach bug
uncomfortable expensive overpriced pricey problem issue complain complained disappoint disappointed disappointing
disappointment unfortunately lack lacked lacking grumpy surly untrained absent hard difficult nightmare hassle
frustrating frustrated frustration cold hot seedy tired unhelpful missing grungy grunge grime gross smoke smoky
web shabby rough sore horrific substandard noise creak groan dim dimly mediocre unacceptable crowded refused
ignored annoying annoyed nasty rusty leaking leak leaky moldy mouldy stuffy damp sticky weak inconvenient unsafe
scary scared dark chemically wait waited waiting pain impossible stench sewage avoid older
unmanned forever disinterested uninterested
""".split())

NEGATIONS = {"not", "no", "never", "nothing", "none", "nobody", "hardly", "barely", "didn't", "didnt",
             "wasn't", "wasnt", "weren't", "werent", "isn't", "isnt", "aren't", "arent", "don't", "dont",
             "doesn't", "doesnt", "couldn't", "couldnt", "won't", "cannot", "can't", "cant", "nor", "neither"}

# Phrases whose words would mislead the word lists. Applied in this order.
_PHRASE_FIXES = [
    (r"hot tub", "hottub"), (r"at all costs?", ""), (r"dis-interested", "disinterested"), (r"(?:could|would|did) ?n[o']?t hear", "quiet"), (r"(?:can|could) (?:\w+ )?hear", "noisy hear"),
    (r"not (?:too|that|very|overly) (?:bad|noisy|loud|small)", "fine"), (r"no problems?", "fine"),
    (r"no issues?", "fine"), (r"no complaints?", "fine"), (r"not a problem", "fine"), (r"can'?t complain", "fine"),
    (r"not a factor", "fine"), (r"without any hassles?", "easy"), (r"smells? like heaven", "lovely"),
    (r"fresh smelling", "fresh"), (r"did ?n[o']t mind", "fine"), (r"not (?:dirty|noisy)", "fine"),
    (r"virtually no noise", "quiet"), (r"no noise", "quiet"),
    (r"(?:needs?|need of|could use|could do(?: with)?) (?:a |an |some )?(?:\w+ )?(?:refit|refurb\w*|renovation|remodel|re-model|update|updating|work|replacement|repairs?|paint)", "poor refit"),
    (r"left a lot to be desired", "poor"), (r"leaves? (?:a lot|much|a bit|something) to be desired", "poor"),
    (r"below expectations?", "poor"), (r"not (?:up to par)", "poor"), (r"not worth", "poor value"),
    (r"too small", "small"), (r"over priced", "overpriced"), (r"(?:impossible|hard) to beat", "unbeatable"),
    (r"(?:a little|a bit|too|very|really) warm", "hot"),
]

# Words that describe a problem with whatever they sit next to ("broken elevator").
_SHARED = {"broken"}

_SENTENCES = re.compile(r"[.!?;:\n]+")
_CLAUSES = re.compile(r",|\s-\s|\s(?:but|however|although|though|except|yet|whereas|while)\s", re.IGNORECASE)
_WORD = re.compile(r"[a-z'$]+")
_ABSENCE = re.compile(r"\bno [a-z]+|there (?:is|was|were|are) no\b|not one\b|(?:don't|didn't|doesn't|dont|didnt) have\b|\bwithout (?:a|an|any)\b")


def _prepare(text):
    text = text.lower().replace("’", "'")
    for pattern, replacement in _PHRASE_FIXES:
        text = re.sub(pattern, replacement, text)
    return text


def _lookup(word):
    if word in POSITIVE:
        return 1
    if word in NEGATIVE:
        return -1
    if word.endswith("s") and word[:-1] in NEGATIVE:
        return -1
    if word.endswith("s") and word[:-1] in POSITIVE:
        return 1
    return 0


def theme_sentiments(prepared, themes):
    """Sentiment (+1/-1/0) of each theme in one prepared clause."""
    words = _WORD.findall(prepared)
    scores = {t: 0 for t in themes}
    any_sentiment = False
    for i, w in enumerate(words):
        value = _lookup(w)
        if not value:
            continue
        any_sentiment = True
        if any(n in NEGATIONS for n in words[max(0, i - 3):i]):
            value = -value
        owners = set() if w in _SHARED else themes_in(w) & set(themes)
        for t in themes:
            # A word that signals one of the clause's themes counts only for that theme.
            if owners and t not in owners:
                continue
            scores[t] += value
    if not any_sentiment and _ABSENCE.search(prepared):
        scores = {t: -1 for t in themes}  # "no elevators", "there was no comforter"
    return {t: (s > 0) - (s < 0) for t, s in scores.items()}, any_sentiment or bool(_ABSENCE.search(prepared))


@dataclass
class Clause:
    text: str            # original wording, for showing as evidence
    themes: List[str]
    sentiment: Dict[str, int]


@dataclass
class Analysis:
    review_id: str
    rating: int
    themes: Dict[str, str] = field(default_factory=dict)  # theme -> "praise" | "complaint" | "mention"
    clauses: List[Clause] = field(default_factory=list)

    @property
    def complaints(self):
        return [t for t in THEME_ORDER if self.themes.get(t) == "complaint"]

    @property
    def praise(self):
        return [t for t in THEME_ORDER if self.themes.get(t) == "praise"]

    def to_dict(self):
        return {
            "review_id": self.review_id,
            "rating": self.rating,
            "themes": self.themes,
            "complaints": self.complaints,
            "praise": self.praise,
            "evidence": [{"text": c.text, "sentiment": c.sentiment} for c in self.clauses],
        }


def analyse_review(review_id, rating, title, text):
    rating = int(rating)
    fallback = 1 if rating >= 4 else -1 if rating <= 2 else 0
    result = Analysis(review_id, rating)
    votes = {}
    for sentence in _SENTENCES.split((title or "") + ". " + (text or "")):
        previous = []
        for original in _CLAUSES.split(sentence):
            original = original.strip()
            if not original:
                continue
            prepared = _prepare(original)
            found = sorted(themes_in(prepared), key=THEME_ORDER.index)
            if not found:
                senti, has_sentiment = theme_sentiments(prepared, previous)
                if previous and has_sentiment:
                    found = previous  # "although not the most convenient" -> previous clause's themes
                else:
                    continue
            else:
                senti, _ = theme_sentiments(prepared, found)
            senti = {t: (s or fallback) for t, s in senti.items()}
            result.clauses.append(Clause(original, found, senti))
            for t in found:
                votes.setdefault(t, []).append(senti[t])
            previous = found
    for t in THEME_ORDER:
        if t in votes:
            v = votes[t]
            result.themes[t] = "complaint" if -1 in v else "praise" if 1 in v else "mention"
    return result
