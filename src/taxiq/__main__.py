"""Command line: `python -m taxiq --salary 1285000` prints the tax and the working."""

from __future__ import annotations

import argparse

from taxiq.engine.evaluator import compare_regimes, compute
from taxiq.engine.model import Profile
from taxiq.llm.explain import template_explanation


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="taxiq", description="Indian income tax, with the working shown.")
    ap.add_argument("--salary", type=int, default=0)
    ap.add_argument("--professional-receipts", type=int, default=0, help="fees taxed under section 194J, e.g. a stipend")
    ap.add_argument("--savings-interest", type=int, default=0)
    ap.add_argument("--deposit-interest", type=int, default=0)
    ap.add_argument("--other-income", type=int, default=0)
    ap.add_argument("--deductions-80c", type=int, default=0)
    ap.add_argument("--deductions-80d", type=int, default=0)
    ap.add_argument("--tds", type=int, default=0)
    ap.add_argument("--tax-year", default="2026-27", choices=["2025-26", "2026-27"])
    ap.add_argument("--regime", default="new", choices=["new", "old"])
    ap.add_argument("--compare", action="store_true", help="show both regimes")
    a = ap.parse_args(argv)

    p = Profile(
        salary=a.salary,
        professional_receipts=a.professional_receipts,
        savings_interest=a.savings_interest,
        deposit_interest=a.deposit_interest,
        other_income=a.other_income,
        deductions_80c=a.deductions_80c,
        deductions_80d=a.deductions_80d,
        tds=a.tds,
    )
    result = compute(p, a.tax_year, a.regime)
    print(template_explanation(result))
    for issue in result.out_of_scope:
        print(f"Out of scope: {issue}")
    if a.compare:
        c = compare_regimes(p, a.tax_year)
        print(f"New regime ₹{c['new']:,}, old regime ₹{c['old']:,}: the {c['better']} regime saves ₹{c['saving']:,}.")


if __name__ == "__main__":
    main()
