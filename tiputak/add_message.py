"""Add a real message you collected, with personal details removed first.

Only add messages you have permission to use. Never make up an example.
"""

import csv

from tiputak.data import COLLECTED_FILE, make_message_id
from tiputak.redact import redact

KEYS = {"s": "scam", "p": "spam", "l": "legit", "u": "unsure"}
TYPES = ["parcel", "bank", "job", "investment", "other"]


def ask(question: str, choices: list[str]) -> str:
    answer = ""
    while answer not in choices:
        answer = input(question).strip().lower()
    return answer


def main() -> None:
    print("Paste one message, then press Enter on an empty line:")
    lines = []
    while line := input():
        lines.append(line)
    text = redact(" ".join(lines))

    print(f"\nThis is what would be saved:\n\n{text}\n")
    if ask("Is every name and personal detail gone? [y/n]: ", ["y", "n"]) == "n":
        print("Nothing was saved. Replace those details with [name] and try again.")
        return

    label = KEYS[ask("[s]cam  s[p]am  [l]egit  [u]nsure: ", list(KEYS))]
    scam_type = ask(f"Type {TYPES}: ", TYPES) if label == "scam" else ""
    language = ask("Language [en/ms]: ", ["en", "ms"])

    is_new_file = not COLLECTED_FILE.exists()
    with COLLECTED_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new_file:
            writer.writerow(["message_id", "text", "label", "scam_type", "language"])
        writer.writerow([make_message_id(text), text, label, scam_type, language])
    print("Saved. Run python -m tiputak.train_baseline to retrain.")


if __name__ == "__main__":
    main()
