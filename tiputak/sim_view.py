"""Turn a practice chat into HTML. All text is escaped, and links are plain text, never clickable."""

import html

from tiputak.sim_chat import Chat
from tiputak.xray_text import TRICK_TEXT

ACTION_NAMES = {
    "en": {
        "report": "Reported it",
        "leave": "Left the chat",
        "verify": "Wanted to check another way",
        "refuse": "Refused",
        "question": "Asked a question",
        "other": "Nothing risky, but no protection either",
        "open_link": "Agreed to open the link",
        "agree_pay": "Agreed to pay",
        "share_details": "Shared private details",
    },
    "ms": {
        "report": "Melaporkannya",
        "leave": "Meninggalkan chat",
        "verify": "Mahu semak dengan cara lain",
        "refuse": "Menolak",
        "question": "Bertanya soalan",
        "other": "Tidak berisiko, tetapi tidak melindungi anda",
        "open_link": "Setuju membuka pautan",
        "agree_pay": "Setuju membayar",
        "share_details": "Berkongsi maklumat peribadi",
    },
}

VIEW_WORDS = {
    "en": {
        "you": "You",
        "pressed": "You pressed the button",
        "tricks": "Trick used:",
        "did": "What you did:",
        "safer": "A safe reply:",
        "why": "Why it works:",
        "points": "points",
        "counted": "already counted",
    },
    "ms": {
        "you": "Anda",
        "pressed": "Anda menekan butang",
        "tricks": "Helah yang digunakan:",
        "did": "Tindakan anda:",
        "safer": "Balasan yang selamat:",
        "why": "Mengapa ia berkesan:",
        "points": "mata",
        "counted": "sudah dikira",
    },
}

SIM_STYLE = """<style>
.sim-banner {position: fixed; top: 0; left: 0; right: 0; z-index: 999999; background: #1d2327;
  color: #fff; font-weight: 700; text-align: center; padding: .6rem 1rem;}
.sim-row {display: flex; margin: .5rem 0;}
.sim-row.me {justify-content: flex-end;}
.sim-bubble {max-width: 85%; padding: .6rem .85rem; border-radius: .9rem; color: #1d2327;
  background: #eceff1; overflow-wrap: anywhere; white-space: pre-wrap;}
.me .sim-bubble {background: #d3ebe9;}
.sim-name {display: block; font-size: .78rem; font-weight: 700; margin-bottom: .1rem;}
.sim-step {border: 1px solid #cfd6d9; border-radius: .5rem; padding: .8rem 1rem; margin: .8rem 0; color: #1d2327;}
.sim-step p {margin: .45rem 0 0;}
.sim-quote {overflow-wrap: anywhere; white-space: pre-wrap;}
.sim-good {color: #1e6038; font-weight: 700;}
.sim-bad {color: #a3211b; font-weight: 700;}
</style>"""


def bubble(name: str, text: str, mine: bool = False) -> str:
    return (
        f'<div class="sim-row{" me" if mine else ""}"><div class="sim-bubble">'
        f'<span class="sim-name">{html.escape(name)}</span>{html.escape(text)}</div></div>'
    )


def chat_html(chat: Chat, language: str) -> str:
    """The chat so far. The page is in `language`; the messages stay in the chat's own language."""
    name = f"{chat.scenario.person} ({chat.scenario.company})"
    rows = []
    for turn in chat.turns:
        rows.append(bubble(name, turn.message))
        if turn.reply:
            rows.append(bubble(VIEW_WORDS[language]["you"], turn.reply, mine=True))
    return f'<div role="log">{"".join(rows)}</div>'


def points_html(action: str, points: int, language: str) -> str:
    words = VIEW_WORDS[language]
    name = html.escape(ACTION_NAMES[language][action])
    if points == 0 and action != "other":
        return f"{name} ({words['counted']})"
    colour = "sim-good" if points > 0 else "sim-bad" if points < 0 else ""
    return f'{name} <span class="{colour}">({f"{points:+d}" if points else 0} {words["points"]})</span>'


def replay_html(chat: Chat, language: str) -> str:
    """Each message with its trick, what the user did, and a safer reply."""
    words, tricks = VIEW_WORDS[language], TRICK_TEXT[language]
    points = chat.score()[1]
    steps = []
    for number, turn in enumerate(chat.turns, 1):
        chips = " ".join(
            f'<span class="xray-chip xray-{name}">{html.escape(tricks[name]["name"])}</span>'
            for name in turn.stage.tricks
        )
        why = " ".join(html.escape(tricks[name]["why"]) for name in turn.stage.tricks)
        parts = [
            f'<div class="sim-quote"><b>{number}.</b> “{html.escape(turn.message)}”</div>',
            f"<p><b>{words['tricks']}</b> {chips}</p>",
            f"<p><b>{words['why']}</b> {why}</p>",
        ]
        if turn.reply:
            parts.append(f'<p class="sim-quote"><b>{words["you"]}:</b> “{html.escape(turn.reply)}”</p>')
            parts.append(f"<p><b>{words['did']}</b> {points_html(turn.action, points[number - 1], language)}</p>")
        elif chat.ended in ("report", "leave"):
            parts.append(f"<p><b>{words['pressed']}:</b> {points_html(chat.ended, points[-1], language)}</p>")
        parts.append(f"<p><b>{words['safer']}</b> “{html.escape(turn.stage.safer[language])}”</p>")
        steps.append(f'<div class="sim-step">{"".join(parts)}</div>')
    return "".join(steps)
