"""The language choice at the top of every page. It is remembered when the user changes page."""

import streamlit as st


def choose_language(languages: list[str]) -> str:
    # Streamlit forgets a widget when its page is left, so the choice is also kept separately.
    if "language_widget" not in st.session_state:
        st.session_state.language_widget = st.session_state.get("language", languages[0])
    st.session_state.language = st.radio(
        "Language / Bahasa",
        languages,
        key="language_widget",
        horizontal=True,
        label_visibility="collapsed",
    )
    return st.session_state.language
