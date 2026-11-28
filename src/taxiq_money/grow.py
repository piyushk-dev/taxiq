"""Saving and investing: SIPs, goals, retirement and how long a lump sum lasts.

Returns are assumptions the person picks, never promises. The app offers three:
careful 8%, middle 10% and hopeful 12% a year.
"""

from __future__ import annotations

import math

from taxiq_money.answer import Answer, months_text, need, optional, pct, rupees, short_rupees

ASSUMPTION = "Returns are an assumption you chose, not a promise. Markets fall as well as rise."


def sip_path(monthly_amount: float, annual_pct: float, years: float, step_up_pct: float = 0) -> list[tuple[float, float]]:
    """(value, money put in) at the end of each year. Money goes in at the start of each month."""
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
    """Monthly SIP that reaches `target` in `years`, counting what you already have."""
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


def _growth_chart(a: Answer, path: list[tuple[float, float]], title: str = "What your money could grow to", start: float = 0) -> None:
    a.line_chart(title, "Years from now", [
        {"name": "Value", "points": [[y, round(v + start)] for y, (v, _) in enumerate(path)]},
        {"name": "Money you put in", "points": [[y, round(p + start)] for y, (_, p) in enumerate(path)]},
    ])


def sip_answer(monthly_amount: float, annual_pct: float, years: float, step_up_pct: float = 0) -> Answer:
    """What a monthly SIP could grow to, at an assumed yearly return."""
    monthly_amount = need(monthly_amount, "the amount a month", 1)
    annual_pct = need(annual_pct, "the yearly return")
    years = need(years, "the number of years", 0, allow_equal=False)
    step_up_pct = optional(step_up_pct, "the yearly raise")
    path = sip_path(monthly_amount, annual_pct, years, step_up_pct)
    value, invested = path[-1]
    a = Answer("Monthly investing", f"{rupees(monthly_amount)} a month for {months_text(years * 12)} could grow to {short_rupees(value)} at {pct(annual_pct)} a year.", tone="good")
    a.figure("You put in", short_rupees(invested))
    a.figure("Growth", short_rupees(value - invested))
    _growth_chart(a, path)
    a.work("Monthly amount", rupees(monthly_amount), f"raised {pct(step_up_pct)} each year" if step_up_pct else "")
    a.work("Months", str(int(round(years * 12))), "each month's money grows from the day it goes in")
    for r in (8, 10, 12):
        if r != annual_pct:
            a.changes.append(f"At {r}% a year it would be {short_rupees(sip_value(monthly_amount, r, years, step_up_pct)[0])}.")
    if not step_up_pct:
        a.changes.append(f"Raising the SIP by 10% each year makes it {short_rupees(sip_value(monthly_amount, annual_pct, years, 10)[0])}.")
    a.assumptions.append(ASSUMPTION)
    a.data = {"value": value, "invested": invested}
    return a


def goal_answer(goal_today: float, years: float, annual_pct: float = 10, inflation_pct: float = 6, have_now: float = 0, goal_name: str = "your goal") -> Answer:
    """Monthly saving needed for a goal priced in today's money."""
    goal_today = need(goal_today, "what it costs today", 1)
    years = need(years, "the years from now", 0, allow_equal=False)
    annual_pct = need(annual_pct, "the yearly return")
    inflation_pct = need(inflation_pct, "the yearly price rise")
    have_now = optional(have_now, "what you have saved")
    target = goal_today * (1 + inflation_pct / 100) ** years
    monthly_amount = sip_needed(target, years, annual_pct, have_now)
    name = (goal_name or "your goal").strip()
    a = Answer("Saving for a goal", "", tone="good")
    if monthly_amount <= 0:
        a.headline = f"What you have saved already covers {name}, if it grows at {pct(annual_pct)} a year."
    else:
        a.headline = f"Save {rupees(monthly_amount)} a month to pay for {name} in {months_text(years * 12)}."
        grown = have_now * (1 + annual_pct / 1200) ** int(round(years * 12))
        path = sip_path(monthly_amount, annual_pct, years)
        _growth_chart(a, path, "Your savings for it", start=0)
        if have_now:
            a.chart["series"][0]["points"] = [[y, round(v + have_now * (1 + annual_pct / 1200) ** (12 * y))] for y, (v, _) in enumerate(path)]
        a.chart["mark"] = None
        a.work("Saved already", rupees(have_now), f"grows to {rupees(grown)}" if have_now else "")
    a.figure("Cost then", short_rupees(target), f"{short_rupees(goal_today)} today")
    a.work("Cost today", rupees(goal_today))
    for r in (8, 12):
        if r != annual_pct:
            a.changes.append(f"At {r}% a year you would need {rupees(sip_needed(target, years, r, have_now))} a month.")
    if years > 1 and monthly_amount > 0:
        a.changes.append(f"Starting a year later raises it to {rupees(sip_needed(target, years - 1, annual_pct, have_now))} a month.")
    if years < 5:
        a.facts.append("For goals under 5 years, many people keep the money in FDs or debt funds. Shares can fall just before you need the money.")
    a.assumptions.append(f"Prices rise {pct(inflation_pct)} a year. Savings grow {pct(annual_pct)} a year.")
    a.assumptions.append(ASSUMPTION)
    a.data = {"monthly": monthly_amount, "target": target}
    return a


def retirement_answer(age: float, retire_at: float, monthly_need_today: float, saved_now: float = 0, annual_pct: float = 10, inflation_pct: float = 6, live_to: float = 85) -> Answer:
    """Retirement target and the monthly saving that reaches it."""
    age = need(age, "your age", 15)
    retire_at = need(retire_at, "the age you want to stop working", age, allow_equal=False)
    monthly_need_today = need(monthly_need_today, "your monthly costs today", 1)
    saved_now = optional(saved_now, "what you have saved")
    annual_pct = need(annual_pct, "the yearly return")
    inflation_pct = need(inflation_pct, "the yearly price rise")
    live_to = need(live_to, "the age to plan until", retire_at, allow_equal=False)
    years_until = retire_at - age
    corpus, need_then = corpus_needed(monthly_need_today, years_until, live_to - retire_at, 7, inflation_pct)
    monthly_amount = sip_needed(corpus, years_until, annual_pct, saved_now)
    a = Answer("Retirement", f"To stop working at {retire_at:g}, aim for {short_rupees(corpus)}. That takes {rupees(monthly_amount)} a month from now.")
    a.figure("Your monthly costs then", rupees(need_then), f"{rupees(monthly_need_today)} today")
    path = sip_path(monthly_amount, annual_pct, years_until)
    a.line_chart("Your retirement savings", "Your age", [
        {"name": "Value", "points": [[age + y, round(v + saved_now * (1 + annual_pct / 1200) ** (12 * y))] for y, (v, _) in enumerate(path)]},
    ], {"x": retire_at, "label": f"Target {short_rupees(corpus)}"})
    a.work("Years until you stop working", f"{years_until:g}")
    a.work("Years the money must last", f"{live_to - retire_at:g}", f"to age {live_to:g}")
    a.work("Saved already", rupees(saved_now))
    if years_until > 5:
        later = sip_needed(corpus, years_until - 5, annual_pct, saved_now * (1 + annual_pct / 100) ** 5)
        a.changes.append(f"Starting 5 years later needs {rupees(later)} a month.")
    a.changes.append(f"Every ₹10,000 less in monthly costs today cuts the target by {short_rupees(corpus * 10_000 / monthly_need_today)}.")
    a.assumptions.append(f"Prices rise {pct(inflation_pct)} a year. Savings grow {pct(annual_pct)} a year until you stop working, then 7% in a safer mix.")
    a.assumptions.append(ASSUMPTION)
    a.data = {"corpus": corpus, "monthly": monthly_amount, "need_then": need_then}
    return a
