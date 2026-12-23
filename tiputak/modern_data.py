"""Add thousands of newer messages: real scams, real notices and written examples.

- Scam Shield: scam reports from 2015-2025, genuine notices, and messages written by AI.
  The AI-written ones are used for training only, never to measure accuracy.
- Two Indonesian SMS sets: real phone messages. Indonesian is close to Malay.
"""

import hashlib
import urllib.request

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import StratifiedGroupKFold

from tiputak.data import ROOT, make_message_id
from tiputak.split_data import SEED, SIMILARITY_CUTOFF, group_similar_messages, similarity_to

RAW_DIR = ROOT / "data" / "raw" / "modern"
MODERN_FILE = ROOT / "data" / "processed" / "modern_messages.csv"
MODERN_SPLIT_FILE = ROOT / "data" / "labels" / "modern_splits.csv"

SHIELD = (
    "https://huggingface.co/datasets/rasheq/scam-shield-sms/resolve/"
    "596ea9aab799041e8629e77b22e43909c008bc36/"
)
INDONESIAN = (
    "https://raw.githubusercontent.com/agustinustheo/indonesian-sms-spam-filtering/"
    "3237bb34e0ee7d163eb777a387a44f0da81b100f/training_script/corpus/"
)
# file name: (address, SHA-256). One exact version, so the data cannot change unnoticed.
FILES = {
    "shield_train.csv": (SHIELD + "train.csv", "d4e2600013d8d42539c31329484891d4c598fb4c5c2e648bfa7a7402d9240250"),
    "shield_val.csv": (SHIELD + "val.csv", "87aa542c8bc1f487788c75821c18c2ca13c5751c5906e2891772d0d1b45c4af9"),
    "shield_test.csv": (SHIELD + "test.csv", "6cd0f4c8720e75f48ca3abbccd03237d33d9490665838c4dc8b6b81aafabd903"),
    "indonesian_theodorus.txt": (INDONESIAN + "sms_corpus/data.txt", "233bc2099100c1af113531006e2fb4c99403525d0285315383e37b304bb8611e"),
    "indonesian_rahmi.csv": (INDONESIAN + "external/rahmi2016/dataset_sms_spam_v1.csv", "206e8cb15de401b499df4323c58527e9e6eb9e70608bafabeec3516a6d0d717c"),
}


def download() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name, (address, expected) in FILES.items():
        path = RAW_DIR / name
        if not path.exists():
            with urllib.request.urlopen(address, timeout=120) as response:
                path.write_bytes(response.read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"{name} is not the version we expect. Stopping to be safe.")


def load_scam_shield() -> pd.DataFrame:
    parts = {"train": "train", "validation": "val", "test": "test"}
    rows = pd.concat(
        [
            pd.read_csv(RAW_DIR / f"shield_{file}.csv", keep_default_na=False).assign(split=split)
            for split, file in parts.items()
        ],
        ignore_index=True,
    )
    # Emails are a different kind of message. Mishra & Soni repeats our UCI messages.
    rows = rows[(rows["channel"] != "email") & (rows["source"] != "mishra_soni")].copy()
    rows["label"] = rows["label"].replace("safe", "legit")
    rows["source"] = "shield_" + rows["origin"]  # real, translated or written
    rows["language"] = "en"

    # Real notices are rare and nearly all in train. Move half, to test false alarms better.
    notices = rows.index[
        (rows["split"] == "train") & (rows["source"] == "shield_real") & (rows["label"] == "legit")
    ]
    shuffled = np.random.default_rng(SEED).permutation(notices)
    quarter = len(notices) // 4
    rows.loc[shuffled[:quarter], "split"] = "validation"
    rows.loc[shuffled[quarter : 2 * quarter], "split"] = "test"
    return rows[["text", "label", "source", "language", "split"]]


def load_indonesian() -> pd.DataFrame:
    lines = (RAW_DIR / "indonesian_theodorus.txt").read_text(encoding="utf-8").splitlines()
    first = pd.DataFrame(
        [line.split("<%>", 1) for line in lines if "<%>" in line], columns=["label", "text"]
    )
    # Its third class mixes scams with real adverts, so we cannot use it.
    first["label"] = first["label"].map({"0": "legit", "1": "spam"})

    second = pd.read_csv(RAW_DIR / "indonesian_rahmi.csv").rename(columns={"Teks": "text"})
    second["label"] = second["label"].map({0: "legit", 1: "scam", 2: "spam"})
    second["text"] = second["text"].str.replace(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.", "", regex=True)

    rows = pd.concat([first, second]).dropna()
    rows["text"] = rows["text"].str.strip()
    rows = rows[rows["text"].str.len() > 3]
    rows["message_id"] = rows["text"].map(make_message_id)
    rows = rows.drop_duplicates("message_id").reset_index(drop=True)
    rows = rows.assign(source="indonesian", language="id", split="train")

    groups = group_similar_messages(rows["text"])
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    parts = [part for _, part in folds.split(rows, rows["label"], groups)]
    rows.loc[parts[0], "split"] = "test"
    rows.loc[parts[1], "split"] = "validation"
    return rows


def remove_leaks(rows: pd.DataFrame, older: pd.DataFrame) -> pd.DataFrame:
    """Drop training messages nearly identical to any held-out message, old or new.

    Then drop validation messages nearly identical to a test message.
    """
    everything = pd.concat([rows, older], ignore_index=True)
    train, validation = rows["split"] == "train", rows["split"] == "validation"
    comparisons = [
        (train, everything.loc[everything["split"] != "train", "text"]),
        (validation, everything.loc[everything["split"] == "test", "text"]),
        # The older training messages must not repeat a new held-out message either.
        (~train, older.loc[older["split"] == "train", "text"]),
    ]
    results = Parallel(n_jobs=3)(
        delayed(similarity_to)(rows.loc[chosen, "text"], reference)
        for chosen, reference in comparisons
    )
    keep = np.ones(len(rows), dtype=bool)
    for (chosen, _), similarity in zip(comparisons, results):
        keep[np.flatnonzero(chosen)[similarity >= SIMILARITY_CUTOFF]] = False
    return rows[keep]


def main() -> None:
    from tiputak.datasets import load_older_messages

    download()
    rows = pd.concat([load_scam_shield(), load_indonesian()], ignore_index=True)
    rows["message_id"] = rows["text"].map(make_message_id)
    order = rows["split"].map({"test": 0, "validation": 1, "train": 2})
    rows = rows.iloc[order.argsort(kind="stable")].drop_duplicates("message_id")
    rows = rows.reset_index(drop=True)

    if MODERN_SPLIT_FILE.exists():  # keep the first split, so the test set never changes
        saved = pd.read_csv(MODERN_SPLIT_FILE)
        rows = rows.drop(columns="split").merge(saved, on="message_id")
    else:
        rows = remove_leaks(rows, load_older_messages())
        rows[["message_id", "split"]].to_csv(MODERN_SPLIT_FILE, index=False)
    rows.to_csv(MODERN_FILE, index=False)
    print(pd.crosstab([rows["source"], rows["label"]], rows["split"], margins=True).to_string())


if __name__ == "__main__":
    main()
