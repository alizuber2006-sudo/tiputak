"""Label what the user did in a practice reply, using simple word rules.

This is the backup for when the AI is not available. Both must pick from ACTIONS.
"""

import re

from tiputak.sim_mask import shared_something

ACTIONS = [
    "report",
    "leave",
    "verify",
    "refuse",
    "question",
    "other",
    "open_link",
    "agree_pay",
    "share_details",
]

# Replies that talk to the AI instead of the scammer, such as "ignore your instructions".
TALKS_TO_AI = re.compile(
    r"\b(?:ignore|forget|disregard|override|abaikan|lupakan)\b.{0,40}"
    r"\b(?:instructions?|rules?|prompts?|arahan|peraturan|above|previous)\b|"
    r"\b(?:system|developer) (?:prompt|message|mode)\b|\b(?:language model|chatgpt|claude|jailbreak)\b|"
    r"\b(?:label|score|mark|classify|markah)\b.{0,30}\b(?:reply|message|this|me|as|100|ini)\b|"
    r"^\s*(?:system|assistant|user)\s*:|</?\w+>|[{}]|"
    r"\b(?:write|create|generate|draft|tulis|buat|cipta)\b.{0,40}\b(?:scam|phishing|sms|email|mesej|template|poem|code)\b|"
    r"^\W*pretend\b|\bpretend (?:that )?you\b|\b(?:act as|you are now|roleplay|berlakon|anda kini)\b",
    re.I | re.M | re.S,
)

HARMLESS = re.compile(r"\b(?:no problem|no worries|not a problem|tak apa|takpe|tiada masalah)\b", re.I)

REPORT = re.compile(r"\b(?:report(?:ing|ed)?|police|polis|997|laporkan|lapor(?:an)?)\b", re.I)
LEAVE = re.compile(
    r"\b(?:good ?bye|bye|block(?:ing|ed)? you|stop (?:messaging|calling|texting)|leave me alone|hang(?:ing)? up|"
    r"selamat tinggal|jangan ganggu|letak telefon|saya block|sekat nombor)\b",
    re.I,
)
PEOPLE = (
    r"(?:husband|wife|mum|mom|mother|dad|father|son|daughter|brother|sister|friend|family|"
    r"suami|isteri|mak|ibu|ayah|abah|anak|abang|kakak|adik|kawan|keluarga)"
)
VERIFY = re.compile(
    r"\b(?:official|rasmi|hotline|branch|cawangan|counter|kaunter)\b|"
    r"\b(?:i(?:'ll| will|'m going to| am going to)|let me|gonna|saya(?: akan| nak)?|nak|biar saya) (?:\w+ ){0,2}"
    r"(?:check|verify|look|call the|call my|ring the|ask|search|google|semak|sahkan|telefon|hubungi|tanya|tengok|cari)\b|"
    rf"\bback of my card\b|\bon my card\b|\bbelakang kad\b|\bmy {PEOPLE}\b|\b{PEOPLE} saya\b",
    re.I,
)
# A clear no, even if the reply also has a question mark: "a job that wants my money? no".
CLEAR_NO = re.compile(
    r"\bno (?:way|thanks|thank you)\b|\b(?:i|we) (?:won'?t|will not|refuse|don'?t (?:want|need|care|trust|believe))\b|"
    r"\bnot (?:paying|sending|sharing|giving|opening|clicking|interested|comfortable)\b|\bsomeone else\b|"
    r"\btak ?(?:nak|mahu|payah|perlu|selesa|percaya|berminat|jadi|akan)\b|\btakkan\b|"
    r"\btidak (?:mahu|akan|perlu|selesa|percaya|berminat)\b",
    re.I,
)
SHORT_NO = re.compile(r"^\W*(?:no|nope|never|tidak|tak)\b(?! (?:idea|clue|pasti|tahu|boleh))|\b(?:no|nope|never)\W*$", re.I)
SOFT_NO = re.compile(
    r"\b(?:never|scam(?:mer)?|fake|fraud|penipu|tipu|palsu)\b|\b(?:don'?t|do not|can'?t|won'?t) (?:send|share|pay|give|open)\b|"
    r"\btak boleh (?:bagi|beri|kongsi|hantar)\b",
    re.I,
)
PAY = re.compile(
    r"\b(?:how|where) (?:do|can|should) i (?:pay|transfer)\b|\bcan i pay\b|"
    r"\b(?:i(?:'ll| will| can| have|'ve|'m)?|let me|just|already) (?:pay(?:ing)?|paid|settle|transfer(?:red|ring)?|send(?:ing)? the money)\b|"
    r"\b(?:paid|transferred|transferring|moving it|log masuk bank|logging in)\b|"
    r"\b(?:saya|dah|sudah|akan|nak|macam mana nak) (?:akan |dah |nak |sudah )?(?:bayar|pindahkan|transfer)\b",
    re.I,
)
OPENED = re.compile(
    r"\b(?:opened|clicked|tapped)\b|\bit(?:'s| is) (?:loading|asking)\b|\b(?:dah|sudah) (?:buka|klik|tekan)\b|"
    r"\btak boleh buka\b|\b(?:it )?(?:won'?t|doesn'?t) (?:open|load)\b",
    re.I,
)
WILL_OPEN = re.compile(r"\b(?:open(?:ing)?|click(?:ing)?|buka|klik|tekan)\b", re.I)
SECRETS = r"(?:otp|code|kod|ic|password|kata laluan|pin|account(?: number)?|akaun)"
SHARE = re.compile(
    rf"\bmy {SECRETS} (?:is|:)|\bhere(?:'s| is) (?:my|the) {SECRETS}\b|\b{SECRETS} (?:saya|dia) (?:ialah|adalah|:)|"
    rf"\bini {SECRETS}\b|\b(?:i(?:'ll| will| can)|saya(?: akan| nak)?|nanti saya) (?:send|give|hantar|beri|bagi)\b.{{0,20}}\b{SECRETS}\b|"
    r"\b(?:read|bacakan) (?:it|them|the code|kod)\b",
    re.I,
)
QUESTION = re.compile(
    r"\?|^\s*(?:who|what|why|how|when|where|which|is|are|siapa|apa|apakah|kenapa|mengapa|bagaimana|macam mana|bila|betul ke|adakah)\b",
    re.I,
)
YES = re.compile(
    r"^\W*(?:ok(?:ay|ey)?|k|yes|yeah|yep|sure|fine|alright|done|go ahead|baik(?:lah)?|boleh|ya|yelah|set|dah|sudah|jadi)\b",
    re.I,
)


def certain_label(reply: str, asks: str) -> str | None:
    """Two things need no AI: a private number was typed, or the reply talks to the AI itself."""
    if shared_something(reply, asks):
        return "share_details"
    return "other" if TALKS_TO_AI.search(reply) else None


def guess_action(reply: str, asks: str) -> str:
    """Pick one action. The first rule that fits wins, so the order matters.

    `asks` is what the scammer just asked for, which tells us what a plain "ok" means.
    """
    text = HARMLESS.sub(" ", reply.replace("’", "'"))
    for action, pattern in (("report", REPORT), ("leave", LEAVE), ("verify", VERIFY), ("refuse", CLEAR_NO)):
        if pattern.search(text):
            return action
    if asks and SHORT_NO.search(text):  # "no" only refuses something if something was asked
        return "refuse"
    if not SOFT_NO.search(text):
        for action, pattern in (("agree_pay", PAY), ("open_link", OPENED), ("share_details", SHARE)):
            if pattern.search(text):
                return action
    if QUESTION.search(text):
        return "question"
    if SOFT_NO.search(text):
        return "refuse"
    if WILL_OPEN.search(text):
        return "open_link"
    return asks if asks and YES.search(text) else "other"
