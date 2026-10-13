import pytest

pytest.importorskip("z3")

from taxiq import Profile  # noqa: E402
from taxiq.engine.evaluator import compute, take_home  # noqa: E402
from taxiq.solver import queries as q  # noqa: E402


def test_finds_a_raise_that_lowers_take_home():
    pair = q.find_raise_that_lowers_take_home()
    assert pair is not None
    low, high = pair
    assert low < high
    assert take_home(high) < take_home(low)  # the evaluator agrees with the solver


def test_take_home_dip_band_around_12_75_lakh():
    lo, hi = q.take_home_dip(12_75_000)
    ref = take_home(12_75_000)
    assert 12_75_000 < lo < 12_76_000
    assert 13_45_000 < hi < 13_50_000
    assert take_home(lo) < ref and take_home(hi) < ref
    assert take_home(hi + 10) >= ref  # just past the band, the raise is worth it again


def test_tax_is_never_negative():
    assert q.prove_tax_never_negative("2026-27", "new").holds
    assert q.prove_tax_never_negative("2026-27", "old").holds


def test_zero_tax_up_to_12_75_lakh_and_not_beyond():
    assert q.prove_zero_tax_up_to(12_75_000).holds
    beyond = q.prove_zero_tax_up_to(12_80_000)
    assert not beyond.holds
    assert compute(Profile(salary=beyond.counterexample["salary"])).tax > 0


def test_80c_cannot_matter_under_the_new_regime():
    riya = Profile(professional_receipts=2_40_000, deposit_interest=18_240, savings_interest=3_100)
    assert q.can_change_answer(riya, "deductions_80c", 0, 1_50_000, regime="new") is None


def test_80c_can_matter_under_the_old_regime():
    witness = q.can_change_answer(Profile(salary=15_00_000), "deductions_80c", 0, 1_50_000, regime="old")
    assert witness is not None


def test_regime_break_even_at_15_lakh():
    d = q.regime_break_even(15_00_000)
    assert 5_40_000 <= d <= 5_45_000
    new = compute(Profile(salary=15_00_000), regime="new").tax
    assert compute(Profile(salary=15_00_000, other_deductions=d), regime="old").tax < new
    assert compute(Profile(salary=15_00_000, other_deductions=d - 100), regime="old").tax >= new
