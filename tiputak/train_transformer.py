"""Fine-tune a small multilingual transformer, to compare with the baseline.

It uses the same training messages, the same text cleaning and the same way of
choosing cut-offs as the first version, so that comparison was fair. It uses only the older
messages. The website does not use this model.
"""

import json
import time

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from tiputak.baseline import clean_text
from tiputak.data import ROOT
from tiputak.datasets import load_split
from tiputak.evaluation import calculate_metrics, choose_cutoffs, print_metrics

BASE_MODEL = "distilbert/distilbert-base-multilingual-cased"
MODEL_DIR = ROOT / "models" / "transformer"
REPORT_FILE = ROOT / "reports" / "transformer_validation.json"
EPOCHS = 3
BATCH_SIZE = 16


def encode(tokenizer, texts):
    cleaned = [clean_text(text) for text in texts]
    return tokenizer(cleaned, truncation=True, max_length=128, padding=True, return_tensors="pt")


def predict(model, tokenizer, texts) -> np.ndarray:
    """Return the scam score for each message."""
    model.eval()
    texts, scores = list(texts), []
    with torch.no_grad():
        for start in range(0, len(texts), 64):
            output = model(**encode(tokenizer, texts[start : start + 64])).logits
            scores.append(output.softmax(dim=1)[:, 1])
    return torch.cat(scores).numpy()


def main() -> None:
    torch.manual_seed(42)
    train, validation = (
        load_split(name, older_only=True) for name in ["train", "validation"]
    )
    labels = torch.tensor((train["label"] == "scam").to_numpy(), dtype=torch.long)
    texts = train["text"].tolist()

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(BASE_MODEL, num_labels=2)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-5)
    # Give the rare scam class more weight, as the baseline does.
    weights = len(labels) / (2 * torch.bincount(labels).float())
    loss_function = torch.nn.CrossEntropyLoss(weight=weights)

    started = time.time()
    for epoch in range(EPOCHS):
        model.train()
        for step, rows in enumerate(torch.randperm(len(texts)).split(BATCH_SIZE)):
            batch = encode(tokenizer, [texts[i] for i in rows])
            loss = loss_function(model(**batch).logits, labels[rows])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            if step % 50 == 0:
                print(f"epoch {epoch + 1} step {step} loss {loss.item():.3f}", flush=True)
    minutes = (time.time() - started) / 60

    is_scam = (validation["label"] == "scam").to_numpy()
    scores = predict(model, tokenizer, validation["text"])
    cutoffs = choose_cutoffs(is_scam, scores)
    metrics = calculate_metrics(is_scam, scores >= cutoffs["medium"])
    print_metrics("TRANSFORMER, validation, Medium or High", metrics)

    model.save_pretrained(MODEL_DIR)
    tokenizer.save_pretrained(MODEL_DIR)
    report = {
        "base_model": BASE_MODEL,
        "training_minutes_on_cpu": round(minutes, 1),
        "cutoffs": cutoffs,
        "medium_or_high": metrics,
    }
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
