"""Label the 50 sample replies yourself, to test the simulator's labels fairly.

You never see the draft labels or the AI's answers, so they cannot influence you.
Read docs/reply_label_guide.md first. Run: python -m tiputak.sim_label_replies
"""

import pandas as pd

from tiputak.data import ROOT
from tiputak.sim_labels import ACTIONS
from tiputak.sim_scenarios import SCENARIOS, Stage

FOLDER = ROOT / "data" / "simulator"
REPLIES_FILE = FOLDER / "replies.csv"  # written by an AI (Claude)
DRAFT_FILE = FOLDER / "label_drafts.csv"  # labelled by an AI (Claude)
REVIEWED_FILE = FOLDER / "label_reviews.csv"  # labelled by you
# The word rules were improved after seeing their mistakes on the 50 replies, so these 30 were
# written afterwards and used once. They are the fair test of the word rules.
FRESH_FILE = FOLDER / "fresh_replies.csv"
FRESH_DRAFT_FILE = FOLDER / "fresh_drafts.csv"


def load_replies(path=REPLIES_FILE) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str)


def find_stage(scenario: str, key: str) -> Stage:
    return next(stage for stage in SCENARIOS[scenario].stages if stage.key == key)


def load_labels(path) -> dict[str, str]:
    if not path.exists():
        return {}
    rows = pd.read_csv(path, dtype=str)
    return dict(zip(rows["reply_id"], rows["action"]))


def main() -> None:
    labels = load_labels(REVIEWED_FILE)
    replies = load_replies()
    menu = "   ".join(f"{number} {name}" for number, name in enumerate(ACTIONS, 1))
    print("Type one number for each reply, or q to stop. Your work is saved after each one.")
    for number, row in enumerate(replies.itertuples(), 1):
        if row.reply_id in labels:
            continue
        line = find_stage(row.scenario, row.stage).line(row.language, "medium")
        print(f"\n[{number} of {len(replies)}]\nScammer: {line}\nPlayer:  {row.reply}\n\n{menu}")
        while True:
            answer = input("> ").strip()
            if answer == "q":
                return
            if answer.isdigit() and 1 <= int(answer) <= len(ACTIONS):
                break
            print(f"Please type a number from 1 to {len(ACTIONS)}.")
        labels[row.reply_id] = ACTIONS[int(answer) - 1]
        pd.DataFrame(labels.items(), columns=["reply_id", "action"]).to_csv(REVIEWED_FILE, index=False)
    print("\nAll done. Now run: python -m tiputak.sim_measure_labels")


if __name__ == "__main__":
    main()
