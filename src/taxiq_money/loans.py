"""Loans, EMIs, credit cards and getting out of debt.

Loans use a yearly rate, as lenders quote it (12 means 12% a year, charged at 1%
a month). Cards use the monthly rate printed on the statement, plus 18% GST on
the interest, and a minimum due of 5% of the balance or ₹200. Every tool uses
this one card model, so the same card gives the same answer everywhere.
"""

from __future__ import annotations

import datetime as dt
import math

from taxiq_money.answer import Answer, add_months, month_year, months_text, need, optional, pct, rupees, short_rupees

MAX_MONTHS = 1200  # 100 years: beyond this a debt never ends
GST = 0.18
CARD_MIN_PCT = 5
CARD_MIN_FLOOR = 200
CARD_RATE = 3.6  # % a month, typical on Indian card statements

RBI_RESET = "https://website.rbi.org.in/web/rbi/-/notifications/reset-of-floating-interest-rate-on-equated-monthly-instalments-emi-based-personal-loans-12529"
RBI_COMPLAINTS = "https://cms.rbi.org.in"


def card_rule(rate_month: float) -> str:
    return f"Card interest {pct(rate_month)} a month plus 18% GST on it. Minimum due is 5% of the balance, at least ₹200."


def monthly(rate_pct: float) -> float:
    """Monthly rate of a loan quoted per year."""
    return rate_pct / 1200


def card_monthly(rate_month_pct: float) -> float:
    """Monthly cost of card debt: the statement rate plus GST on the interest."""
    return rate_month_pct / 100 * (1 + GST)


def card_minimum_due(balance: float) -> float:
    return min(balance, max(balance * CARD_MIN_PCT / 100, CARD_MIN_FLOOR))


def emi(principal: float, rate_pct: float, months: int) -> float:
    """The fixed monthly payment that clears `principal` in `months`."""
    if months <= 0:
        raise ValueError("The loan must last at least one month.")
    r = monthly(rate_pct)
    if r == 0:
        return principal / months
    f = (1 + r) ** months
    return principal * r * f / (f - 1)


def run_debt(balance: float, r: float, pay) -> tuple[float, float, list[float]]:
    """Charge rate r each month and pay pay(balance). Returns (months, interest, balance at each year end)."""
    bal, months, interest, path = balance, 0, 0.0, [balance]
    while bal > 0.5:
        i = bal * r
        interest += i
        bal += i
        bal -= min(pay(bal), bal)
        months += 1
        if months % 12 == 0:
            path.append(bal)
        if months > MAX_MONTHS or (months > 1 and pay(bal) <= bal * r and bal >= balance):
            return math.inf, math.inf, path
    path.append(0.0)
    return months, interest, path


def run_loan(principal: float, rate_pct: float, payment: float) -> tuple[float, float]:
    """A loan paid with a fixed amount. Returns (months, total interest); inf if it never ends."""
    if principal > 0 and payment <= principal * monthly(rate_pct) + 1e-9:
        return math.inf, math.inf
    m, i, _ = run_debt(principal, monthly(rate_pct), lambda b: payment)
    return m, i


def _years(path: list[float]) -> list[list[float]]:
    return [[y, round(v)] for y, v in enumerate(path)]


def emi_answer(principal: float, rate_pct: float, years: float) -> Answer:
    """EMI and total interest for a loan."""
    principal = need(principal, "the loan amount", 1)
    rate_pct = need(rate_pct, "the interest rate")
    years = need(years, "the number of years", 0, allow_equal=False)
    months = int(round(years * 12))
    e = emi(principal, rate_pct, months)
    total = e * months
    a = Answer("EMI", f"Your EMI is {rupees(e)} a month for {months_text(months)}.")
    a.figure("Total interest", short_rupees(total - principal), f"{pct((total - principal) / total * 100, 0)} of everything you pay")
    a.work("Loan amount", rupees(principal))
    a.work("Interest rate", pct(rate_pct) + " a year", f"{pct(rate_pct / 12, 3)} a month")
    a.work("Number of EMIs", str(months), "EMI = P × r × (1+r)^n ÷ ((1+r)^n − 1)")
    a.data = {"emi": e, "months": months, "interest": total - principal}
    return a


def rate_reset(outstanding: float, old_rate: float, new_rate: float, emi_now: float, today: dt.date | None = None) -> Answer:
    """The bank changed the rate. Compare keeping the EMI against keeping the end date."""
    outstanding = need(outstanding, "the amount still owed", 1)
    old_rate = need(old_rate, "the old rate")
    new_rate = need(new_rate, "the new rate")
    emi_now = need(emi_now, "your EMI", 1)
    today = today or dt.date.today()

    months_before, interest_before = run_loan(outstanding, old_rate, emi_now)
    if math.isinf(months_before):
        raise ValueError("At the old rate this EMI does not even cover the interest. Check the amount still owed and the EMI.")
    months_keep, interest_keep, path_keep = run_debt(outstanding, monthly(new_rate), lambda b: emi_now)
    emi_keep_date = emi(outstanding, new_rate, int(months_before))
    interest_keep_date = emi_keep_date * months_before - outstanding
    _, _, path_date = run_debt(outstanding, monthly(new_rate), lambda b: emi_keep_date)
    end_before = add_months(today, int(months_before))

    a = Answer("Rate change on your loan", "")
    if math.isinf(months_keep):
        a.headline = f"At {pct(new_rate)}, your EMI of {rupees(emi_now)} no longer covers the interest. The loan would never end. You need an EMI of at least {rupees(emi_keep_date)} to finish on time."
        a.tone = "bad"
    else:
        extra = months_keep - months_before
        a.headline = (
            f"If your EMI stays at {rupees(emi_now)}, the loan now ends in {month_year(add_months(today, int(months_keep)))}, "
            f"{months_text(extra)} later, and costs {short_rupees(interest_keep - interest_before)} more in interest."
            if extra > 0
            else f"Your loan still ends in {month_year(add_months(today, int(months_keep)))} with the same EMI."
        )
        a.tone = "warn" if extra > 12 else "neutral"
        a.figure("Interest saved by raising the EMI", short_rupees(interest_keep - interest_keep_date))
    a.figure("EMI that keeps your end date", rupees(emi_keep_date), f"ends {month_year(end_before)}")
    series = [{"name": f"EMI {rupees(emi_keep_date)}", "points": _years(path_date)}]
    if not math.isinf(months_keep):
        series.insert(0, {"name": f"EMI {rupees(emi_now)}", "points": _years(path_keep)})
        a.line_chart("Amount still owed", "Years from now", series)

    a.work("Still owed", rupees(outstanding))
    a.work("Rate", f"{pct(old_rate)} to {pct(new_rate)}")
    a.work("Months left at the old rate", str(int(months_before)), f"ends {month_year(end_before)}")
    a.work("Interest left at the old rate", rupees(interest_before))
    a.work("Same EMI at the new rate: months left", "never" if math.isinf(months_keep) else str(int(months_keep)))
    a.work("Same EMI at the new rate: interest left", rupees(interest_keep))
    a.work("Higher EMI: interest left", rupees(interest_keep_date))

    a.changes.append(f"Raising the EMI by {rupees(emi_keep_date - emi_now)} keeps the old end date.")
    if not math.isinf(months_keep):
        m2, i2 = run_loan(outstanding, new_rate, emi_now + 2000)
        if not math.isinf(m2) and months_keep - m2 >= 1:
            a.changes.append(f"Even ₹2,000 more a month ends the loan {months_text(months_keep - m2)} sooner and saves {short_rupees(interest_keep - i2)}.")
    a.step("Ask your lender in writing which option they applied: a higher EMI, a longer loan, or both. RBI rules let you choose.", link=RBI_RESET, link_label="RBI rules")
    a.step("Check the statement your lender must send each quarter. It shows the EMIs left and the current rate.")
    a.step("If the lender does not reply in 30 days, complain to the RBI Ombudsman.", link=RBI_COMPLAINTS, link_label="RBI Ombudsman")
    a.source("RBI: reset of floating interest rate on EMI loans, August 2023", RBI_RESET)
    a.data = {"months_before": months_before, "months_keep_emi": months_keep, "emi_keep_date": emi_keep_date, "interest_before": interest_before, "interest_keep_emi": interest_keep, "interest_keep_date": interest_keep_date}
    return a


def prepay(outstanding: float, rate_pct: float, emi_now: float, amount: float, savings_after: float | None = None, monthly_essentials: float | None = None) -> Answer:
    """Pay `amount` towards the loan now. Show both ways a lender can apply it."""
    outstanding = need(outstanding, "the amount still owed", 1)
    rate_pct = need(rate_pct, "the interest rate")
    emi_now = need(emi_now, "your EMI", 1)
    amount = min(need(amount, "the amount you want to prepay", 1), outstanding)
    months_before, interest_before = run_loan(outstanding, rate_pct, emi_now)
    if math.isinf(months_before):
        raise ValueError("This EMI does not cover the interest, so the loan never ends. Check the amount still owed and the EMI.")
    left = outstanding - amount
    if left <= 0.5:
        months_after, interest_after, new_emi, interest_emi = 0, 0.0, 0.0, 0.0
    else:
        months_after, interest_after = run_loan(left, rate_pct, emi_now)
        new_emi = emi(left, rate_pct, int(months_before))
        interest_emi = new_emi * months_before - left
    saved_tenure = interest_before - interest_after
    saved_emi = interest_before - interest_emi

    a = Answer("Prepay a loan", f"Paying {short_rupees(amount)} now saves {short_rupees(saved_tenure)} in interest and ends the loan {months_text(months_before - months_after)} sooner.", tone="good")
    if left > 0.5:
        a.figure("Or keep the end date: new EMI", rupees(new_emi), f"saves {short_rupees(saved_emi)}")
    a.work("Still owed", rupees(outstanding))
    a.work("Prepayment", rupees(amount))
    a.work("Months left now", str(int(months_before)))
    a.work("Interest left now", rupees(interest_before))
    a.work("Same EMI after prepaying: months left", str(int(months_after)))
    a.work("Same EMI after prepaying: interest left", rupees(interest_after))
    a.work("Same end date: interest left", rupees(interest_emi))
    a.changes.append("A shorter loan saves more interest than a smaller EMI. A smaller EMI frees cash every month.")
    a.changes.append(f"Each rupee you prepay saves about {saved_tenure / amount:.2f} rupees of interest at {pct(rate_pct)}.")
    if savings_after not in (None, "") and monthly_essentials not in (None, "", 0):
        buffer = need(savings_after, "savings left after prepaying") / need(monthly_essentials, "monthly essentials", 1)
        a.work("Savings left after prepaying", rupees(float(savings_after)), f"{buffer:.1f} months of essentials")
        if buffer < 6:
            a.tone = "warn"
            a.facts.append(f"After prepaying you would have {buffer:.1f} months of essential costs saved. Most people keep 6 months for a job loss or an illness.")
    a.step("Ask the lender to use the prepayment to shorten the loan, unless you need a lower EMI. Get it in writing.")
    a.step("Ask about any prepayment charge before you pay.")
    a.step("Collect the new repayment schedule and check the end date.")
    a.data = {"saved_tenure": saved_tenure, "saved_emi": saved_emi, "months_before": months_before, "months_after": months_after, "new_emi": new_emi}
    return a


def _irr_monthly(cashflows: list[float]) -> float:
    """Monthly rate r with sum(cf_t / (1+r)^t) = 0, by bisection. cashflows[0] is now."""
    def npv(r):
        return sum(cf / (1 + r) ** t for t, cf in enumerate(cashflows))

    lo, hi = -0.99, 1.0
    if npv(lo) * npv(hi) > 0:
        return math.nan
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def true_cost(cash_price: float, months: int, monthly_payment: float, upfront_fee: float = 0, monthly_extra: float = 0) -> Answer:
    """What a 'no-cost EMI' or a small loan really costs a year."""
    cash_price = need(cash_price, "the price if you pay in full", 1)
    months = int(need(months, "the number of EMIs", 1))
    monthly_payment = need(monthly_payment, "the EMI", 1)
    upfront_fee = optional(upfront_fee, "the processing fee")
    monthly_extra = optional(monthly_extra, "the extra charges each month")
    pay = monthly_payment + monthly_extra
    r = _irr_monthly([-(cash_price - upfront_fee)] + [pay] * months)
    total = pay * months + upfront_fee
    extra = total - cash_price
    yearly = r * 12 * 100 if not math.isnan(r) else 0.0
    effective = ((1 + r) ** 12 - 1) * 100 if not math.isnan(r) else 0.0
    a = Answer("True cost of an EMI", "")
    if extra <= 0.5:
        a.headline = "This plan costs nothing extra over the cash price."
        a.tone = "good"
    else:
        a.headline = f"You pay {rupees(extra)} more than the cash price. That is a loan at {pct(effective)} a year."
        a.tone = "warn" if effective > 12 else "neutral"
        a.figure("Total you pay", rupees(total), f"against {rupees(cash_price)} in cash")
    a.work("Cash price", rupees(cash_price))
    a.work("Processing fee", rupees(upfront_fee))
    a.work("EMI", rupees(monthly_payment), f"for {months} months")
    a.work("Extra each month", rupees(monthly_extra), "GST on the interest and other charges")
    if extra > 0.5:
        a.work("Rate the way lenders quote it", pct(yearly), "monthly rate × 12")
    a.step("Check your card statement after the first EMI. GST on the interest and a processing fee often show up only there.")
    a.data = {"extra": extra, "effective_rate": effective}
    return a


def card_minimum(outstanding: float, monthly_rate_pct: float = CARD_RATE, fixed_payment: float | None = None) -> Answer:
    """Paying only the minimum due on a credit card, against paying a fixed amount."""
    outstanding = need(outstanding, "your card balance", 1)
    rate = need(monthly_rate_pct, "the interest a month")
    r = card_monthly(rate)
    m_min, i_min, path_min = run_debt(outstanding, r, card_minimum_due)
    a = Answer("Credit card: minimum due", "", tone="warn")
    a.headline = (
        "Paying only the minimum, this balance never clears."
        if math.isinf(m_min)
        else f"Paying only the minimum, your {rupees(outstanding)} card takes {months_text(m_min)} to clear and costs {short_rupees(i_min)} in interest."
    )
    a.work("Card balance", rupees(outstanding))
    a.work("Interest", f"{pct(rate)} a month", f"{pct(((1 + r) ** 12 - 1) * 100, 0)} a year with GST")
    a.work("Minimum due", "5% of the balance", "at least ₹200")
    series = [{"name": "Minimum due only", "points": _years(path_min), "tone": "bad"}]
    fixed = optional(fixed_payment, "what you could pay each month")
    if fixed:
        m_fix, i_fix, path_fix = run_debt(outstanding, r, lambda b: fixed)
        a.figure(f"Paying {rupees(fixed)} a month", months_text(m_fix), f"interest {short_rupees(i_fix)}")
        if not math.isinf(i_fix) and not math.isinf(i_min):
            a.figure("Interest you save", short_rupees(i_min - i_fix))
        series.append({"name": f"{rupees(fixed)} a month", "points": _years(path_fix), "tone": "good"})
        a.data["fixed"] = {"months": m_fix, "interest": i_fix}
    if not math.isinf(m_min):
        a.line_chart("Card balance", "Years from now", series)
    a.changes.append("A personal loan at a lower rate can replace card debt, if you stop adding to the card.")
    a.step("Stop using the card for new spending until the balance is clear.")
    a.step("Pay more than the minimum every month, before the due date, to avoid late fees.")
    a.assumptions.append(card_rule(rate))
    a.data.update({"months_minimum": m_min, "interest_minimum": i_min})
    return a


# ---------- several debts ----------

def _clean_debts(debts: list[dict]) -> list[dict]:
    if not debts:
        raise ValueError("Add at least one loan or card.")
    out = []
    for i, d in enumerate(debts):
        name = (d.get("name") or f"Debt {i + 1}").strip()
        kind = "card" if (d.get("kind") == "card") else "loan"
        balance = need(d.get("balance"), f"what you still owe on {name}", 0)
        if kind == "card":
            rate = need(d.get("rate") if d.get("rate") not in (None, "") else CARD_RATE, f"the monthly rate on {name}")
            out.append({"name": name, "kind": kind, "balance": balance, "rate": rate, "r": card_monthly(rate), "emi": None})
        else:
            rate = need(d.get("rate"), f"the yearly rate on {name}")
            pay = need(d.get("min_payment"), f"the EMI on {name}", 0)
            out.append({"name": name, "kind": kind, "balance": balance, "rate": rate, "r": monthly(rate), "emi": pay})
    return out


def _min_due(d: dict) -> float:
    return card_minimum_due(d["balance"]) if d["kind"] == "card" else min(d["emi"], d["balance"])


def HIGHEST_RATE(d: dict) -> float:
    return -d["r"]


def SMALLEST_BALANCE(d: dict) -> float:
    return d["balance"]


def _simulate(debts: list[dict], budget: float | None, order_key=HIGHEST_RATE):
    """Each month: add interest, pay every minimum, then put what is left of `budget` on debts in order.

    budget None means pay only the minimums. Returns (months, interest, [(name, month closed)], total owed each month).
    """
    ds = [dict(d) for d in debts]
    month, interest, finished, path = 0, 0.0, [], [sum(d["balance"] for d in ds)]
    while any(d["balance"] > 0.5 for d in ds):
        month += 1
        if month > MAX_MONTHS:
            return math.inf, math.inf, finished, path
        for d in ds:
            if d["balance"] > 0.5:
                i = d["balance"] * d["r"]
                interest += i
                d["balance"] += i
        left = math.inf if budget is None else budget
        for d in ds:
            if d["balance"] > 0.5:
                p = min(_min_due(d), d["balance"], left)
                d["balance"] -= p
                left -= p
        if budget is not None:
            for d in sorted([d for d in ds if d["balance"] > 0.5], key=order_key):
                p = min(left, d["balance"])
                d["balance"] -= p
                left -= p
                if left <= 0:
                    break
        for d in ds:
            if d["balance"] <= 0.5 and d["name"] not in [f[0] for f in finished]:
                finished.append((d["name"], month))
        path.append(sum(max(d["balance"], 0) for d in ds))
    return month, interest, finished, path


def debt_plan(debts: list[dict], monthly_budget: float) -> Answer:
    """Clear several debts with one monthly budget, highest rate first.

    Each debt is {"name", "kind": "card" or "loan", "balance", "rate", "min_payment"}.
    For a card, rate is the monthly rate on the statement (3.6 means 3.6% a month) and the
    minimum due follows the card rule. For a loan, rate is yearly and min_payment is the EMI.
    """
    budget = need(monthly_budget, "what you can pay towards debts each month", 1)
    clean = _clean_debts(debts)
    due_now = sum(_min_due(d) for d in clean)
    a = Answer("Getting out of debt", "")
    a.work("Total owed", rupees(sum(d["balance"] for d in clean)))
    a.work("Minimum payments this month", rupees(due_now))
    a.work("Your budget for debts", rupees(budget) + " a month")
    if any(d["kind"] == "card" for d in clean):
        a.assumptions.append(card_rule(next(d["rate"] for d in clean if d["kind"] == "card")))
    if budget + 0.5 < due_now:
        a.headline = f"Your budget is {rupees(due_now - budget)} short of this month's minimum payments. Talk to your lenders before you miss one."
        a.tone = "bad"
        a.step("Call each lender and ask for a lower EMI or a longer loan (restructuring). Ask for the offer in writing.")
        a.step("Do not take a new app loan to pay an old one. It adds a new, higher EMI.")
        a.step("If a recovery agent threatens you, complain to the lender, then to the RBI Ombudsman.", link=RBI_COMPLAINTS, link_label="RBI Ombudsman")
        a.facts.append("Recovery agents may call only between 8 am and 7 pm, and may not threaten or shame you.")
        a.data = {"short": due_now - budget}
        return a

    m_av, i_av, order_av, path = _simulate(clean, budget, HIGHEST_RATE)
    if math.isinf(m_av):
        a.headline = "At this budget the debts keep growing. You need a bigger monthly budget or a lower rate."
        a.tone = "bad"
        return a
    many = len(clean) > 1
    a.headline = f"With {rupees(budget)} a month you are debt-free in {months_text(m_av)}" + (", if you clear the highest rate first." if many else ".")
    a.tone = "warn" if m_av > 36 or any(d["kind"] == "card" for d in clean) else "good"
    a.figure("Interest you will pay", short_rupees(i_av))
    if many:
        a.figure("Clear them in this order", ", then ".join(n for n, _ in order_av), "; ".join(f"{n} closes in month {m}" for n, m in order_av))
        m_sn, i_sn, order_sn, _ = _simulate(clean, budget, SMALLEST_BALANCE)
        if [n for n, _ in order_sn] != [n for n, _ in order_av] and i_sn - i_av > 1:
            a.changes.append(f"Clearing the smallest balance first costs {rupees(i_sn - i_av)} more, but closes a debt sooner. Some people find that easier to stick with.")
    if m_av > 6:
        a.line_chart("Total you owe", "Months from now", [{"name": "Total owed", "points": [[m, round(v)] for m, v in enumerate(path)]}])
    extra = max(500, round(budget * 0.1, -2))
    m_x, i_x, _, _ = _simulate(clean, budget + extra, HIGHEST_RATE)
    if not math.isinf(m_x):
        sooner = m_av - m_x
        if sooner >= 1:
            a.changes.append(f"Paying {rupees(extra)} more a month makes you debt-free {months_text(sooner)} sooner and saves {rupees(i_av - i_x)}.")
        else:
            a.changes.append(f"Paying {rupees(extra)} more a month saves {rupees(i_av - i_x)} in interest. You still finish in {months_text(m_x)}.")
    a.step("Pay every minimum on time. Put every extra rupee on the first debt in the order shown.")
    a.step("Do not open new cards or app loans until you are debt-free.")
    a.facts.append("Debt settlement companies cut what you owe, but your credit report then marks the loan as settled for years.")
    a.data = {"months": m_av, "interest": i_av, "order": order_av}
    return a


def consolidate(debts: list[dict], new_rate: float, new_years: float, fee_pct: float = 2, monthly_budget: float | None = None) -> Answer:
    """One new loan to replace several: is it cheaper than your own plan, or than the minimums?

    Each debt is {"name", "kind": "card" or "loan", "balance", "rate", "min_payment"}, as in debt_plan.
    monthly_budget is what you can pay towards debts each month; with it, the loan is compared with
    clearing the debts yourself at that budget.
    """
    clean = _clean_debts(debts)
    new_rate = need(new_rate, "the new loan's rate")
    new_years = need(new_years, "the new loan's years", 0, allow_equal=False)
    fee_pct = optional(fee_pct, "the processing fee")
    total = sum(d["balance"] for d in clean)
    months = int(round(new_years * 12))
    fee = total * fee_pct / 100 * (1 + GST)
    loan = total + fee
    new_emi = emi(loan, new_rate, months)
    new_cost = new_emi * months - total
    m_cur, i_cur, _, _ = _simulate(clean, None)
    due_now = sum(_min_due(d) for d in clean)
    budget = optional(monthly_budget, "what you can pay each month")
    m_own, i_own = (math.inf, math.inf)
    order_own: list = []
    if budget and budget + 0.5 >= due_now:
        m_own, i_own, order_own, _ = _simulate(clean, budget, HIGHEST_RATE)
    # A fair comparison pays the new loan at the same budget, not just its EMI.
    pay = max(new_emi, budget or 0)
    loan_cost, loan_months = new_cost, months
    if pay > new_emi + 0.5:
        bal, paid, loan_months, r = loan, 0.0, 0, new_rate / 1200
        while bal > 0.005 and loan_months < months:
            bal *= 1 + r
            step = min(pay, bal)
            bal -= step
            paid += step
            loan_months += 1
        loan_cost = paid - total
    a = Answer("One loan to replace many", "")
    a.work("Total owed now", rupees(total))
    a.work("Processing fee with GST", rupees(fee))
    a.work("New loan", rupees(loan), f"{pct(new_rate)} for {months_text(months)}")
    own_cheaper = not math.isinf(i_own) and i_own <= loan_cost
    if own_cheaper:
        a.headline = f"Your own plan ({rupees(budget)} a month) costs {rupees(i_own)}. This loan costs {rupees(loan_cost)} at the same payment. Skip the loan."
        a.tone = "warn"
        a.work(f"Your own plan at {rupees(budget)} a month", f"debt-free in {months_text(m_own)}")
        first = order_own[0][0] if order_own else "the highest-rate debt"
        a.step(f"Keep paying {rupees(budget)} a month. Put everything above the minimums on {first} first. You are debt-free in {months_text(m_own)}.")
        a.step("Do not open new cards or app loans until you are debt-free.")
    else:
        compare = "your own plan" if not math.isinf(i_own) else "paying only the minimums"
        cheaper = math.isinf(min(i_own, i_cur)) or loan_cost < min(i_own, i_cur)
        a.headline = (f"One loan at {pct(new_rate)} costs less than {compare}." if cheaper
                      else "The new loan costs more than your current debts. Take it only if you need a lower monthly payment.")
        a.tone = "good" if cheaper else "warn"
        a.figure("New EMI", rupees(new_emi), f"your minimums this month: {rupees(due_now)}")
        a.figure("Cost of the new loan", rupees(loan_cost),
                 f"interest plus the fee, paying {rupees(pay)} a month for {months_text(loan_months)}" if pay > new_emi + 0.5 else "interest plus the fee")
        if not math.isinf(i_own):
            a.figure(f"Your own plan at {rupees(budget)} a month", rupees(i_own), f"interest, debt-free in {months_text(m_own)}")
        else:
            a.figure("Interest if you pay only the minimums", "never ends" if math.isinf(i_cur) else rupees(i_cur), "" if math.isinf(m_cur) else months_text(m_cur))
    if not budget:
        a.changes.append("Add what you can pay each month to compare the loan with clearing the debts yourself.")
    elif pay > new_emi + 0.5:
        a.assumptions.append("The new loan is paid at your monthly budget, above its EMI. Many personal loans charge 2% to 5% to prepay. Ask before you sign.")
    if any(d["kind"] == "card" for d in clean):
        a.assumptions.append(card_rule(next(d["rate"] for d in clean if d["kind"] == "card")))
    if not own_cheaper and cheaper:
        a.step("Close every old card and app loan with the new money on the day you get it. Keep the closure letters.")
        a.step("Check your credit report a month later. Each old loan should be marked as closed.")
    a.data = {"new_emi": new_emi, "new_cost": new_cost, "loan_cost": loan_cost, "current_interest": i_cur, "current_months": m_cur, "own_interest": i_own}
    return a
