"""Open the new test set once, after every choice has been made.

The first version's test results are in reports/final_test.json.
"""

import json

import joblib
import numpy as np
import pandas as pd

from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.evaluation import print_metrics
from tiputak.model import MODEL_FILE, embed_dataset
from tiputak.train_model import full_levels, level_table, system_metrics

REPORT_FILE = ROOT / "reports" / "final_test_2.json"
EXAM_FILE = ROOT / "data" / "challenge" / "exam.csv"
NEW_SOURCES = ["shield_real", "indonesian"]


def evaluate(name: str, messages: pd.DataFrame, saved: dict, embeddings=None) -> dict:
    is_scam = (messages["label"] == "scam").to_numpy()
    scores = saved["model"].scores(messages["text"], embeddings)
    levels = full_levels(messages, scores, saved["cutoffs"], saved["model"].known_words)
    result = {"messages": len(messages), "scams": int(is_scam.sum())}
    result |= system_metrics(is_scam, levels)
    print_metrics(f"{name}, Medium or High", result["medium_or_high"])
    print_metrics(f"{name}, High only", result["high_only"])
    if "source" in messages:
        table = level_table(messages, levels)
        print("\n" + table.to_string())
        result["levels"] = {" ".join(key): row.to_dict() for key, row in table.iterrows()}
    else:
        wrong = (np.isin(levels, ["medium", "high"]) != is_scam) & (levels != "not_sure")
        for row, level in zip(messages[wrong].itertuples(), levels[wrong]):
            print(f"  WRONG: {row.label} rated {level}: {row.text}")
    return result


def main() -> None:
    if REPORT_FILE.exists():
        raise SystemExit(f"The test set was already used. See reports/{REPORT_FILE.name}")
    saved = joblib.load(MODEL_FILE)
    test = load_split("test")
    is_new = test["source"].isin(NEW_SOURCES)
    report = {}
    for name, part in {"new_test": test[is_new], "first_test_again": test[~is_new]}.items():
        report[name] = evaluate(name, part, saved, embed_dataset(part["text"]))
    report["written_exam"] = evaluate("written_exam", pd.read_csv(EXAM_FILE), saved)
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
