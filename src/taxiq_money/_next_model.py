"""Written by scripts/train_models.py. Do not edit by hand.

Gradient-boosted trees for next month's spending, one set per quantile (0.1, 0.5, 0.9).
The trees are in _next_model.json. Each tree: feature, threshold, left, right, value per node;
feature -1 is a leaf."""

import json
from pathlib import Path

EVAL = {"households": 2000, "test_households": 500, "tests": 6000, "trees": 200, "model_error": 16.7, "average_error": 23.0, "short_model_error": 17.7, "short_average_error": 24.3, "range_inside": 82.0, "average_range_inside": 71.2, "festival_model_error": 16.7, "festival_average_error": 22.9, "festival_rise": 11.6, "widen": 0.5721}

NAMES = ["food", "groceries", "shopping", "travel", "fuel", "bills", "health", "education", "insurance", "cash", "people", "card", "subscriptions", "other", "total", "month", "festival", "festival_last", "months", "last", "before", "third", "a_year_ago", "spread", "empty", "surge", "card_surge"]

BASELINE = [0.0, 0.9910983388709075, 1.745966700468407]

WIDEN = 0.5721081940790701

_TREES: list | None = None


def trees() -> list:
    global _TREES
    if _TREES is None:
        _TREES = json.loads(Path(__file__).with_name("_next_model.json").read_text(encoding="utf-8"))
    return _TREES
