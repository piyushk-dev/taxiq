"""Compute one taxpayer's tax, with the working and its sections in both Acts."""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from taxiq.engine.model import Profile
from taxiq.rules.backend import Concrete
from taxiq.rules.citations import sections
from taxiq.rules.compute import tax_liability
from taxiq.rules.packs import RulePack, get_pack


@dataclass
class TraceLine:
    key: str
    label: str
    amount: Fraction
    sections: dict[str, str | None]

    def to_dict(self) -> dict:
        return {"key": self.key, "label": self.label, "amount": _money(self.amount), "sections": self.sections}


@dataclass
class Result:
    tax_year: str
    act: str
    regime: str
    tax: int
    tds: int
    trace: list[TraceLine]
    out_of_scope: list[str] = field(default_factory=list)

    @property
    def refund(self) -> int:
        """Positive: refund due. Negative: tax still to pay."""
        return self.tds - self.tax

    def value(self, key: str) -> Fraction:
        for line in self.trace:
            if line.key == key:
                return line.amount
        raise KeyError(key)

    def to_dict(self) -> dict:
        return {
            "tax_year": self.tax_year,
            "act": self.act,
            "regime": self.regime,
            "tax": self.tax,
            "tds": self.tds,
            "refund": self.refund,
            "out_of_scope": self.out_of_scope,
            "trace": [line.to_dict() for line in self.trace],
        }


def _money(x: Fraction) -> int | float:
    return int(x) if x.denominator == 1 else round(float(x), 2)


def scope_issues(p: Profile, pack: RulePack) -> list[str]:
    issues = []
    if not p.resident:
        issues.append("Non-residents are out of scope.")
    if p.capital_gains:
        issues.append("Capital gains are not encoded yet (a stretch goal).")
    if p.age >= 60:
        issues.append("Senior citizen slabs are not encoded yet.")
    if p.professional_receipts > pack.presumptive_receipts_limit:
        issues.append("Professional receipts above ₹50 lakh exceed the presumptive scheme.")
    gross = p.salary + p.professional_receipts + p.savings_interest + p.deposit_interest + p.other_income
    if gross > pack.surcharge_threshold:
        issues.append("Income above ₹50 lakh attracts surcharge, which is not encoded yet.")
    return issues


def compute(profile: Profile, tax_year: str = "2026-27", regime: str = "new") -> Result:
    pack = get_pack(tax_year)
    B = Concrete()
    tax = tax_liability(B, profile, pack, regime)
    trace = [TraceLine(s.key, s.label, s.amount, sections(s.rule)) for s in B.trace]
    return Result(
        tax_year=tax_year,
        act=pack.act,
        regime=regime,
        tax=int(tax),
        tds=profile.tds,
        trace=trace,
        out_of_scope=scope_issues(profile, pack),
    )


def compare_regimes(profile: Profile, tax_year: str = "2026-27") -> dict:
    new = compute(profile, tax_year, "new")
    old = compute(profile, tax_year, "old")
    better = "new" if new.tax <= old.tax else "old"
    return {"new": new.tax, "old": old.tax, "better": better, "saving": abs(new.tax - old.tax)}


def take_home(salary: int, tax_year: str = "2026-27", regime: str = "new") -> int:
    """Salary minus tax, for a salary-only taxpayer."""
    return salary - compute(Profile(salary=salary), tax_year, regime).tax
