"""Where each rule lives in each Act.

Keys are stable rule ids used in the engine's trace. "1961" is the Income-tax
Act, 1961 (tax year 2025-26 and earlier); "2025" is the Income-tax Act, 2025
(tax year 2026-27 onwards). None means we have not confirmed the new section.

Status of each mapping is tracked in docs/rules-sources.md. Mappings marked
"secondary" there come from published concordance tables, not the Act text,
and must be checked against the CBDT concordance before the final report.
"""

from __future__ import annotations

CITATIONS: dict[str, dict[str, str | None]] = {
    "standard_deduction": {"1961": "16(ia)", "2025": "19"},
    "presumptive_profession": {"1961": "44ADA", "2025": "58"},
    "deduction_80c": {"1961": "80C", "2025": "123"},
    "deduction_80d": {"1961": "80D", "2025": "126"},
    "deduction_savings_interest": {"1961": "80TTA", "2025": "153"},
    "rounding_income": {"1961": "288A", "2025": None},
    "slab_rates_new": {"1961": "115BAC", "2025": "202"},
    "slab_rates_old": {"1961": "Finance Act, First Schedule", "2025": "Finance Act, First Schedule"},
    "rebate": {"1961": "87A", "2025": "156"},
    "cess": {"1961": "Finance Act", "2025": "Finance Act"},
    "rounding_tax": {"1961": "288B", "2025": None},
    "tds_salary": {"1961": "192", "2025": "392"},
    "tds_professional_fees": {"1961": "194J", "2025": "393"},
    "filing": {"1961": "139", "2025": "263"},
    "processing": {"1961": "143(1)", "2025": "270"},
    "defective_return": {"1961": "139(9)", "2025": None},
}


def sections(rule: str | None) -> dict[str, str | None]:
    """Both Acts' section numbers for a rule id, or empty if the step has no rule."""
    if rule is None:
        return {}
    return dict(CITATIONS[rule])


def map_section(section: str, from_act: str = "1961") -> dict:
    """Translate a section number between the Acts, e.g. 87A (1961) -> 156 (2025)."""
    if from_act not in ("1961", "2025"):
        raise ValueError("from_act must be '1961' or '2025'")
    to_act = "2025" if from_act == "1961" else "1961"
    wanted = section.strip().upper().replace(" ", "")
    for rule, acts in CITATIONS.items():
        here = (acts.get(from_act) or "").upper().replace(" ", "")
        if here and (here == wanted or here.split("(")[0] == wanted):
            return {"rule": rule, from_act: acts[from_act], to_act: acts[to_act]}
    return {"rule": None, from_act: section, to_act: None}
