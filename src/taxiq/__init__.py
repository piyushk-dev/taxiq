"""TaxIQ: Indian income tax as code you can check."""

from taxiq.engine.evaluator import Result, compare_regimes, compute
from taxiq.engine.model import Profile

__all__ = ["Profile", "Result", "compare_regimes", "compute"]
__version__ = "0.1.0"
