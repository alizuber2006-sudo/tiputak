"""TipuTak? website. Start it with: streamlit run app.py"""

import html

import streamlit as st

from tiputak.analyzer import MAX_CHARACTERS, analyze, get_ready
from tiputak.ocr import read_screenshot

PAGE = {
    "English": {
        "intro": "Got a suspicious message? Paste it here to check for signs of a scam.",
        "label": "Message",
        "check": "Check message",
        "checking": "Checking...",
        "loading": "Getting ready... The very first time, this downloads about 490 MB.",
        "examples": "Try an example",
        "upload": "Use a screenshot instead",
        "upload_label": "PNG, JPG or WebP, up to 5 MB",
        "read": "Read text from screenshot",
        "read_done": "Check that the text below is right, then press the button.",
        "no_text": "We could not find any text in that image.",
        "bad_image": "We could not read that image. Try a PNG, JPG or WebP under 5 MB.",
        "empty": "Paste a message first.",
        "why": "Warning signs",
        "marked": "Your message, with the warning signs marked",
        "next": "What to do next",
        "privacy": "We do not save your message. Links are never opened.",
    },
    "Bahasa Melayu": {
        "intro": "Dapat mesej yang mencurigakan? Tampal di sini untuk menyemak tanda-tanda scam.",
        "label": "Mesej",
        "check": "Semak mesej",
        "checking": "Sedang menyemak...",
        "loading": "Sedang bersedia... Kali pertama, ini memuat turun kira-kira 490 MB.",
        "examples": "Cuba contoh",
        "upload": "Guna tangkapan skrin",
        "upload_label": "PNG, JPG atau WebP, sehingga 5 MB",
        "read": "Baca teks daripada tangkapan skrin",
        "read_done": "Pastikan teks di bawah betul, kemudian tekan butang semak.",
        "no_text": "Kami tidak menemui teks dalam imej itu.",
        "bad_image": "Kami tidak dapat membaca imej itu. Cuba PNG, JPG atau WebP bawah 5 MB.",
        "empty": "Tampal mesej dahulu.",
        "why": "Tanda amaran",
        "marked": "Mesej anda, dengan tanda amaran yang ditandakan",
        "next": "Apa yang perlu dibuat",
        "privacy": "Kami tidak menyimpan mesej anda. Pautan tidak akan dibuka.",
    },
}

# Written for this page to show how it works. They are never used as training data.
EXAMPLES = {
    "Parcel": "Pos Malaysia: Your parcel is on hold. Pay the RM2.50 customs fee within 24 hours: http://posmalaysia-redelivery.example.top",
    "Kerja": "Tahniah! Anda terpilih untuk kerja sambilan dari rumah. Tugas mudah sahaja, gaji sehari RM300. Sila buat bayaran pendaftaran RM50 hari ini juga.",
    "Normal": "Hi, are we still meeting for lunch tomorrow? I can pick you up at 12.",
}

COLOURS = {
    "high": ("#fdecea", "#a3211b"),
    "medium": ("#fff4dc", "#7a4a00"),
    "low": ("#e8f3ec", "#1e6038"),
    "not_sure": ("#eceff1", "#3f4d54"),
}

STYLE = """
<style>
.block-container {max-width: 42rem; padding-top: 2.5rem;}
.stButton button {min-height: 2.75rem;}
.risk {padding: 1rem 1.25rem; border-radius: .5rem; font-size: 1.6rem; font-weight: 700;}
.message {white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.7;}
.message mark {background: #ffe08a; color: inherit; padding: .1rem .15rem; border-radius: .2rem;}
</style>
"""


def highlighted_html(text: str, spans: list[list[int]]) -> str:
    """Mark the warning signs. Escaping stops a message from running code on the page."""
    parts, position = [], 0
    for start, end in spans:
        parts.append(html.escape(text[position:start]))
        parts.append(f"<mark>{html.escape(text[start:end])}</mark>")
        position = end
    parts.append(html.escape(text[position:]))
    return f'<div class="message">{"".join(parts)}</div>'


def use_example(name: str) -> None:
    st.session_state.message = EXAMPLES[name]
    st.session_state.pop("result", None)


def show_result(result: dict, words: dict) -> None:
    background, colour = COLOURS[result["level"]]
    st.html(
        f'<div class="risk" role="status" style="background:{background};color:{colour}">'
        f"{html.escape(result['level_text'])}</div>"
    )
    st.caption(result["disclaimer"])
    if result["reasons"]:
        st.subheader(words["why"])
        st.markdown("\n".join(f"- {reason}" for reason in result["reasons"]))
    if result["highlights"]:
        st.subheader(words["marked"])
        st.html(highlighted_html(result["text"], result["highlights"]))
    st.subheader(words["next"])
    st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(result["next_steps"], 1)))


st.set_page_config(page_title="TipuTak?", page_icon="🔎")
st.html(STYLE)
language = st.radio("Language / Bahasa", list(PAGE), horizontal=True)
words = PAGE[language]

st.title("TipuTak?")
st.write(words["intro"])

st.caption(words["examples"])
for column, name in zip(st.columns(len(EXAMPLES)), EXAMPLES):
    column.button(name, on_click=use_example, args=[name], width="stretch")

with st.expander(words["upload"]):
    upload = st.file_uploader(words["upload_label"], type=["png", "jpg", "jpeg", "webp"])
    if upload and st.button(words["read"]):
        try:
            found = read_screenshot(upload.getvalue())
        except ValueError:
            st.error(words["bad_image"])
        else:
            if found:
                st.session_state.message = found[:MAX_CHARACTERS]
                st.session_state.pop("result", None)
                st.success(words["read_done"])
            else:
                st.warning(words["no_text"])

message = st.text_area(words["label"], key="message", height=160, max_chars=MAX_CHARACTERS)
if st.button(words["check"], type="primary", width="stretch"):
    try:
        with st.spinner(words["checking"]):
            st.session_state.result = analyze(message)
    except ValueError:
        st.session_state.pop("result", None)
        st.warning(words["empty"])

if "result" in st.session_state:
    show_result(st.session_state.result, words)
st.caption(words["privacy"])

# Load the models while the user is still reading the page, so the first check is quick.
with st.spinner(words["loading"]):
    get_ready()
