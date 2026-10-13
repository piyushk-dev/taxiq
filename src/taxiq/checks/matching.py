"""Decide whether two lines from different documents are the same income.

Names differ between documents ("STATE BANK OF INDIA" in AIS, "SBI Savings
A/c" on a bank certificate), so we compare normalised names and amounts.
This is the first, simple version; the plan is to treat it as an assignment
problem (Hungarian algorithm over similarity scores) once we have more cases.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

ALIASES = {
    "sbi": "state bank of india",
    "hdfc": "hdfc bank",
    "icici": "icici bank",
    "pnb": "punjab national bank",
    "bob": "bank of baroda",
}

NOISE = {"ltd", "limited", "pvt", "private", "the", "a", "c", "ac", "account", "savings", "sb", "fd", "fixed", "deposit", "no", "bank", "of"}


def normalise(name: str) -> str:
    words = re.sub(r"[^a-z0-9 ]", " ", name.lower()).split()
    expanded = " ".join(ALIASES.get(w, w) for w in words).split()
    kept = [w for w in expanded if w not in NOISE and not w.isdigit()]
    return " ".join(dict.fromkeys(kept))  # drop repeats, keep order


def name_similarity(a: str, b: str) -> float:
    na, nb = normalise(a), normalise(b)
    if not na or not nb:
        return 0.0
    if na in nb or nb in na:
        return 1.0
    return SequenceMatcher(None, na, nb).ratio()


def same_income(a_source: str, a_amount: int, b_source: str, b_amount: int, tolerance: int = 10) -> bool:
    return abs(a_amount - b_amount) <= tolerance and name_similarity(a_source, b_source) >= 0.75
