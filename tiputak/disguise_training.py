"""Add disguised copies of TRAINING messages to the training data.

Scams and normal messages get the same treatment. If only scams were disguised, the model
would learn "typing mistakes = scam", and honest people make typing mistakes too.
"""

import random
import re

import numpy as np
import pandas as pd

from tiputak.disguises import CODE_KINDS, disguise
from tiputak.split_data import SEED

COPIES_PER_LABEL = 2000
MARKS = r"<[^<>]{1,30}>|\[[a-z]+\]|"  # the dataset's own marks, such as <PHONE_NUMBER>

MALAY = {
    "your": "anda", "you": "awak", "account": "akaun", "please": "sila", "pay": "bayar", "now": "sekarang",
    "today": "hari ini", "free": "percuma", "money": "duit", "bank account": "akaun bank", "click": "klik",
    "link": "pautan", "and": "dan", "for": "untuk", "to": "untuk", "with": "dengan", "from": "dari",
    "will": "akan", "has been": "telah", "is": "adalah", "not": "tidak", "if": "kalau", "we": "kami",
    "call": "telefon", "send": "hantar", "number": "nombor", "job": "kerja", "work": "kerja",
    "congratulations": "tahniah", "prize": "hadiah", "won": "menang", "customer": "pelanggan",
    "blocked": "disekat", "suspended": "digantung", "payment": "bayaran", "package": "bungkusan",
    "parcel": "bungkusan", "address": "alamat", "update": "kemas kini", "verify": "sahkan",
    "confirm": "sahkan", "here": "sini", "details": "maklumat", "delivery": "penghantaran",
    "tomorrow": "esok", "can": "boleh", "want": "nak", "this": "ini", "my": "saya", "at": "di",
    "home": "rumah", "tax": "cukai", "loan": "pinjaman", "day": "hari", "or": "atau", "thank you": "terima kasih",
}  # fmt: skip
ENGLISH = re.compile(rf"(?<![<\[\w])(?:{'|'.join(sorted(MALAY, key=len, reverse=True))})(?![>\]\w])", re.I)


def mix_malay(text: str) -> str:
    """Swap about half of the common English words for Malay ones."""
    pick = random.Random(text)
    return ENGLISH.sub(lambda m: MALAY[m.group().lower()] if pick.random() < 0.5 else m.group(), text)


def add_disguised_copies(train: pd.DataFrame) -> pd.DataFrame:
    random_numbers = np.random.default_rng(SEED)
    copies = []
    for is_scam in (True, False):
        rows = train[(train["label"] == "scam") == is_scam].drop_duplicates("text")
        rows = rows.sample(min(COPIES_PER_LABEL, len(rows)), random_state=SEED).copy()
        kinds = random_numbers.choice([*CODE_KINDS, "mixed"], len(rows))
        rows["text"] = [
            mix_malay(text) if kind == "mixed" else disguise(text, kind, also_protect=MARKS)
            for text, kind in zip(rows["text"], kinds)
        ]
        copies.append(rows)
    return pd.concat([train, *copies], ignore_index=True)
