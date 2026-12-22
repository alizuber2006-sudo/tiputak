"""Label the spam messages yourself, one at a time.

You choose first and see the draft label afterwards, so the draft cannot sway you.
Every answer is saved straight away, so you can stop and continue later.
"""

import csv

from tiputak.data import DRAFT_FILE, REVIEWED_FILE, load_labels, load_raw_messages

KEYS = {"s": "scam", "p": "spam", "l": "legit", "u": "unsure"}


def printable(text: str) -> str:
    """Remove hidden control characters: message text is untrusted."""
    return "".join(character for character in text if character.isprintable())


def save_label(message_id: str, label: str) -> None:
    is_new_file = not REVIEWED_FILE.exists()
    with REVIEWED_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new_file:
            writer.writerow(["message_id", "label"])
        writer.writerow([message_id, label])


def main() -> None:
    messages = load_raw_messages().drop_duplicates("message_id")
    todo = load_labels(DRAFT_FILE).merge(messages[["message_id", "text"]], on="message_id")
    done = load_labels(REVIEWED_FILE)["message_id"]
    todo = todo[~todo["message_id"].isin(done)]

    # Shuffle, then put the hardest messages (draft = unsure) first.
    todo = todo.sample(frac=1, random_state=42)
    todo = todo.sort_values("label", key=lambda s: s != "unsure", kind="stable")

    print(f"{len(todo)} messages left. Rules: docs/label_guide.md")
    for row in todo.itertuples():
        print(f"\n{'-' * 70}\n{printable(row.text)}\n")
        answer = ""
        while answer not in [*KEYS, "q"]:
            answer = input("[s]cam  s[p]am  [l]egit  [u]nsure  [q]uit: ").strip().lower()
        if answer == "q":
            break
        save_label(row.message_id, KEYS[answer])
        match = "same as" if KEYS[answer] == row.label else "different from"
        print(f"Saved '{KEYS[answer]}', {match} the draft ('{row.label}').")
    print("\nNow run: python -m tiputak.build_dataset")


if __name__ == "__main__":
    main()
