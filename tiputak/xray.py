"""Scam X-ray: show which tricks a message uses, and where.

There are two separate answers here, and we never mix them:

1. find_tricks()  - phrases matched by written rules. "Warning signs found".
2. find_ai_words() - words that raised the word model's score. "Words that influenced the AI".

Nothing in this file changes the risk rating. The extra patterns below are for display only.
"""

import re
import unicodedata
from dataclasses import dataclass

from tiputak.rules import check_link, drop_known_links, find_warnings
from tiputak.undo_disguises import undo_disguises

TRICKS = ["urgency", "authority", "fear", "reward", "request", "link"]

# The rules we already have, sorted into the six tricks.
TRICK_OF_RULE = {
    "urgency": "urgency",
    "new_number_cash": "authority",
    "account_threat": "fear",
    "fake_authority": "fear",
    "keep_secret": "fear",
    "mystery_contact": "fear",
    "prize": "reward",
    "easy_money_job": "reward",
    "guaranteed_profit": "reward",
    "free_money": "reward",
    "easy_loan": "reward",
    "secret_request": "request",
    "asks_code": "request",
    "pay_first": "request",
    "money_request": "request",
    "asks_details": "request",
    "safe_account": "request",
    "gift_card": "request",
    "click_request": "link",
    "app_file": "link",
    "fake_brand_link": "link",
    "suspicious_link": "link",
    "unknown_link": "link",
}

BRANDS = (
    r"(?:maybank|cimb|rhb|public bank|hong leong|ambank|bank islam|bank rakyat|bsn|bank negara|bnm|"
    r"lhdn|hasil|pdrm|kastam|jpj|kwsp|epf|perkeso|socso|mcmc|pos malaysia|poslaju|j&t|dhl|ninja van|"
    r"shopee|lazada|grab|touch ?n ?go|tng|netflix|whatsapp|facebook|telegram|celcom|maxis|digi|unifi|tnb|"
    r"sbi|hdfc|icici|kotak|axis bank|yes bank|paytm|phonepe|hsbc|barclays|lloyds ?(?:bank)?|santander|"
    r"natwest|halifax|citi ?bank|wells fargo|nedbank|absa|fnb|standard bank|dbs|ocbc|uob|revolut|paypal|"
    r"irs|hmrc|nhs|mygov|medicare|dvla|usps|fedex|royal mail|evri|auspost|singpost|amazon|ebay|microsoft)"
)
OFFICIALS = r"(?:bank|police|customs|tax|court|government|immigration|fraud|security|support)"

CASH = r"(?:rm|myr|rs\.?|inr|usd|sgd|ksh|rp|£|\$|€|₹)\s?\d[\d,.]*\w?"
STOPPED = (
    r"(?:block(?:ed)?|lock(?:ed)?|suspended|deactivated?|disabled|frozen|restricted|terminated|"
    r"on (?:a )?hold|disekat|digantung|dibekukan|ditutup)"
)

EXTRA_PATTERNS = {
    "urgency": [
        r"\b(?:click|tap|pay|update|verify|apply|act|visit|confirm|respond|resolve|restore|register|secure|cancel|claim|join)\b[^.!?\n]{0,60}\b(?:now|immediately|at once)\b",
        r"\b(?:pay|update|verify|apply|act|register|claim)\b[^.!?\n]{0,40}\b(?:today|tonight)\b",
        rf"\b{STOPPED} (?:today|tonight|soon|within|hari ini|malam ini)\b",
        r"\b(?:immediate(?:ly)?|final (?:warning|reminder))\b|\b(?:is|are) still waiting\b|\bwill (?:be closing|expire)\b",
        r"\b(?:klik|tekan|bayar|hubungi|daftar|mohon|layari|sahkan|kemas ?kini)\b[^.!?\n]{0,40}\b(?:sekarang|segera|hari ini)\b",
        r"\b(?:right now|asap|as soon as possible|hurry|don'?t delay|before (?:midnight|it'?s too late))\b",
        r"\b(?:expires?|ends?|closes?) (?:today|tonight|soon)\b|\btoday only\b",
        r"\b(?:limited|few|last) (?:slots?|spots?|seats?)\b|\blimited time\b|\bonly \d+ (?:left|slots?|spots?|seats?)\b",
        r"\bin (?:\d+|one|two|three) (?:hours?|minutes?)\b(?=[^.!?\n]{0,40}\b(?:or|unless|because)\b)",
        r"\b(?:cepat|lekas|sekarang juga|secepat mungkin|hari ini (?:sahaja|je)|malam ini juga)\b",
        r"\b(?:tempat|slot|masa) (?:adalah )?terhad\b|\btinggal \d+ (?:tempat|slot|kekosongan)\b",
        r"\btamat (?:tempoh )?(?:hari ini|malam ini|esok)\b",
    ],
    "authority": [
        rf"\b(?:this is|i am|i'm|we are|we're|calling from|message from)\b[^.!?\n]{{0,25}}\b{OFFICIALS}(?:'s)?(?: (?:team|department|officer|centre|center|services?|staff|agent))?\b",
        r"\b(?:this is|i am|i'm) (?:your (?:boss|manager|ceo|director)|(?:inspector|sergeant|officer|detective)(?: [A-Z]\w+)?)\b",
        rf"\b(?:this is|ini|kami dari|saya dari|we are|i am from) (?:the )?{BRANDS}\b",
        rf"\b{BRANDS} (?:support|security|customer service|officer|agent|team)\b",
        r"\bour (?:officer|representative|specialist|security team|fraud team|agent)\b",
        r"\b(?:kami|saya|ini)(?: adalah)?(?: dari(?:pada)?)? (?:pihak|pusat|jabatan|ibu pejabat|bahagian|pegawai|inspektor|sarjan|tuan)\b[^.!?,\n]{0,25}",
        r"\bpihak bank\b|\bpegawai (?:kami|bank|polis|kastam|cukai)\b",
        r"\b(?:lost|dropped|broke|broken|hilang|rosak)\b[^\n]{0,50}\b(?:new number|temporary number|friend'?s phone|nombor (?:baru|sementara|kawan))\b",
        r"\b(?:this is my|ini) (?:new|temporary|nombor) (?:number|baru|sementara)\b",
    ],
    "fear": [
        rf"\b(?:has|have|is|are|was|be|been|currently|temporar(?:y|ily)|will|telah|akan|sudah)\b[^.!?\n]{{0,15}}\b{STOPPED}\b",
        r"\b(?:prison|jail|punish(?:ed|ment)?|lawsuit|arrears|penjara|muflis)\b",
        r"\b(?:contact|inform|tell|hubungi) your (?:relatives|family|employer|contacts)\b",
        r"\b(?:high.risk|unsafe|unrecogni[sz]ed) (?:\w+ )?(?:activit(?:y|ies)|purchase|payment|transaction|log-?in|device)\b",
        r"\b(?:parcel|package|item|shipment|delivery|bungkusan|parsel)\b[^.!?\n]{0,40}\b(?:returned|stuck|could not be|cannot be|unable|dikembalikan)\b|\breturn your (?:parcel|package)\b",
        r"\b(?:suspicious|unusual|unauthori[sz]ed|fraudulent) (?:activity|log-?in|transactions?|access|payment)\b",
        r"\b(?:aktiviti|transaksi|log masuk) (?:yang )?(?:mencurigakan|luar biasa|tidak dibenarkan)\b",
        r"\b(?:will|akan) (?:be )?(?:arrested|sued|fined|charged in court|cut off|disconnected|deleted|blacklisted|ditangkap|didakwa|didenda|dipotong|dipadam|disaman|disenarai hitam)\b",
        r"\b(?:avoid|elak|elakkan|mengelakkan) (?:a |the |any )?(?:fine|penalty|penalties|suspension|arrest|legal action|denda|saman|tindakan)\b",
        r"\b(?:parcel|package|bungkusan|parsel)\b[^.!?\n]{0,50}\b(?:held|on hold|seized|illegal|ditahan|dirampas|haram)\b",
        r"\b(?:account|line|service|akaun|talian)\b[^.!?\n]{0,30}\b(?:limited|restricted|cut off|dipotong|dipadam|dihadkan)\b",
        r"\b(?:virus|malware|hacked|digodam)\b",
        r"\bdisenarai hitam\b|\bkes (?:jenayah|mahkamah)\b|\btindakan mahkamah\b",
    ],
    "reward": [
        r"\b(?:winner|winnings|jackpot|lottery|loteri|pemenang)\b",
        r"\b(?:you|number|no|email|account)\b[^.!?\n]{0,25}\b(?:won|win|been (?:selected|chosen|shortlisted)|shortlisted)\b[^.!?\n]{0,40}(?:prize|cash|draw|award|car|\d)",
        r"\b(?:loan|pinjaman)\b[^.!?\n]{0,50}\b(?:approved|credited|low interest|instant|diluluskan|lulus)\b|\b(?:instant|pre-?approved|cash|personal) loans?\b",
        r"\byour\b[^.!?\n]{0,30}\b(?:reward|prize|bonus)\b|\bclaim your\b[^.!?\n]{0,20}\b(?:reward|winnings|gift|refund)\b",
        r"\b(?:lifetime|get (?:a |your )?|receive (?:a |your )?|win (?:a )?)\s?free\b|\b(?:complimentary|cashback)\b",
        rf"\b(?:earn|make|acquire|reach|up to|sehingga)\b[^.!?\n]{{0,20}}{CASH}",
        rf"{CASH}\s?(?:a|per|each|every|/|on each|se)[ -]?(?:day|week|month|hour|task|hari|jam|minggu|bulan|tugasan)\b",
        rf"\b(?:donat\w+|give|gift|transfer)\b[^.!?\n]{{0,25}}(?:{CASH}|million|dollars)[^.!?\n]{{0,25}}\bto you\b",
        r"\b(?:trading signals|(?:monthly|daily|weekly|fixed|high) returns?|\d+ ?% (?:monthly |daily |weekly )?returns?|pulangan \d+ ?%)\b",
        r"\b(?:part[ -]?time|work(?:ing)? (?:from|at) home|kerja sambilan)\b[^.!?\n]{0,60}(?:\bearn|\bpay|\bsalary|\bincome|\bgaji|\bdapat|" + CASH + ")",
        r"\b(?:claim|redeem|collect|tebus|tuntut) (?:your |the |a |the |hadiah |ganjaran |baucar )?(?:free |cash )?(?:prize|reward|gift|bonus|voucher|cash|hadiah|ganjaran|baucar|bonus)\b",
        r"\b(?:cash|bonus|exclusive|special) (?:prize|reward|gift)s?\b",
        r"\b(?:tripled|doubled) (?:their|your|my) (?:money|capital|savings)\b",
        r"\b(?:easy|extra|passive) (?:money|cash|income)\b|\b(?:pendapatan|duit) (?:sampingan|tambahan|mudah|lumayan)\b",
        r"\b(?:cabutan bertuah|lucky draw)\b",
        r"\b(?:owed|entitled to|receive|get|terima|dapat|menerima)\b[^.!?\n]{0,15}\b(?:a |tax )?(?:refund|bayaran balik)\b",
    ],
    "request": [
        r"\b(?:update|up-date|verify|confirm|complete|submit|upload|provide|validate|register|correct|kemas ?kini|sahkan|lengkapkan)\b[^.!?\n]{0,25}\b(?:pan|kyc|aadhaar|id|selfie|documents?|docs|details|informations?|address|identity|credentials|mobile number|maklumat|butiran|alamat|dokumen)\b",
        rf"\b(?:pay|settle)\b[^.!?\n]{{0,30}}(?:\b(?:fees?|charges?|customs|duty|tax|installment)\b|{CASH}|\b\d+ (?:usd?|dollars)\b)",
        r"\bunpaid\b[^.!?\n]{0,20}\b(?:fee|charge|duty|bill)\b|\b(?:registration|service|shipping|release) charges?\b",
        r"\b(?:has )?requested (?:money|payment)\b",
        rf"\b(?:send|lend|give|hantar|bank in)\b (?:me |us |saya )?{CASH}",
        r"\b(?:send|provide|tell|text)\b[^.!?\n]{0,20}\b(?:confirmation|verification|security|whatsapp) code\b",
        r"\b(?:share|kongsi)\b[^.!?\n]{0,10}\b(?:your )?(?:screen|skrin)\b",
        r"\bforward (?:it|the code|the message) to (?:me|us)\b",
        r"\b(?:enter|submit|fill in|provide|send|re-?enter|isi|masukkan|hantar|berikan)\b[^.!?\n]{0,25}\b(?:card details|bank log-?in|username|bank account|ic\b|identity card|kad pengenalan|kad bank|nombor kad|akaun bank|maklumat bank)",
        r"\b(?:pay|send|transfer|bayar|hantar|pindahkan)\b[^.!?\n]{0,25}\b(?:deposit|fee|charge|yuran|caj|wang pendahuluan)\b",
        r"\b(?:spot|lend) (?:me|u|you)\b[^.!?\n]{0,15}\d+|\b(?:boleh|nak|tolong) pinjam(?:kan)?\b[^.!?\n]{0,20}\d+",
        r"\b(?:pay|bayar)\b[^.!?\n]{0,20}\b(?:for me|untuk saya)\b",
        r"\b(?:use|guna)\b[^.!?\n]{0,15}\b(?:new account details|akaun baru)\b",
    ],
    "link": [
        # Endings the older link rule does not know. Well-known sites are skipped.
        r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:live|one|link|app|io|gd|us|biz|tk|pw|buzz|club|store|page|web|support|example)\b(?:/\S*)?",
        r"\b(?:scan|imbas)\b[^.!?\n]{0,15}\b(?:qr|kod qr|qr code)\b",
    ],
}

# Honest companies write these too, so they only count when the message also has a link
# or asks for something.
NAMES_A_COMPANY = {
    "authority": [
        rf"\b{BRANDS}\b(?: bank)?",
        r"\bdear (?:valued |our )?(?:\w+ )?(?:customer|user|subscriber|member|client|pelanggan)\b",
        r"\bpelanggan yang dihormati\b",
        # A sender's name at the start, such as "Eflow: We noticed..."
        r"\A\W{0,3}(?!(?:hi|hey|hello|note|reminder|fyi|ps|me|you|buyer|seller|voice note|mum|mom|dad|mak|ayah)\b)(?-i:[A-Z])[\w&.'-]*(?: (?-i:[A-Z])[\w&.'-]*){0,3}\s?:(?=\s)",
    ],
}
WEAK_PATTERNS = {
    "fear": [
        r"\bif (?:this|it) (?:was|is) ?n(?:o|')?t (?:you|done by you)\b|\bif not (?:you|done by you)\b",
        r"\bif you (?:did|do) ?n(?:o|')?t (?:recogni[sz]e|authori[sz]e|make|request)\b",
        r"\b(?:new|unknown) (?:device|payee|log-?in)\b",
    ],
    "reward": [r"\b(?:tax )?refund\b"],
    "request": [r"\b(?:log|sign) ?in\b"],
}

# "We never ask for money" and "Tiada bayaran" are not requests or threats.
NEGATED = re.compile(
    r"\b(?:never|not|no|don'?t|won'?t|avoid|without|jangan|tidak|tak|tiada|usah|elakkan)\b[^.!?\n]{0,25}$",
    re.I,
)
CODE = re.compile(r"\b(?:codes?|kod|otp|tac|pin|passwords?|kata laluan)\b", re.I)
CAN_BE_NEGATED = {"request", "fear", "authority", "urgency"}
KEEPS_ITS_NOT = {"keep_secret", "fake_authority"}  # "do not tell anyone" is itself the trick


@dataclass(frozen=True)
class Trick:
    name: str
    start: int
    end: int


def tidy_with_positions(text: str) -> tuple[str, list[tuple[int, int]]]:
    """Clean the text as analyzer.tidy() does, and remember where each letter came from.

    A letter and its accents are cleaned together, because Unicode may join them into one.
    """
    letters, places = [], []
    for match in re.finditer(r"(?s).[\u0300-\u036f\u3099\u309a]*", text):
        for letter in unicodedata.normalize("NFKC", match.group()):
            if letter in "\n\t" or unicodedata.category(letter) not in ("Cf", "Cc"):
                letters.append(letter)
                places.append(match.span())
    clean = "".join(letters)
    first = len(clean) - len(clean.lstrip())
    last = len(clean.rstrip())
    return clean[first:last], places[first:last]


def read_with_positions(text: str, dictionary=None) -> tuple[str, list[tuple[int, int]]]:
    """Clean the text and undo disguises such as "0TP", still knowing where each letter was."""
    clean, places = tidy_with_positions(text)
    if not dictionary:
        return clean, places
    readable, kept = undo_disguises(clean, dictionary)
    return readable, [places[i] for i in kept]


def join_overlaps(tricks: list[Trick]) -> list[Trick]:
    """Join overlapping phrases of the same trick. Different tricks stay separate."""
    joined: list[Trick] = []
    for trick in sorted(tricks, key=lambda t: (t.name, t.start, t.end)):
        last = joined[-1] if joined else None
        if last and last.name == trick.name and trick.start < last.end:
            joined[-1] = Trick(last.name, last.start, max(last.end, trick.end))
        else:
            joined.append(trick)
    return sorted(joined, key=lambda t: (t.start, TRICKS.index(t.name)))


def find_tricks(text: str, dictionary=None) -> list[Trick]:
    """Find trick phrases, with their exact positions in the original text."""
    clean, places = read_with_positions(text, dictionary)
    found = []
    for warning in find_warnings(clean):
        name = TRICK_OF_RULE.get(warning.name)
        if name == "fear" and CODE.search(clean[warning.start : warning.end]):
            continue  # "don't tell this code to anyone" is good advice, not a threat
        if name and (warning.name in KEEPS_ITS_NOT or not is_negated(name, clean, warning.start)):
            found.append(Trick(name, warning.start, warning.end))
    found += match_patterns(EXTRA_PATTERNS, clean)
    if any(trick.name in ("link", "request") for trick in found):
        found += match_patterns(WEAK_PATTERNS, clean)
    # Naming a company is only a trick when the message also pushes you in some way.
    if any(trick.name != "link" for trick in found):
        found += match_patterns(NAMES_A_COMPANY, clean)
    return [
        Trick(t.name, places[t.start][0], places[t.end - 1][1])
        for t in join_overlaps([trim(t, clean) for t in found])
    ]


def match_patterns(groups: dict[str, list[str]], text: str) -> list[Trick]:
    return [
        Trick(name, *match.span())
        for name, patterns in groups.items()
        for pattern in patterns
        for match in re.finditer(pattern, text, re.I)
        if not is_negated(name, text, match.start())
        and not (name == "link" and check_link(match.group()) is None)
    ]


def is_negated(name: str, text: str, start: int) -> bool:
    return name in CAN_BE_NEGATED and NEGATED.search(text[:start]) is not None


def trim(trick: Trick, text: str) -> Trick:
    """Leave out spaces at either end of a phrase."""
    phrase = text[trick.start : trick.end]
    start = trick.start + len(phrase) - len(phrase.lstrip())
    return Trick(trick.name, start, start + len(phrase.strip()))


def split_into_parts(text: str, tricks: list[Trick]) -> list[tuple[str, list[str]]]:
    """Cut the text wherever a trick starts or ends: [("Pay ", []), ("now", ["urgency"])].

    Words shared by two tricks become one part with both names. Joining the parts always
    gives back the original text.
    """
    cuts = sorted({0, len(text), *(t.start for t in tricks), *(t.end for t in tricks)})
    return [
        (text[start:end], [n for n in TRICKS if any(t.name == n and t.start <= start and end <= t.end for t in tricks)])
        for start, end in zip(cuts, cuts[1:])
    ]


# The word model sees these marks instead of the real link, amount or number.
MARKS = {
    "linktoken": "link",
    "moneytoken": "money",
    "longnumbertoken": "long_number",
    "numbertoken": "number",
}


def find_ai_words(text: str, word_model, dictionary=None, limit: int = 6) -> list[dict]:
    """List the words that raised the word model's score most.

    Each word or word pair adds (its TF-IDF value x its weight) to the score. A pair's share
    is split between its two words. This explains the word model only, which is a quarter of the AI.
    """
    clean, _ = read_with_positions(text, dictionary)
    vectorizer, classifier = word_model
    values = vectorizer.transform([drop_known_links(clean)])
    names, weights = vectorizer.get_feature_names_out(), classifier.coef_[0]

    shares: dict[str, float] = {}
    for column, value in zip(values.indices, values.data):
        words = names[column].split()
        for word in words:
            shares[word] = shares.get(word, 0.0) + float(value * weights[column]) / len(words)

    raised = sorted(((s, w) for w, s in shares.items() if s > 0), reverse=True)[:limit]
    return [{"word": w, "kind": MARKS.get(w, "word"), "share": round(s, 4)} for s, w in raised]
