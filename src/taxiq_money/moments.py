"""Life situations: each one combines the maths in this package into one answer."""

from __future__ import annotations

import datetime as dt
import math

from taxiq_money import grow, loans
from taxiq_money.answer import Answer, add_months, month_year, months_text, need, optional, pct, rupees, short_rupees


def first_salary(take_home: float, essentials: float, wants: float = 0, savings: float = 0, card_debt: float = 0, card_rate_monthly: float = loans.CARD_RATE, return_pct: float = 10, today: dt.date | None = None) -> Answer:
    """A first-job plan in order: clear card debt, build a 6-month cushion, then invest what is left."""
    take_home = need(take_home, "your take-home pay a month", 1)
    essentials = need(essentials, "your essential costs a month")
    wants = optional(wants, "your spending on wants")
    savings = optional(savings, "your savings")
    card_debt = optional(card_debt, "your card or app-loan dues")
    today = today or dt.date.today()
    surplus = take_home - essentials - wants
    a = Answer("First salary plan", "")
    a.work("Take-home pay", rupees(take_home))
    a.work("Essential costs", f"−{rupees(essentials)}", "rent, food, travel, bills, money for parents")
    a.work("Wants", f"−{rupees(wants)}", "eating out, shopping, trips")
    if surplus <= 0:
        a.headline = f"You spend {rupees(-surplus)} more than you earn each month. Cut wants first, then essentials, before you save or invest."
        a.tone = "bad"
        a.data = {"surplus": surplus}
        return a
    a.work("Left each month", rupees(surplus))
    r = loans.card_monthly(card_rate_monthly)
    target = essentials * 6
    gap = max(0.0, target - savings)

    def card_months(left: float) -> float:
        return loans.run_debt(card_debt, r, lambda b: left)[0] if card_debt else 0

    m_card, card_interest = (loans.run_debt(card_debt, r, lambda b: surplus)[:2]) if card_debt else (0, 0.0)
    if math.isinf(m_card):
        a.headline = "Your card interest is more than you can pay each month. Ask the bank to turn the balance into an EMI before anything else."
        a.tone = "bad"
        return a
    m_cushion = math.ceil(gap / surplus) if gap else 0
    card_done = add_months(today, int(m_card))
    cushion_done = add_months(today, int(m_card + m_cushion))
    v10, put10 = grow.sip_value(surplus, return_pct, 10)

    if card_debt:
        a.when(f"Now to {month_year(card_done)}", f"Clear your {rupees(card_debt)} card. It costs {rupees(card_interest)} in interest.")
    if gap:
        a.when(f"{'Then' if card_debt else 'Now'} to {month_year(cushion_done)}", f"Save {short_rupees(gap)} more for emergencies, so you have 6 months of essentials.")
    a.when(f"From {month_year(cushion_done)}" if (card_debt or gap) else "From now", f"Invest {rupees(surplus)} a month.")
    if card_debt:
        a.headline = f"First, clear your {rupees(card_debt)} card by {month_year(card_done)}."
    elif gap:
        a.headline = f"First, build a {short_rupees(target)} emergency cushion by {month_year(cushion_done)}."
    else:
        a.headline = f"You can invest {rupees(surplus)} a month from now."
    a.tone = "warn" if card_debt else "good"
    a.figure("In 10 years, investing could grow to", short_rupees(v10), f"{short_rupees(put10)} put in, at {pct(return_pct)} a year")
    if gap and m_cushion > 2:
        half = surplus / 2
        a.changes.append(f"You can split it: save {rupees(half)} and invest {rupees(half)} each month from {month_year(card_done)}. The cushion then fills by {month_year(add_months(card_done, math.ceil(gap / half)))}.")
    sooner = (m_card + m_cushion) - (card_months(surplus + 2000) + (math.ceil(gap / (surplus + 2000)) if gap else 0))
    if sooner >= 1:
        a.changes.append(f"Spending ₹2,000 less on wants each month lets you start investing {months_text(sooner)} sooner.")
    a.changes.append(f"Raising the SIP by 10% with each pay rise makes it {short_rupees(grow.sip_value(surplus, return_pct, 10, 10)[0])} in 10 years.")
    a.step("Your employer's health cover ends the day you leave the job. Decide whether you want cover of your own.")
    a.step("If anyone depends on your income, size your life cover under My family depends on my income.", link="#/m/family", link_label="My family depends on my income")
    a.step("Name a nominee on your bank account, EPF and every investment you start.")
    if card_debt:
        a.assumptions.append(loans.card_rule(card_rate_monthly))
    a.assumptions.append(grow.ASSUMPTION)
    a.data = {"surplus": surplus, "start": cushion_done.isoformat(), "value_10y": v10}
    return a


def windfall(amount: float, savings: float, essentials: float, loan_outstanding: float = 0, loan_rate: float = 0, loan_emi: float = 0, return_pct: float = 10, years: float = 10) -> Answer:
    """A bonus or lump sum: top up the cushion, then compare prepaying a loan with investing."""
    amount = need(amount, "the amount", 1)
    savings = optional(savings, "your savings")
    essentials = need(essentials, "your essential costs a month", 1)
    years = need(years, "the years to compare over", 0, allow_equal=False)
    gap = max(0.0, essentials * 6 - savings)
    cushion = min(gap, amount)
    rest = amount - cushion
    a = Answer("Bonus or lump sum", "")
    a.work("Amount", rupees(amount))
    a.work("Into your 6-month cushion first", rupees(cushion), f"you have {rupees(savings)}; 6 months of essentials is {rupees(essentials * 6)}")
    if rest <= 0:
        a.headline = f"Put all {rupees(amount)} into savings. Your 6-month cushion is still {rupees(gap - cushion)} short."
        a.tone = "warn"
        return a
    invest_value = rest * (1 + return_pct / 100) ** years
    a.work("Left to use", rupees(rest))
    if optional(loan_outstanding, "the loan still owed"):
        p = loans.prepay(loan_outstanding, loan_rate, loan_emi, rest)
        saved = p.data["saved_tenure"]
        a.headline = f"After {rupees(cushion)} into savings, you can prepay your loan or invest the other {rupees(rest)}." if cushion else f"You can prepay your loan or invest the {rupees(rest)}."
        a.figure("Prepay: interest you save", short_rupees(saved), f"certain; the loan ends {months_text(p.data['months_before'] - p.data['months_after'])} sooner")
        a.figure(f"Invest: value in {years:g} years", short_rupees(invest_value), f"at {pct(return_pct)} a year, not certain")
        a.changes.append(f"Investing beats prepaying only if it earns more than {pct(loan_rate)} a year, every year.")
        a.changes.append("You can split it: part to the loan, part invested.")
    else:
        a.headline = f"After {rupees(cushion)} into savings, {short_rupees(rest)} invested could grow to {short_rupees(invest_value)} in {years:g} years." if cushion else f"{short_rupees(rest)} invested could grow to {short_rupees(invest_value)} in {years:g} years."
        a.tone = "good"
    a.assumptions.append(grow.ASSUMPTION)
    a.data = {"cushion": cushion, "rest": rest, "invest_value": invest_value}
    return a


def _max_ltv(price: float) -> float:
    """RBI caps how much of a home's value a bank may lend."""
    if price <= 30_00_000:
        return 0.90
    if price <= 75_00_000:
        return 0.80
    return 0.75


def buy_house(price: float, savings_for_house: float, take_home: float, rate: float = 8.5, years: float = 20, other_emis: float = 0, stamp_and_registration_pct: float = 7, rent_now: float = 0) -> Answer:
    """Can you afford this home: cash needed, loan, EMI and its share of your pay."""
    price = need(price, "the price of the home", 1)
    savings = optional(savings_for_house, "the savings you can put in")
    take_home = need(take_home, "your take-home pay a month", 1)
    rate = need(rate, "the loan rate")
    years = need(years, "the loan years", 1)
    other_emis = optional(other_emis, "your other EMIs")
    stamp_pct = need(stamp_and_registration_pct, "stamp duty and registration")
    stamp = price * stamp_pct / 100
    cash_for_down = savings - stamp
    loan_needed = max(0.0, price - max(cash_for_down, 0))
    max_loan = price * _max_ltv(price)
    a = Answer("Buying a home", "")
    a.work("Price", rupees(price))
    a.work("Stamp duty and registration", rupees(stamp), f"{pct(stamp_pct)}, paid in cash")
    a.work("Savings left for the down payment", rupees(max(cash_for_down, 0)))
    a.work("Most a bank may lend", rupees(max_loan), f"{pct(_max_ltv(price) * 100, 0)} of the price, under RBI rules")
    if loan_needed > max_loan:
        short = loan_needed - max_loan
        a.headline = f"You need {rupees(short)} more in savings. Banks lend at most {pct(_max_ltv(price) * 100, 0)} of this price."
        a.tone = "warn"
        a.data = {"short": short}
        return a
    months = int(round(years * 12))
    e = loans.emi(loan_needed, rate, months)
    share = (e + other_emis) / take_home * 100
    a.work("Loan", rupees(loan_needed), f"{pct(rate)} for {years:g} years")
    a.headline = f"The EMI would be {rupees(e)}. With your other EMIs, that is {pct(share, 0)} of your take-home pay."
    a.tone = "good" if share <= 35 else "warn"
    a.figure("Interest over the loan", short_rupees(e * months - loan_needed))
    if optional(rent_now, "your rent"):
        a.figure("EMI minus your rent today", rupees(e - float(rent_now)), "extra each month once you move")
    a.changes.append(f"A home 10% cheaper brings the EMI to {rupees(loans.emi(max(0.0, price * 0.9 - max(cash_for_down, 0)), rate, months))}.")
    if years < 30:
        longer = loans.emi(loan_needed, rate, months + 60)
        a.changes.append(f"Five more years on the loan cuts the EMI to {rupees(longer)} but adds {short_rupees(longer * (months + 60) - e * months)} of interest.")
    if share > 50:
        a.facts.append("Lenders often keep all EMIs under about half of take-home pay. A smaller share leaves room for emergencies.")
    a.step("Keep 6 months of expenses aside after the down payment. Do not put all your savings into the house.")
    a.step("Ask the lender for the Key Facts Statement. It lists every fee and the real yearly rate.")
    a.assumptions.append(f"Stamp duty and registration at {pct(stamp_pct)}. It varies by state.")
    a.data = {"emi": e, "loan": loan_needed, "share": share}
    return a


def parents_retiring(corpus: float, monthly_need: float, monthly_pension: float = 0, younger_parent_age: float = 60, return_pct: float = 7, inflation_pct: float = 6, plan_to_age: float = 90) -> Answer:
    """How long a retirement lump sum lasts, and how much a month it can safely pay."""
    corpus = need(corpus, "the lump sum", 1)
    monthly_need = need(monthly_need, "their costs a month", 1)
    pension = optional(monthly_pension, "the pension or rent")
    age = need(younger_parent_age, "the younger parent's age", 40)
    plan_to = need(plan_to_age, "the age to plan until", age, allow_equal=False)
    horizon = int(110 - age)
    months, path = grow.money_path(corpus, monthly_need, return_pct, inflation_pct, pension, max_years=horizon)
    target_months = (plan_to - age) * 12
    lo, hi = 0.0, corpus / 12
    for _ in range(60):
        mid = (lo + hi) / 2
        if grow.months_money_lasts(corpus, mid + pension, return_pct, inflation_pct, pension, max_years=horizon) >= target_months:
            lo = mid
        else:
            hi = mid
    safe = lo + pension

    a = Answer("Parents retiring", "")
    a.work("Lump sum", rupees(corpus))
    a.work("Pension or rent each month", rupees(pension))
    if math.isinf(months):
        a.headline = f"At {rupees(monthly_need)} a month the money lasts beyond age 110."
        a.tone = "good"
        mark = None
    else:
        runs_out = age + months / 12
        a.headline = f"At {rupees(monthly_need)} a month the money runs out when your younger parent is {runs_out:.0f}."
        a.tone = "good" if runs_out >= plan_to else "warn"
        mark = {"x": round(runs_out, 1), "label": f"Runs out at {runs_out:.0f}"}
    a.figure(f"Most it can pay each month until {plan_to:g}", rupees(safe), "including the pension, rising with prices")
    points = [[age + y, round(v)] for y, v in enumerate(path) if age + y <= max(plan_to, age + months / 12 if not math.isinf(months) else plan_to) + 1]
    a.line_chart("Money left", "Younger parent's age", [{"name": "Money left", "points": points}], mark)
    better = grow.months_money_lasts(corpus, monthly_need, return_pct + 1, inflation_pct, pension, max_years=horizon)
    if not math.isinf(months):
        extra_years = (better - months) / 12 if not math.isinf(better) else math.inf
        a.changes.append(
            f"At {pct(return_pct + 1)} instead of {pct(return_pct)}, the money lasts "
            + ("for life." if math.isinf(extra_years) else f"{extra_years:.0f} more year{'s' if round(extra_years) != 1 else ''}, to age {age + better / 12:.0f}.")
        )
    a.step("A big hospital bill comes out of this money unless their health cover pays it. Check their cover under Someone is in hospital.", link="#/m/hospital", link_label="Someone is in hospital")
    a.step("Name a nominee on every account and deposit. List them in My money to see which ones are missing.", link="#/money", link_label="My money")
    a.facts.append("The Senior Citizens' Savings Scheme takes up to ₹30 lakh for each parent and pays interest every quarter.")
    a.assumptions.append(f"Their costs rise {pct(inflation_pct)} a year. The lump sum earns {pct(return_pct)} a year in a safe mix such as FDs and government schemes.")
    a.data = {"months": months, "safe": safe}
    return a


AFTER_DEATH = {
    "always": [
        ("Get 10 or more copies of the death certificate from the municipal office or panchayat. Every claim needs one.", "", ""),
        ("Collect the claimant's PAN, Aadhaar and a cancelled cheque, and the nominee details if any.", "", ""),
    ],
    "bank": [("Banks and FDs: give the claim form at the branch. With a nominee, the bank pays the nominee. Without one, ask for the bank's simpler process for smaller amounts before you get legal-heir papers.", "", "")],
    "mutual_fund": [("Mutual funds: ask the fund house or its registrar (CAMS or KFintech) to move the units to the nominee. You can start it on MF Central.", "https://www.mfcentral.com", "MF Central")],
    "shares": [("Shares: ask the broker or depository participant to move the shares to the nominee's demat account.", "", "")],
    "epf": [("EPF: file Form 20 for the PF money, Form 10D for the pension and Form 5(IF) for the EDLI insurance, on the EPFO site.", "https://www.epfindia.gov.in", "EPFO site")],
    "life_cover": [("Life insurance: file a death claim with the policy number, claim form and death certificate.", "", "")],
    "health_cover": [("Health insurance: if a family floater covered others, ask the insurer to continue it for them.", "", "")],
    "loans": [("Loans and cards: tell each lender in writing.", "", "")],
    "property": [("Property: apply to transfer the name (mutation) at the municipal or land records office.", "", "")],
    "vehicle": [("Vehicle: transfer the registration at the RTO.", "", "")],
    "search": [
        ("Search for deposits you may not know about on RBI's UDGAM.", "https://udgam.rbi.org.in", "UDGAM"),
        ("Search for old shares and unpaid dividends on IEPF.", "https://www.iepf.gov.in", "IEPF"),
        ("Search for unclaimed insurance money on each insurer's website. IRDAI requires every insurer to offer this search.", "", ""),
    ],
}

KIND_GROUP = {
    "bank": "bank", "fd": "bank", "mutual_fund": "mutual_fund", "shares": "shares", "epf": "epf",
    "life_cover": "life_cover", "health_cover": "health_cover", "home_loan": "loans", "other_loan": "loans",
    "credit_card": "loans", "property": "property", "vehicle": "vehicle",
}


def after_a_death(kinds: list[str] | None = None, items: list[dict] | None = None) -> Answer:
    """A claims checklist for what the person held, from the kinds ticked or the money file."""
    groups: list[str] = []
    for k in (kinds or []) + [i.get("kind", "") for i in (items or [])]:
        g = KIND_GROUP.get(k)
        if g and g not in groups:
            groups.append(g)
    order = ["bank", "mutual_fund", "shares", "epf", "life_cover", "health_cover", "loans", "property", "vehicle"]
    groups = [g for g in order if g in groups]
    no_nominee = [i for i in (items or []) if KIND_GROUP.get(i.get("kind", "")) in ("bank", "mutual_fund", "shares", "epf", "life_cover") and not (i.get("nominee") or "").strip()]
    a = Answer("After a death in the family", "")
    a.headline = (f"Start with the death certificate. Then claim these {len(groups)} kinds of accounts in this order." if groups
                  else "Start with the death certificate. Then search for accounts you may not know about.")
    for text, link, label in AFTER_DEATH["always"]:
        a.step(text, link=link, link_label=label)
    for g in groups:
        for text, link, label in AFTER_DEATH[g]:
            a.step(text, link=link, link_label=label)
    for text, link, label in AFTER_DEATH["search"]:
        a.step(text, link=link, link_label=label)
    for i in no_nominee:
        a.work(i.get("name") or i.get("kind"), "No nominee", "expect to show legal-heir papers")
    if no_nominee:
        a.tone = "warn"
        a.working_title = "Accounts without a nominee"
        a.show_working = True
    if "loans" in groups:
        a.facts.append("Heirs repay a loan only from what the person left, unless they co-signed it or stood guarantee.")
    a.facts.append("Papers differ by bank, fund house and state. Ask each one for its checklist in writing.")
    a.data = {"groups": groups, "no_nominee": len(no_nominee)}
    return a
