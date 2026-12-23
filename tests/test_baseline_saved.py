"""The old model must stay exactly as it was, or comparing it with a new one is unfair."""

import json

import joblib
import pandas as pd
import pytest

from tiputak.evaluation import likely_range
from tiputak.save_baseline import (
    BASELINE_MODEL,
    BASELINE_REPORT,
    BASELINE_SCORES,
    EXAM_FILE,
    count_changes,
    file_hash,
    score_messages,
)
from tiputak.data import make_message_id


def test_baseline_model_file_has_not_changed():
    assert json.loads(BASELINE_REPORT.read_text())["model_sha256"] == file_hash(BASELINE_MODEL)


def test_baseline_model_still_gives_the_same_ratings():
    exam = pd.read_csv(EXAM_FILE)
    exam["message_id"] = exam["text"].map(make_message_id)
    now = score_messages(exam, joblib.load(BASELINE_MODEL)).assign(test_set="written_exam")
    before = pd.read_csv(BASELINE_SCORES)
    assert count_changes(before[before["test_set"] == "written_exam"], now) == 0


def test_a_changed_rating_is_noticed():
    before = pd.DataFrame(
        {"message_id": ["a", "b"], "score": [0.1, 0.9], "level": ["low", "high"], "test_set": "t"}
    )
    assert count_changes(before, before) == 0
    assert count_changes(before, before.assign(score=[0.1, 0.8])) == 1
    assert count_changes(before, before.assign(level=["low", "medium"])) == 1
    assert count_changes(before, before.head(1)) == 1


def test_small_tests_give_a_wider_likely_range():
    small, large = likely_range(9, 10), likely_range(900, 1000)
    assert small[1] - small[0] > large[1] - large[0]
    assert likely_range(90, 100) == pytest.approx([0.8256, 0.9448], abs=0.0005)
