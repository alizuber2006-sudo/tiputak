"""Everything the user reads in the Scam X-ray, in English and Malay."""

XRAY_WORDS = {
    "en": {
        "signs": "Warning signs found",
        "signs_note": "These phrases matched our written rules. They are not the AI's reasons.",
        "tap": "Tap or click a coloured phrase to see what it means. The full list is below.",
        "do": "What to do:",
        "none": "We found no known tricks in this message. That does not mean it is safe.",
        "none_flagged": "We found no known tricks, but the AI still rated it as risky because of its overall wording.",
        "ai": "Words that influenced the AI",
        "ai_note": "These words raised the score the most in the AI's word model, which is a quarter of the AI. "
        "The rest looks at letter patterns and the overall meaning, and cannot be shown as words. "
        "A word here is not proof of a scam.",
        "ai_none": "No single word raised the AI's word score.",
        "kinds": {
            "link": "(a link)",
            "money": "(an amount of money)",
            "long_number": "(a long number)",
            "number": "(a number)",
        },
    },
    "ms": {
        "signs": "Tanda amaran ditemui",
        "signs_note": "Frasa ini sepadan dengan peraturan bertulis kami. Ia bukan alasan AI.",
        "tap": "Tekan frasa berwarna untuk melihat maksudnya. Senarai penuh ada di bawah.",
        "do": "Apa yang perlu dibuat:",
        "none": "Kami tidak menemui helah yang diketahui dalam mesej ini. Itu tidak bermakna mesej ini selamat.",
        "none_flagged": "Kami tidak menemui helah yang diketahui, tetapi AI masih menilainya berisiko kerana ayatnya secara keseluruhan.",
        "ai": "Perkataan yang mempengaruhi AI",
        "ai_note": "Perkataan ini paling banyak menaikkan skor dalam model perkataan, iaitu suku daripada AI. "
        "Selebihnya melihat corak huruf dan maksud keseluruhan, dan tidak boleh ditunjukkan sebagai perkataan. "
        "Perkataan di sini bukan bukti scam.",
        "ai_none": "Tiada satu perkataan pun yang menaikkan skor perkataan AI.",
        "kinds": {
            "link": "(pautan)",
            "money": "(jumlah wang)",
            "long_number": "(nombor panjang)",
            "number": "(nombor)",
        },
    },
}

TRICK_TEXT = {
    "en": {
        "urgency": {
            "name": "Urgency",
            "why": "It rushes you so that you act before you have time to think.",
            "do": "Slow down. A real company will still be there after you check.",
        },
        "authority": {
            "name": "Authority or impersonation",
            "why": "It says it comes from a bank, an official or someone you know, but anyone can type that.",
            "do": "Contact them yourself, using a number you already trust.",
        },
        "fear": {
            "name": "Fear or threat",
            "why": "It tries to scare you, or to stop you asking other people for help.",
            "do": "Do not reply. Talk to someone you trust and check the claim yourself.",
        },
        "reward": {
            "name": "Greed or reward",
            "why": "It offers money, a prize or easy work to make you drop your guard.",
            "do": "If you did not enter or apply for it, treat it as fake.",
        },
        "request": {
            "name": "Request for money or details",
            "why": "It asks for money, a code or personal details, which is what a scammer wants.",
            "do": "Do not send anything. Never share an OTP, PIN or password.",
        },
        "link": {
            "name": "Suspicious link",
            "why": "It has a link, file or code that we do not recognise or that looks unusual.",
            "do": "Do not open it. Type the official website address yourself.",
        },
    },
    "ms": {
        "urgency": {
            "name": "Mendesak",
            "why": "Mesej ini menggesa anda supaya bertindak sebelum sempat berfikir.",
            "do": "Bertenang. Syarikat yang sebenar tetap ada selepas anda membuat semakan.",
        },
        "authority": {
            "name": "Kuasa atau penyamaran",
            "why": "Mesej ini mengaku daripada bank, pegawai atau orang yang anda kenali, tetapi sesiapa pun boleh menulisnya.",
            "do": "Hubungi mereka sendiri melalui nombor yang anda sudah percayai.",
        },
        "fear": {
            "name": "Ketakutan atau ugutan",
            "why": "Mesej ini cuba menakutkan anda, atau menghalang anda daripada meminta bantuan orang lain.",
            "do": "Jangan balas. Berbincang dengan orang yang anda percayai dan semak sendiri.",
        },
        "reward": {
            "name": "Ganjaran atau tamak",
            "why": "Mesej ini menawarkan wang, hadiah atau kerja mudah supaya anda kurang berhati-hati.",
            "do": "Jika anda tidak pernah menyertai atau memohon, anggap ia palsu.",
        },
        "request": {
            "name": "Meminta wang atau maklumat",
            "why": "Mesej ini meminta wang, kod atau maklumat peribadi, iaitu perkara yang dimahukan oleh scammer.",
            "do": "Jangan hantar apa-apa. Jangan sekali-kali kongsi OTP, PIN atau kata laluan.",
        },
        "link": {
            "name": "Pautan mencurigakan",
            "why": "Mesej ini ada pautan, fail atau kod yang kami tidak kenali atau kelihatan luar biasa.",
            "do": "Jangan buka. Taip sendiri alamat laman web rasmi.",
        },
    },
}
