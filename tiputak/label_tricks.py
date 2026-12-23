"""Label which tricks a message uses, to test the Scam X-ray fairly.

You see the message, but never X-ray's own answer, so it cannot influence you.
Run: python -m tiputak.label_tricks
"""

import pandas as pd

from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.split_data import SEED
from tiputak.xray import TRICKS

DRAFT_FILE = ROOT / "data" / "labels" / "trick_drafts.csv"  # labelled by an AI (Claude)
REVIEWED_FILE = ROOT / "data" / "labels" / "trick_reviews.csv"  # labelled by you
HOW_MANY = {"scam": 38, "legit": 8, "spam": 4}


def choose_messages(round_number: int = 2) -> pd.DataFrame:
    """Pick the same 50 real messages every time, from the test set.

    Round 1 was used to find weaknesses, so round 2 is a new set with no message in common.

    Only the newer reports count as unseen. The older messages were read while the first
    rules were being written.
    """
    test = load_split("test")
    test = test[test["source"] == "shield_real"]
    for number in range(1, round_number + 1):
        chosen = pd.concat(
            test[test["label"] == label].sample(count, random_state=SEED)
            for label, count in HOW_MANY.items()
        )
        test = test.drop(chosen.index)
    chosen = chosen.sample(frac=1, random_state=SEED).reset_index(drop=True)
    # The dataset hides every link as <URL>. A user would paste a real one, so we put in a
    # made-up link to an unknown site.
    chosen["text"] = chosen["text"].str.replace("<URL>", " www.hidden-link.example ", regex=False)
    return chosen


def load_labels(path) -> dict[str, set[str]]:
    if not path.exists():
        return {}
    rows = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {row.message_id: set(row.tricks.split()) for row in rows.itertuples()}


def save_labels(path, labels: dict[str, set[str]]) -> None:
    rows = [(key, " ".join(t for t in TRICKS if t in tricks)) for key, tricks in labels.items()]
    pd.DataFrame(rows, columns=["message_id", "tricks"]).to_csv(path, index=False)


def main() -> None:
    labels = load_labels(REVIEWED_FILE)
    messages = choose_messages()
    print("Type the numbers of every trick you see, such as 1 5. Press Enter for none. q to stop.")
    menu = "   ".join(f"{i} {name}" for i, name in enumerate(TRICKS, 1))
    for number, row in enumerate(messages.itertuples(), 1):
        if row.message_id in labels:
            continue
        print(f"\n[{number} of {len(messages)}]\n{row.text}\n\n{menu}")
        while True:
            answer = input("> ").replace(",", " ").split()
            if answer == ["q"]:
                return
            if all(a.isdigit() and 1 <= int(a) <= len(TRICKS) for a in answer):
                break
            print(f"Please use numbers from 1 to {len(TRICKS)}.")
        labels[row.message_id] = {TRICKS[int(a) - 1] for a in answer}
        save_labels(REVIEWED_FILE, labels)  # save after each one, so nothing is lost
    print("\nAll done. Now run: python -m tiputak.evaluate_xray")


if __name__ == "__main__":
    main()
