"""Generated Indian households, month by month, to train and test the next-month model.

Each household gets an income, its own spending mix and its own habits. Its spending then
follows patterns seen in Indian payments data and everyday life:
- Festival season. In October 2025 the value of UPI payments rose 9.6% over September (NPCI).
  Here shopping, gifts, eating out and travel
  rise in the three weeks before Diwali. `train_models.py` prints the rise this gives.
- School fees at the start of the school year in April, and smaller parts in July and October.
- An insurance premium once a year, most often from January to March, before the tax year ends.
- Electricity bills rise in the summer. Travel rises in the May and June holidays.
- Weddings, mostly from November to February, and medical bills at random.
- Prices rise about 5% a year. Pay rises in April.
- People with a credit card pay part of their spending a month later, as the card bill.
These are generated numbers, not real statements. Rent, EMIs and SIPs repeat at a fixed
amount, so the app carries them over and they are not generated here.
"""

from __future__ import annotations

import math
import random

from taxiq_money.next_month import festival

START = (2022, 1)
MONTHS = 48  # January 2022 to December 2025: four Diwalis

# Share of monthly income, before each household's own mix.
SHARE = {"food": 0.07, "groceries": 0.12, "shopping": 0.07, "travel": 0.04, "fuel": 0.045, "bills": 0.04, "health": 0.02,
         "cash": 0.04, "people": 0.035, "subscriptions": 0.01, "other": 0.03}
# How much a category moves from month to month (log scale).
SIGMA = {"food": 0.25, "groceries": 0.12, "shopping": 0.5, "travel": 0.4, "fuel": 0.15, "bills": 0.12, "health": 0.35,
         "cash": 0.35, "people": 0.55, "subscriptions": 0.03, "other": 0.45}
# Chance of a month with nothing in the category.
EMPTY = {"shopping": 0.1, "travel": 0.15, "people": 0.25, "other": 0.15, "cash": 0.1, "health": 0.1}
# Extra spending in a full festival month.
FESTIVAL = {"shopping": 0.65, "people": 0.5, "food": 0.15, "travel": 0.2, "other": 0.2, "cash": 0.16}
SUMMER_BILLS = {4: 1.15, 5: 1.35, 6: 1.3, 7: 1.1}
HOLIDAY_TRAVEL = {5: 1.4, 6: 1.3, 12: 1.15}
FEES = {4: 0.5, 7: 0.25, 10: 0.25}
ON_CARD = ("food", "shopping", "travel", "other")
CARD_CHANCE = 0.6  # share of households that pay part of their spending by credit card
FEES_CHANCE = 0.45  # share of households that pay school fees


def month_list() -> list[tuple[int, int]]:
    y, m = START
    out = []
    for _ in range(MONTHS):
        out.append((y, m))
        y, m = (y + (m == 12), m % 12 + 1)
    return out


def household(rng: random.Random) -> list[dict[str, float]]:
    """One household's spending in each month, by category."""
    income = min(4e5, max(25e3, math.exp(rng.gauss(math.log(70e3), 0.5))))
    level = {c: income * s * math.exp(rng.gauss(0, 0.35)) for c, s in SHARE.items()}
    if rng.random() < 0.3:
        level["fuel"] = 0.0  # no vehicle
    fees = income * rng.uniform(0.4, 1.2) if rng.random() < FEES_CHANCE else 0.0  # a year of school fees
    premium_month = rng.choice([1, 2, 3] * 3 + list(range(4, 13))) if rng.random() < 0.6 else 0
    premium = income * rng.uniform(0.2, 0.8)
    card = rng.uniform(0.3, 0.7) if rng.random() < CARD_CHANCE else 0.0
    weddings = {}
    for year in range(START[0], START[0] + MONTHS // 12 + 1):
        if rng.random() < 0.15:
            weddings[(year, rng.choice([11, 12, 1, 2, 2, 3, 5]))] = income * rng.uniform(0.3, 1.2)

    noise = {c: 0.0 for c in SHARE}
    price = pay = 1.0
    last_on_card = sum(level[c] for c in ON_CARD if c in level)
    rows = []
    for k, (y, m) in enumerate(month_list()):
        if m == 4 and k:
            pay *= 1 + rng.uniform(0.03, 0.1)
        price *= 1.004
        f = festival(y, m)
        row: dict[str, float] = {}
        for c, base in level.items():
            noise[c] = 0.3 * noise[c] + rng.gauss(0, SIGMA[c])
            v = base * price * pay ** 0.6 * math.exp(noise[c] - SIGMA[c] ** 2 / 2)
            v *= 1 + FESTIVAL.get(c, 0.0) * f
            if c == "bills":
                v *= SUMMER_BILLS.get(m, 1.0)
            if c == "travel":
                v *= HOLIDAY_TRAVEL.get(m, 1.0)
            if rng.random() < EMPTY.get(c, 0.0):
                v = 0.0
            row[c] = v
        if rng.random() < 0.06:
            row["health"] += income * math.exp(rng.gauss(-1.8, 0.8))
        if (y, m) in weddings:
            row["shopping"] += 0.6 * weddings[(y, m)]
            row["people"] += 0.4 * weddings[(y, m)]
        row["education"] = fees * FEES.get(m, 0.0) * pay ** 0.3
        row["insurance"] = premium if m == premium_month else 0.0
        on_card = sum(row[c] for c in ON_CARD)
        row["card"] = card * last_on_card
        for c in ON_CARD:
            row[c] *= 1 - card
        last_on_card = on_card
        rows.append(row)
    return rows
