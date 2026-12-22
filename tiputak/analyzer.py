"""Check one message. The website and the API both use this file."""

import re
import unicodedata
from functools import lru_cache

import joblib
import numpy as np

from tiputak.baseline import MODEL_FILE, clean_text
from tiputak.messages import DISCLAIMER, LEVELS, REASONS, next_steps
from tiputak.rules import find_warnings, rule_level, total_points

MAX_CHARACTERS = 3000
MIN_WORDS = 3
MIN_KNOWN_SHARE = 0.5
MAX_HIGHLIGHTED_WORDS = 6
ORDER = {"low": 0, "medium": 1, "high": 2}

MALAY_WORDS = set(
    "saya anda awak kami kita dia ini itu yang dan di ke dari untuk dengan adalah ialah tidak tak "
    "jangan sila boleh akan telah sudah belum ada akaun wang bayar bayaran hantar pautan segera "
    "kerja gaji hadiah tahniah menang bungkusan nombor sekarang hari pada atau jika kepada nak".split()
)
ENGLISH_WORDS = set(
    "i you your we he she it this that the and in to from for with is are was not don't please can "
    "will have has account money pay send link now today on or if a an of my me be do".split()
)


@lru_cache(maxsize=1)
def load_model() -> dict:
    return joblib.load(MODEL_FILE)


def tidy(text: str) -> str:
    """Undo tricks such as fancy letters and invisible characters inside words."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cf", "Cc"))
    return text.strip()


def detect_language(text: str) -> str:
    words = re.findall(r"[a-z']+", text.lower())
    malay = sum(word in MALAY_WORDS for word in words)
    english = sum(word in ENGLISH_WORDS for word in words)
    return "ms" if malay > english else "en"


def is_too_unclear(text: str, model) -> bool:
    """True if there are too few words, or most are words the model has never seen."""
    words = re.findall(r"\b[^\W\d_]{2,}\b", clean_text(text))
    words = [word for word in words if not word.endswith("token")]
    if len(words) < MIN_WORDS:
        return True
    known = model[0].vocabulary_
    return sum(word in known for word in words) / len(words) < MIN_KNOWN_SHARE


def risk_level(text: str, score: float, cutoffs: dict, model) -> str:
    """Take the higher of the model's level and the rules' level."""
    from_model = "low"
    if score >= cutoffs["medium"]:
        from_model = "high" if score >= cutoffs["high"] else "medium"
    from_rules = rule_level(total_points(find_warnings(text)))

    # A clear written rule still counts when the text is short or unfamiliar.
    if is_too_unclear(text, model):
        return from_rules if from_rules != "low" else "not_sure"
    return max(from_model, from_rules, key=ORDER.get)


def important_words(text: str, model) -> list[tuple[int, int]]:
    """Find the words that raised the score most.

    We remove one word at a time. The more the score drops, the more it mattered.
    """
    words = list(re.finditer(r"\S+", text))
    versions = [text[: w.start()] + text[w.end() :] for w in words]
    scores = model.decision_function([text, *versions])
    drops = scores[0] - scores[1:]
    if not len(drops) or drops.max() <= 0:
        return []
    best = np.argsort(-drops)[:MAX_HIGHLIGHTED_WORDS]
    return [words[i].span() for i in best if drops[i] >= 0.25 * drops.max()]


def merge_spans(spans: list[tuple[int, int]]) -> list[list[int]]:
    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def analyze(text: str) -> dict:
    """Return the risk level, reasons, highlights and next steps. Saves nothing."""
    text = tidy(text)
    if not text:
        raise ValueError("The message is empty")
    if len(text) > MAX_CHARACTERS:
        raise ValueError(f"The message is longer than {MAX_CHARACTERS} characters")

    saved = load_model()
    model, cutoffs = saved["model"], saved["cutoffs"]
    score = float(model.predict_proba([text])[0, 1])
    level = risk_level(text, score, cutoffs, model)
    language = detect_language(text)

    warnings = find_warnings(text)
    names = list(dict.fromkeys(w.name for w in sorted(warnings, key=lambda w: -w.points)))
    spans = [(w.start, w.end) for w in warnings]
    if level in ("medium", "high") and score >= cutoffs["medium"]:
        names.append("model")
        spans += important_words(text, model)

    return {
        "level": level,
        "level_text": LEVELS[language][level],
        "language": language,
        "text": text,
        "highlights": merge_spans(spans),
        "reasons": [REASONS[language][name] for name in names],
        "next_steps": next_steps(level, language),
        "disclaimer": DISCLAIMER[language],
    }
