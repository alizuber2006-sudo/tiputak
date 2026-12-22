from tiputak.redact import redact


def test_personal_details_are_removed():
    text = "Hi Aminah, call 012-345 6789 or a@b.com. IC 900101-14-5678, acc 1234 5678 9012"
    cleaned = redact(text)
    for private in ["Aminah", "345", "a@b.com", "900101", "5678"]:
        assert private not in cleaned
    assert "[phone]" in cleaned and "[account]" in cleaned


def test_link_keeps_its_website_only():
    assert redact("see https://bad.example/u?id=ali99") == "see https://bad.example/[removed]"


def test_amounts_are_kept():
    assert redact("Bayar RM250 sekarang") == "Bayar RM250 sekarang"
