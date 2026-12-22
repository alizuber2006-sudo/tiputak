"""Remove personal details from a message before it is saved."""

import re

# Order matters: emails and links first, then long numbers.
PATTERNS = [
    ("[email]", r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    ("[ic]", r"\b\d{6}-\d{2}-\d{4}\b"),
    ("[phone]", r"(?<![\w])\+?6?0\d(?:[\s-]?\d){7,9}(?!\d)"),
    ("[account]", r"(?<!\d)\d(?:[\s-]?\d){7,18}(?!\d)"),
    ("[name]", r"(?:(?<=\bDear )|(?<=\bHi )|(?<=\bEncik )|(?<=\bPuan )|(?<=\bCik ))[A-Z][a-z]+"),
]


def redact(text: str) -> str:
    """Hide emails, IC numbers, phone and account numbers, and greeted names.

    This cannot catch everything, so a person must still read the result.
    """
    for replacement, pattern in PATTERNS:
        text = re.sub(pattern, replacement, text)
    # Keep a link's website, but drop the rest: it can contain a personal code.
    return re.sub(r"(https?://[^\s/?#]+|www\.[^\s/?#]+)[/?#]\S*", r"\1/[removed]", text)
