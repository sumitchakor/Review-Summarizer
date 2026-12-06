"""Drafts a polite reply to a review from its themes. Every draft needs human approval.

The draft is built from fixed, pre-checked sentences, so it never invents facts,
never copies the reviewer's words and never promises refunds or compensation.
"""

import hashlib

from .themes import THEME_ORDER

PRAISE = {
    "staff": "the care you received from our team",
    "location": "our location",
    "room": "your room",
    "cleanliness": "the cleanliness of the hotel",
    "food": "our food and drink",
    "amenities": "our facilities",
    "value": "the value of your stay",
    "noise": "a quiet and restful stay",
    "checkin": "a smooth check-in",
    "condition": "the look and feel of the hotel",
}

# Two wordings per theme so replies to different reviews do not read identically.
APOLOGY = {
    "cleanliness": [
        "We are sorry that the cleanliness of the hotel did not meet the standard you should expect, and we will share your comments with our housekeeping team.",
        "We apologise that parts of the hotel were not as clean as they should have been, and we will pass your feedback to our housekeeping team.",
    ],
    "staff": [
        "We are sorry that our team did not give you the help and courtesy you deserved, and we will discuss your feedback with the team.",
        "We apologise that the service from our team fell short, and we will share your comments with our managers.",
    ],
    "checkin": [
        "We apologise for the difficulties with your booking and check-in, and we will review what happened with our front office team.",
        "We are sorry that the check-in and booking process did not go smoothly, and we will look into what went wrong.",
    ],
    "noise": [
        "We are sorry that noise disturbed your rest, as a good night's sleep is one of the most important parts of any stay.",
        "We apologise that noise affected your sleep, and we will look at what we can do to keep rooms quieter.",
    ],
    "room": [
        "We are sorry that your room did not offer the comfort you were looking for.",
        "We apologise that your room fell short of what you expected, and we will review the points you raised.",
    ],
    "condition": [
        "Thank you for pointing out the parts of the building that need attention, and we will pass your comments to our maintenance team.",
        "We are sorry that some areas of the hotel were not in the condition you expected, and we will share this with our maintenance team.",
    ],
    "amenities": [
        "We are sorry that our facilities did not meet your expectations, and we will look into the points you raised.",
        "We apologise that some of our facilities let you down during your stay.",
    ],
    "food": [
        "We are sorry that our food and drink did not live up to your expectations, and we will share your comments with our restaurant team.",
        "We apologise that our food and drink fell short, and we will pass your feedback to our kitchen team.",
    ],
    "value": [
        "We are sorry that your stay did not feel like good value for money, and we appreciate you telling us.",
        "We understand that value for money matters, and we are sorry your stay did not feel worth the price.",
    ],
    "location": [
        "Thank you for your honest comments about the area around the hotel, as they help future guests know what to expect.",
        "We appreciate your comments about the surrounding area and will make sure guests have clear information about it before they book.",
    ],
}

OPENING = {
    "high": ["Thank you for taking the time to share such a kind review.", "Thank you so much for your lovely review."],
    "mid": ["Thank you for sharing your feedback on your recent stay.", "Thank you for taking the time to review your stay with us."],
    "low": ["Thank you for taking the time to tell us about your stay, and we are sorry it fell short of your expectations.",
            "Thank you for your feedback, and we are sorry that your stay was disappointing."],
}

MAX_PRAISE, MAX_COMPLAINTS = 2, 4


def _pick(options, key):
    return options[int(hashlib.md5(key.encode()).hexdigest(), 16) % len(options)]


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def addressed(complaints):
    """The complaints a template draft responds to by name (the first MAX_COMPLAINTS)."""
    return [t for t in THEME_ORDER if t in complaints][:MAX_COMPLAINTS]


def draft_reply(review_id, rating, praise, complaints, signature="Guest Relations Team"):
    rating = int(rating)
    band = "high" if rating >= 4 else "low" if rating <= 2 else "mid"
    praise = [t for t in THEME_ORDER if t in praise][:MAX_PRAISE]
    ordered = [t for t in THEME_ORDER if t in complaints]
    complaints, extra = ordered[:MAX_COMPLAINTS], ordered[MAX_COMPLAINTS:]

    parts = ["Dear Guest,", _pick(OPENING[band], review_id)]
    if praise:
        lead = "We are delighted that you enjoyed" if band != "low" else "We are glad that you appreciated"
        parts.append(f"{lead} {_join([PRAISE[t] for t in praise])}.")
    for t in complaints:
        parts.append(_pick(APOLOGY[t], review_id + t))
    if extra:
        parts.append("We are also sorry about the other points you raised, and we have noted each of them.")
    if complaints:
        parts.append("If you would like to tell us more, please contact our guest relations team directly, as we would value the chance to look into this further.")
    if band == "low":
        parts.append("We hope to have the opportunity to welcome you again and offer you a better experience.")
    else:
        parts.append("We look forward to welcoming you back soon.")
    body = " ".join(parts[1:])
    return f"{parts[0]}\n\n{body}\n\nKind regards,\n{signature}"
