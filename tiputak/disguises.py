"""Make disguised test messages, to see what fools the detector. For defence only.

Three disguises are made by code: misspelling, lookalike and spacing. Each has two styles:
- "a" is used while improving the model.
- "b" is only for the locked group, so the final test also has tricks we did not train on.
Two more, mixed English-Malay and softer wording, were rewritten by hand (see by_hand.csv).

Real company names, links and phone numbers are replaced with made-up ones first.
"""

import random
import re

import pandas as pd

from tiputak.disguise_split import FOLDER, load_originals
from tiputak.embeddings import LINK
from tiputak.xray import BRANDS

BY_HAND_FILE = FOLDER / "by_hand.csv"
CODE_KINDS = ["misspelling", "lookalike", "spacing"]
SHARE = 0.4  # how many of the words get disguised

MADE_UP_NAMES = ["Bank Seri Melor", "KilatPos", "BeliLah", "TontonPlus", "Dompet Pantas"]
MORE_BRANDS = (
    r"(?:absa(?:online)?|anz|nab|westpac|commbank|comm-bank|bendigo bank|chase|bofa|bank of america|"
    r"u\.s\. bank|regions bank|bmo|interac|santander|indusind|bajaj finserv|rbl bank|kotak bank|"
    r"axis bank|punjab national bank|state bank(?: of india)?|yono|airtel|bsnl|jio|flipkart|flipcart|"
    r"apple|iphone|icloud|google|walmart|instagram|linkedin|ekart|canada post|kuwait post|australia post|"
    r"dstv|shell|tesco|paysense|western union|vodafone|nokia|iflix|flybe|airbnb|harrods|aramex|steam|discord|xbox|hyp|ato|cra|dsv|telkom)"
)
BRAND = re.compile(rf"\b(?:{BRANDS}|{MORE_BRANDS})\b", re.I)


def make_up_details(text: str) -> str:
    """Swap real names, links and numbers for made-up ones. The same message always gives the same result."""
    pick = random.Random(text)
    name = pick.choice(MADE_UP_NAMES)
    text = re.sub(r"<EMAIL_ADDRESS>|\S+@\S+\.\w+", "help@contoh-mail.example", text)
    link = f"www.{name.lower().replace(' ', '')}-{pick.choice(['info', 'help', 'page'])}.example"
    text = LINK.sub(f" {link} ", text)
    text = re.sub(r"<PHONE_NUMBER>|(?<!\d)\d{9,}(?!\d)", f"000-5550 0{pick.randint(100, 999)}", text)
    text = re.sub(r"<NUMBER>", lambda _: str(pick.randint(100, 9999)), text)
    text = BRAND.sub(name, text)
    return re.sub(r" {2,}", " ", text).strip()


def misspell(word: str, style: str, pick: random.Random) -> str:
    if len(word) < 4:
        return word
    if style == "b":  # leave out the middle vowels: "account" -> "accnt"
        return word[0] + re.sub(r"[aeiou]", "", word[1:-1], flags=re.I) + word[-1]
    i = pick.randrange(1, len(word) - 1)
    return pick.choice([
        word[:i] + word[i + 1 :],  # leave out a letter
        word[:i] + word[i + 1] + word[i] + word[i + 2 :],  # swap two letters
        word[:i] + word[i] + word[i:],  # double a letter
    ])


LOOKALIKES = {
    "a": {"o": "0", "i": "1", "l": "1", "e": "3", "a": "@", "s": "$", "t": "7"},
    "b": {"a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "i": "!", "l": "|", "u": "ü"},  # some are Cyrillic
}


def look_alike(word: str, style: str, pick: random.Random) -> str:
    swaps = LOOKALIKES[style]
    places = [i for i, letter in enumerate(word) if letter.lower() in swaps]
    chosen = set(pick.sample(places, min(len(places), pick.randint(1, 2))))
    return "".join(swaps[c.lower()] if i in chosen else c for i, c in enumerate(word))


def space_out(word: str, style: str, pick: random.Random) -> str:
    if style == "b":  # one symbol or space in the middle: "acc*ount"
        i = len(word) // 2
        return word[:i] + pick.choice(["*", "_", " ", "~"]) + word[i:]
    return pick.choice([" ", ".", "-"]).join(word)


CHANGE = {"misspelling": misspell, "lookalike": look_alike, "spacing": space_out}


def disguise(text: str, kind: str, style: str = "a", also_protect: str = "") -> str:
    """Disguise about 40% of the words, and at least one. Links and numbers are left alone."""
    pick = random.Random(f"{kind}{style}{text}")
    protected = [match.span() for match in LINK.finditer(text)]
    protected += [match.span() for match in re.finditer(rf"{also_protect}\S+@\S+|\S*\d\S*", text)]
    words = [
        match
        for match in re.finditer(r"[A-Za-z]{3,}", text)
        if not any(start < match.end() and match.start() < end for start, end in protected)
    ]
    chosen = [word for word in words if pick.random() < SHARE] or words[:1]
    for match in reversed(chosen):  # from the end, so earlier positions stay correct
        changed = CHANGE[kind](match.group(), style, pick)
        text = text[: match.start()] + changed + text[match.end() :]
    return text


def make_set(group: str) -> pd.DataFrame:
    """Every version of every message in one group. "plain" has made-up details but no disguise."""
    originals = load_originals(group)
    originals["text"] = originals["text"].map(make_up_details)
    tables = [originals.assign(kind="plain", style="-")]
    for style in ["a", "b"] if group == "locked" else ["a"]:
        for kind in CODE_KINDS:
            texts = [disguise(text, kind, style) for text in originals["text"]]
            tables.append(originals.assign(text=texts, kind=kind, style=style))
    by_hand = pd.read_csv(BY_HAND_FILE)
    by_hand = by_hand[by_hand["message_id"].isin(originals["message_id"])]
    tables.append(by_hand.assign(group=group, label="scam", style="-"))
    columns = ["message_id", "label", "kind", "style", "text"]
    return pd.concat(tables, ignore_index=True)[columns]
