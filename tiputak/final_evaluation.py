"""Open the sealed test set once, after every choice has been made."""

import json
import time

import joblib
import numpy as np
import pandas as pd

from tiputak.baseline import MODEL_FILE, build_model
from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.evaluation import calculate_metrics, choose_cutoffs, print_metrics
from tiputak.train_baseline import flagged_by_source, full_levels
from tiputak.train_transformer import MODEL_DIR, predict

REPORT_FILE = ROOT / "reports" / "final_test.json"
TRANSFORMER_REPORT = ROOT / "reports" / "transformer_validation.json"


def main() -> None:
    if REPORT_FILE.exists():
        raise SystemExit("The test set was already used. See reports/final_test.json")

    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    test = load_split("test")
    is_scam = (test["label"] == "scam").to_numpy()
    report = {"messages": len(test), "scams": int(is_scam.sum())}

    def record(name: str, flagged) -> None:
        metrics = calculate_metrics(is_scam, flagged)
        report[name] = {**metrics, "flagged_by_source": flagged_by_source(test, flagged)}
        print_metrics(name, metrics)

    # The model before Malaysian data was added, with its own validation cut-off.
    train, validation = load_split("train"), load_split("validation")
    uci = train[train["source"] == "uci"]
    old_model = build_model().fit(uci["text"], uci["label"] == "scam")
    old_scores = old_model.predict_proba(validation["text"])[:, 1]
    old_cutoffs = choose_cutoffs((validation["label"] == "scam").to_numpy(), old_scores)
    record("baseline_uci_only", old_model.predict_proba(test["text"])[:, 1] >= old_cutoffs["medium"])

    saved = joblib.load(MODEL_FILE)
    started = time.time()
    scores = saved["model"].predict_proba(test["text"])[:, 1]
    report["baseline_ms_per_message"] = (time.time() - started) / len(test) * 1000
    record("baseline", scores >= saved["cutoffs"]["medium"])

    levels = full_levels(test, scores, saved["cutoffs"], saved["model"])
    record("full_system", np.isin(levels, ["medium", "high"]))
    record("full_system_high_only", levels == "high")
    table = pd.crosstab([test["source"], test["label"]], levels)
    print("\n" + table.to_string())
    report["levels"] = {" ".join(key): row.to_dict() for key, row in table.iterrows()}

    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
    transformer = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR)
    cutoff = json.loads(TRANSFORMER_REPORT.read_text())["cutoffs"]["medium"]
    started = time.time()
    transformer_scores = predict(transformer, tokenizer, test["text"])
    report["transformer_ms_per_message"] = (time.time() - started) / len(test) * 1000
    record("transformer", transformer_scores >= cutoff)

    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
