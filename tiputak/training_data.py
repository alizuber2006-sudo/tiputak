"""Get the training messages ready, so the model cannot take a shortcut.

The real scam reports had names and dates cut out ("expires in ."), but our normal messages
did not. A model could learn "text with gaps = scam". That is a fact about the dataset, not
about scams. So we cut the same kind of gaps into half of the written normal messages.
"""

import re

import numpy as np
import pandas as pd

from tiputak.split_data import SEED

DAYS = r"mon|tues|wednes|thurs|fri|satur|sun"
MONTHS = r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
DATE_OR_TIME = re.compile(
    rf"\b(?:(?:{DAYS})day|today|tomorrow|tonight|yesterday"
    rf"|\d{{1,2}}(?:st|nd|rd|th)? (?:{MONTHS})(?: \d{{4}})?|(?:{MONTHS}) \d{{1,2}}(?:, \d{{4}})?"
    r"|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}(?::\d\d)? ?[ap]m|\d{1,2}:\d\d"
    r"|\d+(?:-\d+)? (?:minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?))\b",
    re.I,
)
NAME = re.compile(r"(?<=[a-z,] )[A-Z][a-z]+(?: [A-Z][a-z]+)*")  # capitalised, mid-sentence
REAL_NOTICE_COPIES = 5  # genuine company notices are rare, so each one counts five times


def cut_gaps(text: str, random: np.random.Generator) -> str:
    """Remove dates and times, and some of the names."""
    text = DATE_OR_TIME.sub("", text)
    text = NAME.sub(lambda match: "" if random.random() < 0.5 else match.group(), text)
    return " ".join(text.split())


def prepare(train: pd.DataFrame) -> pd.DataFrame:
    random = np.random.default_rng(SEED)
    train = train.copy()
    normal = (train["source"] == "shield_written") & (train["label"] != "scam")
    chosen = train.index[normal & (random.random(len(train)) < 0.5)]
    train.loc[chosen, "text"] = [cut_gaps(text, random) for text in train.loc[chosen, "text"]]

    notices = train[(train["source"] == "shield_real") & (train["label"] == "legit")]
    train = pd.concat([train] + [notices] * (REAL_NOTICE_COPIES - 1), ignore_index=True)
    return train[train["text"].str.len() > 3].reset_index(drop=True)
