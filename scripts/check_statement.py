"""Test the spending forecast on real bank statements.

For each full month after the first in a statement, the script forecasts that month from the
months before it. Then it compares the forecast, and a weighted average of past months, with
what was really spent, and checks whether the spending fell inside the forecast's range.
Real statements stay on this computer: keep them in private/, which git ignores, and never
commit them.

    python scripts/check_statement.py private/statement1.csv private/statement2.csv

A statement needs at least two full months; a longer one gives more forecasts. Here the totals
include rent and EMIs, so these errors cannot be compared with the test on generated
households, which leaves them out. Compare the model with the weighted average. A large one-off
payment in a month, such as a phone or jewellery, counts as spending, so both errors will be
large for that month.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from taxiq_money import spending as sp  # noqa: E402
from taxiq_money.answer import rupees  # noqa: E402


def as_csv(txns: list[sp.Txn]) -> str:
    """The rows again, as a plain CSV that TaxIQ reads."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["Date", "Narration", "Withdrawal Amt", "Deposit Amt"])
    for t in txns:
        amount = f"{t.amount:.2f}"
        w.writerow([t.date.strftime("%d/%m/%Y"), t.desc.replace('"', "'"), "" if t.credit else amount, amount if t.credit else ""])
    return out.getvalue()


def check(path: Path) -> list[tuple[float, float, float, bool]]:
    """(really spent, model forecast, weighted average, inside the range) for each month forecast."""
    r = sp.read(path.read_text(encoding="utf-8-sig", errors="replace"))
    if len(r.full) < 2:
        print(f"{path.name}: needs at least two full months.")
        return []
    found = []
    for month in r.full[1:]:
        before = [t for t in r.txns if t.date < dt.date(month[0], month[1], 1)]
        spent = sum(t.amount for t in r.debits if sp._month(t.date) == month and t.category not in sp.NOT_SPENT)
        try:
            a = sp.spending_forecast(as_csv(before))
        except ValueError as e:
            print(f"{path.name}, {sp._month_name(month)}: skipped. {e}")
            continue
        model, average = a.data["total"], a.data["plain"]
        inside = a.data["low"] <= spent <= a.data["high"]
        off = lambda guess: 100 * abs(guess - spent) / spent  # noqa: E731
        print(f"{path.name}, {sp._month_name(month)}: spent {rupees(spent)}. "
              f"Model {rupees(model)}, off by {off(model):.1f}%. Weighted average {rupees(average)}, off by {off(average):.1f}%. "
              f"{'Inside' if inside else 'Outside'} the range {rupees(a.data['low'])} to {rupees(a.data['high'])}.")
        found.append((spent, model, average, inside))
    return found


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    results = [x for p in sys.argv[1:] for x in check(Path(p))]
    if not results:
        return
    n, spent = len(results), sum(s for s, _, _, _ in results)
    model = 100 * sum(abs(m - s) for s, m, _, _ in results) / spent
    average = 100 * sum(abs(a - s) for s, _, a, _ in results) / spent
    closer = sum(abs(m - s) < abs(a - s) for s, m, a, _ in results)
    inside = sum(i for _, _, _, i in results)
    files = len(sys.argv) - 1
    print(f"\n{n} forecast{'s' * (n != 1)} from {files} statement{'s' * (files != 1)}: model off by {model:.1f}%, weighted average off by {average:.1f}%.")
    print(f"The model was closer in {closer} of {n}. Spending fell inside the range in {inside} of {n}.")


if __name__ == "__main__":
    main()
