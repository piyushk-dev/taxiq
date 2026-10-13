"""Golden cases, worked out by hand. Every rule change must keep these passing."""

import pytest

from taxiq import Profile, compare_regimes, compute

GOLDEN = [
    # (description, profile, tax year, regime, expected tax)
    ("salary at the zero-tax edge", Profile(salary=12_75_000), "2026-27", "new", 0),
    ("just over the edge: marginal relief", Profile(salary=12_85_000), "2026-27", "new", 10_400),
    ("₹15 lakh salary", Profile(salary=15_00_000), "2026-27", "new", 97_500),
    ("₹25 lakh salary reaches the 30% slab", Profile(salary=25_00_000), "2026-27", "new", 3_19_800),
    ("₹7 lakh salary, rebate", Profile(salary=7_00_000), "2026-27", "new", 0),
    ("forgotten FD interest crosses ₹12 lakh", Profile(salary=12_70_000, deposit_interest=18_240), "2025-26", "new", 13_770),
    ("old regime with 80C and 80D", Profile(salary=15_00_000, deductions_80c=1_50_000, deductions_80d=25_000), "2026-27", "old", 2_02_800),
    ("old regime, 80C only", Profile(salary=10_00_000, deductions_80c=1_50_000), "2026-27", "old", 75_400),
    ("old regime rebate up to ₹5 lakh", Profile(salary=5_50_000), "2026-27", "old", 0),
]


@pytest.mark.parametrize("desc,profile,year,regime,expected", GOLDEN, ids=[g[0] for g in GOLDEN])
def test_golden(desc, profile, year, regime, expected):
    assert compute(profile, year, regime).tax == expected


def test_riya_gets_her_tds_back():
    riya = Profile(professional_receipts=2_40_000, deposit_interest=18_240, savings_interest=3_100, tds=24_000)
    result = compute(riya, "2025-26", "new")
    assert result.value("professional_income") == 1_20_000
    assert result.value("total_income") == 1_41_340
    assert result.tax == 0
    assert result.refund == 24_000


def test_trace_cites_both_acts():
    result = compute(Profile(salary=12_85_000), "2026-27", "new")
    steps = {line.key: line for line in result.trace}
    assert steps["standard_deduction"].sections == {"1961": "16(ia)", "2025": "19"}
    assert steps["tax_after_rebate"].sections["2025"] == "156"
    assert result.value("slab_tax") == 61_500
    assert result.value("tax_after_rebate") == 10_000
    assert result.act == "2025"


def test_same_numbers_under_both_acts():
    for salary in (6_00_000, 12_85_000, 18_00_000):
        assert compute(Profile(salary=salary), "2025-26").tax == compute(Profile(salary=salary), "2026-27").tax


def test_regime_comparison():
    c = compare_regimes(Profile(salary=15_00_000, deductions_80c=1_50_000, deductions_80d=25_000))
    assert c == {"new": 97_500, "old": 2_02_800, "better": "new", "saving": 1_05_300}


def test_out_of_scope_is_flagged_not_guessed():
    result = compute(Profile(salary=8_00_000, capital_gains=50_000))
    assert any("Capital gains" in issue for issue in result.out_of_scope)
