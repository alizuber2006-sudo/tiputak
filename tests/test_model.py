import numpy as np
import pandas as pd

from tiputak.embeddings import embed, hide_details
from tiputak.rules import drop_known_links
from tiputak.training_data import REAL_NOTICE_COPIES, cut_gaps, prepare


def test_hidden_and_real_details_look_the_same():
    hidden = hide_details("Call <PHONE_NUMBER> or visit <URL> ref <NUMBER>")
    real = hide_details("Call 0123456789 or visit www.bad.top/a ref 884712")
    assert hidden == real


def test_similar_meanings_are_closer_across_languages():
    english, malay, other = embed(
        ["Your bank account is blocked", "Akaun bank anda disekat", "I love this pasta recipe"]
    )
    assert np.dot(english, malay) > np.dot(english, other)


def test_only_well_known_links_are_dropped():
    text = "See https://www.youtube.com/watch?v=abc and www.bad.top"
    assert drop_known_links(text) == "See  and www.bad.top"


def test_gaps_remove_dates():
    text = cut_gaps("your code expires in 5 minutes on 12 March", np.random.default_rng(0))
    assert text == "your code expires in on"


def test_scam_training_messages_are_not_changed():
    rows = pd.DataFrame(
        {
            "text": ["pay today or else"] * 20 + ["your order arrives today"],
            "label": ["scam"] * 20 + ["legit"],
            "source": ["shield_written"] * 20 + ["shield_real"],
        }
    )
    result = prepare(rows)
    assert set(result.loc[result["label"] == "scam", "text"]) == {"pay today or else"}
    assert (result["source"] == "shield_real").sum() == REAL_NOTICE_COPIES
