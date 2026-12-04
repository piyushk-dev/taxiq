"""Is this message a scam? Trained models read the text.

Two models score each message, and the answer uses their average:
- TaxIQ's own model: logistic regression on words and word pairs, trained on Indian scam
  and genuine messages (data/messages.tsv, scripts/train_models.py). It runs here.
- An open-source sentence model (all-MiniLM-L6-v2) that the app runs in the browser, with
  a logistic regression on top, trained on the same messages. The app passes its score in
  as `model_score`. Without it, as in the MCP server, TaxIQ's own model decides alone.
A few hard signs, such as a request for an OTP or a screen-sharing app, always mean a scam.
"""

from __future__ import annotations

import math
import re

from taxiq_money.answer import Answer

URL = re.compile(r"(https?://\S+|www\.\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|in|co|net|org|online|site|top|click|club|xyz|info|apk|me|ly|io|link|live)\b(?:/\S*)?)", re.I)
SHORTENERS = ("bit.ly", "tinyurl", "goo.gl", "t.co", "rb.gy", "cutt.ly", "is.gd", "shorturl")
PHONE = re.compile(r"(?<!\d)(?:\+?91[- ]?)?[6-9]\d{9}(?!\d)")
TOLL_FREE = re.compile(r"\b1800[- ]?[\dx]{3}[- ]?[\dx]{4}\b", re.I)
MONEY = re.compile(r"(?:rs\.?|inr|₹)\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?(?:lakh|crore|rupees|रुपये)", re.I)
WORD = re.compile(r"[a-z]+|[ऀ-ॿ]+")

# What the special tokens mean, for the explanation.
SPECIAL = {
    "<link>": "a link",
    "<short_link>": "a short link that hides where it goes",
    "<apk_link>": "a link to an app file (APK)",
    "<hyphen_link>": "a web address with hyphens, a common way to look like a real company",
    "<phone>": "a mobile number to call or message",
    "<toll_free>": "a toll-free number",
    "<money>": "an amount of money",
}

# Common words that push a score but explain nothing to a reader.
WEAK = {"your", "this", "that", "with", "will", "have", "from", "dear", "please", "today", "here", "them", "they", "aapka", "aapke", "hai",
        "avoid", "been", "into", "about", "also", "just", "more", "only", "need", "make", "must", "after", "before", "were", "what",
        "when", "which", "would", "could", "should", "there", "their", "then", "than", "being", "kindly", "sir", "madam",
        "दिया", "किया", "गया", "आपका", "आपके", "आपको", "है", "हैं", "का", "की", "के", "को", "में", "से", "और", "यह", "कर", "करें", "लिए"}
# Short words that make a word pair say nothing, such as "will be" or "to avoid".
STOP = WEAK | {"to", "be", "is", "the", "of", "in", "on", "for", "and", "or", "you", "we", "it", "as", "at", "by", "an", "are", "was",
               "has", "now", "get", "can", "may", "our", "us", "ka", "ki", "ke", "ko", "se", "aap", "hi", "if", "do", "so", "my", "me",
               "because", "since", "until", "while", "very", "all", "any"}

NOT = r"(?<!not )(?<!never )(?<!n't )(?<!mat )"
HARD = [
    (re.compile(NOT + r"\b(?:share|tell|send|give|enter|reply with|forward|bata\w*|bhej\w*)\b[^.!?]{0,30}\b(?:otp|pin|cvv|password|ओटीपी|पिन)\b", re.I),
     "It asks for an OTP, PIN, CVV or password. No bank, company or officer ever asks for these."),
    (re.compile(r"\b(?:any ?desk|team ?viewer|quick ?support|rustdesk|share (?:your|the) screen|screen ?share)\b", re.I),
     "It asks you to install a screen-sharing app or share your screen. That gives a stranger control of your phone."),
    (re.compile(r"\.apk\b", re.I), "It sends an app file (APK) outside the Play Store. These apps read your messages and OTPs."),
    (re.compile(r"\bdigital arrest\b|\b(?:video|skype|whatsapp) call\b[^.!?]{0,60}\b(?:arrest|police|cbi|customs|court)\b|\b(?:arrest|police|cbi|customs)\b[^.!?]{0,60}\b(?:video|skype) call\b", re.I),
     "It threatens arrest over a call. Police, CBI and customs never question people on video calls or ask for money."),
    (re.compile(r"\b(?:safe|verification|rbi) account\b", re.I), "It asks you to move money to a safe or verification account. No such account exists."),
    (re.compile(r"\b(?:part[- ]?time|work from home|home[- ]based|online job|daily (?:income|earning|payment|salary)|weekly (?:income|payment|salary)|salary\b[^.!?]{0,40}\b(?:daily|weekly|per day))\b"
                r"(?=[\s\S]*(?:wa\.me|t\.me|telegram|whatsapp|per day|per task|daily|weekly|like (?:videos|youtube)|rate (?:hotels|products)))", re.I),
     "It offers easy part-time work with daily or weekly pay, through WhatsApp or Telegram. This is the task scam: they pay a little at first, then ask you to pay in."),
    (re.compile(r"\b(?:upi )?pin\b[^.!?]{0,40}\b(?:to receive|to get|receive)\b|\b(?:receive|get)\b[^.!?]{0,40}\b(?:enter|put)\b[^.!?]{0,20}\bpin\b", re.I),
     "It says you must enter your UPI PIN to receive money. A PIN only ever sends money out of your account."),
]

CHAKSHU = "https://sancharsaathi.gov.in/sfc/"
PORTAL = "https://cybercrime.gov.in"


def tokens(text: str) -> list[str]:
    """Words, word pairs and a few special tokens. Training and the app use the same function."""
    t = text.lower()
    out: list[str] = []
    for m in URL.findall(t):
        out.append("<link>")
        if any(s in m for s in SHORTENERS):
            out.append("<short_link>")
        if ".apk" in m:
            out.append("<apk_link>")
        if "-" in re.sub(r"^https?://", "", m).split("/")[0]:
            out.append("<hyphen_link>")
    t = URL.sub(" ", t)
    if PHONE.search(t):
        out.append("<phone>")
    t = PHONE.sub(" ", t)
    if TOLL_FREE.search(t):
        out.append("<toll_free>")
    if MONEY.search(t):
        out.append("<money>")
    words = [w for w in WORD.findall(t) if len(w) > 1]
    return out + words + [f"{a} {b}" for a, b in zip(words, words[1:])]


def features(text: str) -> dict[str, float]:
    """Each distinct token once, scaled so long and short messages weigh the same."""
    toks = set(tokens(text))
    return {t: 1 / math.sqrt(len(toks)) for t in toks} if toks else {}


def _sigmoid(z: float) -> float:
    return 1 / (1 + math.exp(-z)) if z > -60 else 0.0


def _model():
    from taxiq_money import _message_model  # written by scripts/train_models.py

    return _message_model


def own_score(text: str) -> tuple[float, list[tuple[str, float]]]:
    """TaxIQ's own model: the chance the message is a scam, and each token's push."""
    M = _model()
    f = features(text)
    push = [(k, M.WEIGHTS.get(k, 0.0) * v) for k, v in f.items()]
    return _sigmoid(M.BIAS + sum(p for _, p in push)), sorted(push, key=lambda kv: -kv[1])


DELIVERY = re.compile(r"\bdelivery (?:agent|partner|executive|person|boy)\b", re.I)


def hard_signs(text: str) -> list[str]:
    signs = [(rx, why) for rx, why in HARD]
    if DELIVERY.search(text):  # a delivery OTP is meant to be told to the person at the door
        signs = signs[1:]
    return [why for rx, why in signs if rx.search(text)]


def _readable(token: str) -> str:
    return SPECIAL.get(token, f"“{token}”")


def message_check(text: str, model_score: float | None = None) -> Answer:
    """Score a pasted SMS, WhatsApp or email message and say what to do."""
    text = (text or "").strip()
    if len(text) < 12:
        raise ValueError("Paste the whole message, not just a few words.")
    M = _model()
    own, push = own_score(text)
    scores = [own] + ([float(model_score)] if model_score is not None else [])
    score = sum(scores) / len(scores)
    hard = hard_signs(text)
    if hard:
        score = max(score, 0.95)
    points = round(score * 100)
    if score >= 0.7:
        a = Answer("Message check", "This message looks like a scam. Do not click, call or reply.", tone="bad")
    elif score >= 0.4:
        a = Answer("Message check", "This message has signs of a scam. Check it with the company before you do anything.", tone="warn")
    elif score >= 0.2:
        a = Answer("Message check", "Not sure. It has few scam signs, but the models can miss a new trick. Check it yourself before you click, call or pay.")
    else:
        a = Answer("Message check", "The models found no common scam signs. Still, check before you click a link, call a number or pay.")
    a.figure("Scam score", f"{points} out of 100", "0 looks normal, 100 is surely a scam")
    for why in hard:
        a.facts.append(why)
    words: list[str] = []
    for k, p in push:
        if p <= 0.05 or len(words) == 4:
            continue
        parts = k.split(" ")
        if k in SPECIAL:
            words.append(k)
        elif len(parts) == 2 and not any(w in STOP for w in parts) and not any(w in words for w in parts):
            words.append(k)
        elif len(parts) == 1 and len(k) >= 4 and k not in STOP and not any(k in w.split(" ") for w in words):
            words.append(k)
    if words and score >= 0.4:
        a.facts.insert(0, f"What gave it away: {', '.join(_readable(w) for w in words)}.")
    a.working_title = "How the models scored it"
    a.work("TaxIQ's own model", f"{round(own * 100)} out of 100", f"logistic regression, trained on {M.EVAL['messages']} Indian messages")
    if model_score is not None:
        a.work("Open-source model", f"{round(float(model_score) * 100)} out of 100", "all-MiniLM-L6-v2 sentence model, run in your browser")
    else:
        a.work("Open-source model", "not used", "it runs only in the app, after it loads")
    a.work("Hard signs", str(len(hard)), "each one makes the score at least 95")
    a.work("Final score", f"{points} out of 100", "the average of the models" if model_score is not None else "TaxIQ's own model")
    if score >= 0.2:
        a.step("Do not click the link, call the number, reply or install anything it asks for"
               + ("." if score >= 0.7 else " until you have checked."))
        a.step("To check, call the bank or company on the number from its official website or the back of your card.")
        a.step("Report the message on Chakshu so the number gets blocked for others.", link=CHAKSHU, link_label="Chakshu")
        a.step("If you already paid or shared a code, call 1930 now. Then file the complaint on cybercrime.gov.in.", link=PORTAL, link_label="cybercrime.gov.in")
        if score >= 0.7:
            a.action = {"label": "Paid or shared a code? Call 1930", "href": "tel:1930"}
    else:
        a.step("Even so, never share an OTP, PIN or password, and pay bills only in the official app.")
    a.facts.append(f"In tests on messages it had not seen, TaxIQ's own model was right {M.EVAL['own_accuracy']:.0f}% of the time"
                   + (f", and the two models together {M.EVAL['both_accuracy']:.0f}%." if model_score is not None else "."))
    a.assumptions.append("The models learnt from a few hundred messages. A new trick can fool them. When in doubt, treat a message as a scam.")
    a.source("Chakshu, Sanchar Saathi (Department of Telecommunications)", CHAKSHU)
    a.source("National Cyber Crime Reporting Portal", PORTAL)
    a.data = {"score": score, "own": own, "model": model_score, "hard": len(hard)}
    return a
