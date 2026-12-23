"""Warning signs written by hand, in English and Malay.

Links are only read as text. Nothing here opens or looks up a link.
"""

import re
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Warning:
    name: str
    points: int  # 1 = weak hint, 2 = clear sign, 4 = strong enough for High alone
    start: int
    end: int


SECRET = (
    r"(?:otp|tac|pin|cvv|passwords?|passcode|kata laluan|login details|security code|verification code|kod pengesahan|\d.?digit code|kod \d digit|\d digits on the back)"
)
MONEY = r"(?:rm|myr|£|\$)\s?\d[\d,.]*"

# name: (points, patterns)
RULES = {
    "secret_request": (4, [
        rf"\b(?:send|give|share|provide|forward|tell|need|reply with|enter|confirm|hantar|beri|berikan|bagi|kongsi|kongsikan|masukkan|sahkan)\b[^.!?\n]{{0,40}}\b{SECRET}\b",
        # "Our officer will call to obtain your OTP" asks for it just as much.
        rf"\b(?:obtain|collect|request|require|get|ask (?:you )?for|read (?:me|us|out)|have|perlukan|minta|meminta|dapatkan|mendapatkan|sediakan)\b[^.!?\n]{{0,15}}\b(?:your|the|anda|awak|nombor|kod)\b[^.!?\n]{{0,25}}\b{SECRET}\b",
        rf"\b(?:your|the) {SECRET}\b[^.!?\n]{{0,25}}\bready\b",
    ]),
    "asks_code": (4, [
        r"\b(?:send|share|give|tell|forward|hantar|kongsi|bagi|berikan)\b[^.!?\n]{0,20}\b(?:code|kod)\b[^.!?\n]{0,15}\b(?:sent|texted|received|got|dihantar|diterima|terima)\b",
    ]),
    "app_file": (4, [r"\S*\.apk\b", r"\b(?:install|download|muat turun|pasang)\b[^.!?\n]{0,30}\bapk\b"]),
    "pay_first": (4, [
        r"\b(?:registration|processing|activation|release|clearance|customs) fee\b",
        r"\b(?:yuran|bayaran) (?:pendaftaran|pemprosesan|proses|pengaktifan|pelepasan|kastam)\b",
        r"\b(?:pay|bayar)\b[^.!?\n]{0,20}\b(?:first|dahulu|dulu)\b",
        r"\b(?:just |only )?pay (?:for )?(?:the |a )?(?:shipping|insurance|delivery fee|tax)\b",
        r"\bprepay\b[^\n]{0,40}\bcashback\b",
    ]),
    "money_request": (2, [
        rf"\b(?:need|lend|borrow|perlukan|pinjam)\b[^.!?\n]{{0,20}}{MONEY}",
        r"\b(?:pay|bayar)\b[^\n]{0,30}(?:https?://|www\.)",
        rf"\b(?:pay|transfer|bank in|deposit|remit|bayar|pindahkan|masukkan)\b[^.!?\n]{{0,40}}{MONEY}",
        r"\b(?:unpaid|outstanding|tertunggak|belum dibayar)\b[^.!?\n]{0,30}\b(?:fee|toll|tax|fine|bill|duty|cukai|saman|bil|duti)\b",
    ]),
    "account_threat": (2, [
        r"\b(?:account|card|whatsapp|akaun|kad)\b[^.!?\n]{0,40}\b(?:suspended|blocked|locked|frozen|closed|deactivated|terminated|ditutup|disekat|digantung|dibekukan)\b",
        r"\b(?:arrest warrant|waran tangkap|legal action|tindakan undang-undang)\b",
    ]),
    "prize": (2, [
        r"\b(?:you|u|you've|u've)\s(?:have\s|ve\s)?(?:won|been (?:awarded|selected|chosen))\b",
        r"\b(?:was|are|ur|been) awarded\b",
        r"\bclaim (?:your|ur|yr) (?:prize|reward|award|gift)\b",
        r"\b(?:anda|awak) (?:telah )?(?:menang|memenangi|terpilih)\b",
        r"\b(?:tuntut|menuntut) (?:hadiah|ganjaran)\b",
    ]),
    "mystery_contact": (2, [
        r"\b(?:secret admirer|urgent message waiting)\b",
        r"\bunable to (?:make a )?deliver\w*\b",
        r"\b(?:parcel|package|bungkusan|parsel)\b[^.!?\n]{0,50}\b(?:held|on hold|failed|not be delivered|ditahan|gagal|tidak dapat dihantar)\b",
    ]),
    "easy_money_job": (2, [
        r"\b(?:daily (?:income|payment|salary)|paid daily|gaji (?:sehari|harian))\b",
        r"\b(?:work|job|task|tugas|kerja)\b[^.!?\n]{0,25}\b(?:simple and (?:easy|free)|easy|mudah sahaja|sangat mudah)\b",
        rf"{MONEY}\s*(?:a|per|each|every|/|se)\s?-?(?:day|hour|hari|jam)\b[^\n]{{0,80}}\b(?:whatsapp|telegram|no experience|from home|pm|dm)\b",
        r"\b(?:work(?:ing)? from home|(?:kerja )?dari rumah)\b[^\n]{0,80}\b(?:whatsapp|telegram|no experience|tiada pengalaman)\b",
        r"\b(?:like|subscribe)\b[^\n]{0,80}\b(?:screenshot|get paid|commission|dapat)\b",
    ]),
    "guaranteed_profit": (2, [
        rf"\b(?:earn|earned|make|profit|untung|pendapatan)\b[^.!?\n]{{0,20}}{MONEY}[^.!?\n]{{0,15}}\b(?:hour|day|week|month|jam|sehari|seminggu|sebulan)\b",
        r"\b\d+ ?% ?(?:a |per |every |se)(?:day|week|month|hari|minggu|bulan)\b",
        r"\b(?:make|earn) (?:money|cash) (?:fast|easily|quickly)\b",
        r"\bguaranteed (?:returns?|profits?)\b|\bdouble your (?:money|investment)\b",
        r"\b(?:pulangan|keuntungan|untung) (?:yang )?(?:dijamin|terjamin|pasti)\b|\bjamin untung\b",
        rf"\b(?:invest|pelaburan|labur|send|hantar)\b[^\n]{{0,40}}\b(?:get|receive|become|dapat|jadi)\b[^\n]{{0,15}}(?:{MONEY}|\bback\b|btc)",
    ]),
    "free_money": (2, [
        rf"\bfree\s+(?:money|cash|gifts?|iphones?|bitcoin|crypto|vouchers?|{MONEY})",
        r"\b(?:duit|wang|hadiah|baucar) percuma\b",
        r"\b(?:lucky winner|giveaway|pemenang bertuah)\b",
        r"\b(?:eligible|entitled|qualify|approved|layak|diluluskan)\b[^!?\n]{0,40}\b(?:refund|aid|grant|cash|bantuan|tebus|tuntut)\b",
        r"\bbantuan\b[^!?\n]{0,50}\b(?:diluluskan|layak|tebus|tuntut)\b",
    ]),
    "click_request": (2, [
        r"\b(?:click|tap|press|open|visit|follow)\b[^.!?\n]{0,25}\b(?:links?|here|url)\b",
        r"\b(?:klik|tekan|buka|layari)\b[^.!?\n]{0,25}\b(?:pautan|link|sini|url)\b",
    ]),
    "asks_details": (2, [
        r"\b(?:verify|update|confirm|validate|re-?activate)\b[^.!?\n]{0,20}\b(?:account|details|address|information|identity|card)\b",
        r"\b(?:sahkan|kemas ?kini|mengemas ?kini)\b[^.!?\n]{0,20}\b(?:akaun|maklumat|butiran|alamat|kad)\b",
        r"\b(?:send|give|need|reply with|provide|hantar|berikan|bagi)\b[^.!?\n]{0,30}\b(?:bank details|(?:bank |credit |debit )?card number|account number|ic number|nombor (?:kad|akaun|ic))\b",
    ]),
    "fake_authority": (4, [
        r"\b(?:involved in|linked to|terlibat (?:dalam|dengan))\b[^.!?\n]{0,30}\b(?:money laundering|drugs?|crimes?|criminal|jenayah|dadah|pengubahan wang)\b",
        r"\b(?:do not|don'?t) tell (?:anyone|anybody)\b|\bjangan (?:beritahu|bagitahu) (?:sesiapa|orang)\b",
    ]),
    # Real companies do not mind you asking other people. Scammers do.
    # "Do not share this code" is normal advice, so codes are not in the list.
    "keep_secret": (2, [
        r"\b(?:do not|don'?t|never|must not)\b[^.!?\n]{0,15}\b(?:share|discuss|mention|disclose|tell|talk about)\b[^.!?\n]{0,15}\b(?:notification|message|matter|call|case|conversation|investigation|transaction)\b",
        r"\b(?:do not|don'?t)\b[^.!?\n]{0,15}\b(?:discuss|talk|speak|tell)\b[^.!?\n]{0,30}\b(?:family|anyone|anybody|nobody|bank|police)\b",
        r"\b(?:keep (?:this|it) (?:a secret|secret|confidential|between us)|this (?:matter|call|case) is confidential)\b",
        r"\bjangan\b[^.!?\n]{0,15}\b(?:kongsi|bincang|ceritakan|maklumkan)\w*\b[^.!?\n]{0,20}\b(?:perkara|mesej|kes|siasatan|panggilan|sesiapa|keluarga)\b(?![^.!?\n]{0,15}\b(?:kod|otp|tac)\b)",
        r"\brahsiakan\b[^.!?\n]{0,15}\b(?:perkara|kes|mesej|panggilan|hal)\b",
    ]),
    "safe_account": (4, [
        r"\b(?:move|transfer|pindahkan)\b[^.!?\n]{0,40}\b(?:safe|secure|protected|selamat) (?:account|akaun)\b|\b(?:pindahkan)\b[^.!?\n]{0,40}\bakaun selamat\b",
    ]),
    "gift_card": (4, [
        r"\b(?:buy|get|purchase|send|beli|hantar)\b[^.!?\n]{0,30}\b(?:gift ?cards?|google play|itunes|steam) ?(?:cards?|kad)?\b[^\n]{0,60}\b(?:codes?|numbers?|photos?|pictures?|kod|gambar)\b",
    ]),
    "new_number_cash": (4, [
        r"\b(?:new number|nombor baru|no baru)\b[^\n]{0,80}\b(?:transfer|send|lend|borrow|bank in|pindahkan|pinjam|hantar)\b",
    ]),
    "easy_loan": (2, [
        r"\b(?:loan|pinjaman)\b[^\n]{0,60}\b(?:no documents?|without documents?|bad credit|blacklist(?:ed)?|guaranteed|tanpa dokumen|segera|senarai hitam)\b",
    ]),
    "urgency": (1, [
        r"\b(?:urgent|urgently|immediately|final notice|last chance|act now)\b",
        r"\b(?:within|valid(?: for)?) \d+ ?(?:hours?|hrs?|minutes?)\b",
        r"\b(?:segera|dengan kadar segera|hari ini juga|peluang terakhir|notis terakhir)\b",
        r"\bdalam (?:masa |tempoh )?\d+ (?:jam|minit)\b",
    ]),
}

# "Never share your OTP" and "don't click any link" are good advice, not requests.
CAN_BE_ADVICE = {"secret_request", "asks_code", "click_request", "asks_details", "safe_account"}
NEGATION = re.compile(
    r"\b(?:never|not|don'?t|do not|avoid|jangan|tidak|tak|usah|elakkan)\b[^.!?\n]{0,25}$", re.I
)

LINK = re.compile(
    r"(?:https?://|www\.)[^\s<>\"']+"
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|my|net|org|co|ly|me|xyz|top|click|vip|shop|online|site|info|cc|icu)\b(?:/[^\s<>\"']*)?",
    re.I,
)
SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.ly", "is.gd", "cutt.ly", "rb.gy", "goo.gl", "t.co", "s.id",
    "ow.ly", "shorturl.at", "rebrand.ly",
}
RISKY_ENDINGS = (".xyz", ".top", ".click", ".vip", ".icu", ".cc", ".online", ".site")
OFFICIAL_SITES = {
    "maybank": ("maybank2u.com.my", "maybank.com", "maybank.com.my", "maybank.my"),
    "cimb": ("cimb.com.my", "cimb.com", "cimbclicks.com.my"),
    "posmalaysia": ("pos.com.my", "posmalaysia.com.my"),
    "hasil": ("hasil.gov.my",),
    "shopee": ("shopee.com.my", "shopee.com"),
    "lazada": ("lazada.com.my", "lazada.com"),
}


# Well-known sites. A link anywhere else is one we cannot vouch for.
KNOWN_SITES = {
    "google.com", "youtube.com", "youtu.be", "facebook.com", "instagram.com", "tiktok.com",
    "whatsapp.com", "wikipedia.org", "zoom.us", "microsoft.com", "apple.com", "github.com",
    "gov.my", "edu.my", "grab.com", "netflix.com", "spotify.com",
    *(site for sites in OFFICIAL_SITES.values() for site in sites),
}


def is_site(host: str, site: str) -> bool:
    return host == site or host.endswith("." + site)


def check_link(link: str) -> tuple[str, int] | None:
    """Judge a link by its spelling alone."""
    address = link if link.lower().startswith("http") else "http://" + link
    try:
        parts = urlsplit(address)
        host = (parts.hostname or "").lower().removeprefix("www.")
    except ValueError:  # deliberately broken links can confuse the parser
        return "suspicious_link", 2

    for brand, sites in OFFICIAL_SITES.items():
        if brand in host.replace("-", "") and not any(is_site(host, s) for s in sites):
            return "fake_brand_link", 4
    is_ip_address = re.fullmatch(r"[\d.]+", host) is not None
    if (
        host in SHORTENERS
        or host.endswith(RISKY_ENDINGS)
        or is_ip_address
        or "xn--" in host  # look-alike letters from another alphabet
        or "@" in parts.netloc
    ):
        return "suspicious_link", 2
    if not any(is_site(host, site) for site in KNOWN_SITES):
        return "unknown_link", 1
    return None


def drop_known_links(text: str) -> str:
    """Remove links to well-known sites, because they are not a sign of a scam."""
    return LINK.sub(lambda m: m.group() if check_link(m.group().rstrip(".,!?)")) else "", text)


# An unknown link matters more when the message also talks about money or accounts.
MONEY_TOPIC = re.compile(
    rf"{MONEY}|\b(?:account|bank|payment|log ?in|password|redeem|refund|prize|free|"
    r"akaun|bayar|bayaran|wang|duit|hadiah|tebus|percuma)\b",
    re.I,
)

PHONE = re.compile(r"\d(?:[\s-]?\d){7,}")
CODE_NOTICE = re.compile(
    r"\b(?:your|anda)\b[^\n]{0,30}\b\d{4,8}\b|\b\d{4,8}\b[^\n]{0,30}\b(?:your|anda)\b", re.I
)
SAFETY_ADVICE = re.compile(
    r"\b(?:never|do not|don'?t|jangan)\b[^.!?\n]{0,20}\b(?:share|give|kongsi|beri)", re.I
)


CALL_YOUR_BANK = re.compile(
    r"\bnumber (?:printed )?(?:on|at) (?:the )?(?:back of )?(?:your|the) (?:\w+ )?card\b"
    r"|\bnombor (?:telefon )?(?:di|pada) (?:belakang )?kad\b",
    re.I,
)


def is_safe_notice(text: str) -> bool:
    """True for "If this was not you, call the number on the back of your card".

    It asks for nothing, and gives no link or phone number that could lead to a scammer.
    """
    return bool(
        CALL_YOUR_BANK.search(text)
        and not LINK.search(text)
        and not PHONE.search(text)
        and not find_warnings(text)
    )


def is_code_notice(text: str) -> bool:
    """True for "Your TAC is 123456. Never share it", with no link or phone number."""
    return bool(
        re.search(rf"\b{SECRET}\b", text, re.I)
        and CODE_NOTICE.search(text)
        and SAFETY_ADVICE.search(text)
        and not LINK.search(text)
        and not PHONE.search(text)
        and not find_warnings(text)
    )


def find_warnings(text: str) -> list[Warning]:
    warnings = []
    for name, (points, patterns) in RULES.items():
        for pattern in patterns:
            for match in re.finditer(pattern, text, re.I):
                if name in CAN_BE_ADVICE and NEGATION.search(text[: match.start()]):
                    continue
                # "Enter the code 268534 to log in" gives you a code. It does not ask for yours.
                if name == "secret_request" and re.match(r"\W{0,3}(?:is )?\d{4,8}\b", text[match.end() :]):
                    continue
                warnings.append(Warning(name, points, match.start(), match.end()))
    for match in LINK.finditer(text):
        link = match.group().rstrip(".,!?)")
        found = check_link(link)
        if found == ("unknown_link", 1) and MONEY_TOPIC.search(LINK.sub(" ", text)):
            found = ("unknown_link", 2)
        if found:
            warnings.append(Warning(*found, match.start(), match.start() + len(link)))
    return warnings


def total_points(warnings: list[Warning]) -> int:
    """Count each kind of warning once, however often it appears."""
    return sum({w.name: w.points for w in warnings}.values())


def rule_level(points: int) -> str:
    if points >= 4:
        return "high"
    return "medium" if points >= 2 else "low"
