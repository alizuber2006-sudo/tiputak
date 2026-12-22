"""Everything the user reads about a result, in English and Malay."""

LEVELS = {
    "en": {"low": "Low risk", "medium": "Medium risk", "high": "High risk", "not_sure": "Not sure"},
    "ms": {
        "low": "Risiko rendah",
        "medium": "Risiko sederhana",
        "high": "Risiko tinggi",
        "not_sure": "Tidak pasti",
    },
}

REASONS = {
    "en": {
        "secret_request": "Asks for an OTP, PIN or password",
        "app_file": "Asks you to install an app file (APK)",
        "pay_first": "Asks for a fee or payment before you get something",
        "money_request": "Asks you to send money",
        "account_threat": "Threatens your account or legal action",
        "prize": "Says you won or were chosen for something",
        "mystery_contact": "Uses a mystery message or parcel problem to make you respond",
        "easy_money_job": "Promises easy work or daily pay",
        "guaranteed_profit": "Promises guaranteed profit",
        "urgency": "Pushes you to act quickly",
        "fake_brand_link": "The link uses a known brand's name but is not its official site",
        "suspicious_link": "The link is shortened or looks unusual",
        "model": "The wording is similar to scam messages we have seen",
    },
    "ms": {
        "secret_request": "Meminta OTP, PIN atau kata laluan",
        "app_file": "Meminta anda memasang fail aplikasi (APK)",
        "pay_first": "Meminta yuran atau bayaran terlebih dahulu",
        "money_request": "Meminta anda menghantar wang",
        "account_threat": "Mengugut tentang akaun anda atau tindakan undang-undang",
        "prize": "Mengatakan anda menang atau terpilih",
        "mystery_contact": "Menggunakan mesej misteri atau masalah bungkusan supaya anda membalas",
        "easy_money_job": "Menjanjikan kerja mudah atau gaji harian",
        "guaranteed_profit": "Menjanjikan keuntungan yang dijamin",
        "urgency": "Mendesak anda supaya bertindak cepat",
        "fake_brand_link": "Pautan menggunakan nama jenama terkenal tetapi bukan laman rasminya",
        "suspicious_link": "Pautan dipendekkan atau kelihatan luar biasa",
        "model": "Ayatnya serupa dengan mesej scam yang pernah kami lihat",
    },
}

DANGER_STEPS = {
    "en": [
        "Do not reply, click links, install apps or send money.",
        "Never share an OTP, PIN or password with anyone.",
        "Contact the company yourself, using the number on its official website or your bank card.",
        "Check phone and account numbers at semakmule.rmp.gov.my. No record does not mean it is safe.",
        "If you have already paid or shared bank details, call your bank and 997 (National Scam Response Centre) now.",
    ],
    "ms": [
        "Jangan balas, klik pautan, pasang aplikasi atau hantar wang.",
        "Jangan sekali-kali kongsi OTP, PIN atau kata laluan dengan sesiapa.",
        "Hubungi syarikat itu sendiri melalui nombor di laman web rasmi atau pada kad bank anda.",
        "Semak nombor telefon dan akaun di semakmule.rmp.gov.my. Tiada rekod tidak bermakna selamat.",
        "Jika anda sudah membayar atau berkongsi maklumat bank, hubungi bank anda dan 997 (Pusat Respons Scam Kebangsaan) sekarang.",
    ],
}

CAREFUL_STEPS = {
    "en": [
        "We did not find strong warning signs, but a scam can still look normal.",
        "If it asks for money, a code or personal details, check with the sender another way first.",
    ],
    "ms": [
        "Kami tidak menemui tanda amaran yang kuat, tetapi scam masih boleh kelihatan biasa.",
        "Jika mesej meminta wang, kod atau maklumat peribadi, sahkan dengan penghantar melalui cara lain dahulu.",
    ],
}

NOT_SURE_STEPS = {
    "en": [
        "There is not enough text we understand to judge this message.",
        "Paste the full message if you can. Until you are sure, do not click, pay or share details.",
    ],
    "ms": [
        "Teks yang kami fahami tidak mencukupi untuk menilai mesej ini.",
        "Tampal mesej penuh jika boleh. Selagi belum pasti, jangan klik, bayar atau kongsi maklumat.",
    ],
}

DISCLAIMER = {
    "en": "This is guidance, not a guarantee.",
    "ms": "Ini hanyalah panduan, bukan jaminan.",
}


def next_steps(level: str, language: str) -> list[str]:
    if level in ("medium", "high"):
        return DANGER_STEPS[language]
    return (NOT_SURE_STEPS if level == "not_sure" else CAREFUL_STEPS)[language]
