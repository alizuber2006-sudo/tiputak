import pytest

from tiputak.rules import check_link, find_warnings, rule_level, total_points


def names(text):
    return {warning.name for warning in find_warnings(text)}


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Please send me the OTP you just received", "secret_request"),
        ("Sila berikan nombor TAC anda sekarang", "secret_request"),
        ("Bayaran pendaftaran RM50 diperlukan", "pay_first"),
        ("Please bank in RM200 to this account", "money_request"),
        ("Akaun anda telah digantung", "account_threat"),
        ("Tahniah, anda telah menang", "prize"),
        ("Parcel anda ditahan", "mystery_contact"),
        ("Tugas mudah sahaja, gaji sehari RM300", "easy_money_job"),
        ("Keuntungan dijamin setiap bulan", "guaranteed_profit"),
        ("Balas dalam masa 24 jam", "urgency"),
        ("Our officer will call you to obtain your OTP", "secret_request"),
        ("Pegawai kami akan menghubungi anda untuk mendapatkan nombor TAC", "secret_request"),
        ("Do not discuss this matter with your family", "keep_secret"),
        ("Move your savings to the safe account", "safe_account"),
        ("Buy 3 Google Play cards and send me the codes", "gift_card"),
        ("Install wedding-invite.apk to see it", "app_file"),
    ],
)
def test_warning_is_found(text, expected):
    assert expected in names(text)


@pytest.mark.parametrize(
    "text",
    [
        "Never share your OTP or password with anyone.",
        "Jangan kongsi kata laluan anda dengan sesiapa.",
        "Do not give your PIN to callers.",
        "Please enter the verification code 268534 to log in.",
        "Our staff will never ask you for your OTP.",
    ],
)
def test_safety_advice_is_not_a_request(text):
    assert "secret_request" not in names(text)


@pytest.mark.parametrize(
    "link, expected",
    [
        ("https://www.maybank2u.com.my/home", None),
        ("https://maybank2u.com.my.verify-login.com", "fake_brand_link"),
        ("http://pos-malaysia.example.top/pay", "fake_brand_link"),
        ("bit.ly/abc", "suspicious_link"),
        ("http://192.168.1.1/login", "suspicious_link"),
        ("https://google.com@bad.example", "suspicious_link"),
        ("http://[broken", "suspicious_link"),
        ("https://www.google.com", None),
    ],
)
def test_links_are_judged_by_their_spelling(link, expected):
    found = check_link(link)
    assert (found[0] if found else None) == expected


def test_repeating_one_sign_does_not_add_points():
    assert total_points(find_warnings("urgent urgent urgent")) == 1
    assert [rule_level(p) for p in (0, 1, 2, 3, 4)] == ["low", "low", "medium", "medium", "high"]
