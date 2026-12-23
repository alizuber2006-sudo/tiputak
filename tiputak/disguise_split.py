"""Choose the messages we will disguise, and divide them BEFORE anything is rewritten.

- improve: from the validation messages. We may look at these results and learn from them.
- locked:  from the test messages. Opened once, at the very end.

Neither group was used in training.
They come from splits that already keep near-identical messages apart.
"""

import pandas as pd

from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.split_data import SEED, group_similar_messages

FOLDER = ROOT / "data" / "disguises"
SPLIT_FILE = FOLDER / "split.csv"
SPLIT_OF_GROUP = {"improve": "validation", "locked": "test"}
SIZE = 200  # scams, and the same number of safe messages, in each group
BY_HAND = 90  # scams also rewritten by hand; unclear ones are skipped
REAL_ENGLISH_SCAMS = ["shield_real", "uci"]


def choose(group: str) -> pd.DataFrame:
    messages = load_split(SPLIT_OF_GROUP[group])
    # The X-ray test already showed us these messages, so leave them out.
    seen = pd.concat([pd.read_csv(f) for f in (ROOT / "data" / "labels").glob("trick_drafts*.csv")])
    messages = messages[~messages["message_id"].isin(seen["message_id"])]
    messages = messages[messages["text"].str.len().between(50, 300)]

    scams = messages[(messages["label"] == "scam") & messages["source"].isin(REAL_ENGLISH_SCAMS)]
    safe = messages[messages["label"] == "legit"]
    parts = []
    for label, rows in {"scam": scams, "legit": safe}.items():
        rows = rows.reset_index(drop=True)
        rows["similar"] = group_similar_messages(rows["text"])
        rows = rows.sample(frac=1, random_state=SEED).drop_duplicates("similar").head(SIZE)
        rows["by_hand"] = (label == "scam") & (pd.Series(range(len(rows)), index=rows.index) < BY_HAND)
        parts.append(rows)
    chosen = pd.concat(parts).assign(group=group)
    return chosen[["message_id", "group", "label", "by_hand"]]


def load_originals(group: str) -> pd.DataFrame:
    """The chosen messages of one group, with their text."""
    split = pd.read_csv(SPLIT_FILE)
    chosen = split[split["group"] == group]
    texts = load_split(SPLIT_OF_GROUP[group])[["message_id", "text"]]
    result = chosen.merge(texts, on="message_id", how="left")
    if result["text"].isna().any():
        raise SystemExit("Some chosen messages are missing. Rebuild the data first (see README).")
    return result


def main() -> None:
    if SPLIT_FILE.exists():
        raise SystemExit(f"{SPLIT_FILE.name} already exists. Keeping it, so the locked group never changes.")
    FOLDER.mkdir(parents=True, exist_ok=True)
    split = pd.concat([choose(group) for group in SPLIT_OF_GROUP], ignore_index=True)
    split.to_csv(SPLIT_FILE, index=False)
    print(split.groupby(["group", "label"])["by_hand"].agg(["size", "sum"]).to_string())


if __name__ == "__main__":
    main()
