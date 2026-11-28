"""Next month's spending by category: a trained forecasting model.

A plain average of your recent months misses patterns that repeat across Indian households:
shopping before Diwali, a card bill that follows a big month, school fees in April, a quiet
month after a busy one. Gradient-boosted trees (scripts/train_models.py) learnt these
patterns from generated households. For each category, they predict how next month will
compare with the weighted average of your months, as three quantiles: the middle, a month
that 1 in 10 months fall below, and one that 1 in 10 months go above.

Training and the app use the same `features` function, so the model sees the same numbers.
"""

from __future__ import annotations

import datetime as dt
import statistics

# Diwali (Lakshmi Puja) each year. Most festival shopping falls in the three weeks before it.
DIWALI = {2020: (11, 14), 2021: (11, 4), 2022: (10, 24), 2023: (11, 12), 2024: (10, 31), 2025: (10, 20),
          2026: (11, 8), 2027: (10, 29), 2028: (10, 17), 2029: (11, 5), 2030: (10, 26)}
FESTIVAL_DAYS = 22

# Categories the model forecasts. "total" is the sum of the others, for the range of the total.
CATS = ["food", "groceries", "shopping", "travel", "fuel", "bills", "health", "education", "insurance", "cash",
        "people", "card", "subscriptions", "other", "total"]
QUANTILES = (0.1, 0.5, 0.9)
# Spending often paid by credit card. A card bill follows last month's spending on these.
ON_CARD = ("food", "shopping", "travel", "other")
NAMES = CATS + ["month", "festival", "festival_last", "months", "last", "before", "third", "a_year_ago", "spread", "empty",
                "surge", "card_surge"]


def festival(year: int, month: int) -> float:
    """The share of the festival shopping weeks that fall in this month, 0 to 1."""
    if year not in DIWALI:
        return 0.0
    day = dt.date(year, *DIWALI[year])
    start = day - dt.timedelta(days=FESTIVAL_DAYS - 1)
    first = dt.date(year, month, 1)
    last = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    return max(0, (min(last, day) - max(first, start)).days + 1) / FESTIVAL_DAYS


def weighted(values: list[float]) -> float:
    """The weighted average of the months, newest counting most: TaxIQ's plain method."""
    w = range(1, len(values) + 1)
    return sum(a * b for a, b in zip(w, values)) / sum(w)


def next_month(m: tuple[int, int]) -> tuple[int, int]:
    return (m[0] + (m[1] == 12), m[1] % 12 + 1)


def surges(grid: dict[str, list[float]]) -> tuple[float, float]:
    """Last month against the weighted average: for all spending, and for spending often paid by card."""
    def last_vs_usual(cats) -> float:
        months = len(next(iter(grid.values()), []))
        sums = [sum(grid[c][i] for c in cats if c in grid) for i in range(months)]
        return sums[-1] / weighted(sums) if sums and weighted(sums) else 1.0
    return last_vs_usual([c for c in CATS if c != "total"]), last_vs_usual(ON_CARD)


def features(cat: str, history: list[float], months: list[tuple[int, int]], target: tuple[int, int],
             surge: tuple[float, float]) -> list[float]:
    """What the trees read for one category. `history` is oldest first, one amount per month."""
    n = len(history)
    base = weighted(history)
    ratio = lambda k: history[-k] / base if n >= k else -1.0  # noqa: E731
    back = (target[0] - 1, target[1])
    year_ago = history[months.index(back)] / base if back in months else -1.0
    mean = statistics.mean(history)
    spread = statistics.stdev(history) / mean if n > 1 and mean else 0.0
    empty = sum(1 for v in history if v <= 0) / n
    return ([1.0 if cat == c else 0.0 for c in CATS]
            + [float(target[1]), festival(*target), festival(*months[-1]), float(min(n, 12)),
               ratio(1), ratio(2), ratio(3), year_ago, spread, empty, surge[0], surge[1]])


def _model():
    from taxiq_money import _next_model  # written by scripts/train_models.py

    return _next_model


def _tree(tree: tuple, x: list[float]) -> float:
    feature, threshold, left, right, value = tree
    i = 0
    while feature[i] >= 0:
        i = left[i] if x[feature[i]] <= threshold[i] else right[i]
    return value[i]


def predict(x: list[float]) -> tuple[float, float, float]:
    """(low, middle, high): next month as a share of the weighted average."""
    M = _model()
    trees = M.trees()
    out = sorted(max(0.0, M.BASELINE[q] + sum(_tree(t, x) for t in trees[q])) for q in range(len(QUANTILES)))
    return out[0], out[1], out[2]
