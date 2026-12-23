"""Click through the Scam Simulator page without an AI key."""

import subprocess

import pytest
from streamlit.testing.v1 import AppTest

from tiputak.data import ROOT
from tiputak.sim_chat import MAX_CHATS


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setattr("tiputak.sim_ai.get_key", lambda: None)
    main = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    return main.switch_page("pages/1_Scam_Simulator.py").run()


def press(page, label):
    next(button for button in page.button if button.label == label).click().run()
    assert not page.exception


def shown(page):
    return " ".join(str(block.proto) for block in page.get("html"))


def reply(page, text):
    page.text_input[0].set_value(text)
    press(page, "Send")


def test_a_whole_practice(page):
    assert "Training simulation" in shown(page)
    press(page, "Start practice")
    assert "Training simulation" in shown(page) and "Zentuvo Express" in shown(page)
    reply(page, "who are you?")
    press(page, "Report scam")
    assert page.metric[0].value == "100 / 100"
    assert "Training simulation" in shown(page) and "Authority or impersonation" in shown(page)
    press(page, "Practise again")
    assert "sim_chat" not in page.session_state


def test_unclear_reply_shows_choices(page):
    press(page, "Start practice")
    reply(page, "hello")
    reply(page, "purple elephants")
    press(page, "Agreed to pay")
    press(page, "Leave chat")
    assert page.metric[0].value == "50 / 100"


def test_malay_page(page):
    page.radio[0].set_value("Bahasa Melayu").run()
    press(page, "Mula latihan")
    assert "Bungkusan" in shown(page) or "bungkusan" in shown(page)
    assert "Training simulation" in shown(page)


def test_chats_per_visit_are_limited(page):
    for _ in range(MAX_CHATS):
        press(page, "Start practice")
        press(page, "Leave chat")
        press(page, "Practise again")
    assert not any(button.label == "Start practice" for button in page.button)


def test_the_key_file_is_kept_out_of_git_and_docker():
    ignored = subprocess.run(["git", "check-ignore", ".streamlit/secrets.toml"], cwd=ROOT, capture_output=True)
    assert ignored.returncode == 0
    assert ".streamlit/secrets.toml" in (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
