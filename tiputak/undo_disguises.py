"""Read through common disguises: "0TP" -> "OTP", "p.a.s.s" -> "pass", "acc*ount" -> "account".

A change is only made when the result is a word the model already knows. That keeps "RM50",
"10am" and "4G" as they are. We also remember where every letter came from, so the X-ray can
highlight the original text.
"""

import re
import unicodedata
from itertools import product

from tiputak.embeddings import LINK

# What each look-alike could stand for. "1" can be an i or an l, so we try both.
LOOKALIKES = {
    "0": "o", "1": "il", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "il",
    "|": "li", "€": "e",
    # Cyrillic and Greek letters that look like ours
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ѕ": "s",
    "к": "k", "м": "m", "т": "t", "н": "h", "в": "b", "ο": "o", "α": "a", "ε": "e", "ι": "i",
    "ν": "v", "ρ": "p", "τ": "t", "κ": "k",
}  # fmt: skip
SEPARATOR = r"[ ._*~/|\-]"
LETTER = r"[^\W_]|[@$!|€]"
SHORT_WORDS = set("a i to is of my in on at we us be no if or by do go he me an am it up as so di ke".split())
MONEY_OR_UNIT = re.compile(
    r"(?:rm|myr|rs|inr|usd|gbp|php|sgd|r)[\d,.]+|\d+(?:am|pm|st|nd|rd|th|gb|mb|kg|km|hrs?|mins?|k|p|g|x|d|h|m)",
    re.I,
)
SPACED_LETTERS = re.compile(rf"(?<!\w)(?:{LETTER})(?:{SEPARATOR}(?:{LETTER})){{2,}}(?!\w)")
WORD = re.compile(r"[\w@$!|€]*[\w@$€|]")
BROKEN_WORD = re.compile(r"(?<!\w)[^\W\d_]+(?:[._*~/|\-][^\W\d_]+)+(?!\w)")
SPLIT_WORD = re.compile(r"(?<!\w)([^\W\d_]{2,}) (?=([^\W\d_]{2,})(?!\w))")
MAX_OPTIONS = 64


def options(letter: str) -> str:
    """Every plain letter this one could stand for."""
    small = letter.lower()
    if small in LOOKALIKES:
        return LOOKALIKES[small]
    return unicodedata.normalize("NFD", small)[0]  # é -> e


def is_word(text: str, known: dict) -> bool:
    if text in SHORT_WORDS:
        return True
    return len(text) >= 3 and len(set(text)) > 1 and text.isalpha() and text in known


def read_word(word: str, known: dict) -> str | None:
    """The known word this could stand for, or None."""
    choices = [options(letter) for letter in word]
    total = 1
    for choice in choices:
        total *= len(choice)
    if total > MAX_OPTIONS:
        return None
    return next((w for w in map("".join, product(*choices)) if is_word(w, known)), None)


def read_run(letters: str, known: dict) -> list[str] | None:
    """Split joined letters into the fewest known words: "sendyourotp" -> send, your, otp."""
    best: list[list[str] | None] = [[]] + [None] * len(letters)
    for end in range(1, len(letters) + 1):
        for start in range(max(0, end - 16), end):
            if best[start] is None or (best[end] is not None and len(best[start]) + 1 >= len(best[end])):
                continue
            word = read_word(letters[start:end], known)
            if word:
                best[end] = best[start] + [word]
    return best[-1]


def match_case(new: str, old: str) -> str:
    """Copy capital letters. In "0TP" the zero becomes a capital too, like its neighbours."""
    if old.isupper():
        return new.upper()
    return "".join(n.upper() if o.isupper() else n for n, o in zip(new, old))


def fix_spaced(match: re.Match, known: dict) -> list[tuple[str, int]] | None:
    kept = list(range(match.start(), match.end(), 2))  # every second character is a separator
    letters = "".join(match.string[i] for i in kept)
    if len(set(letters.lower())) == 1 or not any(c.isalpha() for c in letters):
        return None  # "x x x" is a kiss, not a disguise
    words = read_run(letters, known)
    if not words or max(map(len, words)) < 3:
        return None
    result, position = [], 0
    for word in words:
        if result:
            result.append((" ", kept[position]))
        for letter in match_case(word, letters[position : position + len(word)]):
            result.append((letter, kept[position]))
            position += 1
    return result


def fix_lookalikes(match: re.Match, known: dict) -> list[tuple[str, int]] | None:
    word = match.group()
    if MONEY_OR_UNIT.fullmatch(word) or not any(c.isalpha() for c in word):
        return None
    if word.isascii() and word.isalpha():
        return None  # nothing to undo
    new = read_word(word, known)
    if new is None or len(new) < 3:
        return None
    return [(letter, match.start() + i) for i, letter in enumerate(match_case(new, word))]


def fix_broken(match: re.Match, known: dict) -> list[tuple[str, int]] | None:
    pieces = re.split(SEPARATOR, match.group().lower())
    joined = "".join(pieces)
    if len(joined) < 5 or not is_word(joined, known):
        return None
    if not re.search(r"[_*~|]", match.group()) and all(piece in known for piece in pieces):
        return None  # "part-time" is two real words
    return [(c, match.start() + i) for i, c in enumerate(match.group()) if c.isalpha()]


def fix_split(match: re.Match, known: dict) -> list[tuple[str, int]] | None:
    first, second = match.group(1).lower(), match.group(2).lower()
    joined = first + second
    if (first in known and second in known) or len(joined) < 5 or not is_word(joined, known):
        return None
    return [(c, match.start(1) + i) for i, c in enumerate(match.group(1))]  # drop only the space


STEPS = [(SPACED_LETTERS, fix_spaced), (WORD, fix_lookalikes), (BROKEN_WORD, fix_broken), (SPLIT_WORD, fix_split)]


def undo_disguises(text: str, known: dict) -> tuple[str, list[int]]:
    """Return the readable text and, for each letter in it, its position in the given text."""
    places = list(range(len(text)))
    for pattern, fix in STEPS:
        links = [match.span() for match in LINK.finditer(text)]
        links += [match.span() for match in re.finditer(r"\S+@\S+\.\S+", text)]
        letters: list[tuple[str, int]] = []
        done = 0
        for match in pattern.finditer(text):
            in_link = any(start < match.end() and match.start() < end for start, end in links)
            new = None if in_link else fix(match, known)
            if new is not None:
                letters += [(text[i], i) for i in range(done, match.start())] + new
                done = match.end()
        letters += [(text[i], i) for i in range(done, len(text))]
        text = "".join(letter for letter, _ in letters)
        places = [places[i] for _, i in letters]
    return text, places
