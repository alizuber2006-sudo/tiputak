"""Add real Malaysian messages and everyday Malay sentences.

- OfferCheck: 32 real job scams and 46 genuine job posts (English and Malay),
  with personal details already removed by its author.
- Tatoeba: 500 everyday Malay sentences written by volunteers. Without them, nearly
  all the Malay the model sees would be scams, and it could learn "Malay = scam".
"""

import hashlib
import urllib.request

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from tiputak.data import ROOT, make_message_id
from tiputak.split_data import SEED, group_similar_messages

RAW_DIR = ROOT / "data" / "raw" / "offercheck"
EVERYDAY_FILE = ROOT / "data" / "labels" / "malay_everyday.csv"
MALAYSIAN_SPLIT_FILE = ROOT / "data" / "labels" / "malaysian_splits.csv"

# One exact version of the data, so it cannot change without us noticing.
BASE_URL = (
    "https://raw.githubusercontent.com/ShermaineYap/offercheck/"
    "80e7c274dceced930b4de975d8db66f3a9813a00/data/"
)
FILES = {
    "test_scam_real.jsonl": "78c4939bbeaf552b7943474397eef12fbf8cd8eac24679f84735d936d28fbc1d",
    "test_genuine_lowyat.jsonl": "a280fb0e885333dd602ed5e3d8a8bfbb1182b44011f9e628ccd83256874fdf7b",
    "test_genuine_maukerja.jsonl": "6f3547ddf266492afa0771efb0fdbc785b6d4acf64ae653045520c600ff15bba",
}


def download() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = RAW_DIR / name
        if path.exists():
            continue
        with urllib.request.urlopen(BASE_URL + name, timeout=60) as response:
            content = response.read()
        if hashlib.sha256(content).hexdigest() != expected:
            raise SystemExit(f"{name} has changed. Stopping to be safe.")
        path.write_bytes(content)


def load_malaysian_messages() -> pd.DataFrame:
    jobs = pd.concat(
        [pd.read_json(RAW_DIR / name, lines=True) for name in FILES], ignore_index=True
    )
    jobs["label"] = jobs["label"].map({1: "scam", 0: "legit"})
    # Scam messages from one conversation belong together. So do reposted job adverts.
    similar = pd.Series(group_similar_messages(jobs["text"]), index=jobs.index)
    jobs["group"] = jobs["group"].fillna("advert-" + similar.astype(str))
    jobs["language"] = jobs["lang"].fillna("en")
    jobs["source"] = "malaysian_jobs"

    everyday = pd.read_csv(EVERYDAY_FILE, keep_default_na=False)
    everyday["label"] = "legit"
    everyday["language"] = "ms"
    everyday["source"] = "malay_everyday"
    everyday["group"] = [f"everyday-{g}" for g in group_similar_messages(everyday["text"])]

    messages = pd.concat([jobs, everyday], ignore_index=True)
    messages["message_id"] = messages["text"].map(make_message_id)
    columns = ["message_id", "text", "label", "source", "language", "group"]
    return messages[columns].drop_duplicates("message_id").reset_index(drop=True)


def split_malaysian_messages(messages: pd.DataFrame) -> pd.DataFrame:
    """Split about 40/20/40. Test gets a big share, or it would hold too few scams."""
    result = messages[["message_id", "source", "group"]].copy()
    result["split"] = "train"
    split_column = result.columns.get_loc("split")
    kind = messages["source"] + messages["label"] + messages["language"]
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    names = ["test", "test", "validation", "train", "train"]
    for name, (_, rows) in zip(names, folds.split(messages, kind, messages["group"])):
        result.iloc[rows, split_column] = name
    return result


def main() -> None:
    download()
    messages = load_malaysian_messages()
    if not MALAYSIAN_SPLIT_FILE.exists():
        split_malaysian_messages(messages).to_csv(MALAYSIAN_SPLIT_FILE, index=False)
    splits = pd.read_csv(MALAYSIAN_SPLIT_FILE)
    table = messages.merge(splits[["message_id", "split"]], on="message_id")
    print(pd.crosstab([table["source"], table["label"], table["language"]], table["split"]))


if __name__ == "__main__":
    main()
