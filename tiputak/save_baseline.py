"""Save the current model and its test results, before trying to improve on disguised scams.

The first run saves them. Every later run checks that the saved model still behaves the same.
This matters because the model file borrows code from this project, such as clean_text(). If we
change that code, the "old" model would change too, and comparing old with new would be unfair.
"""

import hashlib
import json
import shutil

import joblib
import numpy as np
import pandas as pd

from tiputak.data import ROOT, make_message_id
from tiputak.datasets import load_split
from tiputak.evaluation import likely_range
from tiputak.model import MODEL_FILE, embed_dataset
from tiputak.train_model import full_levels, system_metrics

BASELINE_MODEL = ROOT / "models" / "baseline_model.joblib"
BASELINE_REPORT = ROOT / "reports" / "baseline.json"
BASELINE_SCORES = ROOT / "reports" / "baseline_scores.csv"  # IDs and scores only, no messages
EXAM_FILE = ROOT / "data" / "challenge" / "exam.csv"
MODERN = ["shield_real", "indonesian"]


def file_hash(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_test_sets() -> dict[str, pd.DataFrame]:
    test = load_split("test")
    exam = pd.read_csv(EXAM_FILE)
    exam["message_id"] = exam["text"].map(make_message_id)
    is_modern = test["source"].isin(MODERN)
    return {"new_test": test[is_modern], "first_test": test[~is_modern], "written_exam": exam}


def score_messages(messages: pd.DataFrame, saved: dict, embeddings=None) -> pd.DataFrame:
    """The model's score, and the level a user would see, for each message."""
    model, cutoffs = saved["model"], saved["cutoffs"]
    scores = model.scores(messages["text"], embeddings)
    levels = full_levels(messages, scores, cutoffs, model.known_words)
    return pd.DataFrame(
        {"message_id": messages["message_id"].to_numpy(), "score": scores.round(6), "level": levels}
    )


def summarise(labels, levels) -> dict:
    labels, levels = np.asarray(labels), np.asarray(levels)
    is_scam, is_safe = labels == "scam", labels == "legit"
    flagged = np.isin(levels, ["medium", "high"])
    caught, false_alarms = int(flagged[is_scam].sum()), int(flagged[is_safe].sum())
    return {
        "messages": len(labels),
        "scams": int(is_scam.sum()),
        **system_metrics(is_scam, levels),
        "scams_caught_likely_range": likely_range(caught, int(is_scam.sum())),
        # Adverts are not scams, but they are not everyday safe messages either.
        "safe_messages": {
            "messages": int(is_safe.sum()),
            "false_alarms": false_alarms,
            "false_alarm_rate": false_alarms / int(is_safe.sum()),
            "likely_range": likely_range(false_alarms, int(is_safe.sum())),
        },
    }


def count_changes(before: pd.DataFrame, now: pd.DataFrame) -> int:
    """How many messages have a different level or score than the saved ones."""
    both = before.merge(now, on=["test_set", "message_id"], how="outer", suffixes=("_old", "_now"))
    same_score = (both["score_old"] - both["score_now"]).abs() < 0.0001
    return int((~same_score | (both["level_old"] != both["level_now"])).sum())


def main() -> None:
    first_time = not BASELINE_REPORT.exists()
    if first_time:
        shutil.copyfile(MODEL_FILE, BASELINE_MODEL)
    elif json.loads(BASELINE_REPORT.read_text())["model_sha256"] != file_hash(BASELINE_MODEL):
        raise SystemExit("The saved baseline model file has changed.")

    saved = joblib.load(BASELINE_MODEL)
    report = {"model_sha256": file_hash(BASELINE_MODEL), "cutoffs": saved["cutoffs"]}
    tables = []
    for name, messages in load_test_sets().items():
        table = score_messages(messages, saved, embed_dataset(messages["text"]))
        report[name] = summarise(messages["label"], table["level"])
        tables.append(table.assign(test_set=name))
    scores = pd.concat(tables, ignore_index=True)

    if first_time:
        scores.to_csv(BASELINE_SCORES, index=False)
        BASELINE_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print("Baseline saved.")
    else:
        changed = count_changes(pd.read_csv(BASELINE_SCORES), scores)
        if changed:
            raise SystemExit(f"The baseline model now rates {changed} messages differently!")
        print(f"The baseline model still gives the same answer for all {len(scores)} messages.")

    for name in ["new_test", "first_test", "written_exam"]:
        part, safe = report[name], report[name]["safe_messages"]
        result = part["medium_or_high"]
        low, high = part["scams_caught_likely_range"]
        print(f"\n{name}: {part['messages']} messages")
        print(f"  scams caught   {result['caught_scams']}/{part['scams']} = {result['recall']:.1%}"
              f" (likely {low:.1%} to {high:.1%})")
        print(f"  precision {result['precision']:.1%}, F1 {result['f1']:.1%}")
        print(f"  false alarms, all non-scams  {result['false_alarms']} = {result['false_alarm_rate']:.1%}")
        low, high = safe["likely_range"]
        print(f"  false alarms, safe messages  {safe['false_alarms']}/{safe['messages']}"
              f" = {safe['false_alarm_rate']:.1%} (likely {low:.1%} to {high:.1%})")
        print(f"  scams called Low {part['scams_called_low']}")


if __name__ == "__main__":
    main()
