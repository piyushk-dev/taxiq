"""The tax computation, written once for both backends.

`p` is anything with the Profile fields. In concrete mode they are numbers; in
symbolic mode some of them are Z3 expressions. Do not use Python `if` on a
value derived from `p`: use B.ite, B.min or B.max so the solver can follow it.
"""

from __future__ import annotations

from taxiq.rules.packs import RulePack


def slab_tax(B, income, regime):
    tax = B.num(0)
    lower = 0
    for slab in regime.slabs:
        above = B.max(income - lower, 0)
        portion = above if slab.upto is None else B.min(above, slab.upto - lower)
        tax = tax + portion * B.num(slab.rate)
        if slab.upto is not None:
            lower = slab.upto
    return tax


def total_income(B, p, pack: RulePack, regime_name: str):
    R = pack.regime(regime_name)
    sd = B.step("standard_deduction", "Standard deduction", B.min(p.salary, R.standard_deduction), "standard_deduction")
    salary = B.step("salary_income", "Income from salary", p.salary - sd)
    profession = B.step(
        "professional_income",
        "Professional income, 50% of receipts",
        p.professional_receipts * B.num(pack.presumptive_profit_share),
        "presumptive_profession",
    )
    other = B.step("other_sources", "Interest and other income", p.savings_interest + p.deposit_interest + p.other_income)
    gross = B.step("gross_total_income", "Gross total income", salary + profession + other)

    deductions = B.num(0)
    if R.allows_deductions:
        d80c = B.step("deduction_80c", "Deduction for investments", B.min(p.deductions_80c, pack.cap_80c), "deduction_80c")
        d80d = B.step("deduction_80d", "Deduction for health insurance", B.min(p.deductions_80d, pack.cap_80d_self), "deduction_80d")
        d80tta = B.step(
            "deduction_80tta", "Deduction for savings interest", B.min(p.savings_interest, pack.cap_80tta), "deduction_savings_interest"
        )
        other = B.step("other_deductions", "Other deductions (HRA, home-loan interest)", p.other_deductions)
        deductions = d80c + d80d + d80tta + other

    return B.step("total_income", "Total income, rounded to ₹10", B.round_to_10(B.max(gross - deductions, 0)), "rounding_income")


def tax_liability(B, p, pack: RulePack, regime_name: str):
    R = pack.regime(regime_name)
    income = total_income(B, p, pack, regime_name)
    base = B.step("slab_tax", "Tax at slab rates", slab_tax(B, income, R), R.slab_rule)

    within_limit = income <= R.rebate_income_limit
    with_rebate = B.max(base - R.rebate_max, 0)
    above_limit = B.min(base, income - R.rebate_income_limit) if R.marginal_relief else base
    after = B.step("tax_after_rebate", "Tax after rebate and marginal relief", B.ite(within_limit, with_rebate, above_limit), "rebate")

    cess = B.step("cess", "Health and education cess, 4%", after * B.num(pack.cess_rate), "cess")
    return B.step("tax_payable", "Tax payable, rounded to ₹10", B.round_to_10(after + cess), "rounding_tax")
