"""Shared helpers for loading messages and labels."""

import csv
import hashlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "data" / "raw" / "SMSSpamCollection"
DRAFT_FILE = ROOT / "data" / "labels" / "draft_labels.csv"
REVIEWED_FILE = ROOT / "data" / "labels" / "reviewed_labels.csv"
DATASET_FILE = ROOT / "data" / "processed" / "messages.csv"
SPLIT_FILE = ROOT / "data" / "labels" / "splits.csv"
COLLECTED_FILE = ROOT / "data" / "labels" / "collected_messages.csv"

LABELS = ["scam", "spam", "legit", "unsure"]


def make_message_id(text: str) -> str:
    """Give a message a short, stable ID based on its text.

    Capital letters and extra spaces are ignored, so exact repeats share an ID.
    """
    normalised = " ".join(text.lower().split())
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()[:12]


def load_raw_messages(path: Path = RAW_FILE) -> pd.DataFrame:
    """Load the UCI file, which has one 'label<TAB>message' per line."""
    messages = pd.read_csv(
        path,
        sep="\t",
        names=["uci_label", "text"],
        encoding="utf-8",
        quoting=csv.QUOTE_NONE,  # quote marks are part of the message
        keep_default_na=False,  # a message saying "NA" is not missing data
    )
    messages["message_id"] = messages["text"].map(make_message_id)
    return messages


def load_labels(path: Path) -> pd.DataFrame:
    """Load a label file. A file that does not exist yet counts as empty."""
    if not path.exists():
        return pd.DataFrame(columns=["message_id", "label"])
    labels = pd.read_csv(path, dtype=str, keep_default_na=False)
    unknown = set(labels["label"]) - set(LABELS)
    if unknown:
        raise ValueError(f"Unknown labels in {path.name}: {sorted(unknown)}")
    if labels["message_id"].duplicated().any():
        raise ValueError(f"The same message is labelled twice in {path.name}")
    return labels


def apply_labels(
    messages: pd.DataFrame, draft: pd.DataFrame, reviewed: pd.DataFrame
) -> pd.DataFrame:
    """Add our label to each message, and record where it came from.

    Your reviewed label wins, then the draft, then UCI's 'ham' (= legit).
    """
    result = messages.copy()
    result["label"] = result["uci_label"].map({"ham": "legit"})
    result["label_source"] = result["uci_label"].map({"ham": "uci_ham"})

    for source, labels in [("ai_draft", draft), ("human_review", reviewed)]:
        lookup = labels.set_index("message_id")["label"]
        new_labels = result["message_id"].map(lookup)
        has_label = new_labels.notna()
        result.loc[has_label, "label"] = new_labels[has_label]
        result.loc[has_label, "label_source"] = source

    if result["label"].isna().any():
        raise ValueError("Some spam messages have no draft or reviewed label")
    return result
