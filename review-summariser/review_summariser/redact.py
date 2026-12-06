"""Removes personal data from review text before it is shown or used.

Removed automatically: email addresses, web links and phone numbers.
Removed from a list: names of real people (staff or reviewers), kept in
data/redact_names.txt. A person checks the reviews and maintains that list,
because no simple rule can find every name reliably.
"""

import os
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")


def load_names(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        names = [l.strip() for l in fh if l.strip() and not l.lstrip().startswith("#")]
    return sorted(names, key=len, reverse=True)  # longest first: "Mike M." before "Mike"


def redact(text, names=()):
    text = _EMAIL.sub("[email]", text or "")
    text = _URL.sub("[link]", text)
    text = _PHONE.sub("[phone]", text)
    for name in names:
        text = re.sub(r"(?<!\w)" + re.escape(name) + r"(?!\w)", "[name]", text)
    return text
