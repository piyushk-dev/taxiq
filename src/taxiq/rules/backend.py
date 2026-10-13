"""Arithmetic backends.

Every rule in rules/compute.py is written against this small interface, so the
same code runs two ways:

* Concrete: exact fractions for one taxpayer, recording each step in a trace.
* Symbolic: Z3 expressions, so the solver can reason about every taxpayer at once.

Plain Python operators (+, -, *, <=) already work on both fractions and Z3
expressions. Only branching, min/max, constants and rounding need the backend.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction


@dataclass
class Step:
    key: str
    label: str
    amount: Fraction
    rule: str | None  # key into rules.citations.CITATIONS


class Concrete:
    symbolic = False

    def __init__(self) -> None:
        self.trace: list[Step] = []

    def num(self, x) -> Fraction:
        return Fraction(x)

    def ite(self, cond, a, b):
        return a if cond else b

    def min(self, a, b):
        return a if a <= b else b

    def max(self, a, b):
        return a if a >= b else b

    def round_to_10(self, x) -> Fraction:
        """Nearest multiple of 10, halves rounded up (sections 288A and 288B)."""
        return Fraction(math.floor((x + 5) / 10) * 10)

    def step(self, key: str, label: str, value, rule: str | None = None):
        self.trace.append(Step(key, label, Fraction(value), rule))
        return value


class Symbolic:
    symbolic = True

    def __init__(self) -> None:
        try:
            import z3
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("The solver needs Z3: pip install 'taxiq[solver]'") from exc
        self.z3 = z3

    def num(self, x):
        f = Fraction(x)
        return self.z3.Q(f.numerator, f.denominator)

    def ite(self, cond, a, b):
        return self.z3.If(cond, a, b)

    def min(self, a, b):
        return self.z3.If(a <= b, a, b)

    def max(self, a, b):
        return self.z3.If(a >= b, a, b)

    def round_to_10(self, x):
        return self.z3.ToReal(self.z3.ToInt((x + 5) / 10)) * 10

    def step(self, key: str, label: str, value, rule: str | None = None):
        return value
