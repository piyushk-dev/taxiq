"""The investing forecast model.

It does not guess where markets go next. It replays history: each simulated future is
built from real Nifty 50 years, drawn at random with replacement (a bootstrap). So the
spread of outcomes matches what Indian shares have really done, crashes included. The
part kept in FDs earns a fixed rate. The seed is fixed, so the same inputs always give
the same answer, and moving one number changes only what that number changes.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

# Nifty 50 price change in each calendar year, in %. Source: NSE Indices.
NIFTY_50 = {
    2000: -14.65, 2001: -16.18, 2002: 3.25, 2003: 71.90, 2004: 10.68, 2005: 36.34, 2006: 39.83,
    2007: 54.77, 2008: -51.79, 2009: 75.76, 2010: 17.95, 2011: -24.62, 2012: 27.70, 2013: 6.76,
    2014: 31.39, 2015: -4.06, 2016: 3.01, 2017: 28.65, 2018: 3.15, 2019: 12.02, 2020: 14.90,
    2021: 24.12, 2022: 4.33, 2023: 20.03, 2024: 8.80,
}
FIRST, LAST = min(NIFTY_50), max(NIFTY_50)
DIVIDENDS = 1.3  # about what Nifty 50 companies pay out a year, in %
FUTURES = 2000
SEED = 2025

# Points taken off every share year, because the next 25 years may be slower than the last.
OUTLOOKS = {"same": 0.0, "slower": 2.0, "much_slower": 4.0}
OUTLOOK_TEXT = {
    "same": f"as good as {FIRST} to {LAST}",
    "slower": f"2% a year less than in {FIRST} to {LAST}",
    "much_slower": f"4% a year less than in {FIRST} to {LAST}",
}


def shares_for(years: float) -> int:
    """A common split by how soon the money is needed: shares can fall just before you need them."""
    return 0 if years < 3 else 30 if years < 5 else 50 if years < 7 else 70


def pick_shares(shares_pct, years: float) -> tuple[float, bool]:
    """(share of money in shares, True if TaxIQ picked it by the years)."""
    if shares_pct in (None, "", "auto"):
        return float(shares_for(years)), True
    v = float(shares_pct)
    if not 0 <= v <= 100:
        raise ValueError("The share in shares must be between 0% and 100%.")
    return v, False


def cut_for(outlook: str) -> float:
    if outlook not in OUTLOOKS:
        raise ValueError(f"Unknown outlook {outlook!r}. Use same, slower or much_slower.")
    return OUTLOOKS[outlook]


def mix_returns(shares_pct: float, fd_pct: float = 7, cut: float = 2) -> list[float]:
    """The mix's return in each historical year, as a fraction. Rebalanced once a year."""
    w = shares_pct / 100
    return [w * (r + DIVIDENDS - cut) / 100 + (1 - w) * fd_pct / 100 for r in NIFTY_50.values()]


def worst_year(shares_pct: float, fd_pct: float = 7, cut: float = 2) -> tuple[int, float]:
    rets = mix_returns(shares_pct, fd_pct, cut)
    i = min(range(len(rets)), key=rets.__getitem__)
    return list(NIFTY_50)[i], rets[i] * 100


def quantile(sorted_values: list[float], q: float) -> float:
    """Linear interpolation between the nearest ranks."""
    n = len(sorted_values)
    pos = q * (n - 1)
    lo = int(pos)
    hi = min(lo + 1, n - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


@dataclass
class Forecast:
    x: list[float]          # years from now at each point
    low: list[float]        # 1 in 10 futures end below this
    mid: list[float]        # half end below this
    high: list[float]       # 1 in 10 futures end above this
    invested: list[float]   # money put in so far
    finals: list[float]     # every future's value at the end
    per_rupee: list[float]  # every future's value of ₹1 a month (with the yearly raise)
    growth: list[float]     # every future's growth of ₹1 kept from the start

    def chance_at_least(self, target: float) -> float:
        return sum(v >= target for v in self.finals) / len(self.finals)

    def monthly_for(self, target: float, have_now: float, chance: float) -> float:
        """The monthly amount that reaches `target` in `chance` of the futures."""
        need = sorted(max(0.0, (target - have_now * g) / a) if a else 0.0 for a, g in zip(self.per_rupee, self.growth))
        return quantile(need, chance)


def run(monthly: float, years: float, shares_pct: float, have_now: float = 0, step_up_pct: float = 0,
        fd_pct: float = 7, cut: float = 2, futures: int = FUTURES) -> Forecast:
    """Simulate `futures` futures. Money goes in at the start of each month."""
    n = int(round(years * 12))
    if n < 1:
        raise ValueError("The number of years must be at least one month.")
    full, rest = divmod(n, 12)
    spans = [12] * full + ([rest] if rest else [])
    rets = mix_returns(shares_pct, fd_pct, cut)
    rates = [(1 + r) ** (1 / 12) - 1 for r in rets]

    def factors(m: float, months: int) -> tuple[float, float]:
        grow = (1 + m) ** months
        return grow, (months if m == 0 else (1 + m) * (grow - 1) / m)

    year12 = [factors(m, 12) for m in rates]
    rng = random.Random(SEED)
    raise_by = 1 + step_up_pct / 100
    by_point: list[list[float]] = [[] for _ in spans]
    finals, per_rupee, growth = [], [], []
    for _ in range(futures):
        a, g, amount = 0.0, 1.0, 1.0
        for s, months in enumerate(spans):
            if s:
                amount *= raise_by
            k = rng.randrange(len(rates))
            grow, ann = year12[k] if months == 12 else factors(rates[k], months)
            a = a * grow + amount * ann
            g *= grow
            by_point[s].append(monthly * a + have_now * g)
        per_rupee.append(a)
        growth.append(g)
        finals.append(monthly * a + have_now * g)

    x, low, mid, high, invested = [0.0], [have_now], [have_now], [have_now], [have_now]
    put, amount, done = have_now, monthly, 0
    for s, months in enumerate(spans):
        if s:
            amount *= raise_by
        put += amount * months
        done += months
        vals = sorted(by_point[s])
        x.append(round(done / 12, 2))
        low.append(quantile(vals, 0.1))
        mid.append(quantile(vals, 0.5))
        high.append(quantile(vals, 0.9))
        invested.append(put)
    return Forecast(x, low, mid, high, invested, finals, per_rupee, growth)


def _sip_value(rets: list[float]) -> float:
    """What ₹1 a month grows to over these yearly returns, money in at the start of each month."""
    a = 0.0
    for r in rets:
        m = (1 + r) ** (1 / 12) - 1
        grow = (1 + m) ** 12
        a = a * grow + ((1 + m) * (grow - 1) / m if m else 12)
    return a


def backtest(years: int = 5, shares_pct: float = 70, fd_pct: float = 7) -> tuple[int, int]:
    """Test the model on years it has not seen.

    For each run of `years` real years, build the range from all the other years only, then
    check whether the real result of a SIP over that run fell inside the 8 in 10 range.
    Returns (runs inside the range, runs tested).
    """
    history = list(NIFTY_50)
    rets = dict(zip(history, mix_returns(shares_pct, fd_pct, 0)))
    inside = tested = 0
    for s in range(len(history) - years + 1):
        held_out = history[s:s + years]
        actual = _sip_value([rets[y] for y in held_out])
        pool = [rets[y] for y in history if y not in held_out]
        rng = random.Random(SEED)
        sims = sorted(_sip_value([rng.choice(pool) for _ in range(years)]) for _ in range(FUTURES))
        inside += quantile(sims, 0.1) <= actual <= quantile(sims, 0.9)
        tested += 1
    return inside, tested
