import json

import joblib
import pandas as pd
import pytest

from tiputak.analyzer import analyze
from tiputak.data import ROOT
from tiputak.disguise_split import SPLIT_FILE
from tiputak.disguise_training import add_disguised_copies, mix_malay
from tiputak.disguises import BY_HAND_FILE, CODE_KINDS, disguise, make_up_details
from tiputak.model import read_message
from tiputak.save_baseline import BASELINE_MODEL
from tiputak.undo_disguises import undo_disguises
from tiputak.xray import find_tricks, split_into_parts


@pytest.fixture(scope="module")
def known():
    return joblib.load(BASELINE_MODEL)["model"].known_words


@pytest.mark.parametrize(
    "text, readable",
    [
        ("Send me your 0TP", "Send me your OTP"),
        ("your acc0unt is l0cked, cl!ck h3re", "your account is locked, click here"),
        ("s e n d y o u r OTP", "send your OTP"),
        ("your p.a.s.s.w.o.r.d please", "your password please"),
        ("your acc*ount is blo_cked", "your account is blocked"),
        ("your аccоunt", "your account"),  # two of these letters are Cyrillic
        ("hantar b@yaran 5egera", "hantar bayaran segera"),
    ],
)
def test_disguises_are_undone(text, readable, known):
    assert undo_disguises(text, known)[0] == readable


@pytest.mark.parametrize(
    "text",
    [
        "RM50 at 10am, 4G, 24/7, T&C and/or 1st",
        "part-time job, I.ll see you x x x",
        "Pay at www.maybank-l0gin.example or mail me at h3llo@bad.example",
        "Jumpa pukul 5pm nanti, bawa RM5",
        "Happy birthday 🎉🎉 see u @ 7",
        "",
    ],
)
def test_normal_writing_is_left_alone(text, known):
    assert undo_disguises(text, known) == (text, list(range(len(text))))


def test_every_letter_remembers_its_place(known):
    text = "🙏 s e n d your 0TP n.o.w"
    clean, places = undo_disguises(text, known)
    assert clean == "🙏 send your OTP now"
    assert len(places) == len(clean)
    assert places == sorted(places)
    start = clean.index("OTP")
    assert text[places[start] : places[start + 2] + 1] == "0TP"


@pytest.mark.parametrize("kind", CODE_KINDS)
def test_disguise_is_repeatable_and_keeps_links_and_amounts(kind):
    text = "Please verify your account and pay RM250 at www.contoh-bank.example today"
    changed = disguise(text, kind)
    assert changed != text
    assert changed == disguise(text, kind)
    assert "RM250" in changed and "www.contoh-bank.example" in changed


def test_real_names_links_and_numbers_are_replaced():
    text = make_up_details("PayPal: verify at https://real-site.com/x or call 0123456789, ref <NUMBER>")
    assert "PayPal" not in text and "real-site" not in text and "0123456789" not in text
    assert "<" not in text


def test_groups_do_not_share_messages():
    split = pd.read_csv(SPLIT_FILE)
    assert not split["message_id"].duplicated().any()
    assert set(split["group"]) == {"improve", "locked"}


def test_hand_written_versions_belong_to_a_chosen_scam_and_use_made_up_links():
    split = pd.read_csv(SPLIT_FILE).set_index("message_id")
    by_hand = pd.read_csv(BY_HAND_FILE)
    assert by_hand["message_id"].isin(split[split["label"] == "scam"].index).all()
    assert not by_hand.duplicated(["message_id", "kind"]).any()
    links = by_hand["text"].str.findall(r"(?:www\.|@)\S+").explode().dropna()
    assert links.str.contains(r"\.example\b").all()


def test_training_copies_treat_scams_and_normal_messages_alike():
    train = pd.DataFrame(
        {
            "text": [f"please verify your account number {i} at <URL>" for i in range(40)],
            "label": ["scam", "legit"] * 20,
        }
    )
    added = add_disguised_copies(train).iloc[len(train) :]
    assert added["label"].value_counts().to_dict() == {"scam": 20, "legit": 20}
    assert added["text"].str.contains("<URL>", regex=False).all()  # the dataset's marks survive
    assert "<NUMBER>" in mix_malay("send the number <NUMBER> now")


def test_locked_group_is_fingerprinted():
    saved = json.loads((ROOT / "data" / "disguises" / "locked_fingerprint.json").read_text())
    assert len(saved["sha256"]) == 64 and saved["messages"] == 2900


@pytest.mark.parametrize(
    "text, trick, phrase",
    [
        ("🙏 Please s e n d me your 0TP now", "request", "s e n d me your 0TP"),
        ("Your acc*ount has been bl0cked", "fear", "acc*ount has been bl0cked"),
        ("Tahniah! Sila h@ntar nombor T.A.C anda", "request", "h@ntar nombor T.A.C"),
    ],
)
def test_xray_highlights_the_disguised_words_in_the_original(text, trick, phrase, known):
    tricks = find_tricks(text, known)
    assert phrase in [text[t.start : t.end] for t in tricks if t.name == trick]
    assert "".join(part for part, _ in split_into_parts(text, tricks)) == text


def test_xray_is_the_same_for_a_message_without_disguises(known):
    text = "Pos Malaysia: Your parcel is on hold. Pay the RM2.50 customs fee within 24 hours"
    assert find_tricks(text, known) == find_tricks(text)


def test_website_reads_and_marks_a_disguised_scam():
    text = "Please s e n d me your 0TP <b>now</b>"
    result = analyze(text)
    assert result["level"] == "high"
    assert result["text"] == text and result["xray"]["text"] == text
    marked = [text[start:end] for start, end in result["highlights"]]
    assert any("0TP" in part for part in marked)
    assert any("0TP" in text[t["start"] : t["end"]] for t in result["xray"]["tricks"])


def test_old_saved_models_read_the_text_unchanged():
    assert read_message({"model": None}, "your 0TP") == "your 0TP"
