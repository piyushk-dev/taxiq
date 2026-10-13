"""Questions only a solver can answer.

Each query turns rules/compute.py into Z3 equations through the Symbolic
backend. Salaries are whole rupees; the scope is resident individuals under
60 with income up to ₹50 lakh.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from types import SimpleNamespace

from taxiq.engine.evaluator import take_home
from taxiq.engine.model import Profile
from taxiq.rules.backend import Symbolic
from taxiq.rules.compute import tax_liability
from taxiq.rules.packs import get_pack

MAX_SALARY = 50_00_000


@dataclass
class Proof:
    holds: bool
    counterexample: dict | None = None


def _salary_profile(salary_real) -> SimpleNamespace:
    p = SimpleNamespace(**{f.name: f.default for f in fields(Profile)})
    p.salary = salary_real
    return p


def _tax_of_salary(B, s, pack, regime):
    return tax_liability(B, _salary_profile(B.z3.ToReal(s)), pack, regime)


def _value(model, var) -> int:
    return model.eval(var, model_completion=True).as_long()


def find_raise_that_lowers_take_home(tax_year: str = "2026-27", regime: str = "new", max_salary: int = MAX_SALARY):
    """Two salaries a < b where b takes home less than a, or None if no such pair exists."""
    B = Symbolic()
    z3, pack = B.z3, get_pack(tax_year)
    a, b = z3.Ints("a b")
    take_a = z3.ToReal(a) - _tax_of_salary(B, a, pack, regime)
    take_b = z3.ToReal(b) - _tax_of_salary(B, b, pack, regime)
    s = z3.Solver()
    s.add(0 <= a, a < b, b <= max_salary, take_b < take_a)
    if s.check() != z3.sat:
        return None
    m = s.model()
    return _value(m, a), _value(m, b)


def take_home_dip(reference: int, tax_year: str = "2026-27", regime: str = "new", max_salary: int = MAX_SALARY):
    """The lowest and highest salary above `reference` that take home less than `reference` does."""
    B = Symbolic()
    z3, pack = B.z3, get_pack(tax_year)
    ref_take_home = take_home(reference, tax_year, regime)
    bounds = []
    for direction in ("minimize", "maximize"):
        s = z3.Int("s")
        opt = z3.Optimize()
        opt.add(s > reference, s <= max_salary, z3.ToReal(s) - _tax_of_salary(B, s, pack, regime) < ref_take_home)
        getattr(opt, direction)(s)
        if opt.check() != z3.sat:
            return None
        bounds.append(_value(opt.model(), s))
    return tuple(bounds)


def prove_tax_never_negative(tax_year: str = "2026-27", regime: str = "new", max_salary: int = MAX_SALARY) -> Proof:
    B = Symbolic()
    z3, pack = B.z3, get_pack(tax_year)
    s = z3.Int("s")
    solver = z3.Solver()
    solver.add(0 <= s, s <= max_salary, _tax_of_salary(B, s, pack, regime) < 0)
    if solver.check() == z3.sat:
        return Proof(False, {"salary": _value(solver.model(), s)})
    return Proof(True)


def prove_zero_tax_up_to(salary_limit: int, tax_year: str = "2026-27", regime: str = "new") -> Proof:
    """Every salary up to the limit pays no tax, or here is one that does."""
    B = Symbolic()
    z3, pack = B.z3, get_pack(tax_year)
    s = z3.Int("s")
    solver = z3.Solver()
    solver.add(0 <= s, s <= salary_limit, _tax_of_salary(B, s, pack, regime) > 0)
    if solver.check() == z3.sat:
        salary = _value(solver.model(), s)
        return Proof(False, {"salary": salary, "take_home": take_home(salary, tax_year, regime)})
    return Proof(True)


def can_change_answer(profile: Profile, field_name: str, low: int, high: int, tax_year: str = "2026-27", regime: str = "new"):
    """Could the unknown `field_name`, anywhere in [low, high], change this taxpayer's tax?

    Returns None when it cannot (so the interview never asks), or two values
    of the field that give different tax.
    """
    if field_name not in {f.name for f in fields(Profile)}:
        raise ValueError(f"Unknown field {field_name!r}")
    B = Symbolic()
    z3, pack = B.z3, get_pack(tax_year)
    u, v = z3.Ints("u v")

    def tax_with(var):
        p = SimpleNamespace(**profile.to_dict())
        setattr(p, field_name, z3.ToReal(var))
        return tax_liability(B, p, pack, regime)

    s = z3.Solver()
    s.add(low <= u, u <= high, low <= v, v <= high, tax_with(u) != tax_with(v))
    if s.check() != z3.sat:
        return None
    m = s.model()
    return _value(m, u), _value(m, v)


def regime_break_even(salary: int, tax_year: str = "2026-27", max_deductions: int = 20_00_000):
    """Smallest total of old-regime deductions at which the old regime beats the new one.

    The deductions are treated as one already-worked-out amount (80C, HRA,
    home-loan interest and so on), so the answer is the target a salaried
    person would have to reach.
    """
    B = Symbolic()
    z3, pack = B.z3, get_pack(tax_year)
    new_tax = tax_liability(B, _salary_profile(salary), pack, "new")
    d = z3.Int("d")
    p = _salary_profile(salary)
    p.other_deductions = z3.ToReal(d)
    old_tax = tax_liability(B, p, pack, "old")
    opt = z3.Optimize()
    opt.add(0 <= d, d <= max_deductions, old_tax < new_tax)
    opt.minimize(d)
    if opt.check() != z3.sat:
        return None
    return _value(opt.model(), d)


__all__ = [
    "Proof",
    "can_change_answer",
    "find_raise_that_lowers_take_home",
    "prove_tax_never_negative",
    "prove_zero_tax_up_to",
    "regime_break_even",
    "take_home_dip",
]
