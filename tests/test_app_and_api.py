import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from streamlit.testing.v1 import AppTest

from api import app
from tiputak.data import ROOT
from tiputak.ocr import MAX_IMAGE_BYTES, read_screenshot

client = TestClient(app)


def make_screenshot(text: str) -> bytes:
    image = Image.new("RGB", (900, 200), "white")
    ImageDraw.Draw(image).text((30, 60), text, fill="black", font=ImageFont.load_default(36))
    file = io.BytesIO()
    image.save(file, format="PNG")
    return file.getvalue()


def test_api_checks_a_message():
    response = client.post("/check", json={"text": "Please send me your OTP code now"})
    assert response.status_code == 200
    assert response.json()["level"] == "high"


@pytest.mark.parametrize("text", ["", "   ", "a" * 3001])
def test_api_rejects_bad_text(text):
    assert client.post("/check", json={"text": text}).status_code == 422


def test_screenshot_text_is_read():
    text = read_screenshot(make_screenshot("Please send your OTP code"))
    assert "OTP" in text


@pytest.mark.parametrize("content", [b"not an image", b"x" * (MAX_IMAGE_BYTES + 1)])
def test_bad_image_is_rejected(content):
    response = client.post("/read-screenshot", files={"image": ("a.png", content)})
    assert response.status_code == 422


def test_website_shows_a_result_and_escapes_the_message():
    page = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    page.text_area[0].set_value("Send your OTP <script>alert(1)</script> now please")
    [button for button in page.button if button.label == "Check message"][0].click().run()
    assert not page.exception
    shown = " ".join(str(block.proto) for block in page.get("html"))
    assert "High risk" in shown
    assert "<script>" not in shown


def check_on_page(message):
    page = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    page.text_area[0].set_value(message)
    [button for button in page.button if button.label == "Check message"][0].click().run()
    assert not page.exception
    return page


def test_rules_and_ai_words_have_separate_headings():
    page = check_on_page("URGENT! You have won RM500. Send me your OTP to claim the prize")
    headings = [heading.value for heading in page.subheader]
    assert "Warning signs found" in headings
    assert "Words that influenced the AI" in headings


def test_nothing_found_does_not_mean_safe():
    page = check_on_page("Hi, are we still meeting for lunch tomorrow? I can pick you up at 12.")
    shown = " ".join(block.value for block in page.markdown)
    assert "no known tricks" in shown
    assert "does not mean it is safe" in shown


def test_api_returns_the_xray():
    text = "Akaun anda digantung 🎉 hantar nombor TAC"
    xray = TestClient(app).post("/check", json={"text": text}).json()["xray"]
    assert xray["text"] == text
    assert {"fear", "request"} <= {trick["name"] for trick in xray["tricks"]}
