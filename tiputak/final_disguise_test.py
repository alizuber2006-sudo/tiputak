"""Open the locked group ONCE, and compare the old model with the new one.

Both also take the normal test set, to see whether the new model bothers more honest people.
"""

import json

import joblib
import numpy as np
from scipy.stats import binomtest

from tiputak.data import ROOT
from tiputak.disguises import make_set
from tiputak.measure_disguises import lock, print_disguises, summarise_disguises
from tiputak.model import MODEL_FILE, embed_dataset, read_message
from tiputak.save_baseline import BASELINE_MODEL, file_hash, load_test_sets, score_messages, summarise

REPORT_FILE = ROOT / "reports" / "final_disguise_test.json"


def rate_all(messages, saved) -> np.ndarray:
    readable = messages.assign(text=[read_message(saved, text) for text in messages["text"]])
    return score_messages(readable, saved, embed_dataset(readable["text"]))["level"].to_numpy()


def compare(old_right, new_right) -> dict:
    """Count messages only one model got right. The p-value asks: could this be luck?"""
    only_old = int((old_right & ~new_right).sum())
    only_new = int((new_right & ~old_right).sum())
    different = only_old + only_new
    chance = binomtest(only_new, different).pvalue if different else 1.0
    return {"only_old_right": only_old, "only_new_right": only_new, "p_value": float(chance)}


def main() -> None:
    if REPORT_FILE.exists():
        raise SystemExit(f"The locked group was already opened. See reports/{REPORT_FILE.name}")
    lock()  # stops if the locked group has changed
    models = {"old": joblib.load(BASELINE_MODEL), "new": joblib.load(MODEL_FILE)}
    if file_hash(BASELINE_MODEL) == file_hash(MODEL_FILE):
        raise SystemExit("The old and new models are the same file.")
    report = {"model_sha256": {"old": file_hash(BASELINE_MODEL), "new": file_hash(MODEL_FILE)}}

    locked = make_set("locked")
    levels = {name: rate_all(locked, saved) for name, saved in models.items()}
    flagged = {name: np.isin(found, ["medium", "high"]) for name, found in levels.items()}
    report["disguised"] = {n: summarise_disguises(locked, found) for n, found in levels.items()}
    report["paired"] = {}
    for (label, kind, style), rows in locked.groupby(["label", "kind", "style"], sort=False).indices.items():
        right = {n: f[rows] == (label == "scam") for n, f in flagged.items()}
        report["paired"][f"{label} {kind} {style}"] = compare(right["old"], right["new"])

    report["normal_test"] = {}
    for part, messages in load_test_sets().items():
        labels = messages["label"].to_numpy()
        found = {name: rate_all(messages, saved) for name, saved in models.items()}
        right = {n: np.isin(f, ["medium", "high"]) == (labels == "scam") for n, f in found.items()}
        report["normal_test"][part] = {
            **{name: summarise(labels, result) for name, result in found.items()},
            "paired_scams": compare(right["old"][labels == "scam"], right["new"][labels == "scam"]),
            "paired_safe": compare(right["old"][labels == "legit"], right["new"][labels == "legit"]),
        }
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for name in models:
        print(f"\n===== {name.upper()} MODEL, locked disguised messages")
        print_disguises(report["disguised"][name])
    print("\n===== PAIRED: only old right / only new right / p-value")
    for name, result in report["paired"].items():
        print(f"{name:<24}{result['only_old_right']:>4}{result['only_new_right']:>4}   p={result['p_value']:.4f}")
    print("\n===== NORMAL TEST SETS")
    for part, result in report["normal_test"].items():
        for name in models:
            r, safe = result[name], result[name]["safe_messages"]
            m = r["medium_or_high"]
            print(f"{part:<13}{name:<5}caught {m['caught_scams']}/{r['scams']} ({m['recall']:.1%})  precision {m['precision']:.1%}"
                  f"  F1 {m['f1']:.1%}  false alarms: all {m['false_alarms']} ({m['false_alarm_rate']:.1%}),"
                  f" safe {safe['false_alarms']}/{safe['messages']} ({safe['false_alarm_rate']:.1%})  scams called Low {r['scams_called_low']}")
        print("   scams", result["paired_scams"], "\n   safe ", result["paired_safe"])


if __name__ == "__main__":
    main()
