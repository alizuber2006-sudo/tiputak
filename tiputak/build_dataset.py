"""Combine the messages with our labels and save the result."""

from tiputak.data import (
    DATASET_FILE,
    DRAFT_FILE,
    REVIEWED_FILE,
    apply_labels,
    load_labels,
    load_raw_messages,
)


def main() -> None:
    draft = load_labels(DRAFT_FILE)
    reviewed = load_labels(REVIEWED_FILE)
    dataset = apply_labels(load_raw_messages(), draft, reviewed)

    DATASET_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(DATASET_FILE, index=False, encoding="utf-8")

    unique = dataset.drop_duplicates("message_id")
    print("Unique messages by label:")
    print(unique["label"].value_counts().to_string())
    print("\nWhere those labels came from:")
    print(unique["label_source"].value_counts().to_string())

    print("\nDraft scam types:")
    print(draft.loc[draft["label"] == "scam", "scam_type"].value_counts().to_string())

    both = draft.merge(reviewed, on="message_id", suffixes=("_draft", "_yours"))
    if len(both):
        agreed = (both["label_draft"] == both["label_yours"]).sum()
        print(f"\nYou agreed with the draft on {agreed} of {len(both)} reviewed messages.")
    print(f"\nSaved to {DATASET_FILE}")


if __name__ == "__main__":
    main()
