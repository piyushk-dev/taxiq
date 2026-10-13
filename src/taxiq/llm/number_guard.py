"""The number guard.

Every number a language model writes in an explanation must already exist in
the engine's working. If even one does not, the explanation is rejected and
rewritten (and after two failures we show the plain template explanation).

Handles Indian formats: "₹12,10,000", "12.1 lakh", "1210000" and "Rs 12,10,000"
are all the same number. Section numbers ("section 87A") and tax years
("2026-27") are checked separately from amounts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction

from taxiq.engine.evaluator import Result
from taxiq.rules.citations import CITATIONS
from taxiq.rules.packs import get_pack

_SEC = r"\d+[A-Z]*(?:\([0-9a-z]+\))*"
SECTION_RE = re.compile(rf"\b(?:sections?|secs?\.?|ss?\.)\s*({_SEC}(?:\s*(?:,|&|and)\s*{_SEC})*)", re.IGNORECASE)
SECTION_SPLIT = re.compile(r"\s*(?:,|&|\band\b)\s*", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}(?:-\d{2})?\b")
FORM_RE = re.compile(r"\bITR-?\d\b|\bForm\s*(?:16|26AS)\b", re.IGNORECASE)
NUMBER_RE = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr|%)?", re.IGNORECASE)

SCALE = {"lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "lacs": 100_000, "crore": 10_000_000, "crores": 10_000_000, "cr": 10_000_000}


@dataclass
class GuardResult:
    ok: bool
    unknown_numbers: list[str] = field(default_factory=list)
    unknown_sections: list[str] = field(default_factory=list)


def extract(text: str) -> tuple[list[tuple[str, Fraction]], list[tuple[str, Fraction]], list[str]]:
    """Split text into (amounts, percentages, sections). Each amount keeps its original spelling."""
    sections = [s for m in SECTION_RE.finditer(text) for s in SECTION_SPLIT.split(m.group(1)) if s]
    cleaned = SECTION_RE.sub(" ", text)
    cleaned = FORM_RE.sub(" ", cleaned)
    cleaned = YEAR_RE.sub(" ", cleaned)

    amounts, percents = [], []
    for m in NUMBER_RE.finditer(cleaned):
        raw, unit = m.group(1), (m.group(2) or "").lower()
        value = Fraction(raw.replace(",", ""))
        if unit == "%":
            percents.append((m.group(0).strip(), value))
        else:
            amounts.append((m.group(0).strip(), value * SCALE.get(unit, 1)))
    return amounts, percents, sections


def allowed_values(result: Result, profile=None) -> tuple[set[Fraction], set[Fraction], set[str]]:
    """Every number the explanation may use: the working, the inputs and the rule constants."""
    pack = get_pack(result.tax_year)
    amounts = {line.amount for line in result.trace}
    amounts |= {Fraction(result.tax), Fraction(result.tds), Fraction(abs(result.refund))}
    if profile is not None:
        amounts |= {Fraction(v) for v in profile.to_dict().values() if isinstance(v, int) and not isinstance(v, bool)}
    regime = pack.regime(result.regime)
    amounts |= {Fraction(regime.standard_deduction), Fraction(regime.rebate_income_limit), Fraction(regime.rebate_max)}
    amounts |= {Fraction(s.upto) for s in regime.slabs if s.upto is not None}
    amounts.add(Fraction(10))  # "rounded to ₹10" (sections 288A and 288B)

    percents = {s.rate * 100 for s in regime.slabs} | {pack.cess_rate * 100, pack.presumptive_profit_share * 100}
    sections = {s.upper() for acts in CITATIONS.values() for s in acts.values() if s}
    return amounts, percents, sections


def _close(x: Fraction, allowed: set[Fraction]) -> bool:
    # "12.1 lakh" is a rounding of 12,10,000; allow the last shown digit of slack
    return any(abs(x - a) <= Fraction(1, 2) or (x >= 100_000 and abs(x - a) / x < Fraction(1, 1000)) for a in allowed)


def check(text: str, result: Result, profile=None) -> GuardResult:
    amounts, percents, sections = extract(text)
    ok_amounts, ok_percents, ok_sections = allowed_values(result, profile)
    bad = [raw for raw, v in amounts if not _close(v, ok_amounts)]
    bad += [raw for raw, v in percents if v not in ok_percents]
    bad_sections = [s for s in sections if s.upper() not in ok_sections]
    return GuardResult(ok=not bad and not bad_sections, unknown_numbers=bad, unknown_sections=bad_sections)
