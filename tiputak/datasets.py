"""Load every message source as one table for training or evaluation."""

import pandas as pd

from tiputak.data import COLLECTED_FILE, DATASET_FILE, SPLIT_FILE
from tiputak.malaysian_data import MALAYSIAN_SPLIT_FILE, load_malaysian_messages
from tiputak.modern_data import MODERN_FILE
from tiputak.split_data import SIMILARITY_CUTOFF, similarity_to

COLUMNS = ["message_id", "text", "label", "source", "language"]


def load_older_messages() -> pd.DataFrame:
    """Load the UCI and Malaysian messages with their saved splits."""
    uci = pd.read_csv(DATASET_FILE, keep_default_na=False).drop_duplicates("message_id")
    uci = uci.assign(source="uci", language="en")
    uci = uci.merge(pd.read_csv(SPLIT_FILE)[["message_id", "split"]], on="message_id")

    malaysian = load_malaysian_messages().merge(
        pd.read_csv(MALAYSIAN_SPLIT_FILE)[["message_id", "split"]], on="message_id"
    )
    messages = pd.concat([uci, malaysian], ignore_index=True)
    return messages[messages["label"] != "unsure"][[*COLUMNS, "split"]]


def load_fixed_messages() -> pd.DataFrame:
    """Load every message: the older ones and the newer ones from modern_data.py."""
    newer = pd.read_csv(MODERN_FILE, keep_default_na=False)
    messages = pd.concat([load_older_messages(), newer[[*COLUMNS, "split"]]], ignore_index=True)
    return messages.drop_duplicates("message_id")


def load_split(name: str, older_only: bool = False) -> pd.DataFrame:
    messages = load_older_messages() if older_only else load_fixed_messages()
    chosen = messages[messages["split"] == name]
    if name == "train" and COLLECTED_FILE.exists():
        collected = pd.read_csv(COLLECTED_FILE, keep_default_na=False)
        collected = collected[collected["label"] != "unsure"].assign(source="collected")
        # Do not train on something nearly identical to a held-out message.
        held_out = messages[messages["split"] != "train"]
        safe = similarity_to(collected["text"], held_out["text"]) < SIMILARITY_CUTOFF
        chosen = pd.concat([chosen, collected[safe]])
        chosen = chosen.drop_duplicates("message_id")
    return chosen[COLUMNS].reset_index(drop=True)
