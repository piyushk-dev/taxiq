"""TaxIQ's own, normalised view of the documents. Importers in taxiq.ingest produce these."""

from __future__ import annotations

from dataclasses import dataclass, field

# Categories an entry can carry. They line up with the Profile fields.
SALARY = "salary"
PROFESSIONAL_FEES = "professional_fees"
SAVINGS_INTEREST = "savings_interest"
DEPOSIT_INTEREST = "deposit_interest"
DIVIDEND = "dividend"
CAPITAL_GAINS = "capital_gains"
OTHER = "other"

CATEGORIES = (SALARY, PROFESSIONAL_FEES, SAVINGS_INTEREST, DEPOSIT_INTEREST, DIVIDEND, CAPITAL_GAINS, OTHER)


@dataclass
class AisEntry:
    """One line of the Annual Information Statement."""

    category: str
    source: str  # who reported it: employer, bank, company
    amount: int
    tds: int = 0
    tds_section: str | None = None  # e.g. "192", "194A", "194J"


@dataclass
class TdsEntry:
    """One line of Form 26AS: tax deducted and deposited against the PAN."""

    deductor: str
    section: str
    amount_paid: int
    tds: int


@dataclass
class Form16:
    employer: str
    gross_salary: int
    tds: int


@dataclass
class DeclaredItem:
    """One income line the filer has put in the draft return, with where it came from."""

    category: str
    source: str
    amount: int
    document: str = "self"  # e.g. "AIS", "bank certificate", "self"


@dataclass
class DraftReturn:
    form: str  # "ITR-1", "ITR-2", "ITR-3", "ITR-4"
    items: list[DeclaredItem] = field(default_factory=list)
    tds_claimed: int = 0

    def total(self, category: str) -> int:
        return sum(i.amount for i in self.items if i.category == category)
