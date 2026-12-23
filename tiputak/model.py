"""The scam model: two small models that look at a message in different ways.

- "words" counts telling words and word pairs. It is strong on common scam phrases.
- "meaning" uses the 384 meaning numbers from embeddings.py. It copes better with new
  wording, and with Malay, because similar meanings get similar numbers.

The final score is their average, because each one covers mistakes the other makes.
"""

import hashlib

import numpy as np
from joblib import Parallel, delayed
from sklearn.neural_network import MLPClassifier

from tiputak.baseline import build_model
from tiputak.data import ROOT
from tiputak.embeddings import embed, hide_details
from tiputak.rules import drop_known_links

MODEL_FILE = ROOT / "models" / "scam_model.joblib"
CACHE_FILE = ROOT / "data" / "processed" / "embeddings.npz"
COPIES = 5
SCALE = 20  # the meaning numbers are tiny, and this kind of model learns better from bigger ones


class ScamModel:
    def __init__(self):
        self.words = build_model()
        # Each copy starts from different random numbers. Averaging them gives steadier scores.
        self.meaning = [
            MLPClassifier((128,), alpha=1e-3, early_stopping=True, max_iter=60, random_state=seed)
            for seed in range(COPIES)
        ]

    def fit(self, texts, is_scam, embeddings) -> "ScamModel":
        self.words.fit(texts, is_scam)
        self.meaning = Parallel(n_jobs=COPIES)(
            delayed(copy.fit)(embeddings * SCALE, is_scam) for copy in self.meaning
        )
        return self

    def scores(self, texts, embeddings=None) -> np.ndarray:
        """Return a score from 0 to 1 for each message. Higher is more like a scam."""
        texts = [drop_known_links(text) for text in texts]
        embeddings = embed(texts) if embeddings is None else embeddings
        words = self.words.predict_proba(texts)[:, 1]
        meaning = np.mean(
            [copy.predict_proba(embeddings * SCALE)[:, 1] for copy in self.meaning], axis=0
        )
        return (words + meaning) / 2

    @property
    def known_words(self) -> dict:
        return self.words[0].vocabulary_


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
