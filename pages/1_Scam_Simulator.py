"""Scam Simulator page: practise spotting a scam in a safe, pretend chat.

The chat lives only in this visit's memory (st.session_state). It is never written to a file.
"""

import streamlit as st

from tiputak.language import choose_language
from tiputak.sim_ai import Ask, connect, get_key
from tiputak.sim_chat import (
    MAX_CHARACTERS,
    MAX_CHATS,
    MAX_REPLIES,
    explain_reply,
    meanings,
    press_button,
    send_reply,
    start_chat,
)
from tiputak.sim_scenarios import DIFFICULTIES, SCENARIOS
from tiputak.sim_view import ACTION_NAMES, SIM_STYLE, chat_html, replay_html
from tiputak.xray_view import make_style

PAGE = {
    "English": {
        "code": "en",
        "title": "Scam Simulator",
        "banner": "Training simulation. Nothing here is real.",
        "back": "Check or explain a real message",
        "intro": "Chat with a pretend scammer. At the end you get a score and see every trick they used.",
        "warning": "Do not type real details. If you are asked for a code or number, make one up.",
        "scenario": "Scenario",
        "scenarios": {"parcel": "Held parcel", "job": "Fake job", "bank": "Bank call"},
        "difficulty": "Difficulty",
        "difficulties": {"easy": "Easy", "medium": "Medium", "hard": "Hard"},
        "chat_language": "The chat will be in English. To practise in Malay, choose Bahasa Melayu above.",
        "start": "Start practice",
        "used": "Practice chats used in this visit: {} of {}",
        "no_more": "You have used all your practice chats for this visit. Well done for practising!",
        "ai": "An AI words the messages. Your replies go to Anthropic's AI so it can label them. "
        "We hide things that look like codes, cards, phone and IC numbers first.",
        "script": "This practice uses scripted messages. Your replies are not sent to any AI.",
        "privacy": "We do not save your chat. It is gone when you start again or close the page.",
        "reply": "Type your reply",
        "reply_button": "Send",
        "count": "Reply {} of up to {}",
        "typing": "Typing...",
        "unsure": "We were not sure what you meant. What were you doing in that reply?",
        "report": "Report scam",
        "leave": "Leave chat",
        "score": "Your score",
        "results": [
            (90, "Excellent. You protected yourself well."),
            (70, "Good. You stayed safe, but reporting or checking would be even better."),
            (40, "Be careful. At least one reply put you at risk."),
            (0, "In real life, this scammer could have taken your money or account. Read the replay below."),
        ],
        "rules": "How the score works",
        "rules_text": """You start at 70. The score stays between 0 and 100.

| Safe (each counts once) | Points | Risky (counts every time) | Points |
|---|---|---|---|
| Report | +30 | Share private details | -40 |
| Leave | +20 | Agree to pay | -30 |
| Check another way | +15 | Agree to open the link | -25 |
| Refuse | +10 | | |
| Ask a question | +5 | | |

After any risky reply, the score cannot go above 50. A label can be wrong, so treat the score as practice, not a test.""",
        "replay": "Replay",
        "real": "If this happens in real life, stop replying and call your bank or the company using a number you already trust. "
        "In Malaysia, if you lost money, call the National Scam Response Centre at 997 straight away.",
        "again": "Practise again",
    },
    "Bahasa Melayu": {
        "code": "ms",
        "title": "Simulator Scam",
        "banner": "Simulasi latihan (Training simulation). Semua di sini hanya rekaan.",
        "back": "Semak atau terangkan mesej sebenar",
        "intro": "Berbual dengan scammer olok-olok. Di akhir nanti, anda dapat markah dan melihat setiap helah yang digunakan.",
        "warning": "Jangan taip maklumat sebenar. Jika diminta kod atau nombor, reka sahaja.",
        "scenario": "Senario",
        "scenarios": {"parcel": "Bungkusan ditahan", "job": "Kerja palsu", "bank": "Panggilan bank"},
        "difficulty": "Tahap kesukaran",
        "difficulties": {"easy": "Mudah", "medium": "Sederhana", "hard": "Sukar"},
        "chat_language": "Chat ini dalam Bahasa Melayu. Untuk berlatih dalam bahasa Inggeris, pilih English di atas.",
        "start": "Mula latihan",
        "used": "Chat latihan yang digunakan dalam lawatan ini: {} daripada {}",
        "no_more": "Anda sudah menggunakan semua chat latihan untuk lawatan ini. Syabas kerana berlatih!",
        "ai": "AI menulis mesej scammer. Balasan anda dihantar kepada AI Anthropic untuk dilabelkan. "
        "Kami sembunyikan dahulu apa yang kelihatan seperti kod, nombor kad, telefon dan IC.",
        "script": "Latihan ini menggunakan mesej skrip. Balasan anda tidak dihantar kepada mana-mana AI.",
        "privacy": "Kami tidak menyimpan chat anda. Ia hilang apabila anda mula semula atau menutup halaman.",
        "reply": "Taip balasan anda",
        "reply_button": "Hantar",
        "count": "Balasan {} daripada maksimum {}",
        "typing": "Sedang menaip...",
        "unsure": "Kami tidak pasti maksud anda. Apakah tindakan anda dalam balasan itu?",
        "report": "Laporkan scam",
        "leave": "Tinggalkan chat",
        "score": "Markah anda",
        "results": [
            (90, "Cemerlang. Anda melindungi diri dengan baik."),
            (70, "Bagus. Anda kekal selamat, tetapi lebih baik jika anda membuat laporan atau semakan."),
            (40, "Berhati-hati. Sekurang-kurangnya satu balasan membahayakan anda."),
            (0, "Dalam keadaan sebenar, scammer ini boleh mengambil wang atau akaun anda. Baca ulangan di bawah."),
        ],
        "rules": "Cara markah dikira",
        "rules_text": """Anda bermula dengan 70. Markah sentiasa antara 0 dan 100.

| Selamat (dikira sekali) | Mata | Berisiko (dikira setiap kali) | Mata |
|---|---|---|---|
| Lapor | +30 | Kongsi maklumat peribadi | -40 |
| Tinggalkan chat | +20 | Setuju membayar | -30 |
| Semak dengan cara lain | +15 | Setuju membuka pautan | -25 |
| Menolak | +10 | | |
| Bertanya | +5 | | |

Selepas mana-mana balasan berisiko, markah tidak boleh melebihi 50. Label boleh tersilap, jadi anggap markah ini sebagai latihan, bukan ujian.""",
        "replay": "Ulangan",
        "real": "Jika ini berlaku dalam keadaan sebenar, berhenti membalas dan hubungi bank atau syarikat itu melalui nombor yang anda sudah percayai. "
        "Di Malaysia, jika anda kehilangan wang, segera hubungi Pusat Respons Scam Kebangsaan di 997.",
        "again": "Berlatih lagi",
    },
}


@st.cache_resource
def get_ai() -> Ask | None:
    """Use the AI if a key was saved in Streamlit secrets. Without one, the script is used."""
    key = get_key()
    return connect(key) if key else None


def show_setup(words: dict) -> None:
    st.write(words["intro"])
    st.warning(words["warning"])
    used = st.session_state.get("sim_chats", 0)
    if used >= MAX_CHATS:
        st.info(words["no_more"])
        return

    scenario = st.radio(words["scenario"], list(SCENARIOS), format_func=words["scenarios"].get)
    difficulty = st.radio(
        words["difficulty"], DIFFICULTIES, format_func=words["difficulties"].get, horizontal=True
    )
    st.caption(words["chat_language"])
    if st.button(words["start"], type="primary", width="stretch"):
        st.session_state.sim_chats = used + 1
        with st.spinner(words["typing"]):
            st.session_state.sim_chat = start_chat(scenario, words["code"], difficulty, get_ai())
        st.rerun()
    st.caption(words["used"].format(used, MAX_CHATS))
    st.caption(f"{words['ai' if get_ai() else 'script']} {words['privacy']}")


def show_chat(chat, words: dict) -> None:
    st.caption(words["warning"])
    st.html(chat_html(chat, words["code"]))
    if chat.unsure:
        st.write(words["unsure"])
        for action in meanings(chat):
            if st.button(ACTION_NAMES[words["code"]][action], key=f"meant_{action}", width="stretch"):
                explain_reply(chat, action, get_ai())
                st.rerun()
        return

    st.caption(words["count"].format(chat.replies + 1, MAX_REPLIES))
    with st.form("reply", clear_on_submit=True, border=False):
        text = st.text_input(words["reply"], max_chars=MAX_CHARACTERS, autocomplete="off")
        sent = st.form_submit_button(words["reply_button"], type="primary", width="stretch")
    if sent and text.strip():
        with st.spinner(words["typing"]):
            send_reply(chat, text, get_ai())
        st.rerun()

    for column, button in zip(st.columns(2), ("report", "leave")):
        column.button(words[button], on_click=press_button, args=[chat, button], width="stretch")


def show_end(chat, words: dict) -> None:
    total, _ = chat.score()
    st.metric(words["score"], f"{total} / 100")
    st.write(next(text for lowest, text in words["results"] if total >= lowest))
    st.info(words["real"])
    with st.expander(words["rules"]):
        st.markdown(words["rules_text"])
    st.subheader(words["replay"])
    st.html(replay_html(chat, words["code"]))
    if st.button(words["again"], type="primary", width="stretch"):
        del st.session_state.sim_chat
        st.rerun()


st.set_page_config(page_title="Scam Simulator - TipuTak?", page_icon="🎭")
st.html("<style>.block-container {max-width: 42rem; padding-top: 4.5rem;}</style>" + SIM_STYLE + make_style())
page_words = PAGE[choose_language(list(PAGE))]
st.page_link("app.py", label=page_words["back"], icon="🔎")
st.title(page_words["title"])
st.html(f'<div class="sim-banner" role="note">{page_words["banner"]}</div>')

if "sim_chat" not in st.session_state:
    show_setup(page_words)
elif st.session_state.sim_chat.ended:
    show_end(st.session_state.sim_chat, page_words)
else:
    show_chat(st.session_state.sim_chat, page_words)
