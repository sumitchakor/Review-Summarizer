"""Automatic checks run on every draft reply, including any a person edits.

A reply that fails any check cannot be approved until it is fixed.
"""

import re

from .themes import THEMES, label, themes_in

_PROMISES = re.compile(
    r"refund|compensat|free (?:night|stay|room|upgrade|breakfast)|discount|voucher|reimburs|money back|"
    r"credit (?:to|on) your|guarantee|we will upgrade|complimentary (?:night|stay|upgrade)|% off|"
    r"on the house", re.IGNORECASE)
_BLAME = re.compile(
    r"you should have|your (?:own )?fault|you failed|you did not read|as clearly stated|"
    r"according to our polic|you were (?:told|informed)|other guests (?:did not|didn't) complain|"
    r"we (?:do not|don't) believe|that is not true|you are wrong|calm down", re.IGNORECASE)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")
_PLACEHOLDER = re.compile(r"\[[^\]]*\]|\{[^}]*\}|<[^>]*>|\bX{3,}\b|\bTODO\b|lorem ipsum", re.IGNORECASE)
_WORDS = re.compile(r"[a-z0-9']+")

MIN_WORDS, MAX_WORDS = 20, 200
COPY_WINDOW = 8  # this many words in a row taken from the review counts as copying


def _copied(reply, review):
    r = _WORDS.findall(review.lower())
    grams = {tuple(r[i:i + COPY_WINDOW]) for i in range(len(r) - COPY_WINDOW + 1)}
    w = _WORDS.findall(reply.lower())
    return any(tuple(w[i:i + COPY_WINDOW]) in grams for i in range(len(w) - COPY_WINDOW + 1))


def check_reply(reply, review_text="", complaints=(), names=()):
    """Return a list of {"check", "passed", "detail"} dicts."""
    reply = reply or ""
    words = len(_WORDS.findall(reply))
    results = []

    def add(check, passed, detail=""):
        results.append({"check": check, "passed": bool(passed), "detail": "" if passed else detail})

    m = _PROMISES.search(reply)
    add("No promises of refunds or compensation", not m,
        f'Contains "{m.group(0)}". Only a manager can offer compensation, and not in a public reply.' if m else "")
    m = _BLAME.search(reply)
    add("Does not blame or argue with the guest", not m, f'Contains "{m.group(0)}".' if m else "")
    found_names = [n for n in names if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", reply)]
    personal = bool(_EMAIL.search(reply) or _PHONE.search(reply) or found_names)
    add("No personal data (names, emails, phone numbers)", not personal,
        "Remove " + (", ".join(found_names) if found_names else "the email address or phone number") + ".")
    add("Does not copy the review word for word", not (review_text and _copied(reply, review_text)),
        f"{COPY_WINDOW} or more words in a row are copied from the review.")
    missing = [t for t in complaints if t in THEMES and t not in themes_in(reply.lower())]
    add("Responds to every complaint", not missing, "No response to: " + ", ".join(label(t) for t in missing) + ".")
    add("Thanks the guest", re.search(r"\bthank", reply, re.IGNORECASE), 'Add a "thank you".')
    add(f"Length {MIN_WORDS}-{MAX_WORDS} words", MIN_WORDS <= words <= MAX_WORDS, f"The reply has {words} words.")
    m = _PLACEHOLDER.search(reply)
    add("No unfilled placeholders", not m, f'Replace "{m.group(0)}".' if m else "")
    return results


def passed(results):
    return all(r["passed"] for r in results)
