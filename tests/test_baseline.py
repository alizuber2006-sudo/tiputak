import numpy as np
import pandas as pd
import pytest

from tiputak.baseline import clean_text
from tiputak.evaluation import calculate_metrics, choose_cutoffs
from tiputak.split_data import group_similar_messages, split_messages


def test_clean_text_replaces_exact_details():
    cleaned = clean_text("WIN £1,000 or RM500! Call 09061701461 or visit www.example.com now 24")
    assert cleaned.split() == (
        "win moneytoken or moneytoken ! call longnumbertoken or visit linktoken now numbertoken"
    ).split()


def test_hidden_numbers_in_the_dataset_look_like_normal_numbers():
    assert clean_text("send &lt;#&gt; now").split() == clean_text("send 50 now").split()


def test_same_scam_with_a_new_phone_number_is_grouped():
    texts = pd.Series(
        [
            "URGENT! You have won a £2000 prize. Call 09061790121 now",
            "URGENT! You have won a £900 prize. Call 09058094454 now",
            "Are we still meeting for lunch tomorrow?",
        ]
    )
    groups = group_similar_messages(texts)
    assert groups[0] == groups[1]
    assert groups[0] != groups[2]


def test_no_group_is_in_two_splits():
    # Ten made-up templates, each repeated with three different numbers.
    words = "apple bridge candle dragon engine forest guitar hammer island jacket".split()
    rows = [f"{word * 3} call {n}" for word in words for n in (11111, 22222, 33333)]
    messages = pd.DataFrame(
        {
            "message_id": [str(i) for i in range(30)],
            "text": rows,
            "label": ["scam"] * 15 + ["legit"] * 15,
        }
    )
    splits = split_messages(messages)
    assert splits["group"].nunique() == 10
    assert set(splits["split"]) == {"train", "validation", "test"}
    assert (splits.groupby("group")["split"].nunique() == 1).all()


def test_metrics_match_a_hand_worked_example():
    # 2 scams caught, 1 missed, 1 false alarm, 4 correctly left alone.
    is_scam = [1, 1, 1, 0, 0, 0, 0, 0]
    flagged = [1, 1, 0, 1, 0, 0, 0, 0]
    metrics = calculate_metrics(is_scam, flagged)
    assert metrics["precision"] == pytest.approx(2 / 3)
    assert metrics["recall"] == pytest.approx(2 / 3)
    assert metrics["f1"] == pytest.approx(2 / 3)
    assert metrics["false_alarm_rate"] == pytest.approx(1 / 5)
    assert metrics["accuracy"] == pytest.approx(6 / 8)


def test_cutoffs_follow_the_rules():
    is_scam = np.array([0, 0, 1, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.4, 0.5, 0.8, 0.9])
    assert choose_cutoffs(is_scam, scores) == {"low": 0.4, "medium": 0.4, "high": 0.8}
