"""Choose the ITR form, and say why."""

from __future__ import annotations

from dataclasses import dataclass, field

from taxiq.engine.model import Profile

FIFTY_LAKH = 50_00_000


@dataclass
class FormChoice:
    form: str
    reasons: list[str] = field(default_factory=list)
    in_scope: bool = True


def choose_itr_form(p: Profile) -> FormChoice:
    gross = p.salary + p.professional_receipts + p.savings_interest + p.deposit_interest + p.other_income + p.capital_gains

    if not p.resident:
        return FormChoice("ITR-2", ["Non-residents cannot use ITR-1 or ITR-4."], in_scope=False)

    if p.professional_receipts:
        if p.professional_receipts <= FIFTY_LAKH and gross <= FIFTY_LAKH and not p.capital_gains:
            return FormChoice(
                "ITR-4",
                [
                    "Professional fees (TDS under section 194J) are income from a profession, not salary, so ITR-1 cannot hold them.",
                    "Receipts are within the presumptive limit, so ITR-4 under section 44ADA works: 50% of receipts is taxed as profit.",
                    "ITR-3 is the alternative if you keep full accounts.",
                ],
            )
        return FormChoice("ITR-3", ["Professional income outside the presumptive scheme needs ITR-3."], in_scope=False)

    if p.capital_gains:
        return FormChoice("ITR-2", ["Capital gains need ITR-2 (not encoded yet)."], in_scope=False)

    if gross > FIFTY_LAKH:
        return FormChoice("ITR-2", ["Income above ₹50 lakh rules out ITR-1."], in_scope=False)

    return FormChoice("ITR-1", ["Salary, interest and one house property, with income up to ₹50 lakh."])
