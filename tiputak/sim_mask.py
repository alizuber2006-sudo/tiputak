"""Hide private numbers in a practice reply before it is kept, shown or sent to the AI.

This is stricter than redact.py, which is for saving example messages: here even a 4-digit
code is hidden. It cannot catch names, addresses or a password made only of ordinary words.
"""

import re
import unicodedata

INVISIBLE = re.compile(r"[\u00ad\u200b-\u200f\u2060\ufeff]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# Four or more digits, even if split by spaces, dots or dashes: "12 34 56" and "1-2-3-4".
DIGITS = re.compile(r"(?<!\d)\+?\d(?:[\s.,()/_*-]{0,3}\d){3,}(?!\d)")
# Ordinary amounts of up to four digits, such as "RM1500", "RM2,900" or "RM3.80", are kept.
AMOUNT = re.compile(r"\bRM\s?(?:\d{1,4}|\d,\d{3})(?:\.\d{2})?(?![\d,.]*\d)", re.I)

NUMBER_WORDS = (
    "zero|oh|one|two|three|four|five|six|seven|eight|nine|"
    "kosong|sifar|satu|dua|tiga|empat|lima|enam|tujuh|lapan|sembilan"
)
SPOKEN = re.compile(rf"\b(?:(?:{NUMBER_WORDS})[\s,.-]+){{3,}}(?:{NUMBER_WORDS})\b", re.I)

# "my PIN is 123" or "password: hunter2". The secret must contain a digit, so that
# "my password is private" is not changed.
SECRET = re.compile(
    r"\b(password|kata laluan|pin|otp|tac|cvv|cvc|code|kod)\b(\s*(?:is|ialah|adalah|:|=)?\s*)"
    r"(?=[^\s\[\]]*\d)[^\s\[\]]{3,}",
    re.I,
)

CODE_WORDS = re.compile(r"\b(?:otp|tac|pin|cvv|cvc|code|kod|password|kata laluan)\b", re.I)


def name_number(match: re.Match) -> str:
    digits = re.sub(r"\D", "", match.group())
    if len(digits) == 12 and "01" <= digits[2:4] <= "12" and "01" <= digits[4:6] <= "31":
        return "[ic]"
    if len(digits) >= 13:
        return "[card]"
    if re.match(r"(?:60|0)1?\d{7,10}$|1[38]00\d{6}$", digits):
        return "[phone]"
    return "[code]" if len(digits) <= 8 else "[account]"


def mask(text: str) -> str:
    """Return the text with private numbers replaced by marks such as [code]."""
    # Turn look-alike characters such as "１２３" into plain ones, and drop invisible ones.
    text = INVISIBLE.sub("", unicodedata.normalize("NFKC", text))
    text = EMAIL.sub("[email]", text)

    # Set ordinary amounts aside, so that they are not mistaken for codes.
    pieces, position = [], 0
    for amount in AMOUNT.finditer(text):
        pieces += [hide(text[position : amount.start()]), amount.group()]
        position = amount.end()
    return "".join(pieces + [hide(text[position:])])


def hide(text: str) -> str:
    text = DIGITS.sub(name_number, text)
    text = SPOKEN.sub("[code]", text)
    return SECRET.sub(r"\1\2[code]", text)


def shared_something(masked: str, asks: str) -> bool:
    """Did the reply give away a secret? A masked number is stronger proof than any AI label.

    A phone number is not counted, because the user may be naming an official hotline.
    A short number such as a date only counts if a code was asked for or mentioned.
    """
    if any(mark in masked for mark in ("[ic]", "[card]", "[account]")):
        return True
    words = masked.replace("[code]", "")  # the mark itself is not the word "code"
    return words != masked and (asks == "share_details" or bool(CODE_WORDS.search(words)))
