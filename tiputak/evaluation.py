"""Metrics and risk cut-offs. In this file, 1 = scam and 0 = not scam."""

import numpy as np
from sklearn.metrics import confusion_matrix


def calculate_metrics(is_scam, flagged) -> dict:
    tn, fp, fn, tp = confusion_matrix(is_scam, flagged, labels=[0, 1]).ravel().tolist()
    return {
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0,
        "false_alarm_rate": fp / (fp + tn) if fp + tn else 0.0,
        "accuracy": (tp + tn) / (tp + tn + fp + fn),
        "caught_scams": tp,
        "missed_scams": fn,
        "false_alarms": fp,
        "correctly_not_flagged": tn,
    }


def choose_cutoffs(
    is_scam, scores, medium_recall=0.90, high_precision=0.90, low_recall=0.98
) -> dict:
    """Choose the scores at which each level begins.

    Medium: the highest cut-off that still catches 90% of scams.
    High: the lowest cut-off, at or above Medium, where 90% of flagged messages are scams.
    Low: only 2% of scams score below this. Between Low and Medium we say "Not sure".
    """
    possible = np.unique(scores)
    results = [(c, calculate_metrics(is_scam, scores >= c)) for c in possible]

    medium = max(c for c, m in results if m["recall"] >= medium_recall)
    precise = [c for c, m in results if c >= medium and m["precision"] >= high_precision]
    if not precise:
        raise ValueError("No cut-off is precise enough to be called High risk")
    low = max(c for c, m in results if m["recall"] >= low_recall)
    return {"low": float(low), "medium": float(medium), "high": float(min(precise))}


def print_metrics(title: str, metrics: dict) -> None:
    print(f"\n{title}")
    for name in ["precision", "recall", "f1", "false_alarm_rate"]:
        print(f"  {name:<17} {metrics[name]:.1%}")
    print("                     flagged   not flagged")
    print(f"  really a scam      {metrics['caught_scams']:>7}   {metrics['missed_scams']:>11}")
    print(f"  not a scam         {metrics['false_alarms']:>7}   {metrics['correctly_not_flagged']:>11}")


def likely_range(count: int, total: int) -> list[float]:
    """The range the true rate is probably in (95% Wilson interval). Small tests give wide ones."""
    if not total:
        return [0.0, 1.0]
    z, rate = 1.96, count / total
    middle = rate + z**2 / (2 * total)
    spread = z * np.sqrt(rate * (1 - rate) / total + z**2 / (4 * total**2))
    size = 1 + z**2 / total
    return [max(0.0, float((middle - spread) / size)), min(1.0, float((middle + spread) / size))]
