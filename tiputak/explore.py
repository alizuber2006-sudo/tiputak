"""Print a simple summary of the original UCI data."""

from tiputak.data import load_raw_messages


def main() -> None:
    messages = load_raw_messages()
    unique = messages.drop_duplicates("message_id")

    print(f"Messages: {len(messages)}")
    print(messages["uci_label"].value_counts().to_string())

    print(f"\nExact repeats (ignoring capitals and spacing): {len(messages) - len(unique)}")
    print(f"Unique messages: {len(unique)}")
    print(unique["uci_label"].value_counts().to_string())

    clashes = messages.groupby("message_id")["uci_label"].nunique().gt(1).sum()
    print(f"\nSame text with both labels: {clashes}")
    print(f"Empty messages: {messages['text'].str.strip().eq('').sum()}")

    print("\nTypical (median) length in characters, unique messages:")
    print(unique["text"].str.len().groupby(unique["uci_label"]).median().to_string())

    print("\nShare of unique messages containing each clue (%):")
    clues = {
        "a link": r"https?:|www\.",
        "a 5+ digit number": r"\d{5,}",
        "a pound sign": "£",
        "'urgent'": r"\burgent\b",
        "'free'": r"\bfree\b",
    }
    for name, pattern in clues.items():
        found = unique["text"].str.contains(pattern, case=False, regex=True)
        share = found.groupby(unique["uci_label"]).mean() * 100
        print(f"  {name:<18} ham {share['ham']:5.1f}   spam {share['spam']:5.1f}")


if __name__ == "__main__":
    main()
