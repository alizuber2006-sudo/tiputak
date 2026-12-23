import pytest

from tiputak.evaluate_xray import score_trick
from tiputak.xray import TRICKS, Trick, find_tricks
from tiputak.xray_text import TRICK_TEXT, XRAY_WORDS
from tiputak.xray_view import (
    COLOURS,
    ai_words_html,
    legend_html,
    message_html,
    warning_signs_html,
)


def make_xray(text):
    tricks = [{"name": t.name, "start": t.start, "end": t.end} for t in find_tricks(text)]
    return {"text": text, "tricks": tricks, "ai_words": []}


@pytest.mark.parametrize(
    "attack",
    [
        "<script>alert(1)</script>",
        "<img src=x onerror=alert(1)>",
        '"><svg onload=alert(1)>',
        "</mark></div><style>*{display:none}</style>",
        "www.bad.top/<script>alert(1)</script>",
    ],
)
def test_pasted_html_is_never_run(attack):
    page = warning_signs_html(make_xray(f"URGENT! Send me your OTP {attack} now"), "en")
    for tag in ("<script", "<img", "<svg", "<style"):
        assert tag not in page
    assert "&lt;" in page


def test_ai_words_are_escaped():
    xray = {"ai_words": [{"word": "<b>x</b>", "kind": "word", "share": 1.0}]}
    assert "<b>" not in ai_words_html(xray, "en")


@pytest.mark.parametrize("language", ["en", "ms"])
def test_every_trick_has_a_colour_and_a_written_label(language):
    assert list(COLOURS) == TRICKS
    legend = legend_html(language)
    for name in TRICKS:
        label = TRICK_TEXT[language][name]["name"]
        assert label in legend
        assert f"[{label}]" in message_html("word", [Trick(name, 0, 4)], language)


def test_overlap_shows_both_labels():
    page = message_html("Pay now", [Trick("request", 0, 7), Trick("urgency", 4, 7)], "en")
    assert "[Urgency + Request for money or details]" in page


def test_each_found_trick_is_explained():
    page = warning_signs_html(make_xray("URGENT! Send me your OTP"), "en")
    for name in ("urgency", "request"):
        assert TRICK_TEXT["en"][name]["why"] in page
        assert TRICK_TEXT["en"][name]["do"] in page


def test_both_languages_have_the_same_words():
    assert XRAY_WORDS["en"].keys() == XRAY_WORDS["ms"].keys()
    assert XRAY_WORDS["en"]["kinds"].keys() == XRAY_WORDS["ms"]["kinds"].keys()


def test_precision_and_recall_match_a_hand_worked_example():
    result = score_trick([True, True, True, False], [True, False, False, True])
    assert (result["right"], result["wrong"], result["missed"]) == (1, 1, 2)
    assert result["precision"] == 0.5
    assert result["recall"] == pytest.approx(1 / 3)


def test_no_score_when_there_is_nothing_to_measure():
    result = score_trick([False], [False])
    assert result["precision"] is None and result["recall"] is None
