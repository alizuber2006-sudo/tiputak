import pandas as pd
import pytest

from tiputak.data import apply_labels, load_labels, load_raw_messages, make_message_id


def make_labels(rows):
    return pd.DataFrame(rows, columns=["message_id", "label"])


def test_id_ignores_capitals_and_spacing():
    assert make_message_id("You have  WON") == make_message_id("you have won ")
    assert make_message_id("You have won") != make_message_id("You have lost")


def test_loader_keeps_quotes_and_the_word_na(tmp_path):
    file = tmp_path / "messages"
    file.write_text('ham\t"Hello there\nspam\tNA\n', encoding="utf-8")
    assert load_raw_messages(file)["text"].tolist() == ['"Hello there', "NA"]


def test_reviewed_label_beats_draft_label():
    messages = pd.DataFrame(
        {"uci_label": ["ham", "spam", "spam"], "message_id": ["a", "b", "c"]}
    )
    draft = make_labels([("b", "spam"), ("c", "scam")])
    reviewed = make_labels([("b", "scam")])

    result = apply_labels(messages, draft, reviewed)

    assert result["label"].tolist() == ["legit", "scam", "scam"]
    assert result["label_source"].tolist() == ["uci_ham", "human_review", "ai_draft"]


def test_spam_without_a_label_is_an_error():
    messages = pd.DataFrame({"uci_label": ["spam"], "message_id": ["a"]})
    with pytest.raises(ValueError):
        apply_labels(messages, make_labels([]), make_labels([]))


def test_misspelled_label_is_an_error(tmp_path):
    file = tmp_path / "labels.csv"
    file.write_text("message_id,label\na,scma\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_labels(file)
