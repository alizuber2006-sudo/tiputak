"""Train the scam model, then choose cut-offs and report on validation.

The test set is not used here. See final_evaluation.py.
"""

import json

import joblib
import numpy as np
import pandas as pd

from tiputak.analyzer import risk_level
from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.disguise_training import add_disguised_copies
from tiputak.evaluation import calculate_metrics, choose_cutoffs, print_metrics
from tiputak.model import MODEL_FILE, ScamModel, embed_dataset, make_dictionary, read_message
from tiputak.training_data import prepare

REPORT_FILE = ROOT / "reports" / "validation.json"


def full_levels(messages: pd.DataFrame, scores, cutoffs: dict, known_words: dict) -> np.ndarray:
    """The level a user would see: model + rules + 'Not sure'."""
    pairs = zip(messages["text"], scores)
    return np.array([risk_level(text, score, cutoffs, known_words) for text, score in pairs])


def level_table(messages: pd.DataFrame, levels) -> pd.DataFrame:
    return pd.crosstab([messages["source"], messages["label"]], levels)


def system_metrics(is_scam, levels) -> dict:
    return {
        "medium_or_high": calculate_metrics(is_scam, np.isin(levels, ["medium", "high"])),
        "high_only": calculate_metrics(is_scam, levels == "high"),
        # The worst mistake: telling someone that a scam is Low risk.
        "scams_called_low": int(((levels == "low") & is_scam).sum()),
        "messages_called_low": int((levels == "low").sum()),
        "not_sure": int((levels == "not_sure").sum()),
    }


def main() -> None:
    train, validation = prepare(load_split("train")), load_split("validation")
    is_scam = (validation["label"] == "scam").to_numpy()

    dictionary = make_dictionary(train["text"])  # made before any disguised words are added
    readable = [read_message({"dictionary": dictionary}, text) for text in validation["text"]]
    validation = validation.assign(text=readable)
    train = add_disguised_copies(train)

    model = ScamModel(use_letters=True).fit(train["text"], train["label"] == "scam", embed_dataset(train["text"]))
    scores = model.scores(validation["text"], embed_dataset(validation["text"]))
    cutoffs = choose_cutoffs(is_scam, scores, medium_recall=0.93, high_precision=0.95)
    levels = full_levels(validation, scores, cutoffs, model.known_words)

    words_only = model.words.predict_proba(validation["text"])[:, 1]
    words_cutoff = choose_cutoffs(is_scam, words_only, medium_recall=0.93)["medium"]
    report = {
        "training_messages": len(train),
        "validation_messages": len(validation),
        "cutoffs": cutoffs,
        "word_model_alone": calculate_metrics(is_scam, words_only >= words_cutoff),
        "all_models": calculate_metrics(is_scam, scores >= cutoffs["medium"]),
        "full_system": system_metrics(is_scam, levels),
    }
    print("Cut-offs:", {name: round(value, 3) for name, value in cutoffs.items()})
    print_metrics("WORD MODEL ALONE", report["word_model_alone"])
    print_metrics("ALL MODELS", report["all_models"])
    print_metrics("FULL SYSTEM, Medium or High", report["full_system"]["medium_or_high"])
    print_metrics("FULL SYSTEM, High only", report["full_system"]["high_only"])
    print("\nScams called Low:", report["full_system"]["scams_called_low"])
    print(level_table(validation, levels).to_string())

    saved = {"model": model, "cutoffs": cutoffs, "dictionary": dictionary}
    joblib.dump(saved, MODEL_FILE, compress=3)
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
