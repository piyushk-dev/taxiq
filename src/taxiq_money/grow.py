"""Saving and investing: SIPs, goals, retirement, real returns and how long a lump sum lasts.

SIPs, goals and retirement use the forecast model (forecast.py): it replays real Nifty 50
years thousands of times, so answers come as a likely amount with a bad and a good case,
or as the chance of reaching a goal. Nothing here is a promise.
"""

from __future__ import annotations

import math

from taxiq_money import forecast as fc
from taxiq_money.answer import Answer, months_text, need, optional, pct, rupees, short_rupees

ASSUMPTION = "The past is not a promise. Markets can do worse than anything in the data."
MODEL = (f"TaxIQ simulated {fc.FUTURES:,} futures. Each one is built from real Nifty 50 years "
         f"({fc.FIRST} to {fc.LAST}, plus {fc.DIVIDENDS:g}% a year for dividends), drawn at random. The rest of the money earns the FD rate.")
NO_TAX = "Tax and fund charges are not counted. A fund's yearly charge, its expense ratio, lowers the result."
NSE = ("NSE Indices: Nifty 50 history", "https://www.niftyindices.com/reports/historical-data")


def sip_path(monthly_amount: float, annual_pct: float, years: float, step_up_pct: float = 0) -> list[tuple[float, float]]:
    """(value, money put in) at the end of each year, at a fixed rate. Money goes in at the start of each month."""
    i = annual_pct / 1200
    months = int(round(years * 12))
    value, invested, amount, out = 0.0, 0.0, monthly_amount, [(0.0, 0.0)]
    for m in range(months):
        if m and m % 12 == 0:
            amount *= 1 + step_up_pct / 100
        value = (value + amount) * (1 + i)
        invested += amount
        if (m + 1) % 12 == 0 or m == months - 1:
            out.append((value, invested))
    return out


def sip_value(monthly_amount: float, annual_pct: float, years: float, step_up_pct: float = 0) -> tuple[float, float]:
    return sip_path(monthly_amount, annual_pct, years, step_up_pct)[-1]


def sip_needed(target: float, years: float, annual_pct: float, have_now: float = 0) -> float:
    """Monthly SIP that reaches `target` in `years` at a fixed rate, counting what you already have."""
    i = annual_pct / 1200
    n = int(round(years * 12))
    gap = target - have_now * (1 + i) ** n
    if gap <= 0:
        return 0.0
    factor = n if i == 0 else ((1 + i) ** n - 1) / i * (1 + i)
    return gap / factor


def money_path(corpus: float, monthly_need: float, annual_pct: float, inflation_pct: float, monthly_income: float = 0, max_years: int = 60) -> tuple[float, list[float]]:
    """Take out what you need each month (rising with prices each year).

    Returns (months until the money runs out, balance at the start of each year).
    """
    i = annual_pct / 1200
    bal, need_now, path = corpus, monthly_need, [corpus]
    for m in range(max_years * 12):
        if m and m % 12 == 0:
            need_now *= 1 + inflation_pct / 100
            path.append(max(bal, 0.0))
        draw = max(need_now - monthly_income, 0)
        bal -= draw
        if bal < 0:
            path.append(0.0)
            return m + max(0.0, 1 + bal / max(draw, 1)), path
        bal *= 1 + i
    return math.inf, path


def months_money_lasts(corpus: float, monthly_need: float, annual_pct: float, inflation_pct: float, monthly_income: float = 0, max_years: int = 60) -> float:
    return money_path(corpus, monthly_need, annual_pct, inflation_pct, monthly_income, max_years)[0]


def corpus_needed(monthly_need_today: float, years_until: float, years_needed: float, annual_pct: float, inflation_pct: float) -> tuple[float, float]:
    """Money needed on day one to pay a rising monthly need for `years_needed`. Returns (corpus, monthly need then)."""
    need_then = monthly_need_today * (1 + inflation_pct / 100) ** years_until
    real = (1 + annual_pct / 100) / (1 + inflation_pct / 100) - 1
    rm = (1 + real) ** (1 / 12) - 1
    n = int(round(years_needed * 12))
    if abs(rm) < 1e-12:
        return need_then * n, need_then
    return need_then * (1 - (1 + rm) ** -n) / rm * (1 + rm), need_then


# ---------- answers that use the forecast model ----------

def _fan(a: Answer, f: fc.Forecast, title: str, x0: float = 0, x_label: str = "Years from now") -> None:
    """The forecast as a chart: the likely range shaded, the most likely line, and the money put in."""
    xs = [x0 + x for x in f.x]
    a.line_chart(title, x_label, [
        {"name": "Most likely", "points": [[x, round(v)] for x, v in zip(xs, f.mid)]},
        {"name": "Money you put in", "points": [[x, round(v)] for x, v in zip(xs, f.invested)]},
    ], band={"name": "8 in 10 futures", "low": [[x, round(v)] for x, v in zip(xs, f.low)],
             "high": [[x, round(v)] for x, v in zip(xs, f.high)]})


def _mix_text(shares: float) -> str:
    if shares == 0:
        return "all in FDs"
    if shares == 100:
        return "all in shares"
    return f"{shares:g}% in shares, {100 - shares:g}% in FDs"


def _model_work(a: Answer, shares: float, picked: bool, years: float, outlook: str, fd_rate: float) -> None:
    a.work("Mix", _mix_text(shares), f"a common split for {months_text(years * 12)}" if picked else "you chose it")
    if shares:
        a.work("Share years", fc.OUTLOOK_TEXT[outlook], f"drawn from the Nifty 50, {fc.FIRST} to {fc.LAST}")
        year, worst = fc.worst_year(shares, fd_rate, fc.cut_for(outlook))
        a.facts.append(f"The worst year in the data is {year}. With your mix, that year cuts the value by {pct(-worst, 0)}. "
                       "Plan to sit through a year like that without selling.")
    if shares < 100:
        a.work("FD rate", pct(fd_rate), "before tax")
    a.work("Futures simulated", f"{fc.FUTURES:,}", "the same seed every time, so the answer moves only when your numbers do")


def sip_answer(monthly_amount: float, years: float, shares_pct="auto", outlook: str = "slower", step_up_pct: float = 0,
               have_now: float = 0, fd_rate: float = 7) -> Answer:
    """What a monthly SIP could grow to: the likely amount, a bad case and a good case."""
    monthly_amount = need(monthly_amount, "the amount a month", 1)
    years = need(years, "the number of years", 0, allow_equal=False)
    step_up_pct = optional(step_up_pct, "the yearly raise")
    have_now = optional(have_now, "what you have invested now")
    fd_rate = need(fd_rate, "the FD rate")
    shares, picked = fc.pick_shares(shares_pct, years)
    cut = fc.cut_for(outlook)
    f = fc.run(monthly_amount, years, shares, have_now, step_up_pct, fd_rate, cut)
    lo, mid, hi, put = f.low[-1], f.mid[-1], f.high[-1], f.invested[-1]
    loss = 1 - f.chance_at_least(put)
    short_and_risky = shares > 0 and years < 3
    raised = f", raised {pct(step_up_pct)} each year," if step_up_pct else ""
    a = Answer("Investing forecast", f"{rupees(monthly_amount)} a month{raised} for {months_text(years * 12)} will most likely grow to {short_rupees(mid)}.",
               tone="warn" if short_and_risky else "neutral")
    a.figure("Bad case", short_rupees(lo), "1 in 10 futures end lower")
    a.figure("Good case", short_rupees(hi), "1 in 10 futures end higher")
    a.figure("You put in", short_rupees(put), f"{pct(loss * 100, 0)} of futures end below this" if loss >= 0.005 else "no future ends below this")
    _fan(a, f, "What your money could grow to")
    _model_work(a, shares, picked, years, outlook, fd_rate)
    a.work("Monthly amount", rupees(monthly_amount), f"raised {pct(step_up_pct)} each year" if step_up_pct else "")
    if have_now:
        a.work("Invested now", rupees(have_now))
    if short_and_risky:
        a.warning = "Money you need within 3 years is safer in FDs or RDs. Shares can fall just before you need it."
    for other in (0, 50, 100):
        if other != shares:
            g = fc.run(monthly_amount, years, other, have_now, step_up_pct, fd_rate, cut)
            if other == 0:
                a.changes.append(f"All in FDs at {pct(fd_rate)}: {short_rupees(g.mid[-1])} for certain, before tax.")
            else:
                mix = _mix_text(other)
                a.changes.append(f"{mix[0].upper()}{mix[1:]}: most likely {short_rupees(g.mid[-1])}, bad case {short_rupees(g.low[-1])}.")
    if not step_up_pct:
        g = fc.run(monthly_amount, years, shares, have_now, 10, fd_rate, cut)
        a.changes.append(f"Raising the SIP by 10% each year: most likely {short_rupees(g.mid[-1])}.")
    a.assumptions += [MODEL, NO_TAX, ASSUMPTION]
    a.source(*NSE)
    a.data = {"short": f"Most likely {short_rupees(mid)} in {months_text(years * 12)}", "low": lo, "mid": mid, "high": hi, "invested": put, "loss_chance": loss, "shares_pct": shares}
    return a


def goal_answer(goal_today: float, years: float, shares_pct="auto", outlook: str = "slower", inflation_pct: float = 6,
                have_now: float = 0, goal_name: str = "your goal", fd_rate: float = 7) -> Answer:
    """Monthly saving that gives a 3 in 4 chance of paying for a goal priced in today's money."""
    goal_today = need(goal_today, "what it costs today", 1)
    years = need(years, "the years from now", 0, allow_equal=False)
    inflation_pct = need(inflation_pct, "the yearly price rise")
    have_now = optional(have_now, "what you have saved")
    fd_rate = need(fd_rate, "the FD rate")
    shares, picked = fc.pick_shares(shares_pct, years)
    cut = fc.cut_for(outlook)
    target = goal_today * (1 + inflation_pct / 100) ** years
    name = (goal_name or "your goal").strip()
    unit = fc.run(1, years, shares, have_now, 0, fd_rate, cut)  # values are linear in the monthly amount
    m75 = unit.monthly_for(target, have_now, 0.75)
    m90 = unit.monthly_for(target, have_now, 0.9)
    a = Answer("Saving for a goal", "")
    safe = sip_needed(target, years, ((1 + fd_rate / 100) ** (1 / 12) - 1) * 1200, have_now) if shares else m75
    # For a goal under 7 years, when FDs need the same or less, shares add risk and buy nothing.
    fd_first = shares > 0 and m75 > 0 and years < 7 and safe <= m75 + 0.5
    if m75 <= 0:
        f = fc.run(0, years, shares, have_now, 0, fd_rate, cut)
        a.headline = f"What you have saved already gives a {pct(f.chance_at_least(target) * 100, 0)} chance of paying for {name}."
    elif fd_first:
        f = fc.run(safe, years, 0, have_now, 0, fd_rate, cut)
        a.headline = (f"Save {rupees(safe)} a month in FDs or RDs to pay for {name} in {months_text(years * 12)}. "
                      "Putting part of it in shares would not lower that amount.")
    else:
        f = fc.run(m75, years, shares, have_now, 0, fd_rate, cut)
        a.headline = f"Save {rupees(m75)} a month for a 3 in 4 chance of paying for {name} in {months_text(years * 12)}."
    _fan(a, f, "Your savings for it")
    a.figure("Cost then", short_rupees(target), f"{short_rupees(goal_today)} today")
    if fd_first:
        a.figure(f"With {_mix_text(shares)}", f"{rupees(m75)} a month", "for a 3 in 4 chance only")
    elif m90 > m75:
        a.figure("For a 9 in 10 chance", f"{rupees(m90)} a month")
    a.work("Cost today", rupees(goal_today))
    a.work("Prices rise", f"{pct(inflation_pct)} a year", f"so it costs {rupees(target)} then")
    if have_now:
        a.work("Saved already", rupees(have_now))
    _model_work(a, shares, picked, years, outlook, fd_rate)
    if m75 > 0:
        a.work("Monthly amount", rupees(m75), "reaches the cost in 3 of every 4 futures")
    if fd_first:
        a.facts.append(f"For {months_text(years * 12)}, the model expects shares to earn little more than an FD, "
                       "and they can fall just before you need the money. So the FD amount is the safer plan.")
    elif shares:
        a.changes.append(f"All in FDs you would need {rupees(safe)} a month, with no market risk, before tax. "
                         "FD interest is taxed every year at your slab rate, so after tax you would need more.")
        if m75 > 0:
            a.facts.append(f"In half of the futures, {rupees(unit.monthly_for(target, have_now, 0.5))} a month is enough. "
                           "The plan above asks for more, so that 3 in 4 futures get there.")
    if years > 1 and m75 > 0 and not fd_first:
        later = fc.run(1, years - 1, fc.pick_shares(shares_pct, years - 1)[0], have_now, 0, fd_rate, cut)
        a.changes.append(f"Starting a year later raises it to {rupees(later.monthly_for(target, have_now, 0.75))} a month.")
    a.assumptions += [MODEL, NO_TAX, ASSUMPTION]
    a.source(*NSE)
    a.data = {"monthly": safe if fd_first else m75, "monthly_90": m90, "target": target, "shares_pct": 0 if fd_first else shares,
              "fd_first": fd_first}
    return a


def retirement_answer(age: float, retire_at: float, monthly_need_today: float, saved_now: float = 0, shares_pct="auto",
                      outlook: str = "slower", inflation_pct: float = 6, live_to: float = 85, fd_rate: float = 7) -> Answer:
    """Retirement target, and the monthly saving that reaches it in 3 of every 4 futures."""
    age = need(age, "your age", 15)
    retire_at = need(retire_at, "the age you want to stop working", age, allow_equal=False)
    monthly_need_today = need(monthly_need_today, "your monthly costs today", 1)
    saved_now = optional(saved_now, "what you have saved")
    inflation_pct = need(inflation_pct, "the yearly price rise")
    live_to = need(live_to, "the age to plan until", retire_at, allow_equal=False)
    fd_rate = need(fd_rate, "the FD rate")
    years_until = retire_at - age
    shares, picked = fc.pick_shares(shares_pct, years_until)
    cut = fc.cut_for(outlook)
    corpus, need_then = corpus_needed(monthly_need_today, years_until, live_to - retire_at, 7, inflation_pct)
    unit = fc.run(1, years_until, shares, saved_now, 0, fd_rate, cut)
    monthly_amount = unit.monthly_for(corpus, saved_now, 0.75)
    a = Answer("Retirement", f"To stop working at {retire_at:g}, aim for {short_rupees(corpus)}. "
                             f"Save {rupees(monthly_amount)} a month for a 3 in 4 chance of getting there.")
    a.figure("Your monthly costs then", rupees(need_then), f"{rupees(monthly_need_today)} today")
    a.figure("For a 9 in 10 chance", f"{rupees(unit.monthly_for(corpus, saved_now, 0.9))} a month")
    f = fc.run(monthly_amount, years_until, shares, saved_now, 0, fd_rate, cut)
    _fan(a, f, "Your retirement savings", x0=age, x_label="Your age")
    a.chart["mark"] = {"x": retire_at, "label": f"Target {short_rupees(corpus)}"}
    a.work("Years until you stop working", f"{years_until:g}")
    a.work("Years the money must last", f"{live_to - retire_at:g}", f"to age {live_to:g}")
    a.work("Saved already", rupees(saved_now))
    _model_work(a, shares, picked, years_until, outlook, fd_rate)
    if years_until > 5:
        later = fc.run(1, years_until - 5, shares, saved_now, 0, fd_rate, cut)
        a.changes.append(f"Starting 5 years later needs {rupees(later.monthly_for(corpus, saved_now, 0.75))} a month.")
    a.changes.append(f"Every ₹10,000 less in monthly costs today cuts the target by {short_rupees(corpus * 10_000 / monthly_need_today)}.")
    a.assumptions.append(f"Prices rise {pct(inflation_pct)} a year. After you stop working the money earns 7% in a safer mix.")
    a.assumptions += [MODEL, NO_TAX, ASSUMPTION]
    a.source(*NSE)
    a.data = {"corpus": corpus, "monthly": monthly_amount, "need_then": need_then, "shares_pct": shares}
    return a


# ---------- what an investment really earned ----------

def _value_at(rate: float, monthly: float, months: int, lump: float) -> float:
    """Value after `months` at a monthly rate, with money in at the start of each month."""
    grow = (1 + rate) ** months
    ann = months if rate == 0 else (1 + rate) * (grow - 1) / rate
    return monthly * ann + lump * grow


def real_return(value_now: float, months_invested: float, monthly_amount: float = 0, lump_sum: float = 0, fd_rate: float = 7) -> Answer:
    """The yearly return an investment really earned (XIRR), from what went in and what it is worth."""
    value_now = need(value_now, "what it is worth today")
    months = int(round(need(months_invested, "the months you have invested", 1)))
    monthly_amount = optional(monthly_amount, "the amount a month")
    lump_sum = optional(lump_sum, "the one-time amount")
    fd_rate = need(fd_rate, "the FD rate")
    if not monthly_amount and not lump_sum:
        raise ValueError("Enter the amount a month, the one-time amount, or both.")
    put = monthly_amount * months + lump_sum
    lo, hi = -0.99, 1.0
    for _ in range(100):  # the value rises with the rate, so halving the gap always converges
        mid = (lo + hi) / 2
        if _value_at(mid, monthly_amount, months, lump_sum) < value_now:
            lo = mid
        else:
            hi = mid
    yearly = ((1 + lo) ** 12 - 1) * 100
    fd_value = _value_at((1 + fd_rate / 100) ** (1 / 12) - 1, monthly_amount, months, lump_sum)
    gain = value_now - put
    if months < 12:  # a yearly rate from a few months says little, so show the plain change
        gain_pct = (value_now - put) / put * 100
        a = Answer("What it really earned", f"In {months_text(months)} your investment {'grew' if gain_pct >= 0 else 'fell'} by {pct(abs(gain_pct))}.")
        a.facts.append("Over less than a year, shares often fall for a while. Judge a fund over 3 years or more.")
    elif yearly >= 0:
        a = Answer("What it really earned", f"Your investment earned {pct(yearly)} a year.", tone="neutral" if yearly >= fd_rate else "warn")
    else:
        a = Answer("What it really earned", f"Your investment lost {pct(-yearly)} a year.", tone="warn")
    a.figure("Total gain", short_rupees(gain), f"{pct(gain / put * 100)} of what you put in, over {months_text(months)}")
    a.figure(f"An FD at {pct(fd_rate)} would be", short_rupees(fd_value), "before tax")
    a.work("You put in", rupees(put), f"{rupees(monthly_amount)} a month for {months} months" if monthly_amount else "")
    if lump_sum:
        a.work("One-time amount", rupees(lump_sum), "at the start")
    a.work("Worth today", rupees(value_now))
    a.work("Yearly return", pct(yearly), "the rate at which each rupee put in grows to today's value. Apps call this XIRR")
    if monthly_amount and months > 12:
        a.facts.append("Apps often show the total gain as a percentage. That is not a yearly return. "
                       "A SIP's money went in at different times, so only part of it has grown for the whole period.")
    if yearly < fd_rate and months >= 12:
        a.step("Before you add more money, compare your fund's yearly return with a Nifty 50 index fund over the same years. Check the fund's expense ratio too.")
    a.assumptions.append("Every monthly amount went in at the start of its month. Withdrawals and dividends paid out are not counted.")
    a.data = {"yearly_pct": yearly, "invested": put, "fd_value": fd_value}
    return a
