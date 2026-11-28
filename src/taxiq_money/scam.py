"""Is this offer or call a scam? Checks the signs that India's cyber-crime cases share."""

from __future__ import annotations

from taxiq_money.answer import Answer, optional, pct

HELPLINE = "1930"
PORTAL = "https://cybercrime.gov.in"
CHAKSHU = "https://sancharsaathi.gov.in/sfc/"
SEBI_CHECK = "https://www.sebi.gov.in/intermediaries.html"
RBI_NBFC = "https://www.rbi.org.in/Scripts/BS_NBFCList.aspx"

# Each sign: (key, what the person saw, why it matters, hard sign?)
SIGNS = [
    ("pay_to_receive", "They ask you to pay first to get a prize, refund, job or loan.", "Real refunds and prizes never need a payment from you.", True),
    ("officials_video", "Someone says they are police, CBI, customs or a court, on a phone or video call.", "Officials do not question or arrest anyone over a call. A digital arrest is always a scam.", True),
    ("parcel", "A courier or customs call says a parcel in your name has drugs or fake passports.", "This is how most digital-arrest scams start. Couriers do not call to report crimes.", True),
    ("share_codes", "They ask for an OTP, your UPI PIN, or to install a screen-sharing app.", "You never enter a UPI PIN to receive money. An OTP lets them take money out.", True),
    ("task_deposit", "You earn small amounts for tasks (likes, reviews), then they ask you to deposit money.", "This is the most common 'part-time job' scam.", True),
    ("safe_account", "They ask you to move your money to a safe account or a verification account.", "No bank, police or regulator asks you to move money to keep it safe.", True),
    ("tips_group", "A WhatsApp or Telegram group shares 'sure-shot' stock tips or IPO allotments.", "Fake investment schemes caused most reported cyber-fraud losses in India in 2025.", True),
    ("unknown_app", "They want you to trade on an app or website that is not your broker's.", "Fake trading apps show profits you can never withdraw.", True),
    ("kyc_link", "An SMS says your account or SIM will be blocked unless you update KYC through a link.", "Banks do not block accounts through SMS links.", True),
    ("urgency", "They push you to act now and tell no one.", "Pressure and secrecy stop you from checking.", False),
    ("unregistered", "The adviser or company cannot show a SEBI or RBI registration.", "Anyone giving paid stock tips must be SEBI-registered. Lenders must be RBI-registered.", False),
]


def check(signs: list | dict | None = None, promised_return_pct: float = 0, return_period: str = "year", guaranteed: bool = False, already_paid: bool = False) -> Answer:
    """Score the signs a person ticked and the return they were promised."""
    picked = {k for k, v in signs.items() if v} if isinstance(signs, dict) else set(signs or [])
    hard, soft = [], []
    for key, seen, why, is_hard in SIGNS:
        if key in picked:
            (hard if is_hard else soft).append((seen, why))
    p = optional(promised_return_pct, "the return they promised")
    yearly = ((1 + p / 100) ** 12 - 1) * 100 if return_period == "month" else p
    if p:
        if guaranteed and yearly >= 15:
            hard.append((f"They promise a guaranteed {pct(p)} a {return_period}.", f"That is {pct(yearly, 0)} a year. A bank FD pays about 7%. Nobody can guarantee much more."))
        elif yearly >= 24:
            hard.append((f"They promise {pct(p)} a {return_period}.", f"That is {pct(yearly, 0)} a year, far above what shares have paid over long periods."))
        elif guaranteed and yearly >= 10:
            soft.append((f"They promise a guaranteed {pct(p)} a {return_period}.", "A guarantee above FD rates needs a close look at who stands behind it."))

    a = Answer("Is this a scam?", "", working_title="Why", show_working=True)
    for seen, why in hard:
        a.work(seen, "Scam sign", why)
    for seen, why in soft:
        a.work(seen, "Warning", why)

    if already_paid:
        a.headline = f"Call {HELPLINE} now. Money reported in the first hour is the easiest to freeze."
        a.tone = "bad"
        a.action = {"label": f"Call {HELPLINE}", "href": f"tel:{HELPLINE}"}
        a.step("Call your bank's fraud line and block your cards and UPI.")
        a.step("File the complaint on cybercrime.gov.in with the transaction IDs and screenshots.", link=PORTAL, link_label="cybercrime.gov.in")
        a.step("Do not pay anyone who offers to get the money back for a fee. That is a second scam.")
    else:
        if hard:
            a.headline = "Stop. This matches a known scam pattern. Do not pay or share any code."
            a.tone = "bad"
        elif soft:
            a.headline = "Be careful. Check who they are before you pay anything."
            a.tone = "warn"
        else:
            a.headline = "None of the common scam signs match. Still check their registration before you pay."
        if picked & {"officials_video", "parcel"}:
            a.step("Hang up. Do not stay on any video call, and do not move money, whatever they threaten.")
            a.step("Tell your family now. These callers keep you alone and scared so you cannot check.")
        a.step("Do not pay, do not share an OTP or PIN, and do not install any app they send.")
        if picked & {"tips_group", "unknown_app", "unregistered"} or p:
            a.step("Check the company on SEBI's list yourself, not through a link they give.", link=SEBI_CHECK, link_label="SEBI's list")
        if picked & {"pay_to_receive", "unregistered"}:
            a.step("For a loan offer, check the lender on the RBI list.", link=RBI_NBFC, link_label="RBI list")
        a.step("Report the number or message on Chakshu so others get warned.", link=CHAKSHU, link_label="Chakshu")
        a.facts.append(f"Already lost money? Call {HELPLINE}, the national cyber-crime helpline, at once.")
    a.source("National Cyber Crime Reporting Portal", PORTAL)
    a.data = {"hard": len(hard), "soft": len(soft), "yearly_return": yearly}
    return a


def signs() -> list[dict]:
    """The list the app shows as tick boxes."""
    return [{"key": k, "text": seen, "hard": h} for k, seen, _, h in SIGNS]
