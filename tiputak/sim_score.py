"""Work out the practice score. The AI never sees or chooses these numbers."""

START = 70
GOOD = {"report": 30, "leave": 20, "verify": 15, "refuse": 10, "question": 5}  # each counts once
RISKY = {"share_details": -40, "agree_pay": -30, "open_link": -25}  # counts every time
RISKY_LIMIT = 50  # good replies cannot hide a risky one


def score_chat(actions: list[str]) -> tuple[int, list[int]]:
    """Return the score out of 100, and the points for each action in order."""
    points, seen = [], set()
    for action in actions:
        if action in RISKY:
            points.append(RISKY[action])
        else:
            points.append(0 if action in seen else GOOD.get(action, 0))
        seen.add(action)

    highest = RISKY_LIMIT if seen & set(RISKY) else 100
    return max(0, min(highest, START + sum(points))), points
