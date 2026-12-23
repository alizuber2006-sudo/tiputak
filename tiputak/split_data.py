"""Remove repeats, group near-identical messages, and split the data once."""

import re

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold

from tiputak.data import DATASET_FILE, SPLIT_FILE

SIMILARITY_CUTOFF = 0.6  # 1 = same wording, 0 = nothing in common
SEED = 42


def hide_numbers(text: str) -> str:
    """Treat every number alike, so a changed phone number is not a new message."""
    return re.sub(r"\d+", "0", text.lower())


def make_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(preprocessor=hide_numbers, analyzer="char_wb", ngram_range=(3, 5))


def similarity_to(texts: pd.Series, reference: pd.Series) -> np.ndarray:
    """For each text, how similar is its closest match in the reference messages?"""
    vectorizer = make_vectorizer().fit(pd.concat([texts, reference]))
    rows, columns = vectorizer.transform(texts), vectorizer.transform(reference).T.tocsr()
    # Compare 1,000 messages at a time, so a big dataset does not fill the memory.
    parts = [
        (rows[start : start + 1000] @ columns).max(axis=1).toarray().ravel()
        for start in range(0, rows.shape[0], 1000)
    ]
    return np.concatenate(parts) if parts else np.array([])


def group_similar_messages(texts: pd.Series, cutoff: float = SIMILARITY_CUTOFF) -> np.ndarray:
    """Give near-identical messages the same group number.

    Messages are compared by the short runs of letters they share. If A is like B
    and B is like C, all three join one group.
    """
    vectors = make_vectorizer().fit_transform(texts)
    similarity = vectors @ vectors.T
    _, groups = connected_components(similarity >= cutoff, directed=False)
    return groups


def split_messages(messages: pd.DataFrame) -> pd.DataFrame:
    """Split about 60/20/20, keeping groups whole and label shares similar."""
    result = messages[["message_id"]].copy()
    result["group"] = group_similar_messages(messages["text"])
    result["split"] = "train"

    # Cut the data into five parts: one for test, one for validation, three to train.
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    parts = [rows for _, rows in folds.split(messages, messages["label"], result["group"])]
    split_column = result.columns.get_loc("split")
    result.iloc[parts[0], split_column] = "test"
    result.iloc[parts[1], split_column] = "validation"
    return result


def main() -> None:
    if SPLIT_FILE.exists():
        raise SystemExit(
            f"{SPLIT_FILE.name} already exists. Keeping it, so the test set never changes."
        )
    dataset = pd.read_csv(DATASET_FILE, keep_default_na=False)
    unique = dataset.drop_duplicates("message_id").reset_index(drop=True)
    splits = split_messages(unique)
    splits.to_csv(SPLIT_FILE, index=False)

    sizes = splits["group"].value_counts()
    print(f"Removed {len(dataset) - len(unique)} exact repeats, leaving {len(unique)}.")
    print(f"{sizes[sizes > 1].sum()} messages have a near-identical partner.")
    print(f"The biggest group has {sizes.max()} messages.\n")
    print(pd.crosstab(splits["split"], unique["label"], margins=True).to_string())


if __name__ == "__main__":
    main()
