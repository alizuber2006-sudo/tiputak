"""The baseline model: TF-IDF features + logistic regression."""

import html
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline

from tiputak.data import ROOT

MODEL_FILE = ROOT / "models" / "baseline.joblib"


def clean_text(text: str) -> str:
    """Replace exact links, amounts and numbers with general words.

    The model should learn "there is a phone number", not memorise one number.
    Links are only matched as text. They are never opened.
    """
    text = html.unescape(text).lower()  # turns "&amp;" back into "&"
    # UCI hid numbers in many normal messages as "<#>". Left alone, that mark
    # would be an accidental "not a scam" clue.
    text = re.sub(r"<(?:#|decimal|time)>", " 0 ", text)
    # Our Malaysian data uses marks such as "[phone]" for removed details.
    text = re.sub(r"\[(?:phone|account|ic)\]", " 00000 ", text)
    text = re.sub(r"\[(?:name|surname|email|company|channel)\]", " ", text)
    text = re.sub(r"(?:https?://|www\.)\S+", " linktoken ", text)
    text = re.sub(r"(?:£|\$|\brm)\s*\d[\d,.]*", " moneytoken ", text)
    text = re.sub(r"\d{5,}", " longnumbertoken ", text)
    text = re.sub(r"\d+", " numbertoken ", text)
    return text


def build_model() -> Pipeline:
    return make_pipeline(
        TfidfVectorizer(
            preprocessor=clean_text,
            ngram_range=(1, 2),  # single words and pairs, such as "you won"
            min_df=2,  # ignore anything seen in only one message
            sublinear_tf=True,  # repeating a word ten times is not ten times the evidence
        ),
        # A small alpha lets the model rely more on telling words (chosen on validation).
        # Scams are rare here, so "balanced" makes each missed scam count for more.
        LogisticRegression(class_weight="balanced", alpha=0.02, max_iter=2000),
    )
