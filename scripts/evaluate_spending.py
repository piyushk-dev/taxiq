"""Compare the next-month spending model with simpler methods, and find out what it depends on.

    python scripts/evaluate_spending.py      (needs numpy and scikit-learn; takes a few minutes)

It uses the same generated households, the same split and the same tree settings as
scripts/train_models.py, and checks that its trees give the same numbers as the trees the app runs.

1. Baselines. Each method forecasts next month's spending without rent, EMIs and SIPs:
   last month, the mean of the months, the weighted average, linear regression on the same
   features, and the trees.
2. Ablation. Train the trees again without one group of features, and measure how much worse they get.
3. Stress test. Test on households whose patterns differ from the households the trees learnt from.
4. Learning curve. Train on fewer households.

The error is the total of the misses divided by the total spent (weighted absolute percentage
error), the same measure as in train_models.py. Writes docs/evaluation.md.
"""

from __future__ import annotations

import random
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import households as hh  # noqa: E402
import train_models as tm  # noqa: E402

from taxiq_money import next_month as nm  # noqa: E402
from taxiq_money import _next_model  # noqa: E402

N = len(nm.CATS)
GROUPS = {  # feature groups for the ablation, by name in nm.NAMES
    "Month and Diwali weeks": ["month", "festival", "festival_last"],
    "Last three months against the average": ["last", "before", "third"],
    "Same month last year": ["a_year_ago"],
    "How much the category moves": ["spread", "empty"],
    "Last month's jump in spending and card spending": ["surge", "card_surge"],
    "Number of months in the statement": ["months"],
}
SCENARIOS = {  # stress test: changes to the generated households, applied to test households only
    "Same patterns as training": {},
    "No Diwali rise": {"FESTIVAL": {}},
    "Diwali rise twice as big": {"FESTIVAL": {k: 2 * v for k, v in hh.FESTIVAL.items()}},
    "No credit cards": {"CARD_CHANCE": 0.0},
    "Every household has a credit card": {"CARD_CHANCE": 1.0},
    "No school fees": {"FEES_CHANCE": 0.0},
    "No seasons: no Diwali, fees, summer bills or holidays": {"FESTIVAL": {}, "FEES_CHANCE": 0.0, "SUMMER_BILLS": {}, "HOLIDAY_TRAVEL": {}},
    "Spending 1.5 times as jumpy": {"SIGMA": {k: 1.5 * v for k, v in hh.SIGMA.items()}},
}
STRESS_HOMES = 500
CURVE = [50, 150, 300, 600]  # training households for the learning curve; the full set is added


def split():
    """The households, split and rows of train_models.train_next_month, in the same order."""
    rng = random.Random(tm.SEED)
    homes = [hh.household(rng) for _ in range(tm.HOUSEHOLDS)]
    held = rng.sample(range(tm.HOUSEHOLDS), int(tm.HOUSEHOLDS * (tm.TEST_SHARE + tm.CALIBRATION_SHARE)))
    test_ids = set(held[:int(tm.HOUSEHOLDS * tm.TEST_SHARE)])
    calib_ids = set(held[int(tm.HOUSEHOLDS * tm.TEST_SHARE):])
    rows = tm.next_month_rows(homes, rng)
    return rows, test_ids, calib_ids


def xy(rows, cols=None):
    x = np.array([r[4] for r in rows])
    y = np.array([min(r[5] / r[6], 8.0) for r in rows])
    return (x if cols is None else x[:, cols]), y


def ratios(rows, models, cols=None) -> dict[int, tuple]:
    """Next month as a share of the weighted average, per row: (low, middle, high) or (middle,)."""
    live = [r for r in rows if r[4] is not None]
    x = np.array([r[4] for r in live])
    if cols is not None:
        x = x[:, cols]
    p = np.sort(np.maximum(np.stack([m.predict(x) for m in models], axis=1), 0), axis=1)
    return {id(r): tuple(v) for r, v in zip(live, p)}


def cases(rows) -> list[list]:
    by: dict[tuple, list] = defaultdict(list)
    for r in rows:
        by[(r[0], r[1])].append(r)
    return list(by.values())


def guess(parts: list, method: str, ratio: dict | None = None) -> float:
    if method == "last":
        return sum(r[7][-1] for r in parts)
    if method == "mean":
        return sum(statistics.mean(r[7]) for r in parts)
    if method == "weighted":
        return sum(r[6] for r in parts)
    mid = lambda v: v[len(v) // 2]  # noqa: E731
    return sum(r[6] * mid(ratio[id(r)]) for r in parts if r[4] is not None)


def error(all_cases, method, ratio=None, keep=lambda case: True) -> float:
    miss = spent = 0.0
    for case in all_cases:
        if not keep(case):
            continue
        parts = [r for r in case if r[3] != "total"]
        actual = next(r for r in case if r[3] == "total")[5]
        miss += abs(guess(parts, method, ratio) - actual)
        spent += actual
    return 100 * miss / spent


def inside(all_cases, ratio, widen) -> float:
    """Share of months that fall inside the calibrated 8 in 10 range of the total."""
    hits = n = 0
    for case in all_cases:
        total = next(r for r in case if r[3] == "total")
        if total[4] is None:
            continue
        lo, mid, hi = ratio[id(total)]
        n += 1
        hits += max(0.0, mid - widen * (mid - lo)) * total[6] <= total[5] <= (mid + widen * (hi - mid)) * total[6]
    return 100 * hits / n


def short(case) -> bool:
    return case[0][2] <= 3


def festive(case) -> bool:
    total = next(r for r in case if r[3] == "total")
    return total[4] is not None and total[4][N + 1] >= 0.5


def with_changes(changes: dict, n: int, seed: int) -> list:
    """Generate n households with some settings changed, then put the settings back."""
    saved = {k: getattr(hh, k) for k in changes}
    try:
        for k, v in changes.items():
            setattr(hh, k, v)
        rng = random.Random(seed)
        return [hh.household(rng) for _ in range(n)]
    finally:
        for k, v in saved.items():
            setattr(hh, k, v)


def table(head: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" if i == 0 else "---:" for i in range(len(head))) + " |"]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out)


def main() -> None:
    from sklearn.linear_model import QuantileRegressor

    start = time.time()
    pc = lambda v: f"{v:.1f}%"  # noqa: E731
    rows, test_ids, calib_ids = split()
    fit_rows = [r for r in rows if r[0] not in test_ids | calib_ids and r[4] is not None]
    test = [r for r in rows if r[0] in test_ids]
    test_cases = cases(test)
    x, y = xy(fit_rows)
    print(f"{len(fit_rows):,} training rows from {tm.HOUSEHOLDS - len(test_ids) - len(calib_ids)} households; "
          f"{len(test_cases):,} forecasts on {len(test_ids)} test households")

    # The trees: the same settings as train_models.py. Check they match the trees the app runs.
    trees = [tm.fit_trees(q, x, y) for q in nm.QUANTILES]
    sample = [r[4] for r in test if r[4] is not None][:200]
    for q, m in enumerate(trees):
        shipped = [_next_model.BASELINE[q] + sum(nm._tree(t, row) for t in _next_model.trees()[q]) for row in sample]
        assert max(abs(a - b) for a, b in zip(shipped, m.predict(np.array(sample)))) < 1e-4, "retrain the models first"
    tree_ratio = ratios(test, trees)

    # 1. Baselines.
    lin_rows = random.Random(tm.SEED).sample(fit_rows, min(40_000, len(fit_rows)))
    lx, ly = xy(lin_rows)
    linear = QuantileRegressor(quantile=0.5, alpha=0.0, solver="highs").fit(lx, ly)
    lin_ratio = ratios(test, [linear])
    methods = [
        ("Last month", "last", None),
        ("Mean of the months", "mean", None),
        ("Weighted average, newest month counts most", "weighted", None),
        ("Linear regression on the same features", "model", lin_ratio),
        ("Gradient-boosted trees (TaxIQ)", "model", tree_ratio),
    ]
    base = []
    for name, method, ratio in methods:
        base.append([name, pc(error(test_cases, method, ratio)), pc(error(test_cases, method, ratio, short)),
                     pc(error(test_cases, method, ratio, festive))])
    print("\n1. Error on next month's spending, lower is better (all forecasts, 3 months or less, festival months)")
    for row in base:
        print(f"  {row[0]:<46} {row[1]:>7} {row[2]:>7} {row[3]:>7}")
    full = error(test_cases, "model", tree_ratio)
    avg = error(test_cases, "weighted")

    # Error by category, for the weighted average and the trees.
    by_cat = []
    for c in nm.CATS[:-1]:
        rs = [r for r in test if r[3] == c]
        spent = sum(r[5] for r in rs)
        if spent <= 0:
            continue
        w = sum(abs(r[6] - r[5]) for r in rs)
        t = sum(abs((r[6] * tree_ratio[id(r)][1] if r[4] is not None else 0) - r[5]) for r in rs)
        by_cat.append((c, 100 * spent / sum(r[5] for r in test if r[3] != "total"), 100 * w / spent, 100 * t / spent, w - t))
    gain = sum(max(g, 0) for *_, g in by_cat)
    by_cat.sort(key=lambda v: -v[4])
    print("\n   By category: share of spending, error of weighted average, error of trees, share of the total gain")
    for c, share, w, t, g in by_cat:
        print(f"  {c:<14} {share:5.1f}%  {w:6.1f}%  {t:6.1f}%  {100 * g / gain:5.1f}%")

    # 2. Ablation: the median trees without one group of features.
    print(f"\n2. Ablation: error without one group of features (all features: {pc(full)})")
    ablation = []
    for name, feats in GROUPS.items():
        drop = {nm.NAMES.index(f) for f in feats}
        cols = [i for i in range(len(nm.NAMES)) if i not in drop]
        m = tm.fit_trees(0.5, x[:, cols], y)
        e = error(test_cases, "model", ratios(test, [m], cols))
        ablation.append([name, pc(e), f"{e - full:+.1f}"])
        print(f"  {name:<50} {pc(e):>7}  ({e - full:+.1f} points)")

    # 3. Stress test: households whose patterns differ from training.
    print("\n3. Stress test: test households with other patterns (trees, weighted average, months inside the range)")
    stress = []
    for k, (name, changes) in enumerate(SCENARIOS.items()):
        homes = with_changes(changes, STRESS_HOMES, seed=1000 + k)
        srows = tm.next_month_rows(homes, random.Random(2000 + k))
        sc = cases(srows)
        sr = ratios(srows, trees)
        e_t, e_w, ins = error(sc, "model", sr), error(sc, "weighted"), inside(sc, sr, _next_model.WIDEN)
        stress.append([name, pc(e_t), pc(e_w), pc(ins)])
        print(f"  {name:<54} {pc(e_t):>7} {pc(e_w):>7} {pc(ins):>7}")

    # 4. Learning curve: the median trees trained on fewer households.
    print("\n4. Learning curve: error against the number of training households")
    train_homes = sorted({r[0] for r in fit_rows})
    curve = []
    for n in CURVE + [len(train_homes)]:
        keep = set(random.Random(n).sample(train_homes, n)) if n < len(train_homes) else set(train_homes)
        sx, sy = xy([r for r in fit_rows if r[0] in keep])
        e = error(test_cases, "model", ratios(test, [tm.fit_trees(0.5, sx, sy)]))
        curve.append([f"{n:,}", pc(e)])
        print(f"  {n:>5} households  {pc(e)}")
    print(f"\nDone in {time.time() - start:.0f} s")

    top = by_cat[:3]
    doc = f"""# How the spending model was evaluated

Written by `scripts/evaluate_spending.py`. Run it again after `scripts/train_models.py` to update this page.

The model forecasts next month's spending without rent, EMIs and SIPs. These repeat at a fixed amount, so the app carries them over.
It learnt from generated Indian households ([scripts/households.py](../scripts/households.py)).
{tm.HOUSEHOLDS - len(test_ids) - len(calib_ids):,} households were used to train the trees, {len(calib_ids)} to set the width of the range, and {len(test_ids)} to test.
The test households were never seen in training.
Each test household gives {tm.DRAWS} forecasts, from 1 to 12 months of statement: {len(test_cases):,} forecasts in all.

The error is the total of the misses divided by the total spent (weighted absolute percentage error). Lower is better.

## 1. Compared with simpler methods

{table(["Method", "All forecasts", "3 months of statement or less", "Festival months"], base)}

The linear regression reads the same features as the trees and uses the same loss (median). It was fitted on {len(lin_rows):,} training rows.

Where the trees gain most over the weighted average, by category:

{table(["Category", "Share of spending", "Weighted average", "Trees", "Share of the total gain"],
       [[c, f"{s:.1f}%", pc(w), pc(t), f"{100 * g / gain:.0f}%"] for c, s, w, t, g in by_cat])}

## 2. Ablation: what each group of features adds

The trees were trained again without one group of features. With all features the error is {pc(full)}.

{table(["Features left out", "Error", "Change, in points"], ablation)}

## 3. Stress test: households that differ from the training households

The trees were trained on the usual households. Here they are tested on {STRESS_HOMES} new households each, generated with one pattern changed.
This shows what happens if real families do not follow a pattern we built in.

{table(["Test households", "Trees", "Weighted average", "Months inside the 8 in 10 range"], stress)}

## 4. Learning curve

{table(["Training households", "Error"], curve)}

## What this shows, and what it does not

- The trees beat every simpler method: {pc(full)} against {pc(avg)} for the weighted average.
- Most of the gain comes from {", ".join(c for c, *_ in top)}.
- The stress test shows how the model behaves when a pattern we built in is missing or larger in the test households.
- All of these tests use generated households. They do not show that real families follow these patterns.
  `scripts/check_statement.py` runs the same forecast on real statements.
"""
    (ROOT / "docs" / "evaluation.md").write_text(doc, encoding="utf-8")
    print("Wrote docs/evaluation.md")


if __name__ == "__main__":
    main()
