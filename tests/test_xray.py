import joblib
import numpy as np
import pytest

from tiputak.analyzer import tidy
from tiputak.model import MODEL_FILE
from tiputak.rules import RULES
from tiputak.xray import (
    TRICK_OF_RULE,
    TRICKS,
    Trick,
    find_ai_words,
    find_tricks,
    split_into_parts,
    tidy_with_positions,
)
from tiputak.xray_text import TRICK_TEXT


def names(text):
    return {trick.name for trick in find_tricks(text)}


def phrases(text, name):
    return [text[t.start : t.end] for t in find_tricks(text) if t.name == name]


@pytest.mark.parametrize(
    "text, trick",
    [
        ("Hurry, only 3 spots left", "urgency"),
        ("Reply within 24 hours", "urgency"),
        ("Cepat, tempat terhad!", "urgency"),
        ("Sila balas dalam masa 24 jam", "urgency"),
        ("This is the bank's fraud team", "authority"),
        ("Pos Malaysia: your parcel is on hold", "authority"),
        ("Kami dari pusat khidmat pelanggan", "authority"),
        ("Saya Aiman, telefon rosak. Ini nombor sementara", "authority"),
        ("You will be arrested", "fear"),
        ("Do not discuss this matter with your family", "fear"),
        ("Akaun anda telah digantung", "fear"),
        ("Kami mengesan transaksi mencurigakan", "fear"),
        ("Claim your free gift", "reward"),
        ("You have won a holiday", "reward"),
        ("Tahniah, anda telah menang", "reward"),
        ("Jana pendapatan sampingan dari rumah", "reward"),
        ("Please send me your OTP", "request"),
        ("Share your screen with our agent", "request"),
        ("Sila hantar nombor TAC anda", "request"),
        ("Isi nombor kad pengenalan anda", "request"),
        ("Log in at www.bad-site.top", "link"),
        ("Click the link below", "link"),
        ("Klik pautan ini", "link"),
        ("Muat turun kad-jemputan.apk", "link"),
    ],
)
def test_each_trick_is_found_in_both_languages(text, trick):
    assert trick in names(text)


@pytest.mark.parametrize(
    "text",
    [
        "Are you coming to badminton tonight? We need one more player.",
        "Your table for 4 is confirmed for Saturday, 7:30pm.",
        "Never share your OTP or PIN with anyone.",
        "Your code is 4821. Please don't tell this code to anyone.",
        "Last time we met was in March, wasn't it?",
        "We will never ask you to send money or bank details.",
        "Check out https://www.youtube.com/watch?v=abc",
        "Adik dah makan ke belum? Ayah beli nasi ayam ni.",
        "Jangan kongsi kata laluan anda dengan sesiapa.",
        "Temu duga anda pada 14 Mei. Tiada bayaran dikenakan.",
    ],
)
def test_safe_message_has_no_tricks(text):
    assert find_tricks(text) == []


def test_mixed_english_and_malay():
    text = "Hi dear, akaun anda telah digantung. Please send me your OTP segera!"
    assert {"fear", "request", "urgency"} <= names(text)


def test_repeated_phrase_is_marked_every_time():
    assert phrases("Urgent! Call me. URGENT!", "urgency") == ["Urgent", "URGENT"]


def test_positions_survive_emojis_and_fancy_letters():
    text = "👨‍👩‍👧 Hi!  🎉 Please send me your Ｏ\u200bＴＰ now 🙏🏽"
    assert phrases(text, "request") == ["send me your Ｏ\u200bＴＰ"]


@pytest.mark.parametrize(
    "text",
    ["  plain  ", "👨‍👩‍👧 ½ ① ﬁ", "cafe\u0301 \u200bO\u200bTP\r\n", "ＦＲＥＥ\tＲＭ５００", "", " \n "],
)
def test_position_map_cleans_text_like_the_analyzer(text):
    clean, places = tidy_with_positions(text)
    assert clean == tidy(text)
    assert len(places) == len(clean)


def test_overlapping_tricks_show_both_names():
    text = "Pay now please"
    parts = split_into_parts(text, [Trick("request", 0, 7), Trick("urgency", 4, 14)])
    assert parts == [
        ("Pay ", ["request"]),
        ("now", ["urgency", "request"]),
        (" please", ["urgency"]),
    ]


def test_same_trick_is_not_marked_twice():
    tricks = find_tricks("Click this link: www.bad-site.top and pay the registration fee first")
    for name in TRICKS:
        same = [t for t in tricks if t.name == name]
        assert all(a.end <= b.start for a, b in zip(same, same[1:]))


@pytest.mark.parametrize(
    "text",
    [
        "<script>alert(1)</script> URGENT! Send me your OTP",
        "<b>You have won</b> RM500 & <img src=x onerror=alert(1)>",
        "Tahniah! 🎉 Klik www.bad.top <i>segera</i>",
    ],
)
def test_parts_always_rebuild_the_original_text(text):
    parts = split_into_parts(text, find_tricks(text))
    assert "".join(part for part, _ in parts) == text
    assert any(tricks for _, tricks in parts)


def test_every_trick_has_text_in_both_languages():
    for language in ("en", "ms"):
        assert list(TRICK_TEXT[language]) == TRICKS
        for text in TRICK_TEXT[language].values():
            assert all(text[key] for key in ("name", "why", "do"))


def test_rule_names_are_real():
    links = {"fake_brand_link", "suspicious_link", "unknown_link"}
    assert set(TRICK_OF_RULE) <= set(RULES) | links


@pytest.fixture(scope="module")
def word_model():
    return joblib.load(MODEL_FILE)["model"].words


def test_ai_word_shares_add_up_to_the_word_model_score(word_model):
    text = "Your account is blocked, verify your details now"
    vectorizer, classifier = word_model
    values = vectorizer.transform([text]).toarray()[0]
    raised = [word["share"] for word in find_ai_words(text, word_model, limit=1000)]
    total = float(np.dot(values, classifier.coef_[0]))
    score = float(word_model.decision_function([text])[0]) - float(classifier.intercept_[0])
    assert total == pytest.approx(score)
    assert sum(raised) >= total - 0.001  # words that lowered the score are left out


def test_ai_words_do_not_come_from_the_rules(word_model):
    words = find_ai_words("zxqv blorf wuggle", word_model)
    assert words == []


def test_ai_words_describe_links_and_money(word_model):
    kinds = {w["kind"] for w in find_ai_words("Pay RM500 at www.bad.top", word_model, limit=50)}
    assert kinds & {"link", "money"}


def test_company_name_alone_is_not_a_trick():
    assert "authority" not in names("Amazon: your order has been delivered. Thank you!")
    assert "authority" in names("Amazon: your account is locked, update your details at www.bad.top")


def test_login_alert_needs_a_link_or_a_request():
    alert = "You logged in from a new device. If this wasn't you, call the number on your card."
    assert "fear" not in names(alert)
    assert "fear" in names(alert + " www.bad.top/check")


def test_malay_company_name_alone_is_not_a_trick():
    assert "authority" not in names("Pos Malaysia: parcel anda telah dihantar. Terima kasih!")
    assert "authority" in names("Pos Malaysia: parcel anda ditahan, bayar RM5 di www.bad.top")
