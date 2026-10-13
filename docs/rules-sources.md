# Rules and their sources

Every rule id in `src/taxiq/rules/citations.py`, where its numbers come from, and how sure we are of its section in the 2025 Act.

| Rule id | What it does | 1961 Act | 2025 Act | Status of the 2025 mapping |
| --- | --- | --- | --- | --- |
| standard_deduction | ₹75,000 (new) or ₹50,000 (old) off salary | 16(ia) | 19 | Consistent across tables |
| presumptive_profession | 50% of professional receipts is profit | 44ADA | 58 | Consistent across tables |
| deduction_80c | Investments, up to ₹1,50,000 (old regime) | 80C | 123 | Consistent across tables |
| deduction_80d | Health insurance, up to ₹25,000 below 60 (old regime) | 80D | 126 | Secondary table |
| deduction_savings_interest | Savings interest, up to ₹10,000 (old regime) | 80TTA | 153 | Secondary table |
| slab_rates_new | New regime slabs | 115BAC | 202 | Secondary tables only: verify |
| slab_rates_old | Old regime slabs | Finance Act, First Schedule | Finance Act, First Schedule | Rates come from the Finance Act |
| rebate | Rebate up to ₹12 lakh (new) or ₹5 lakh (old), with marginal relief | 87A | 156 | Consistent across tables |
| cess | 4% health and education cess | Finance Act | Finance Act | Rates come from the Finance Act |
| rounding_income, rounding_tax | Round to ₹10 | 288A, 288B | not yet found | To find |
| tds_salary | TDS on salary | 192 | 392 | Secondary table: verify |
| tds_professional_fees | TDS on professional fees | 194J | 393 | Consistent across tables |
| filing | Filing the return | 139 | 263 | Secondary table |
| processing | Processing and intimation | 143(1) | 270 | Secondary source: verify |
| defective_return | Defective return notice | 139(9) | not yet found | To find |

Rates for tax years 2025-26 and 2026-27: Budget 2025 slabs, unchanged by Budget 2026.

Sources: [ClearTax section mapping](https://cleartax.in/s/income-tax-act-2025-section-numbers-old-vs-new), [Budget 2026 coverage](https://www.storyboard18.com/amp/special-coverage/budget-2026-no-change-in-tax-rates-in-budget-2026-rebate-continues-for-income-up-to-%e2%82%b912-lakh-88610.htm). Before the final report, check every row against the CBDT's official concordance and the Act text.
