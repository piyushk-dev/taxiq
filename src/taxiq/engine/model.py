"""What we know about one taxpayer for one tax year. All amounts in rupees."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class Profile:
    salary: int = 0  # gross salary, from Form 16
    professional_receipts: int = 0  # e.g. a stipend paid as professional fees (TDS under 194J)
    savings_interest: int = 0
    deposit_interest: int = 0  # FD and RD interest
    other_income: int = 0
    deductions_80c: int = 0  # old regime only
    deductions_80d: int = 0  # old regime only
    other_deductions: int = 0  # old regime only: HRA exemption, home-loan interest, already worked out
    tds: int = 0  # total TDS credited (Form 26AS)
    capital_gains: int = 0  # not encoded yet: flagged as out of scope
    age: int = 25
    resident: bool = True

    def to_dict(self) -> dict:
        return asdict(self)
