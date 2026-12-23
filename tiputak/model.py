"""The scam model: small models that look at a message in different ways.

- "words" counts telling words and word pairs. It is strong on common scam phrases.
- "letters" counts short runs of letters, so "acount" still looks like "account".
- "meaning" uses the 384 meaning numbers from embeddings.py. It copes better with new
  wording, and with Malay, because similar meanings get similar numbers.

Meaning is half of the final score. Words and letters share the other half. They are combined
because each one covers mistakes the others make.
"""

import hashlib

import numpy as np
from joblib import Parallel, delayed
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline, make_pipeline

from tiputak.baseline import build_model, clean_text
from tiputak.data import ROOT
from tiputak.embeddings import embed, hide_details
from tiputak.rules import drop_known_links
from tiputak.undo_disguises import undo_disguises

MODEL_FILE = ROOT / "models" / "scam_model.joblib"
CACHE_FILE = ROOT / "data" / "processed" / "embeddings.npz"
COPIES = 5
SCALE = 20  # the meaning numbers are tiny, and this kind of model learns better from bigger ones


def build_letter_model() -> Pipeline:
    """Counts short runs of letters instead of whole words, so "acount" still looks like "account"."""
    return make_pipeline(
        TfidfVectorizer(
            preprocessor=clean_text,
            analyzer="char_wb",
            ngram_range=(2, 5),
            min_df=5,
            max_features=100_000,
            sublinear_tf=True,
            dtype=np.float32,
        ),
        LogisticRegression(class_weight="balanced", alpha=0.02, max_iter=2000),
    )


class ScamModel:
    letters = None  # models saved before this was added have no letter model

    def __init__(self, use_letters: bool = False):
        if use_letters:
            self.letters = build_letter_model()
        self.words = build_model()
        # Each copy starts from different random numbers. Averaging them gives steadier scores.
        self.meaning = [
            MLPClassifier((128,), alpha=1e-3, early_stopping=True, max_iter=60, random_state=seed)
            for seed in range(COPIES)
        ]

    def fit(self, texts, is_scam, embeddings) -> "ScamModel":
        self.words.fit(texts, is_scam)
        if self.letters is not None:
            self.letters.fit(texts, is_scam)
        self.meaning = Parallel(n_jobs=COPIES)(
            delayed(copy.fit)(embeddings * SCALE, is_scam) for copy in self.meaning
        )
        return self

    def scores(self, texts, embeddings=None) -> np.ndarray:
        """Return a score from 0 to 1 for each message. Higher is more like a scam."""
        texts = [drop_known_links(text) for text in texts]
        embeddings = embed(texts) if embeddings is None else embeddings
        words = self.words.predict_proba(texts)[:, 1]
        if self.letters is not None:  # words and letters share one half of the score
            words = (words + self.letters.predict_proba(texts)[:, 1]) / 2
        meaning = np.mean(
            [copy.predict_proba(embeddings * SCALE)[:, 1] for copy in self.meaning], axis=0
        )
        return (words + meaning) / 2

    @property
    def known_words(self) -> dict:
        return self.words[0].vocabulary_


def read_message(saved: dict, text: str) -> str:
    """The text as this saved model should read it. Older saved models have no dictionary."""
    dictionary = saved.get("dictionary")
    return undo_disguises(text, dictionary)[0] if dictionary else text


def make_dictionary(texts) -> frozenset:
    """Single words seen at least twice. undo_disguises() only ever changes text into these."""
    vocabulary = build_model()[0].fit(texts).vocabulary_
    return frozenset(word for word in vocabulary if " " not in word)


def embed_dataset(texts) -> np.ndarray:
    """Like embed(), but remembers the results, because 34,000 messages take 15 minutes.

    Only used for the training data. A user's message is never saved.
    """
    texts = [drop_known_links(text) for text in texts]
    keys = [hashlib.sha256(hide_details(text).encode()).hexdigest() for text in texts]
    saved = {}
    if CACHE_FILE.exists():
        with np.load(CACHE_FILE) as file:
            saved = dict(zip(file["keys"].tolist(), file["vectors"]))
    new = {key: text for key, text in zip(keys, texts) if key not in saved}
    if new:
        saved.update(zip(new, embed(list(new.values()))))
        np.savez(CACHE_FILE, keys=np.array(list(saved)), vectors=np.array(list(saved.values())))
    return np.array([saved[key] for key in keys])
