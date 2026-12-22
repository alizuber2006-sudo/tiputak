"""Train on the training set, then choose cut-offs and report on validation.

The test set is not used here. See final_evaluation.py.
"""

import json

import joblib
import numpy as np
import pandas as pd

from tiputak.analyzer import risk_level
from tiputak.baseline import MODEL_FILE, build_model
from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.evaluation import calculate_metrics, choose_cutoffs, print_metrics
from tiputak.rules import find_warnings, rule_level, total_points

REPORT_FILE = ROOT / "reports" / "baseline_validation.json"


def full_levels(messages: pd.DataFrame, scores, cutoffs: dict, model) -> np.ndarray:
    """The level a user would see: model + rules + 'Not sure'."""
    pairs = zip(messages["text"], scores)
    return np.array([risk_level(text, score, cutoffs, model) for text, score in pairs])


def flagged_by_source(messages: pd.DataFrame, flagged) -> dict:
    """Count flagged messages for each source and label."""
    table = messages.assign(flagged=flagged).groupby(["source", "label"])["flagged"]
    return {
        f"{source} {label}": {"flagged": int(group.sum()), "total": len(group)}
        for (source, label), group in table
    }


def main() -> None:
    train, validation = load_split("train"), load_split("validation")
    is_scam = (validation["label"] == "scam").to_numpy()

    # Before: English UCI messages only. After: Malaysian data added as well.
    report = {"data": "validation"}
    for name, rows in {"uci_only": train[train["source"] == "uci"], "all_data": train}.items():
        model = build_model().fit(rows["text"], rows["label"] == "scam")
        scores = model.predict_proba(validation["text"])[:, 1]
        cutoffs = choose_cutoffs(is_scam, scores)
        flagged = scores >= cutoffs["medium"]
        report[name] = {
            "cutoffs": cutoffs,
            "medium_or_high": calculate_metrics(is_scam, flagged),
            "high_only": calculate_metrics(is_scam, scores >= cutoffs["high"]),
            "flagged_by_source": flagged_by_source(validation, flagged),
        }
        print_metrics(f"MODEL, {name}, {len(rows)} training messages", report[name]["medium_or_high"])

    points = validation["text"].map(lambda text: rule_level(total_points(find_warnings(text))))
    report["rules_alone"] = calculate_metrics(is_scam, points != "low")
    print_metrics("RULES ALONE", report["rules_alone"])

    levels = full_levels(validation, scores, cutoffs, model)
    flagged = np.isin(levels, ["medium", "high"])
    report["full_system"] = {
        "medium_or_high": calculate_metrics(is_scam, flagged),
        "high_only": calculate_metrics(is_scam, levels == "high"),
        "not_sure": int((levels == "not_sure").sum()),
        "flagged_by_source": flagged_by_source(validation, flagged),
    }
    print_metrics("FULL SYSTEM, Medium or High", report["full_system"]["medium_or_high"])
    print_metrics("FULL SYSTEM, High only", report["full_system"]["high_only"])
    print("\nLevels by source and label:")
    print(pd.crosstab([validation["source"], validation["label"]], levels).to_string())

    MODEL_FILE.parent.mkdir(exist_ok=True)
    joblib.dump({"model": model, "cutoffs": cutoffs}, MODEL_FILE)
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
