"""Turn a message into 384 numbers that describe its meaning.

We use a small language model that already knows many languages, including English and
Malay. Messages with a similar meaning get similar numbers, even with different words.
The model runs on this computer. Messages are never sent anywhere.
"""

import html
import re
from functools import lru_cache

import numpy as np

# One exact version, so every computer gets the same numbers.
MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_VERSION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
MAX_TOKENS = 128
BATCH_SIZE = 32

LINK = re.compile(
    r"<URL>\S*|(?:https?://|www\.)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}/\S*"
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|my|net|org|co|ly|me|xyz|top|click|vip|shop|online|"
    r"site|info|cc|icu|uk|in|id|au|us|io|app|link|example)\b",
    re.I,
)


def hide_details(text: str) -> str:
    """Replace links, phone numbers and long numbers with plain words.

    Some datasets hid these details and others did not. Making them all look the same
    stops the model from learning which dataset a message came from.
    """
    text = html.unescape(text).replace("\ufffd", " ")
    text = re.sub(r"<(?:#|decimal|time)>", "5", text)  # how UCI hides numbers
    text = re.sub(r"<EMAIL_ADDRESS>|\[email\]|\S+@\S+\.\S+", " email address ", text)
    text = LINK.sub(" link ", text)
    text = re.sub(r"<PHONE_NUMBER>|\[phone\]|\bphonenumber\b", " phone number ", text)
    text = re.sub(r"(?<!\d)\+?\d(?:[\s-]?\d){8,}(?!\d)", " phone number ", text)
    text = re.sub(r"<(?:NUMBER|IBAN_CODE)>|\[(?:account|ic)\]|\d{5,}", " 12345 ", text)
    text = re.sub(r"\[(?:name|surname|company|channel)\]|<[a-z_]+>", " ", text, flags=re.I)
    return " ".join(text.split())


@lru_cache(maxsize=1)
def load_language_model():
    """Load the model. The first time, this downloads about 490 MB."""
    import onnxruntime
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    def fetch(name: str) -> str:
        try:  # use the saved copy without going online
            return hf_hub_download(MODEL_NAME, name, revision=MODEL_VERSION, local_files_only=True)
        except FileNotFoundError:
            return hf_hub_download(MODEL_NAME, name, revision=MODEL_VERSION)

    tokenizer = Tokenizer.from_file(fetch("onnx/tokenizer.json"))
    tokenizer.enable_truncation(MAX_TOKENS)
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    session = onnxruntime.InferenceSession(
        fetch("onnx/model.onnx"), providers=["CPUExecutionProvider"]
    )
    return tokenizer, session


def embed(texts) -> np.ndarray:
    """Return one row of 384 numbers for each message."""
    tokenizer, session = load_language_model()
    # This model expects every text to begin with "query: ".
    texts = ["query: " + hide_details(text) for text in texts]
    result = np.zeros((len(texts), 384), dtype=np.float32)
    order = np.argsort([len(text) for text in texts])  # similar lengths together is faster
    for start in range(0, len(order), BATCH_SIZE):
        rows = order[start : start + BATCH_SIZE]
        encoded = tokenizer.encode_batch([texts[i] for i in rows])
        ids = np.array([e.ids for e in encoded], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        inputs = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        names = {i.name for i in session.get_inputs()}
        output = session.run(None, {k: v for k, v in inputs.items() if k in names})[0]
        # Average over the real words, then scale every row to length 1.
        mean = (output * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        result[rows] = mean / np.linalg.norm(mean, axis=1, keepdims=True)
    return result
