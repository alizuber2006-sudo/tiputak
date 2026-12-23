"""TipuTak? website. Start it with: streamlit run app.py"""

import html

import streamlit as st

from tiputak.analyzer import MAX_CHARACTERS, analyze, get_ready
from tiputak.language import choose_language
from tiputak.messages import DISCLAIMER, LEVELS, next_steps
from tiputak.ocr import read_screenshot
from tiputak.xray import TRICKS
from tiputak.xray_text import XRAY_WORDS
from tiputak.xray_view import ai_words_html, legend_html, make_style, warning_signs_html

PAGE = {
    "English": {
        "code": "en",
        "intro": "Got a suspicious message? Find out if it looks like a scam, in English or Malay.",
        "views": {
            "check": ("Check", "Is it a scam? Get a risk level and what to do."),
            "explain": ("Explain", "See each trick in the message and how it works."),
            "practise": ("Practise", "Chat with a pretend scammer and get a score."),
        },
        "buttons": {"check": "Check message", "explain": "Explain message"},
        "example_names": {"parcel": "Fake parcel", "job": "Fake job (Malay)", "disguised": "Disguised scam", "normal": "Normal message"},
        "found": "Tricks found:",
        "more": "Explain these tricks",
        "back": "See what to do",
        "label": "Message",
        "checking": "Checking...",
        "loading": "Getting ready... The very first time, this downloads about 490 MB.",
        "examples": "No message? Try a made-up one:",
        "upload": "Use a screenshot instead",
        "upload_label": "PNG, JPG or WebP, up to 5 MB",
        "read": "Read text from screenshot",
        "read_done": "Check that the text above is right, then press the button.",
        "no_text": "We could not find any text in that image.",
        "bad_image": "We could not read that image. Try a PNG, JPG or WebP under 5 MB.",
        "empty": "Paste a message first.",
        "next": "What to do next",
        "privacy": "We do not save your message. Links are never opened.",
    },
    "Bahasa Melayu": {
        "code": "ms",
        "intro": "Dapat mesej yang mencurigakan? Semak sama ada ia kelihatan seperti scam, dalam bahasa Inggeris atau Melayu.",
        "views": {
            "check": ("Semak", "Adakah ini scam? Lihat tahap risiko dan apa yang perlu dibuat."),
            "explain": ("Terangkan", "Lihat setiap helah dalam mesej dan cara ia berfungsi."),
            "practise": ("Berlatih", "Berbual dengan scammer olok-olok dan dapatkan markah."),
        },
        "buttons": {"check": "Semak mesej", "explain": "Terangkan mesej"},
        "example_names": {"parcel": "Bungkusan palsu", "job": "Kerja palsu", "disguised": "Scam yang disamarkan", "normal": "Mesej biasa"},
        "found": "Helah ditemui:",
        "more": "Terangkan helah ini",
        "back": "Lihat apa yang perlu dibuat",
        "label": "Mesej",
        "checking": "Sedang menyemak...",
        "loading": "Sedang bersedia... Kali pertama, ini memuat turun kira-kira 490 MB.",
        "examples": "Tiada mesej? Cuba contoh rekaan:",
        "upload": "Guna tangkapan skrin",
        "upload_label": "PNG, JPG atau WebP, sehingga 5 MB",
        "read": "Baca teks daripada tangkapan skrin",
        "read_done": "Pastikan teks di atas betul, kemudian tekan butang.",
        "no_text": "Kami tidak menemui teks dalam imej itu.",
        "bad_image": "Kami tidak dapat membaca imej itu. Cuba PNG, JPG atau WebP bawah 5 MB.",
        "empty": "Tampal mesej dahulu.",
        "next": "Apa yang perlu dibuat",
        "privacy": "Kami tidak menyimpan mesej anda. Pautan tidak akan dibuka.",
    },
}

# Written for this page to show how it works. They are never used as training data.
EXAMPLES = {
    "parcel": "Zentuvo Express: Your parcel is on hold. Pay the RM2.50 customs fee within 24 hours: http://zentuvo-redelivery.example",
    "job": "Tahniah! Anda terpilih untuk kerja sambilan dari rumah. Tugas mudah sahaja, gaji sehari RM300. Sila buat bayaran pendaftaran RM50 hari ini juga.",
    "disguised": "Bank Velmora: y0ur acc0unt is bl0cked. Send your 0TP now or you will be f.i.n.e.d",
    "normal": "Hi, are we still meeting for lunch tomorrow? I can pick you up at 12.",
}
ICONS = {"check": "🔎", "explain": "💡", "practise": "🎭"}

COLOURS = {
    "high": ("#fdecea", "#a3211b"),
    "medium": ("#fff4dc", "#7a4a00"),
    "low": ("#e8f3ec", "#1e6038"),
    "not_sure": ("#eceff1", "#3f4d54"),
}

STYLE = """
<style>
.block-container {max-width: 42rem; padding-top: 2rem;}
.stButton button {min-height: 2.75rem;}
[data-testid="stColumn"] [data-testid="stCaptionContainer"] {margin-top: -.7rem;}
.risk {padding: 1rem 1.25rem; border-radius: .5rem; font-size: 1.6rem; font-weight: 700;}
</style>
"""


def use_example(name: str) -> None:
    st.session_state.message = EXAMPLES[name]
    st.session_state.run_check = True  # one click fills the box and checks it


def read_upload(upload, words: dict) -> None:
    """Put the screenshot's text in the message box, for the user to correct."""
    try:
        found = read_screenshot(upload.getvalue())
    except ValueError:
        st.session_state.upload_note = ("error", words["bad_image"])
        return
    if found:
        st.session_state.message = found[:MAX_CHARACTERS]
        st.session_state.pop("result", None)
    st.session_state.upload_note = ("success", words["read_done"]) if found else ("warning", words["no_text"])


def choose_view(view: str) -> None:
    st.session_state.view = view


def show_options(words: dict) -> None:
    """The three things a visitor can do. The chosen one is highlighted."""
    for column, (view, (name, about)) in zip(st.columns(3), words["views"].items()):
        kind = "primary" if view == st.session_state.view else "secondary"
        label = f"{ICONS[view]} {name}"
        if view == "practise":
            if column.button(label, key="view_practise", width="stretch"):
                st.session_state.pop("result", None)
                st.switch_page("pages/1_Scam_Simulator.py")
        else:
            column.button(
                label, key=f"view_{view}", type=kind, on_click=choose_view, args=[view], width="stretch"
            )
        column.caption(about)


def show_level(result: dict, language: str) -> None:
    background, colour = COLOURS[result["level"]]
    st.html(
        f'<div class="risk" role="status" style="background:{background};color:{colour}">'
        f"{html.escape(LEVELS[language][result['level']])}</div>"
    )
    st.caption(DISCLAIMER[language])


def nothing_found(result: dict, language: str) -> str:
    flagged = result["level"] in ("medium", "high")
    return XRAY_WORDS[language]["none_flagged" if flagged else "none"]


def show_check(result: dict, words: dict) -> None:
    """The short answer: how risky it is, which tricks it uses and what to do."""
    language = words["code"]
    found = {trick["name"] for trick in result["xray"]["tricks"]}
    if found:
        st.write(f"**{words['found']}**")
        st.html(legend_html(language, [name for name in TRICKS if name in found]))
    else:
        st.write(nothing_found(result, language))
    st.subheader(words["next"])
    steps = next_steps(result["level"], language)
    st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1)))
    st.button(words["more"], icon="💡", on_click=choose_view, args=["explain"], width="stretch")


def show_explain(result: dict, words: dict) -> None:
    """The Scam X-ray: the rule matches and the AI's words, as two separate answers."""
    language = words["code"]
    xray, texts = result["xray"], XRAY_WORDS[language]
    st.subheader(texts["signs"])
    if xray["tricks"]:
        st.caption(texts["signs_note"])
        st.html(warning_signs_html(xray, language))
    else:
        st.write(nothing_found(result, language))

    st.subheader(texts["ai"])
    if xray["ai_words"]:
        st.html(ai_words_html(xray, language))
        st.caption(texts["ai_note"])
    else:
        st.write(texts["ai_none"])
    st.button(words["back"], icon="🔎", on_click=choose_view, args=["check"], width="stretch")


st.set_page_config(page_title="TipuTak?", page_icon="🔎")
st.html(STYLE + make_style())
words = PAGE[choose_language(list(PAGE))]
st.session_state.setdefault("view", "check")

st.title("TipuTak?")
st.write(words["intro"])
show_options(words)

message = st.text_area(words["label"], key="message", height=130, max_chars=MAX_CHARACTERS)
pressed = st.button(words["buttons"][st.session_state.view], type="primary", width="stretch")
result_area = st.container()  # right under the button, so a phone user sees it without scrolling

st.caption(words["examples"])
with st.container(horizontal=True):
    for name, label in words["example_names"].items():
        st.button(label, key=f"example_{name}", on_click=use_example, args=[name])

with st.expander(words["upload"]):
    upload = st.file_uploader(words["upload_label"], type=["png", "jpg", "jpeg", "webp"])
    if upload:
        st.button(words["read"], on_click=read_upload, args=[upload, words])
    if "upload_note" in st.session_state:
        kind, text = st.session_state.pop("upload_note")
        getattr(st, kind)(text)

with result_area:
    if pressed or st.session_state.pop("run_check", False):
        try:
            with st.spinner(words["checking"]):
                st.session_state.result = analyze(message)
        except ValueError:
            st.session_state.pop("result", None)
            st.warning(words["empty"])

    if "result" in st.session_state:
        show_level(st.session_state.result, words["code"])
        show = show_check if st.session_state.view == "check" else show_explain
        show(st.session_state.result, words)

st.caption(words["privacy"])

# Load the models while the user is still reading the page, so the first check is quick.
with st.spinner(words["loading"]):
    get_ready()
