"""Check one message. The website and the API both use this file."""

import re
import unicodedata
from dataclasses import asdict
from functools import lru_cache
from threading import Lock

import joblib
import numpy as np

from tiputak.baseline import clean_text
from tiputak.embeddings import load_language_model
from tiputak.messages import DISCLAIMER, LEVELS, REASONS, next_steps
from tiputak.model import MODEL_FILE, ScamModel
from tiputak.rules import (
    find_warnings,
    is_code_notice,
    is_safe_notice,
    rule_level,
    total_points,
)
from tiputak.undo_disguises import undo_disguises
from tiputak.xray import find_ai_words, find_tricks

MAX_CHARACTERS = 3000
LOADING = Lock()
MIN_WORDS = 3
MIN_WORDS_FOR_MODEL = 8
MIN_KNOWN_SHARE = 0.5

MALAY_WORDS = set(
    "saya anda awak kami kita dia ini itu yang dan di ke dari untuk dengan adalah ialah tidak tak "
    "jangan sila boleh akan telah sudah belum ada akaun wang bayar bayaran hantar pautan segera "
    "kerja gaji hadiah tahniah menang bungkusan nombor sekarang hari pada atau jika kepada nak "
    "dalam dapat jam pelaburan untung pinjaman".split()
)
ENGLISH_WORDS = set(
    "i you your we he she it this that the and in to from for with is are was not don't please can "
    "will have has account money pay send link now today on or if a an of my me be do".split()
)


@lru_cache(maxsize=1)
def load_model() -> dict:
    return joblib.load(MODEL_FILE)


def get_ready() -> None:
    """Load both models ahead of time. After the first call, this takes no time."""
    with LOADING:  # if two visitors arrive together, the second waits instead of loading again
        load_model()
        load_language_model()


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


def is_too_unclear(text: str, known_words: dict) -> bool:
    """True if there are too few words, or most are words the model has never seen."""
    words = re.findall(r"\b[^\W\d_]{2,}\b", clean_text(text))
    words = [word for word in words if not word.endswith("token")]
    if len(words) < MIN_WORDS:
        return True
    return sum(word in known_words for word in words) / len(words) < MIN_KNOWN_SHARE


def risk_level(text: str, score: float, cutoffs: dict, known_words: dict) -> str:
    """Combine the model's score with the written rules.

    High and Medium need a high score or clear warning signs. Low needs a low score AND no
    warning signs. When the two disagree, we say so with "Not sure" instead of guessing.
    """
    if is_code_notice(text) or is_safe_notice(text):
        return "low"
    warnings = find_warnings(text)
    from_rules = rule_level(total_points(warnings))

    # A clear written rule still counts when the text is short or unfamiliar.
    if is_too_unclear(text, known_words):
        return from_rules if from_rules != "low" else "not_sure"

    looks_normal = score < cutoffs["low"]
    if from_rules == "high":
        # One very clear sign, such as asking for your OTP, is enough by itself.
        one_clear_sign = any(w.points >= 4 for w in warnings)
        return "high" if one_clear_sign or not looks_normal else "medium"
    # A few harmless words are not enough evidence for the model to accuse anyone.
    enough_evidence = warnings or len(text.split()) >= MIN_WORDS_FOR_MODEL
    if score >= cutoffs["medium"] and enough_evidence:
        return "high" if score >= cutoffs["high"] else "medium"
    if from_rules == "medium":
        # The model has seen few Malay scams, so it may not overrule a clear Malay warning.
        clear_malay_sign = detect_language(text) == "ms" and any(
            w.points >= 2 and "link" not in w.name for w in warnings
        )
        return "medium" if clear_malay_sign or not looks_normal else "not_sure"
    # We cannot vouch for a link we do not know, so never call it Low.
    if not looks_normal or any("link" in w.name for w in warnings):
        return "not_sure"
    return "low"


def most_suspicious_sentence(text: str, model: ScamModel) -> list[tuple[int, int]]:
    """Score each sentence on its own and return the place of the worst one."""
    sentences = [m for m in re.finditer(r"\S.*?(?:[.!?](?=\s)|(?=\n)|$)", text, re.S)]
    if len(sentences) < 2:
        return []  # marking the whole message would not help anyone
    scores = model.scores([m.group() for m in sentences])
    return [sentences[int(np.argmax(scores))].span()]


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
    original = text
    text = tidy(text)
    if not text:
        raise ValueError("The message is empty")
    if len(text) > MAX_CHARACTERS:
        raise ValueError(f"The message is longer than {MAX_CHARACTERS} characters")

    get_ready()
    saved = load_model()
    model, cutoffs, dictionary = saved["model"], saved["cutoffs"], saved["dictionary"]
    # Everything below reads "0TP" as "OTP". The places lead back to the text you pasted.
    readable, places = undo_disguises(text, dictionary)
    score = float(model.scores([readable])[0])
    level = risk_level(readable, score, cutoffs, model.known_words)
    language = detect_language(readable)

    warnings = find_warnings(readable)
    names = list(dict.fromkeys(w.name for w in sorted(warnings, key=lambda w: -w.points)))
    spans = [(w.start, w.end) for w in warnings]
    if level in ("medium", "high") and score >= cutoffs["medium"]:
        names.append("model")
        spans = spans or most_suspicious_sentence(readable, model)
    spans = [(places[start], places[end - 1] + 1) for start, end in spans]

    return {
        "level": level,
        "level_text": LEVELS[language][level],
        "language": language,
        "text": text,
        "highlights": merge_spans(spans),
        "reasons": [REASONS[language][name] for name in names],
        "next_steps": next_steps(level, language),
        "disclaimer": DISCLAIMER[language],
        "xray": {
            "text": original,  # positions below refer to this exact text
            "tricks": [asdict(trick) for trick in find_tricks(original, dictionary)],
            "ai_words": find_ai_words(original, model.words, dictionary),
        },
    }
