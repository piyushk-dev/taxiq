"""The pre-filing checks. Each returns findings: what is wrong, how serious, how to fix it."""

from __future__ import annotations

from dataclasses import dataclass, field

from taxiq.checks import documents as d
from taxiq.checks.documents import AisEntry, DraftReturn, Form16, TdsEntry
from taxiq.checks.itr_form import choose_itr_form
from taxiq.checks.matching import same_income
from taxiq.engine.model import Profile

FIX, INFO, STOP = "fix", "info", "stop"

# AIS category -> the Profile field it feeds
PROFILE_FIELD = {
    d.SALARY: "salary",
    d.PROFESSIONAL_FEES: "professional_receipts",
    d.SAVINGS_INTEREST: "savings_interest",
    d.DEPOSIT_INTEREST: "deposit_interest",
    d.DIVIDEND: "other_income",
    d.OTHER: "other_income",
    d.CAPITAL_GAINS: "capital_gains",
}


@dataclass
class Finding:
    check: str
    severity: str  # "fix", "info" or "stop"
    message: str
    amount: int | None = None
    sections: dict = field(default_factory=dict)


def profile_from_documents(ais: list[AisEntry], tds: list[TdsEntry], **extra) -> Profile:
    """What the department's own records say this person earned."""
    p = Profile(**extra)
    for e in ais:
        name = PROFILE_FIELD.get(e.category, "other_income")
        setattr(p, name, getattr(p, name) + e.amount)
    p.tds = sum(t.tds for t in tds)
    return p


def _salary_matches(ais, form16, draft):
    if form16 is None:
        return []
    ais_salary = sum(e.amount for e in ais if e.category == d.SALARY)
    if abs(ais_salary - form16.gross_salary) > 100:
        return [Finding("salary_matches", FIX, f"Form 16 shows salary of ₹{form16.gross_salary:,} but AIS shows ₹{ais_salary:,}. Another employer, or a revised Form 16?", ais_salary - form16.gross_salary)]
    return []


def _tds_claimable(tds, draft):
    available = sum(t.tds for t in tds)
    if draft.tds_claimed > available + 1:
        gap = draft.tds_claimed - available
        return [Finding("tds_claimable", FIX, f"You claim ₹{gap:,} more TDS than Form 26AS shows. That part of the refund will be held back.", gap)]
    return []


def _income_left_out(ais, draft):
    findings = []
    for category in (d.SALARY, d.PROFESSIONAL_FEES, d.SAVINGS_INTEREST, d.DEPOSIT_INTEREST, d.DIVIDEND, d.OTHER):
        reported = sum(e.amount for e in ais if e.category == category)
        declared = draft.total(category)
        if reported - declared > 100:
            label = category.replace("_", " ")
            findings.append(Finding("income_left_out", FIX, f"₹{reported - declared:,} of {label} is in your AIS but not in your return.", reported - declared))
    return findings


def _counted_twice(draft):
    findings = []
    items = draft.items
    for i, a in enumerate(items):
        for b in items[i + 1 :]:
            if a.category == b.category and a.document != b.document and same_income(a.source, a.amount, b.source, b.amount):
                findings.append(Finding("counted_twice", INFO, f"₹{a.amount:,} from {a.source} appears in both {a.document} and {b.document}. Count it once.", a.amount))
    return findings


def _right_form(profile, draft):
    choice = choose_itr_form(profile)
    if not choice.in_scope:
        return [Finding("within_scope", STOP, " ".join(choice.reasons) + " TaxIQ will prepare a summary for a CA.")]
    if draft.form != choice.form:
        return [Finding("right_form", FIX, f"Use {choice.form}, not {draft.form}. " + " ".join(choice.reasons), sections={"1961": "139", "2025": "263"})]
    return []


def run_checks(ais: list[AisEntry], tds: list[TdsEntry], draft: DraftReturn, form16: Form16 | None = None) -> list[Finding]:
    profile = profile_from_documents(ais, tds)
    findings = []
    findings += _right_form(profile, draft)
    findings += _income_left_out(ais, draft)
    findings += _tds_claimable(tds, draft)
    findings += _salary_matches(ais, form16, draft)
    findings += _counted_twice(draft)
    order = {STOP: 0, FIX: 1, INFO: 2}
    return sorted(findings, key=lambda f: order[f.severity])
