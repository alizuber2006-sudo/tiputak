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
    r"(?:otp|tac|pin|cvv|passwords?|kata laluan|security code|verification code|kod pengesahan)"
)
MONEY = r"(?:rm|myr|£|\$)\s?\d[\d,.]*"

# name: (points, patterns)
RULES = {
    "secret_request": (4, [
        rf"\b(?:send|give|share|provide|forward|tell|reply with|enter|confirm|hantar|beri|berikan|bagi|kongsi|kongsikan|masukkan|sahkan)\b[^.!?\n]{{0,40}}\b{SECRET}\b",
    ]),
    "app_file": (4, [r"\S*\.apk\b", r"\b(?:install|download|muat turun|pasang)\b[^.!?\n]{0,30}\bapk\b"]),
    "pay_first": (4, [
        r"\b(?:registration|processing|activation|release|clearance|customs) fee\b",
        r"\b(?:yuran|bayaran) (?:pendaftaran|pemprosesan|proses|pengaktifan|pelepasan|kastam)\b",
        r"\bprepay\b[^\n]{0,40}\bcashback\b",
    ]),
    "money_request": (2, [
        rf"\b(?:pay|transfer|bank in|deposit|remit|bayar|pindahkan|masukkan)\b[^.!?\n]{{0,40}}{MONEY}",
        r"\b(?:unpaid|outstanding|tertunggak|belum dibayar)\b[^.!?\n]{0,30}\b(?:fee|toll|tax|fine|bill|duty|cukai|saman|bil|duti)\b",
    ]),
    "account_threat": (2, [
        r"\b(?:account|card|akaun|kad)\b[^.!?\n]{0,40}\b(?:suspended|blocked|locked|frozen|disekat|digantung|dibekukan)\b",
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
        r"\b(?:parcel|package|bungkusan|parsel)\b[^.!?\n]{0,50}\b(?:held|on hold|failed|ditahan|gagal|tidak dapat dihantar)\b",
    ]),
    "easy_money_job": (2, [
        r"\b(?:daily (?:income|payment|salary)|paid daily|gaji (?:sehari|harian))\b",
        r"\b(?:work|job|task|tugas|kerja)\b[^.!?\n]{0,25}\b(?:simple and (?:easy|free)|easy|mudah sahaja|sangat mudah)\b",
        r"\b(?:like|subscribe)\b[^\n]{0,80}\b(?:screenshot|get paid|commission)\b",
    ]),
    "guaranteed_profit": (2, [
        r"\bguaranteed (?:returns?|profits?)\b|\bdouble your (?:money|investment)\b",
        r"\b(?:pulangan|keuntungan|untung) (?:yang )?(?:dijamin|terjamin)\b|\bjamin untung\b",
    ]),
    "urgency": (1, [
        r"\b(?:urgent|urgently|immediately|final notice|last chance|act now)\b",
        r"\b(?:within|valid(?: for)?) \d+ ?(?:hours?|hrs?|minutes?)\b",
        r"\b(?:segera|dengan kadar segera|hari ini juga|peluang terakhir|notis terakhir)\b",
        r"\bdalam (?:masa |tempoh )?\d+ (?:jam|minit)\b",
    ]),
}

# "Never share your OTP" is good advice, not a request.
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
    return None


def find_warnings(text: str) -> list[Warning]:
    warnings = []
    for name, (points, patterns) in RULES.items():
        for pattern in patterns:
            for match in re.finditer(pattern, text, re.I):
                if name == "secret_request" and NEGATION.search(text[: match.start()]):
                    continue
                warnings.append(Warning(name, points, match.start(), match.end()))
    for match in LINK.finditer(text):
        link = match.group().rstrip(".,!?)")
        found = check_link(link)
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
