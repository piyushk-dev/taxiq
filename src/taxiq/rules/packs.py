"""Rule packs: the numbers of the law for each tax year.

Rates did not change between tax year 2025-26 (Income-tax Act, 1961) and
2026-27 (Income-tax Act, 2025); Budget 2026 left the slabs unchanged. The packs
differ in which Act they cite. A new Budget means a new pack, never an edit to
an old one.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Slab:
    upto: int | None  # upper edge of the band; None = no limit
    rate: Fraction


@dataclass(frozen=True)
class Regime:
    name: str
    standard_deduction: int
    slabs: tuple[Slab, ...]
    slab_rule: str
    rebate_income_limit: int
    rebate_max: int
    marginal_relief: bool
    allows_deductions: bool  # 80C, 80D and 80TTA


@dataclass(frozen=True)
class RulePack:
    tax_year: str
    act: str  # "1961" or "2025"
    new: Regime
    old: Regime
    cess_rate: Fraction = Fraction(4, 100)
    presumptive_profit_share: Fraction = Fraction(1, 2)
    presumptive_receipts_limit: int = 50_00_000  # 75 lakh if almost all receipts are digital
    cap_80c: int = 1_50_000
    cap_80d_self: int = 25_000  # self and family, below 60
    cap_80tta: int = 10_000
    surcharge_threshold: int = 50_00_000  # surcharge above this is not encoded yet

    def regime(self, name: str) -> Regime:
        if name == "new":
            return self.new
        if name == "old":
            return self.old
        raise ValueError(f"Unknown regime {name!r}; use 'new' or 'old'")


def _pct(n: int) -> Fraction:
    return Fraction(n, 100)


NEW_REGIME = Regime(
    name="new",
    standard_deduction=75_000,
    slabs=(
        Slab(4_00_000, _pct(0)),
        Slab(8_00_000, _pct(5)),
        Slab(12_00_000, _pct(10)),
        Slab(16_00_000, _pct(15)),
        Slab(20_00_000, _pct(20)),
        Slab(24_00_000, _pct(25)),
        Slab(None, _pct(30)),
    ),
    slab_rule="slab_rates_new",
    rebate_income_limit=12_00_000,
    rebate_max=60_000,
    marginal_relief=True,
    allows_deductions=False,
)

OLD_REGIME_BELOW_60 = Regime(
    name="old",
    standard_deduction=50_000,
    slabs=(
        Slab(2_50_000, _pct(0)),
        Slab(5_00_000, _pct(5)),
        Slab(10_00_000, _pct(20)),
        Slab(None, _pct(30)),
    ),
    slab_rule="slab_rates_old",
    rebate_income_limit=5_00_000,
    rebate_max=12_500,
    marginal_relief=False,
    allows_deductions=True,
)

PACKS: dict[str, RulePack] = {
    "2025-26": RulePack("2025-26", "1961", NEW_REGIME, OLD_REGIME_BELOW_60),
    "2026-27": RulePack("2026-27", "2025", NEW_REGIME, OLD_REGIME_BELOW_60),
}


def get_pack(tax_year: str) -> RulePack:
    try:
        return PACKS[tax_year]
    except KeyError:
        raise ValueError(f"No rule pack for tax year {tax_year!r}; have {sorted(PACKS)}") from None
