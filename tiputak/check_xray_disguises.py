"""Does the X-ray find the same tricks in a disguised message as in the undisguised one?

This compares X-ray with itself, so it shows what a disguise hides. It does not show whether
the tricks were right in the first place. For that, see evaluate_xray.py.
"""

import json

import joblib

from tiputak.data import ROOT
from tiputak.disguises import CODE_KINDS, make_set
from tiputak.model import MODEL_FILE
from tiputak.xray import find_tricks, split_into_parts

REPORT_FILE = ROOT / "reports" / "xray_disguises.json"


def main() -> None:
    dictionary = joblib.load(MODEL_FILE)["dictionary"]
    messages = make_set("locked")
    messages = messages[messages["label"] == "scam"]
    plain = messages[messages["kind"] == "plain"].set_index("message_id")["text"]
    expected = {key: {t.name for t in find_tricks(text, dictionary)} for key, text in plain.items()}

    report = {}
    print(f"{'disguise':<14}{'style':<7}{'tricks':>7}{'found before':>14}{'found now':>11}{'extra now':>11}")
    for (kind, style), rows in messages[messages["kind"].isin(CODE_KINDS)].groupby(["kind", "style"]):
        total = before = now = extra = 0
        for row in rows.itertuples():
            wanted = expected[row.message_id]
            tricks = find_tricks(row.text, dictionary)
            # The highlighted page must always rebuild the exact text that was pasted.
            assert "".join(part for part, _ in split_into_parts(row.text, tricks)) == row.text
            names = {t.name for t in tricks}
            total += len(wanted)
            before += len(wanted & {t.name for t in find_tricks(row.text)})
            now += len(wanted & names)
            extra += len(names - wanted)
        report[f"{kind} {style}"] = {"tricks": total, "found_before": before, "found_now": now, "extra_now": extra}
        print(f"{kind:<14}{style:<7}{total:>7}{before / total:>14.1%}{now / total:>11.1%}{extra:>11}")
    REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
