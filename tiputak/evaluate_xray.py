"""Measure how well the Scam X-ray finds each trick in 50 unseen messages, and show mistakes.

Your labels are used where they exist. Otherwise the AI's draft labels are used.
"""

import json

import joblib

from tiputak.data import ROOT
from tiputak.label_tricks import DRAFT_FILE, REVIEWED_FILE, choose_messages, load_labels
from tiputak.model import MODEL_FILE
from tiputak.xray import TRICKS, find_tricks

REPORT_FILE = ROOT / "reports" / "xray_tricks.json"


def score_trick(expected: list[bool], found: list[bool]) -> dict:
    right = sum(e and f for e, f in zip(expected, found))
    wrong = sum(f and not e for e, f in zip(expected, found))
    missed = sum(e and not f for e, f in zip(expected, found))
    return {
        "right": right,
        "wrong": wrong,
        "missed": missed,
        # With nothing to divide by, there is no score. We do not report it as 0% or 100%.
        "precision": right / (right + wrong) if right + wrong else None,
        "recall": right / (right + missed) if right + missed else None,
    }


def main() -> None:
    reviewed = load_labels(REVIEWED_FILE)
    labels = load_labels(DRAFT_FILE) | reviewed
    messages = choose_messages()
    expected = [labels[key] for key in messages["message_id"]]
    dictionary = joblib.load(MODEL_FILE)["dictionary"]  # reads disguised words, like the website
    found = [{trick.name for trick in find_tricks(text, dictionary)} for text in messages["text"]]

    report = {
        "messages": len(messages),
        "labelled_by_person": sum(key in reviewed for key in messages["message_id"]),
        "tricks": {
            name: score_trick([name in e for e in expected], [name in f for f in found])
            for name in TRICKS
        },
    }
    print(f"{report['messages']} messages, {report['labelled_by_person']} labelled by a person\n")
    print(f"{'trick':<11}{'right':>6}{'wrong':>7}{'missed':>8}{'precision':>11}{'recall':>8}")
    for name, s in report["tricks"].items():
        shown = ["-" if s[key] is None else f"{s[key]:.0%}" for key in ("precision", "recall")]
        print(f"{name:<11}{s['right']:>6}{s['wrong']:>7}{s['missed']:>8}{shown[0]:>11}{shown[1]:>8}")

    print("\nMISTAKES")
    for text, e, f in zip(messages["text"], expected, found):
        if e != f:
            print(f"  missed: {', '.join(sorted(e - f)) or '-'}   wrong: {', '.join(sorted(f - e)) or '-'}")
            print(f"    {' '.join(text.split())[:160]}")
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
