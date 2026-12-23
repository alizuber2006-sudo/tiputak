"""Measure how well a model handles disguised messages.

The locked group is protected twice: its fingerprint is saved before any measuring, and only
final_disguise_test.py may score it.
"""

import hashlib
import json

import joblib
import numpy as np
import pandas as pd

from tiputak.data import ROOT
from tiputak.disguise_split import FOLDER
from tiputak.disguises import make_set
from tiputak.evaluation import likely_range
from tiputak.save_baseline import BASELINE_MODEL, score_messages

LOCK_FILE = FOLDER / "locked_fingerprint.json"
REPORT_FILE = ROOT / "reports" / "disguises_baseline.json"


def fingerprint(messages: pd.DataFrame) -> str:
    return hashlib.sha256("\n".join(messages["text"]).encode()).hexdigest()


def lock() -> None:
    """Save the locked group's fingerprint once. Later, check that it is still the same."""
    messages = make_set("locked")
    now = {"messages": len(messages), "sha256": fingerprint(messages)}
    if not LOCK_FILE.exists():
        LOCK_FILE.write_text(json.dumps(now, indent=2) + "\n")
        print("Locked the final group:", now["sha256"][:16])
    elif json.loads(LOCK_FILE.read_text()) != now:
        raise SystemExit("The locked group has changed. The final test would not be fair.")


def summarise_disguises(messages: pd.DataFrame, levels) -> list[dict]:
    """For each disguise: how many were flagged, next to the same messages without a disguise."""
    messages = messages.assign(flagged=np.isin(levels, ["medium", "high"]), low=levels == "low")
    plain = messages[messages["kind"] == "plain"].set_index("message_id")["flagged"]
    rows = []
    for (label, kind, style), part in messages.groupby(["label", "kind", "style"], sort=False):
        flagged = int(part["flagged"].sum())
        rows.append({
            "label": label, "kind": kind, "style": style, "messages": len(part),
            "flagged": flagged, "rate": flagged / len(part),
            "likely_range": likely_range(flagged, len(part)),
            "same_messages_plain": int(plain.loc[part["message_id"]].sum()),
            "called_low": int(part["low"].sum()),
        })
    return rows


def print_disguises(rows: list[dict]) -> None:
    print(f"{'label':<6}{'disguise':<13}{'style':<6}{'flagged':>12}{'rate':>7}  {'likely range':<14}{'plain':>6}{'Low':>5}")
    for r in rows:
        low, high = r["likely_range"]
        print(f"{r['label']:<6}{r['kind']:<13}{r['style']:<6}{r['flagged']:>6}/{r['messages']:<5}{r['rate']:>7.1%}"
              f"  {low:.0%} to {high:<8.0%}{r['same_messages_plain']:>6}{r['called_low']:>5}")


def main() -> None:
    lock()
    messages = make_set("improve")
    levels = score_messages(messages, joblib.load(BASELINE_MODEL))["level"].to_numpy()
    rows = summarise_disguises(messages, levels)
    REPORT_FILE.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print_disguises(rows)


if __name__ == "__main__":
    main()
