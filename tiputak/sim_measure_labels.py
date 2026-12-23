"""Measure how often the simulator's labels match a person's, and show every mistake.

Your labels are used where they exist. Otherwise the draft labels are used, and the report says so.
The real AI is measured only if a key is saved. Run: python -m tiputak.sim_measure_labels
"""

import json
from collections.abc import Callable

from tiputak.data import ROOT
from tiputak.sim_ai import MODEL, AIUnavailable, connect, get_key, label_reply
from tiputak.sim_label_replies import (
    DRAFT_FILE,
    FRESH_DRAFT_FILE,
    FRESH_FILE,
    REVIEWED_FILE,
    find_stage,
    load_labels,
    load_replies,
)
from tiputak.sim_labels import ACTIONS, certain_label, guess_action
from tiputak.sim_score import RISKY

REPORT_FILE = ROOT / "reports" / "simulator_labels.json"


def measure(name: str, choose: Callable, replies, expected: dict[str, str], by_rules=True) -> dict:
    """`choose` takes a reply and its stage, and returns an action or None."""
    found, asked = {}, 0
    for row in replies.itertuples():
        stage = find_stage(row.scenario, row.stage)
        found[row.reply_id] = choose(row.reply, stage, row.language)
        asked += by_rules and found[row.reply_id] == "other" and bool(stage.asks)
    pairs = [(expected[key], found[key]) for key in expected]
    result = {
        "replies": len(pairs),
        "same_label": sum(e == f for e, f in pairs),
        "no_answer": sum(f is None for _, f in pairs),
        # The mistakes that matter most: risky replies called safe, and the other way round.
        "risky": sum(e in RISKY for e, _ in pairs),
        "risky_missed": sum(e in RISKY and f not in RISKY for e, f in pairs),
        "wrongly_risky": sum(e not in RISKY and f in RISKY for e, f in pairs),
        "asked_player": asked,  # the backup asks what was meant instead of guessing
        "wrong_without_asking": sum(
            expected[row.reply_id] != found[row.reply_id]
            and not (by_rules and found[row.reply_id] == "other" and find_stage(row.scenario, row.stage).asks)
            for row in replies.itertuples()
        ),
        "labels": {},
    }
    for action in ACTIONS:
        right = sum(e == f == action for e, f in pairs)
        predicted, actual = sum(f == action for _, f in pairs), sum(e == action for e, _ in pairs)
        result["labels"][action] = {"right": right, "predicted": predicted, "actual": actual}

    print(f"\n{name}: same label for {result['same_label']} of {result['replies']}")
    print(f"  risky replies missed: {result['risky_missed']} of {result['risky']}")
    print(f"  safe replies called risky: {result['wrongly_risky']} of {len(pairs) - result['risky']}")
    if by_rules:
        print(f"  unsure, so the player is asked: {asked}")
        print(f"  wrong without asking: {result['wrong_without_asking']}")
    print(f"  {'label':<15}{'right':>6}{'chosen':>8}{'actual':>8}")
    for action, s in result["labels"].items():
        print(f"  {action:<15}{s['right']:>6}{s['predicted']:>8}{s['actual']:>8}")
    print("  MISTAKES")
    for row in replies.itertuples():
        if found[row.reply_id] != expected[row.reply_id]:
            print(f"    should be {expected[row.reply_id]}, got {found[row.reply_id]}: {row.reply}")
    return result


def word_rules(text: str, stage, _language: str) -> str:
    return certain_label(text, stage.asks) or guess_action(text, stage.asks)


def main() -> None:
    replies, reviewed = load_replies(), load_labels(REVIEWED_FILE)
    expected = load_labels(DRAFT_FILE) | reviewed
    print(f"{len(expected)} replies, {len(reviewed)} labelled by a person (the rest are an AI's drafts)")
    report = {
        "labelled_by_person": len(reviewed),
        "word_rules_fresh_30": measure(
            "Word rules, 30 fresh replies (fair test)",
            word_rules,
            load_replies(FRESH_FILE),
            load_labels(FRESH_DRAFT_FILE),
        ),
        "word_rules_tuned_50": measure(
            "Word rules, the 50 replies used to improve them (NOT a fair test)", word_rules, replies, expected
        ),
    }

    key = get_key()
    if key:
        ask = connect(key)

        def ask_ai(text, stage, language):
            try:
                return label_reply(ask, text, stage.line(language, "medium"), stage.asks)[0]
            except AIUnavailable:
                return None

        report["ai"] = {"model": MODEL} | measure(f"AI ({MODEL}), 50 replies", ask_ai, replies, expected, by_rules=False)
    else:
        print("\nThe AI was NOT measured, because no key is saved. See the README.")
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
