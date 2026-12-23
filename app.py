"""TipuTak? website. Start it with: streamlit run app.py"""

import html

import streamlit as st

from tiputak.analyzer import MAX_CHARACTERS, analyze, get_ready
from tiputak.messages import DISCLAIMER, LEVELS, next_steps
from tiputak.ocr import read_screenshot
from tiputak.xray_text import XRAY_WORDS
from tiputak.xray_view import ai_words_html, make_style, warning_signs_html

PAGE = {
    "English": {
        "code": "en",
        "practise": "Practise spotting scams",
        "intro": "Got a suspicious message? Paste it here to check for signs of a scam.",
        "label": "Message",
        "check": "Check message",
        "checking": "Checking...",
        "loading": "Getting ready... The very first time, this downloads about 490 MB.",
        "examples": "Try a made-up example",
        "upload": "Use a screenshot instead",
        "upload_label": "PNG, JPG or WebP, up to 5 MB",
        "read": "Read text from screenshot",
        "read_done": "Check that the text below is right, then press the button.",
        "no_text": "We could not find any text in that image.",
        "bad_image": "We could not read that image. Try a PNG, JPG or WebP under 5 MB.",
        "empty": "Paste a message first.",
        "next": "What to do next",
        "privacy": "We do not save your message. Links are never opened.",
    },
    "Bahasa Melayu": {
        "code": "ms",
        "practise": "Berlatih mengesan scam",
        "intro": "Dapat mesej yang mencurigakan? Tampal di sini untuk menyemak tanda-tanda scam.",
        "label": "Mesej",
        "check": "Semak mesej",
        "checking": "Sedang menyemak...",
        "loading": "Sedang bersedia... Kali pertama, ini memuat turun kira-kira 490 MB.",
        "examples": "Cuba contoh rekaan",
        "upload": "Guna tangkapan skrin",
        "upload_label": "PNG, JPG atau WebP, sehingga 5 MB",
        "read": "Baca teks daripada tangkapan skrin",
        "read_done": "Pastikan teks di bawah betul, kemudian tekan butang semak.",
        "no_text": "Kami tidak menemui teks dalam imej itu.",
        "bad_image": "Kami tidak dapat membaca imej itu. Cuba PNG, JPG atau WebP bawah 5 MB.",
        "empty": "Tampal mesej dahulu.",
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
</style>
"""


def use_example(name: str) -> None:
    st.session_state.message = EXAMPLES[name]
    st.session_state.pop("result", None)


def show_xray(result: dict, language: str) -> None:
    """Show the rule matches and the AI's words as two separate answers."""
    xray, words = result["xray"], XRAY_WORDS[language]

    st.subheader(words["signs"])
    if xray["tricks"]:
        st.caption(words["signs_note"])
        st.html(warning_signs_html(xray, language))
    else:
        flagged = result["level"] in ("medium", "high")
        st.write(words["none_flagged" if flagged else "none"])

    st.subheader(words["ai"])
    if xray["ai_words"]:
        st.html(ai_words_html(xray, language))
        st.caption(words["ai_note"])
    else:
        st.write(words["ai_none"])


def show_result(result: dict, words: dict) -> None:
    """Show everything in the language chosen on the page, whatever language the message is in."""
    level, language = result["level"], words["code"]
    background, colour = COLOURS[level]
    st.html(
        f'<div class="risk" role="status" style="background:{background};color:{colour}">'
        f"{html.escape(LEVELS[language][level])}</div>"
    )
    st.caption(DISCLAIMER[language])
    show_xray(result, language)
    st.subheader(words["next"])
    steps = next_steps(level, language)
    st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1)))


st.set_page_config(page_title="TipuTak?", page_icon="🔎")
st.html(STYLE + make_style())
language = st.radio("Language / Bahasa", list(PAGE), horizontal=True)
words = PAGE[language]

st.title("TipuTak?")
st.write(words["intro"])
st.page_link("pages/1_Scam_Simulator.py", label=words["practise"], icon="🎭")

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
