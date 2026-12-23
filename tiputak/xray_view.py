"""Turn a Scam X-ray result into HTML for the website.

Every piece of the message is escaped, so pasted HTML or scripts are shown as plain text.
No JavaScript is used. Tapping a phrase gives it "focus", and the CSS shows its explanation.
"""

import html

from tiputak.xray import TRICKS, Trick, split_into_parts
from tiputak.xray_text import TRICK_TEXT, XRAY_WORDS

# (background, text and border). Dark text on a pale background is easy to read.
COLOURS = {
    "urgency": ("#ffe3c2", "#7a3e00"),
    "authority": ("#dbe7ff", "#1d3f8f"),
    "fear": ("#ffd9d6", "#8f1d17"),
    "reward": ("#d6f2dc", "#14532d"),
    "request": ("#ecdcff", "#5b2191"),
    "link": ("#cdf0f2", "#0f4c52"),
}


def make_style() -> str:
    rules = [
        ".xray-text {white-space: pre-wrap; overflow-wrap: anywhere; line-height: 2.3;}",
        ".xray-hit {cursor: pointer; padding: .15rem .25rem; border-radius: .25rem;"
        " border-bottom: 3px solid; -webkit-box-decoration-break: clone; box-decoration-break: clone;}",
        ".xray-hit:focus {outline: 3px solid #1d2327; outline-offset: 1px;}",
        ".xray-tag {font-size: .72rem; font-weight: 700; white-space: nowrap; margin-left: .3rem;}",
        ".xray-legend {display: flex; flex-wrap: wrap; gap: .4rem; margin: .75rem 0;}",
        ".xray-chip {font-size: .8rem; font-weight: 600; padding: .15rem .55rem;"
        " border-radius: 1rem; border: 1px solid;}",
        ".xray-card {border-left: 5px solid; border-radius: .4rem; padding: .7rem .9rem;"
        " margin: .6rem 0; color: #1d2327;}",
        ".xray-card p {margin: .25rem 0 0; color: #1d2327;}",
        ".xray-panel {display: none; border: 2px solid #1d2327;}",
        ".xray-hint {font-size: .85rem; opacity: .75; margin: .5rem 0 0;}",
    ]
    for name, (background, colour) in COLOURS.items():
        rules.append(f".xray-{name} {{background: {background}; color: {colour}; border-color: {colour};}}")
        # Show the matching explanation when a phrase with this trick is tapped.
        rules.append(f".xray:has(.xray-on-{name}:focus) .xray-panel-{name} {{display: block;}}")
    return "<style>" + "\n".join(rules) + "</style>"


def make_card(name: str, language: str, extra: str = "", classes: str = "") -> str:
    text, words = TRICK_TEXT[language][name], XRAY_WORDS[language]
    return (
        f'<div class="xray-card xray-{name} {classes}"><strong>{html.escape(text["name"])}</strong>'
        f"{extra}<p>{html.escape(text['why'])}</p>"
        f"<p><b>{html.escape(words['do'])}</b> {html.escape(text['do'])}</p></div>"
    )


def message_html(text: str, tricks: list[Trick], language: str) -> str:
    """The original message, with each trick phrase coloured and labelled."""
    pieces = []
    for part, names in split_into_parts(text, tricks):
        safe = html.escape(part)
        if names:
            label = " + ".join(html.escape(TRICK_TEXT[language][name]["name"]) for name in names)
            on = " ".join(f"xray-on-{name}" for name in names)
            # Shared words use the first trick's colour and show every trick's name.
            safe = (
                f'<mark class="xray-hit xray-{names[0]} {on}" tabindex="0" role="button">{safe}'
                f'<span class="xray-tag">[{label}]</span></mark>'
            )
        pieces.append(safe)
    return f'<div class="xray-text">{"".join(pieces)}</div>'


def legend_html(language: str, names: list[str] = TRICKS) -> str:
    chips = "".join(
        f'<span class="xray-chip xray-{name}">{html.escape(TRICK_TEXT[language][name]["name"])}</span>'
        for name in names
    )
    return f'<div class="xray-legend">{chips}</div>'


def warning_signs_html(xray: dict, language: str) -> str:
    """The message, the legend and one explanation for each trick found."""
    tricks = [Trick(**trick) for trick in xray["tricks"]]
    found = [name for name in TRICKS if any(t.name == name for t in tricks)]
    words = XRAY_WORDS[language]

    panels = "".join(make_card(n, language, classes=f"xray-panel xray-panel-{n}") for n in found)
    cards = []
    for name in found:
        phrases = dict.fromkeys(xray["text"][t.start : t.end] for t in tricks if t.name == name)
        quoted = ", ".join(f"“{html.escape(phrase)}”" for phrase in phrases)
        cards.append(make_card(name, language, extra=f": {quoted}"))
    return (
        f'<div class="xray">{legend_html(language)}{message_html(xray["text"], tricks, language)}'
        f'<p class="xray-hint">{html.escape(words["tap"])}</p>{panels}</div>{"".join(cards)}'
    )


def ai_words_html(xray: dict, language: str) -> str:
    kinds = XRAY_WORDS[language]["kinds"]
    chips = "".join(
        f'<span class="xray-chip">{html.escape(kinds.get(item["kind"], item["word"]))}</span>'
        for item in xray["ai_words"]
    )
    return f'<div class="xray-legend">{chips}</div>'
