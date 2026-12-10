"""Months short in a year: four ways to decide each month's saving, run on generated households.

Each household has 3 years of history. For each month of the 4th year, each plan decides how much
to save on payday, using only the months before. The rest stays in the account to spend.
A month is short when the account ends the month below zero: the family has to borrow or break its savings.

Plans:
- Average: save what is left after the average of the last 12 months.
- Last month: save what was left last month.
- Flat: save the same amount every month, the same total for the year as TaxIQ.
- Sinking fund: the same set-aside as TaxIQ, and a fixed cushion on top of the weighted average,
  sized so the year's saving is the same as TaxIQ's. It shows what the model's range adds.
- TaxIQ: save what is left after the top of the range, and set money aside for the yearly costs
  (fees and premiums) seen in the last 12 months. That pot pays them when they come.

Income cancels out: each plan saves income less its own spending estimate, so only the estimate matters.

Run: python scripts/simulate_saving.py
"""

from __future__ import annotations

import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import households as hh  # noqa: E402
from taxiq_money import next_month as nm  # noqa: E402

HOMES = 500
SEED = 2026  # new households, not the ones the model was trained on
YEARLY = ("education", "insurance")
PARTS = nm.CATS[:-1]
EVERYDAY = [c for c in PARTS if c not in YEARLY]


def run(home: list[dict], months: list) -> dict[str, tuple[int, float]]:
    """For each plan: months short in the 4th year, and the total saved, as a share of the year's spending."""
    start = len(months) - 12
    widen = nm._model().WIDEN
    total = [sum(r[c] for c in PARTS) for r in home]
    everyday = [sum(r[c] for c in EVERYDAY) for r in home]
    yearly = [sum(r[c] for c in YEARLY) for r in home]

    # TaxIQ: the estimate is the top of the range for everyday spending, plus the set-aside.
    keep, pot, set_aside, plain = [], 0.0, [], []
    for t in range(start, len(months)):
        hist, past = everyday[t - 12:t], months[t - 12:t]
        surge = nm.surges({c: [home[k][c] for k in range(t - 12, t)] for c in EVERYDAY})
        lo, mid, hi = nm.predict(nm.features("total", hist, past, months[t], surge))
        high = nm.weighted(hist) * (mid + widen * (hi - mid))
        # Each yearly cost seen in the last 12 months is due again 12 months later. A cost first seen before
        # this year is spread over the months left until it is due; a newer one over 12 months.
        aside = 0.0
        for k in range(t - 12, t):
            if yearly[k] > 0:
                due = k + 12
                n = due - start + 1 if k < start else 12
                aside += yearly[k] / n
        keep.append(high + aside)
        set_aside.append(aside)
        plain.append(nm.weighted(hist))

    def short(estimates: list[float], pot_pays: bool) -> tuple[int, float]:
        bal, pot, n_short, saved = 0.0, 0.0, 0, 0.0
        for i, t in enumerate(range(start, len(months))):
            bal += estimates[i]  # what the plan keeps in the account: income less the saving
            if pot_pays:
                bal -= set_aside[i]
                pot += set_aside[i]
                paid = min(pot, yearly[t])
                pot -= paid
                bal -= total[t] - paid
            else:
                bal -= total[t]
            n_short += bal < 0
        return n_short, sum(estimates)

    plans = {
        "Average": [statistics.mean(total[t - 12:t]) for t in range(start, len(months))],
        "Last month": [total[t - 1] for t in range(start, len(months))],
    }
    out = {name: short(e, False) for name, e in plans.items()}
    out["Flat"] = short([statistics.mean(keep)] * 12, False)  # same total saving as TaxIQ, equal each month
    out["TaxIQ"] = short(keep, True)
    # The same set-aside, but the cushion is a fixed share of the weighted average, sized to save the same in the year.
    share = (sum(keep) - sum(set_aside)) / sum(plain)
    out["Sinking fund"] = short([share * p + a for p, a in zip(plain, set_aside)], True)
    out["fees"] = any(r["education"] > 0 for r in home)
    return out


def main() -> None:
    rng = random.Random(SEED)
    months = hh.month_list()
    results = [run(hh.household(rng), months) for _ in range(HOMES)]
    print(f"{HOMES} generated households, {months[-12][0]}: months short in the year (account below zero at month end)")

    homes = [r for r in results if r["fees"]]
    for label, group in (("All households", results), (f"The {len(homes)} households that pay school fees", homes)):
      print(label)
      for name in ("Average", "Last month", "Flat", "Sinking fund", "TaxIQ"):
        shorts = [r[name][0] for r in group]
        print(f"  {name:11s} mean {statistics.mean(shorts):.1f} months, "
              f"{100 * sum(s == 0 for s in shorts) / len(group):.0f}% never short, "
              f"{100 * sum(s >= 3 for s in shorts) / len(group):.0f}% short 3 months or more")
    # TaxIQ keeps more in the account than the average plan, so it saves less. By how much, against a year's spending?
    more = [r["TaxIQ"][1] / r["Average"][1] - 1 for r in results]
    print(f"  TaxIQ keeps {100 * statistics.median(more):.0f}% more for spending than the average plan (median), so it saves that much less")


if __name__ == "__main__":
    main()
