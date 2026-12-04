"""Insurance: what a hospital bill really costs you, whether a cut claim was fair,
how much life cover a family needs, and what a 'money-back' policy really earns."""

from __future__ import annotations

import datetime as dt
import math

from taxiq_money.answer import Answer, about_rupees, need, optional, pct, rupees, short_rupees

BIMA_BHAROSA = "https://bimabharosa.irdai.gov.in"
OMBUDSMAN = "https://www.cioins.co.in"
FREE_LOOK_DAYS = 30  # IRDAI (Protection of Policyholders' Interests) Regulations, 2024
IRDAI_RULE = "IRDAI rule on room-rent deductions (2020): pharmacy, implants, devices, tests and ICU are not cut in proportion to the room."
IRDAI = "https://irdai.gov.in"

# Bill heads. The room-rent cut reaches the "linked" heads only.
LINKED = ("doctor_fees", "surgery", "nursing")
NOT_CUT = ("icu", "medicines", "implants", "tests")
LABELS = {
    "doctor_fees": "Doctor and surgeon fees",
    "surgery": "Operation theatre and procedure",
    "nursing": "Nursing and hospital services",
    "icu": "ICU",
    "medicines": "Medicines and consumables",
    "implants": "Implants and devices",
    "tests": "Tests and scans",
    "other": "Other charges",
    "not_covered": "Items your policy does not pay",
}


def _ratio(room_rent: float, cap: float) -> float:
    return min(1.0, cap / room_rent) if cap and room_rent > cap else 1.0


def _pay(admissible: float, sum_insured: float, deductible: float, copay_pct: float) -> float:
    return max(0.0, min(admissible, sum_insured) - deductible) * (1 - copay_pct / 100)


def _claim(sum_insured, room_rent, days, cap, bill, copay_pct, deductible, cut_only_room):
    ratio = _ratio(room_rent, cap)
    lines = []
    room_billed = room_rent * days
    room_paid = min(room_rent, cap) * days if cap else room_billed
    lines.append(("Room rent", room_billed, room_paid, f"the policy pays up to {rupees(cap)} a day" if room_paid < room_billed else ""))
    for key in LINKED:
        billed = bill.get(key, 0)
        paid = billed if cut_only_room else billed * ratio
        lines.append((LABELS[key], billed, paid, f"cut by the same share as the room; you get {pct(ratio * 100)}" if paid < billed else ""))
    for key in NOT_CUT:
        lines.append((LABELS[key], bill.get(key, 0), bill.get(key, 0), ""))
    nc = bill.get("not_covered", 0)
    lines.append((LABELS["not_covered"], nc, 0.0, "not payable" if nc else ""))
    total = sum(b for _, b, _, _ in lines)
    admissible = sum(p for _, _, p, _ in lines)
    insurer = _pay(admissible, sum_insured, deductible, copay_pct)
    return {"lines": lines, "total": total, "admissible": admissible, "insurer": insurer, "you": total - insurer, "ratio": ratio}


def _range(sum_insured, room_rent, days, cap, bill_total, not_covered, copay_pct, deductible):
    """Insurer pays at least `low` (all other charges cut with the room) and at most `high` (none cut)."""
    room_billed = room_rent * days
    room_paid = min(room_rent, cap) * days if cap else room_billed
    other = max(0.0, bill_total - room_billed - not_covered)
    ratio = _ratio(room_rent, cap)
    high = _pay(room_paid + other, sum_insured, deductible, copay_pct)
    low = _pay(room_paid + other * ratio, sum_insured, deductible, copay_pct)
    return low, high, room_billed, room_paid, other, ratio


def hospital_bill(sum_insured: float, room_rent_per_day: float, days: float, room_cap_per_day: float = 0, room_cap_pct_of_cover: float = 0, bill_total: float = 0, doctor_fees: float = 0, surgery: float = 0, nursing: float = 0, icu: float = 0, medicines: float = 0, implants: float = 0, tests: float = 0, not_covered: float = 0, copay_pct: float = 0, deductible: float = 0, cut_only_room: bool = False) -> Answer:
    """How much of a hospital bill the insurer pays under a room-rent limit, co-pay and deductible.

    Give bill_total for a quick range, or the bill heads (doctor_fees, surgery, nursing, icu,
    medicines, implants, tests, not_covered) for the exact amount.
    """
    sum_insured = need(sum_insured, "the sum insured", 1)
    room_rent = need(room_rent_per_day, "the room rent a day")
    days = need(days, "the days in hospital", 0, allow_equal=False)
    cap = optional(room_cap_per_day, "the room-rent limit")
    if not cap and room_cap_pct_of_cover:
        cap = sum_insured * optional(room_cap_pct_of_cover, "the room-rent limit") / 100
    copay_pct = optional(copay_pct, "the co-pay")
    deductible = optional(deductible, "the deductible")
    bill = {k: optional(v, LABELS[k].lower()) for k, v in {
        "doctor_fees": doctor_fees, "surgery": surgery, "nursing": nursing, "icu": icu,
        "medicines": medicines, "implants": implants, "tests": tests, "not_covered": not_covered}.items()}
    detailed = any(bill[k] for k in LINKED + NOT_CUT)
    total_given = optional(bill_total, "the bill total")
    if not detailed and not total_given:
        raise ValueError("Enter the bill total, or add the bill details.")

    a = Answer("Hospital bill", "")
    a.source(IRDAI_RULE, IRDAI)
    if not detailed:
        low, high, room_billed, room_paid, other, ratio = _range(sum_insured, room_rent, days, cap, total_given, bill["not_covered"], copay_pct, deductible)
        if high - low < 1:
            a.headline = f"Your insurer pays {rupees(high)} of a {rupees(total_given)} bill. You pay {rupees(total_given - high)}."
        else:
            a.headline = f"Your insurer pays between {rupees(low)} and {rupees(high)} of a {rupees(total_given)} bill. Add the bill details for the exact amount."
        a.tone = "good" if total_given - low <= 0.1 * total_given else "warn"
        a.work("Room rent", f"{rupees(room_paid)} of {rupees(room_billed)}", f"the policy pays up to {rupees(cap)} a day" if room_paid < room_billed else "")
        a.work("Other charges", f"{rupees(other * ratio)} to {rupees(other)}", "depends on how much is medicines, implants and tests, which are never cut" if ratio < 1 else "")
        if bill["not_covered"]:
            a.work(LABELS["not_covered"], f"0 of {rupees(bill['not_covered'])}", "not payable")
        r = {"insurer": low, "you": total_given - low, "total": total_given, "ratio": ratio, "admissible": room_paid + other}
        a.data = {"low": low, "high": high, "total": total_given, "ratio": ratio}
    else:
        r = _claim(sum_insured, room_rent, days, cap, bill, copay_pct, deductible, cut_only_room)
        a.headline = f"Your insurer pays {rupees(r['insurer'])} of a {rupees(r['total'])} bill. You pay {rupees(r['you'])}."
        a.tone = "good" if r["you"] <= 0.1 * r["total"] else "warn"
        if total_given and abs(total_given - r["total"]) > 1:
            gap = total_given - r["total"]
            a.warning = (f"Your bill parts add up to {rupees(r['total'])}. That is {rupees(abs(gap))} {'less' if gap > 0 else 'more'} than the total you entered. "
                         "This answer uses the parts. Add the missing part, or correct the total.")
        for label, billed, paid, why in r["lines"]:
            if billed:
                a.work(label, f"{rupees(paid)} of {rupees(billed)}", why)
        if cap and room_rent > cap:
            lost = sum(b - p for label, b, p, _ in r["lines"] if label != LABELS["not_covered"])
            a.figure("Lost to the room-rent limit", rupees(lost), f"your room costs {rupees(room_rent)} a day; the limit is {rupees(cap)}")
            within = _claim(sum_insured, cap, days, cap, bill, copay_pct, deductible, cut_only_room)
            a.changes.append(f"A room at {rupees(cap)} a day or less avoids the cut. The insurer would then pay {rupees(within['insurer'])}.")
            if not cut_only_room:
                only = _claim(sum_insured, room_rent, days, cap, bill, copay_pct, deductible, True)
                a.changes.append(f"If your policy cuts only the room rent, you pay {rupees(only['you'])}. Check the policy wording for proportionate deduction.")
        a.data = {"insurer": r["insurer"], "you": r["you"], "total": r["total"], "ratio": r["ratio"]}
    if r["admissible"] > sum_insured:
        a.work("Sum insured", rupees(sum_insured), f"{rupees(r['admissible'] - sum_insured)} over the cover")
        a.changes.append(f"A cover of {short_rupees(r['admissible'])} or more would pay the whole admissible bill.")
    before_copay = max(0.0, min(r["admissible"], sum_insured) - deductible)
    copay_amount = before_copay * copay_pct / 100
    if deductible:
        a.work("Deductible", f"−{rupees(deductible)}")
    if copay_pct:
        a.work(f"Co-pay of {pct(copay_pct)}", f"−{rupees(copay_amount)}", "your share of every claim")
        a.changes.append(f"Without the {pct(copay_pct)} co-pay, you would pay {rupees(copay_amount)} less.")
    if detailed:
        a.work("Insurer pays", rupees(r["insurer"]))
        a.work("You pay", rupees(r["you"]))
    a.step("At admission, ask for a room within your limit. Tell the desk the limit in your policy.")
    a.step("Ask the hospital for an itemised bill, and keep the discharge summary.")
    a.step("If the insurer pays less than this, ask for the deduction sheet in writing and complain to its grievance team.")
    a.step("If the insurer does not fix it in 14 days, raise it on Bima Bharosa.", link=BIMA_BHAROSA, link_label="Bima Bharosa")
    a.step("If you still disagree, go to the Insurance Ombudsman within a year of the insurer's final reply. It is free.", link=OMBUDSMAN, link_label="Insurance Ombudsman")
    a.assumptions.append("Policies differ. This follows IRDAI's standard room-rent rule. Your policy wording decides.")
    return a


def claim_cut(bill_total: float, insurer_paid: float, sum_insured: float, room_rent_per_day: float = 0, days: float = 0, room_cap_per_day: float = 0, copay_pct: float = 0, not_covered: float = 0, deductible: float = 0, doctor_fees: float = 0, surgery: float = 0, nursing: float = 0, icu: float = 0, medicines: float = 0, implants: float = 0, tests: float = 0) -> Answer:
    """The insurer already paid less than the bill. Does the cut fit the room-rent limit, co-pay and listed items?

    Add the bill parts (doctor_fees, surgery, nursing, icu, medicines, implants, tests) for an exact amount.
    """
    total = need(bill_total, "the bill total", 1)
    paid = need(insurer_paid, "what the insurer paid")
    sum_insured = need(sum_insured, "the sum insured", 1)
    room_rent = optional(room_rent_per_day, "the room rent a day")
    days = optional(days, "the days in hospital")
    cap = optional(room_cap_per_day, "the room-rent limit")
    copay_pct = optional(copay_pct, "the co-pay")
    nc = optional(not_covered, "the items not paid")
    deductible = optional(deductible, "the deductible")
    low, high, room_billed, room_paid, other, ratio = _range(sum_insured, room_rent, days, cap, total, nc, copay_pct, deductible)
    parts = {k: optional(v, LABELS[k].lower()) for k, v in {
        "doctor_fees": doctor_fees, "surgery": surgery, "nursing": nursing, "icu": icu,
        "medicines": medicines, "implants": implants, "tests": tests}.items()}
    if any(parts.values()):
        low = high = _claim(sum_insured, room_rent, days, cap, {**parts, "not_covered": nc}, copay_pct, deductible, False)["insurer"]
    gap = total - paid
    a = Answer("My claim was cut", "")
    a.source(IRDAI_RULE, IRDAI)
    a.figure("Insurer cut", rupees(gap), f"{pct(gap / total * 100, 0)} of the bill")
    a.figure("Your policy should pay", f"{rupees(low)} to {rupees(high)}" if high - low >= 1 else rupees(high),
             "from the limits you entered" if high - low >= 1 else "from the bill parts and limits you entered")
    a.work("Bill", rupees(total))
    a.work("Room rent over the limit", rupees(room_billed - room_paid), f"{rupees(room_rent)} a day against a {rupees(cap)} limit" if cap and room_rent > cap else "")
    if ratio < 1:
        a.work("Other charges cut with the room", f"up to {rupees(other * (1 - ratio))}", "less if part of the bill is medicines, implants or tests")
    a.work("Items not paid", rupees(nc))
    if copay_pct:
        a.work("Co-pay", pct(copay_pct))
    if min(total - nc, sum_insured) < total - nc:
        a.work("Over the sum insured", rupees(total - nc - sum_insured))
    if paid + 1 < low:
        strict = "" if high - low < 1 else ", even at their strictest"
        a.headline = f"The insurer paid {rupees(low - paid)} less than your policy's limits allow{strict}. Ask for the deduction sheet and complain."
        a.tone = "bad"
    elif paid <= high + 1:
        a.headline = "The cut fits the room-rent limit, co-pay and items you entered. Check the deduction sheet line by line before you accept it."
        a.tone = "warn"
    else:
        a.headline = "The insurer paid more than your policy's limits require, so the cut is smaller than it could have been."
        a.tone = "good"
    a.step("Ask the insurer or TPA for the deduction sheet. Every cut must have a reason and a policy clause.")
    a.step("Complain in writing to the insurer's grievance team. Quote the policy number and the claim number.")
    a.step("If it does not fix it in 14 days, raise it on Bima Bharosa.", link=BIMA_BHAROSA, link_label="Bima Bharosa")
    a.step("If you still disagree, go to the Insurance Ombudsman within a year of the final reply. It is free.", link=OMBUDSMAN, link_label="Insurance Ombudsman")
    a.facts.append("A policy held for 5 years or more cannot be refused for not disclosing an illness, except for fraud (IRDAI, 2024).")
    short_by = max(0.0, low - paid)
    a.letter = "\n".join([
        "To the Grievance Officer,",
        "",
        "Policy number: [your policy number]",
        "Claim number: [your claim number]",
        "Patient: [patient's name]",
        "Hospital: [hospital name], admitted on [date], discharged on [date]",
        "",
        f"The hospital bill was {rupees(total)}. You paid {rupees(paid)}. That is {rupees(gap)} less than the bill.",
        (f"Under the room-rent limit, the co-pay and the items you listed as not payable, the claim should be at least {rupees(low)}. "
         f"The payment is {rupees(short_by)} short of that." if short_by else
         "Please explain each deduction so that I can check it against the policy."),
        "",
        "Please send me, within 14 days:",
        "1. The deduction sheet with every amount you did not pay.",
        "2. The policy clause for each deduction.",
        "3. Payment of any amount you deducted without a clause.",
        "",
        "If I do not get a reply in 14 days, I will raise this on Bima Bharosa and with the Insurance Ombudsman.",
        "",
        "[Your name, phone number and date]",
    ])
    a.data = {"low": low, "high": high, "gap": gap}
    return a


def life_cover(yearly_family_expenses: float, years_needed: float, loans: float = 0, goals: float = 0, existing_cover: float = 0, savings: float = 0, inflation_pct: float = 6, return_pct: float = 7) -> Answer:
    """How much money the family would need if your income stopped today."""
    e = need(yearly_family_expenses, "the family's living costs a year", 1)
    n = int(round(need(years_needed, "the years your family needs support", 1)))
    loans = optional(loans, "loans")
    goals = optional(goals, "big goals")
    existing = optional(existing_cover, "the life cover you own")
    savings = optional(savings, "savings and investments")
    g, r = inflation_pct / 100, return_pct / 100
    living = sum(e * (1 + g) ** t / (1 + r) ** t for t in range(n))
    gross = living + loans + goals
    gap = max(0.0, gross - existing - savings)
    a = Answer("Life cover", "")
    if gap <= 0:
        a.headline = "Your cover and savings already meet what your family would need."
        a.tone = "good"
    else:
        a.headline = f"Your family would need about {about_rupees(gap)} more if your income stopped today."
        a.tone = "warn"
    a.work(f"Living costs for {n} years", rupees(living), f"{rupees(e)} a year, prices rising {pct(inflation_pct)}, money earning {pct(return_pct)}")
    a.work("Loans to clear", rupees(loans))
    a.work("Goals to fund", rupees(goals))
    a.work("Life cover you own", f"−{rupees(existing)}")
    a.work("Savings and investments", f"−{rupees(savings)}")
    if n > 5:
        shorter = sum(e * (1 + g) ** t / (1 + r) ** t for t in range(n - 5))
        a.changes.append(f"Covering 5 fewer years lowers the need by {short_rupees(living - shorter)}.")
    a.changes.append("Each loan you close lowers the need by the same amount.")
    a.facts.append("Cover from your employer stops when you leave the job. Count only cover you own.")
    a.data = {"gap": gap, "living": living}
    return a


def _irr(flows: dict[int, float]) -> float:
    """Yearly rate where the flows (year: amount) add to zero today. Bisection."""
    def npv(rate):
        return sum(v / (1 + rate) ** t for t, v in flows.items())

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


def policy_return(yearly_premium: float, pay_years: float, payouts: list[dict], fd_rate: float = 7, tax_rate: float = 0, years_paid: float = 0, surrender_value: float = 0, bought_on: str = "", today: dt.date | None = None) -> Answer:
    """What a savings or money-back policy really earns, against an FD after tax, and whether to continue.

    payouts is a list of {"year", "amount"}: money paid back at the end of that policy year.
    tax_rate is the person's income-tax rate (0, 5, 20 or 30). FD interest is taxed at it.
    bought_on is an ISO date; it gives the 30-day free-look deadline.
    """
    prem = need(yearly_premium, "the premium a year", 1)
    pay_years = int(round(need(pay_years, "the years you pay", 1)))
    fd_before = need(fd_rate, "the FD rate")
    tax = optional(tax_rate, "your tax rate")
    tax_cess = tax * 1.04  # 4% health and education cess on the tax
    fd = fd_before * (1 - tax_cess / 100)
    pays: dict[int, float] = {}
    for p in payouts or []:
        if p.get("year") in (None, "") and p.get("amount") in (None, ""):
            continue
        year = int(round(need(p.get("year"), "the year of each payout", 1)))
        pays[year] = pays.get(year, 0.0) + need(p.get("amount"), "the amount of each payout")
    if not pays:
        raise ValueError("Add at least one payout from the benefit illustration: the year and the amount.")
    horizon = max(pays)
    flows: dict[int, float] = {}
    for t in range(pay_years):
        flows[t] = flows.get(t, 0.0) - prem
    for y, v in pays.items():
        flows[y] = flows.get(y, 0.0) + v
    irr = _irr(flows) * 100
    tax_free = prem <= 5_00_000
    if not tax_free and not math.isnan(irr):
        irr *= 1 - tax_cess / 100
    fd_value = sum(prem * (1 + fd / 100) ** (horizon - t) for t in range(pay_years))
    plan_value = sum(v * (1 + fd / 100) ** (horizon - y) for y, v in pays.items())

    a = Answer("A policy someone is selling you", "")
    if math.isnan(irr):
        a.headline = "The payouts never add up to what you pay in. This plan loses money."
        a.tone = "bad"
    elif irr < fd:
        fd_text = f"An FD at {pct(fd_before)} earns {pct(fd)} after tax" if tax else f"An FD at {pct(fd)}"
        a.headline = f"This plan earns about {pct(irr)} a year. {fd_text} and would leave you {short_rupees(fd_value - plan_value)} richer by year {horizon}."
        a.tone = "warn"
    else:
        lead = irr - fd
        fd_text = f"an FD at {pct(fd_before)} earns {pct(fd)} after tax" if tax else f"an FD earns {pct(fd)}"
        if lead < 1:
            a.headline = f"This plan earns about {pct(irr)} a year and {fd_text}. That is only a little more, and your money is locked in for {horizon} years."
            a.tone = "warn"
        else:
            a.headline = f"This plan earns about {pct(irr)} a year and {fd_text}. The plan earns more, but your money is locked in for {horizon} years."
            a.tone = "good"
    a.figure("You pay in", short_rupees(prem * pay_years), f"{rupees(prem)} a year for {pay_years} years")
    a.figure("You get back", short_rupees(sum(pays.values())), f"last payout in year {horizon}")
    a.work("Premiums", f"{rupees(prem)} a year, years 1 to {pay_years}")
    for y in sorted(pays):
        a.work(f"Payout at the end of year {y}", rupees(pays[y]))
    a.work(f"Same premiums in an FD earning {pct(fd)} after tax, by year {horizon}", rupees(fd_value))
    a.work(f"Plan payouts kept in that FD, by year {horizon}", rupees(plan_value))

    yp, sv = optional(years_paid, "the years paid so far"), optional(surrender_value, "the surrender value")
    if yp and sv:
        yp = int(round(yp))
        cont: dict[int, float] = {0: -sv}
        for t in range(max(0, pay_years - yp)):
            cont[t] = cont.get(t, 0.0) - prem
        for y, v in pays.items():
            if y > yp:
                cont[y - yp] = cont.get(y - yp, 0.0) + v
        c_irr = _irr(cont) * 100
        if not math.isnan(c_irr):
            a.figure("If you continue from here", f"{pct(c_irr)} a year", f"on the {rupees(sv)} you could take back now")
            a.changes.append(f"Continuing earns {pct(c_irr)} a year on the surrender value plus future premiums. " + ("That beats the FD rate, so surrendering now would cost you." if c_irr >= fd else "That is below the FD rate."))
            a.work("Surrender value today", rupees(sv), f"after {yp} years paid")
    if bought_on:
        today = today or dt.date.today()
        try:
            bought = dt.date.fromisoformat(bought_on)
        except ValueError:
            raise ValueError("Enter the date you bought it as a date.") from None
        deadline = bought + dt.timedelta(days=FREE_LOOK_DAYS)
        if today <= deadline:
            a.step(f"You can return this policy for a refund until {deadline:%d %B %Y}. Write to the insurer before then and keep the receipt.", when=deadline.isoformat())
        else:
            a.facts.append(f"The 30-day free-look period ended on {deadline:%d %B %Y}.")
            a.step("Ask the insurer for the surrender value and the paid-up value in writing before you decide.")
    a.step("Ask the seller for the life cover (sum assured) in writing. Compare it with what your family needs under My family depends on my income.", link="#/s/family", link_label="My family depends on my income")
    a.step("If someone told you this was an FD or a guaranteed scheme, complain to the insurer, then on Bima Bharosa.", link=BIMA_BHAROSA, link_label="Bima Bharosa")
    a.assumptions.append("Numbers come from the benefit illustration the seller must give you. Use the guaranteed column.")
    if tax_free:
        a.assumptions.append(f"FD interest is taxed at your slab of {pct(tax, 0)}, plus 4% cess. Plan payouts are taken as tax-free under section 10(10D). "
                             "That needs a yearly premium of ₹5 lakh or less, and a premium of at most 10% of the sum assured. Check both in the policy.")
    else:
        a.assumptions.append(f"FD interest and the plan's payouts are both taxed at your slab of {pct(tax, 0)}, plus 4% cess. A yearly premium above ₹5 lakh makes the payouts taxable.")
    a.source("IRDAI (Protection of Policyholders' Interests) Regulations, 2024: 30-day free-look period")
    a.data = {"irr": irr, "fd_value": fd_value, "plan_value": plan_value}
    return a
