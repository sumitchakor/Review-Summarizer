"""The 10 hotel review themes and the words that signal each one.

Each pattern is a regular expression matched against lower-case text at a word
start. Patterns were written on the 40 development reviews only (see WRITEUP.md).
"""

import re

THEMES = {
    "cleanliness": {
        "label": "Cleanliness",
        "patterns": [
            r"clean", r"dirt", r"filth", r"stain", r"dust", r"smell", r"stink", r"stench", r"odou?r",
            r"mou?ld", r"mildew", r"bugs?\b", r"cockroach", r"roach", r"spider", r"hairs?\b", r"grime",
            r"grunge", r"housekeep", r"hygien", r"spotless", r"immaculate", r"tidy", r"sewage", r"cigarette",
            r"smok(?:e|er|ing)", r"gross", r"sanitar", r"unclean", r"blood",
        ],
    },
    "staff": {
        "label": "Staff & service",
        "patterns": [
            r"staff", r"employee", r"front desk", r"desk staff", r"desk clerk", r"reception(?:ist)?\b(?! area)",
            r"clerk", r"concierge", r"manager", r"management", r"(?<!room )(?<!customer )service\b",
            r"friendly", r"unfriendly", r"helpful", r"unhelpful", r"rude", r"polite", r"courteous", r"attentive",
            r"bell ?(?:man|men|hop|boy)", r"valet", r"doorm[ae]n", r"waiter", r"waitress", r"bartender",
            r"personn?el", r"cleaning lady", r"grumpy", r"surly", r"untrained", r"hospitality", r"welcom",
            r"drivers?\b", r"the team", r"accommodating",
        ],
    },
    "checkin": {
        "label": "Check-in & booking",
        "patterns": [
            r"check(?:ed|ing)?[ -]?in\b", r"check(?:ed|ing)?[ -]?out\b", r"reservation", r"(?:my|our|the|online) booking",
            r"priceline", r"expedia", r"hotwire", r"upgrade", r"room (?:was|wasn't|was not|is|isn't) (?:not )?ready",
            r"cancel", r"refund", r"charged", r"overcharg", r"polic(?:y|ies)", r"deposit", r"front office",
            r"loyalty", r"rewards? member", r"wait(?:ed|ing)? (?:for|until) (?:our|the|a) room",
        ],
    },
    "location": {
        "label": "Location",
        "patterns": [
            r"location", r"located", r"locate\b", r"close to", r"near\b", r"nearby", r"walking distance",
            r"walk(?:ed|ing)? (?:to|everywhere|distance)", r"steps (?:from|away|to)", r"minutes? (?:from|to|walk|away)",
            r"blocks? (?:from|away|to)", r"subway", r"metro\b", r"train station", r"light rail", r"bus stop",
            r"downtown", r"neighbou?rhood", r"(?<!pool )(?<!breakfast )(?<!lobby )(?<!lounge )(?<!bar )(?<!dining )(?<!seating )area\b",
            r"convenient(?:ly)? (?:to|for|location|located)", r"proximity", r"beach", r"transit", r"cabs?\b",
            r"taxi", r"seedy", r"safest", r"street access", r"far from", r"far north", r"interstate", r"highway", r"campus",
        ],
    },
    "noise": {
        "label": "Noise & sleep",
        "patterns": [
            r"nois", r"loud", r"quiet", r"peaceful", r"sleep", r"slept", r"(?:can|could|cannot|can't|couldn't) (?:\w+ )?hear",
            r"construction (?:noise|work|and|going|next|outside|site|crew)",
            r"traffic", r"thin walls", r"airplane", r"planes\b", r"party", r"creak", r"peep", r"soundproof",
            r"insulat", r"nightclub", r"bustle",
        ],
    },
    "food": {
        "label": "Food & drink",
        "patterns": [
            r"breakfast", r"restaurant", r"food", r"dinner", r"lunch", r"meals?\b", r"menu", r"buffet",
            r"coffee(?! maker)", r"(?<!mini )(?<!power )bar\b", r"bars\b(?! down)", r"drinks?\b", r"wine", r"cocktail", r"room service",
            r"omelet", r"chef", r"dining", r"dine", r"cookies", r"snacks?\b", r"\btea\b", r"chowder", r"pastr",
        ],
    },
    "amenities": {
        "label": "Facilities & amenities",
        "patterns": [
            r"pool", r"gym\b", r"fitness", r"\bspa\b", r"hot tub", r"jacuzzi", r"wi-?fi", r"internet", r"parking",
            r"garage", r"elevator", r"lifts?\b", r"shuttle", r"vending", r"laundry", r"business cent", r"lobby",
            r"facilit", r"amenit",
            r"massage", r"courtesy car",
        ],
    },
    "value": {
        "label": "Value for money",
        "patterns": [
            r"price(?!line)", r"value", r"\brates?\b", r"deal\b", r"\bcost", r"expensive", r"pricey", r"cheap",
            r"affordable", r"worth\b", r"overpriced", r"budget", r"money", r"\bpaid\b", r"\$", r"bargain",
            r"reasonabl[ey] priced", r"for what we paid",
        ],
    },
    "condition": {
        "label": "Building condition",
        "patterns": [
            r"dated", r"outdated", r"\bold\b", r"older", r"worn", r"tired", r"run[ -]down", r"renovat", r"remodel",
            r"re-model", r"refurb", r"refit", r"updated", r"modernized", r"modernised", r"brand new", r"broken",
            r"repair", r"maintenan", r"shabby", r"rough around", r"vintage", r"revamp", r"weathered", r"needs? work",
            r"gone down ?hill", r"key card", r"drawers", r"falling apart",
        ],
    },
    "room": {
        "label": "Room & comfort",
        "patterns": [
            r"(?<!laundry )(?<!breakfast )(?<!rest )(?<!dining )rooms?\b(?! service)", r"beds?\b", r"bedding",
            r"mattress", r"pillow", r"sheets", r"bathroom", r"rest ?room", r"shower", r"toilet", r"bath ?tub",
            r"\btub\b", r"suites?\b", r"\bview\b", r"windows?\b", r"decor", r"closet", r"air ?con", r"\ba/?c\b",
            r"heater", r"heating", r"blanket", r"comforter", r"plug", r"outlets?\b", r"lamps?\b", r"light bulb",
            r"spacious", r"cramped", r"towels?\b", r"\btv\b", r"television", r"\biron\b", r"ironing",
            r"fridge", r"refrigerator", r"microwave", r"mini ?bar",
        ],
    },
}

THEME_ORDER = ["cleanliness", "staff", "checkin", "noise", "room", "condition", "amenities", "food", "value", "location"]

_COMPILED = {t: re.compile("|".join(r"(?:(?<![a-z])" + p + ")" for p in d["patterns"])) for t, d in THEMES.items()}


def themes_in(text):
    """Set of theme keys whose words appear in a piece of (lower-case) text."""
    return {t for t, rx in _COMPILED.items() if rx.search(text)}


def label(theme):
    return THEMES[theme]["label"]
