"""Try each fix by itself, then together, on the improvement group. The locked group is not used.

How the winner is chosen was written down before any result was seen:
1. On all validation messages, false alarms on safe messages may rise by at most 0.5 points and
   scams caught may fall by at most 1 point, compared with the current model.
2. Among those, the winner catches the most disguised scams in the improvement group, averaging
   the five disguises so that each counts equally. A tie goes to the simpler version.
Every version chooses its own cut-offs on validation, exactly as the current model did.
"""

import json
from itertools import product

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.disguise_training import add_disguised_copies
from tiputak.disguises import make_set
from tiputak.evaluation import choose_cutoffs
from tiputak.measure_disguises import summarise_disguises
from tiputak.model import ScamModel, build_letter_model, embed_dataset
from tiputak.save_baseline import BASELINE_MODEL
from tiputak.train_model import full_levels
from tiputak.training_data import prepare
from tiputak.undo_disguises import undo_disguises

REPORT_FILE = ROOT / "reports" / "disguise_fixes.json"
CANDIDATES = ROOT / "data" / "processed" / "candidates"


def train_versions() -> dict[tuple[bool, bool], ScamModel]:
    """Four models: with or without the letter model, and with or without disguised examples."""
    models = {}
    train = prepare(load_split("train"))
    for disguised in (False, True):
        path = CANDIDATES / f"disguised_{disguised}.joblib"
        if path.exists():
            models[disguised] = joblib.load(path)
            continue
        rows = add_disguised_copies(train) if disguised else train
        is_scam = rows["label"] == "scam"
        if disguised:
            model = ScamModel().fit(rows["text"], is_scam, embed_dataset(rows["text"]))
        else:
            model = joblib.load(BASELINE_MODEL)["model"]  # nothing else changes, so reuse it
        model.letters = build_letter_model().fit(rows["text"], is_scam)
        CANDIDATES.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, path)
        models[disguised] = model
    return models


def evaluate_version(name, model, use_letters, texts, validation, improve) -> dict:
    letters, model.letters = model.letters, model.letters if use_letters else None
    try:
        scores = {part: model.scores(rows, vectors) for part, (rows, vectors) in texts.items()}
    finally:
        model.letters = letters
    is_scam = (validation["label"] == "scam").to_numpy()
    cutoffs = choose_cutoffs(is_scam, scores["validation"], medium_recall=0.93, high_precision=0.95)
    levels = {
        part: full_levels(pd.DataFrame({"text": rows}), scores[part], cutoffs, model.known_words)
        for part, (rows, _) in texts.items()
    }
    flagged = np.isin(levels["validation"], ["medium", "high"])
    is_safe = (validation["label"] == "legit").to_numpy()
    disguises = summarise_disguises(improve, levels["improve"])
    scams = [r["rate"] for r in disguises if r["label"] == "scam" and r["kind"] != "plain"]
    safe = [r["rate"] for r in disguises if r["label"] == "legit" and r["kind"] != "plain"]
    return {
        "name": name, "cutoffs": cutoffs,
        "validation_scams_caught": float(flagged[is_scam].mean()),
        "validation_false_alarms_safe": float(flagged[is_safe].mean()),
        "validation_false_alarms_all": float(flagged[~is_scam].mean()),
        "disguised_scams_caught": float(np.mean(scams)),
        "disguised_safe_false_alarms": float(np.mean(safe)),
        "disguises": disguises,
    }  # fmt: skip


def choose_winner(results: list[dict]) -> dict:
    now = results[0]
    allowed = [
        r for r in results
        if r["validation_false_alarms_safe"] <= now["validation_false_alarms_safe"] + 0.005
        and r["validation_scams_caught"] >= now["validation_scams_caught"] - 0.01
    ]
    return max(allowed, key=lambda r: (round(r["disguised_scams_caught"], 4), -results.index(r)))


def main() -> None:
    validation, improve = load_split("validation"), make_set("improve")
    models = train_versions()
    known = joblib.load(BASELINE_MODEL)["model"].known_words
    texts = {}
    for normalised in (False, True):
        texts[normalised] = {}
        for part, messages in {"validation": validation, "improve": improve}.items():
            rows = [undo_disguises(t, known)[0] if normalised else t for t in messages["text"]]
            texts[normalised][part] = (rows, embed_dataset(rows))

    # Simplest first. Each fix alone, then the combinations.
    versions = sorted(product([False, True], repeat=3), key=sum)
    jobs = []
    for normalised, letters, disguised in versions:
        used = [n for n, on in [("normalise", normalised), ("letters", letters), ("disguised examples", disguised)] if on]
        jobs.append((" + ".join(used) or "current model", models[disguised], letters, texts[normalised]))
    results = Parallel(n_jobs=4)(delayed(evaluate_version)(*job, validation, improve) for job in jobs)

    winner = choose_winner(results)
    REPORT_FILE.write_text(json.dumps({"winner": winner["name"], "versions": results}, indent=2) + "\n", encoding="utf-8")
    kinds = ["plain", "misspelling", "lookalike", "spacing", "mixed_malay", "softer"]
    print(f"{'version':<42}{'val scams':>10}{'val safe FA':>12}{'all FA':>8}{'disguised':>10}{'safe+typos':>11}  " + " ".join(f"{k[:8]:>8}" for k in kinds))
    for r in results:
        rate = {d["kind"]: d["rate"] for d in r["disguises"] if d["label"] == "scam"}
        print(f"{r['name']:<42}{r['validation_scams_caught']:>10.1%}{r['validation_false_alarms_safe']:>12.1%}"
              f"{r['validation_false_alarms_all']:>8.1%}{r['disguised_scams_caught']:>10.1%}{r['disguised_safe_false_alarms']:>11.1%}  "
              + " ".join(f"{rate[k]:>8.1%}" for k in kinds))
    print("\nWinner by the rule written above:", winner["name"])


if __name__ == "__main__":
    main()
