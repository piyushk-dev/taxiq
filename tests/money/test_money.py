"""Hand-checked cases for the TaxIQ money engine. Each expected number is worked out in the comment."""

import datetime as dt
import math

import pytest

from taxiq_money import api, cover, grow, household, loans, moments, scam
from taxiq_money.answer import pct, rupees, short_rupees

TODAY = dt.date(2026, 11, 26)
CARD = {"name": "Card", "kind": "card", "balance": 40_000, "rate": 3.6}


def test_indian_number_format():
    assert rupees(1234567) == "₹12,34,567"
    assert rupees(999) == "₹999"
    assert rupees(-1500) == "−₹1,500"
    assert short_rupees(23_23_391) == "₹23.2 lakh"
    assert short_rupees(7_21_00_000) == "₹7.21 crore"


def test_percent_keeps_whole_numbers():
    assert pct(60, 0) == "60%"
    assert pct(90, 0) == "90%"
    assert pct(12.5) == "12.5%"


def test_emi_matches_bank_tables():
    # ₹10 lakh at 12% for 12 months: the textbook EMI is ₹88,848.79
    assert loans.emi(10_00_000, 12, 12) == pytest.approx(88_848.79, abs=0.01)
    # ₹50 lakh at 8.5% for 20 years: ₹43,391 in every bank's EMI table
    assert round(loans.emi(50_00_000, 8.5, 240)) == 43_391


def test_paying_the_emi_clears_the_loan_on_time():
    for principal, rate, months in [(5_00_000, 10.5, 36), (30_00_000, 8.4, 180), (80_000, 0, 8)]:
        m, _ = loans.run_loan(principal, rate, loans.emi(principal, rate, months))
        assert m == months


def test_payment_below_interest_never_ends():
    m, interest = loans.run_loan(10_00_000, 12, 9_000)  # interest alone is ₹10,000 a month
    assert math.isinf(m) and math.isinf(interest)


def test_one_card_gives_one_answer_everywhere():
    # Paying only the minimum on a ₹40,000 card must take as long in every tool.
    alone = loans.card_minimum(40_000).data["months_minimum"]
    as_one_debt = loans.consolidate([CARD], 14, 3).data["current_months"]
    assert alone == as_one_debt
    # And the card costs the same per month: 3.6% plus 18% GST is 4.248%.
    assert loans.card_monthly(3.6) == pytest.approx(0.04248)


def test_rate_reset_stretches_the_loan_like_the_reddit_case():
    a = loans.rate_reset(25_00_000, 6.9, 9.2, 20_000, today=TODAY)
    assert a.data["months_keep_emi"] > a.data["months_before"] + 12 * 15
    assert a.data["emi_keep_date"] == pytest.approx(loans.emi(25_00_000, 9.2, int(a.data["months_before"])))
    assert a.chart and len(a.chart["series"]) == 2


def test_prepaying_to_cut_tenure_saves_more_than_cutting_emi():
    a = loans.prepay(30_00_000, 8.5, 30_000, 3_00_000)
    assert a.data["saved_tenure"] > a.data["saved_emi"] > 0


def test_true_cost_of_a_real_no_cost_emi_is_zero():
    a = loans.true_cost(60_000, 6, 10_000)
    assert a.data["extra"] == pytest.approx(0)
    assert "nothing extra" in a.headline


def test_minimum_due_costs_far_more_than_a_fixed_payment():
    a = loans.card_minimum(1_00_000, fixed_payment=10_000)
    assert a.data["interest_minimum"] > 5 * a.data["fixed"]["interest"]


def test_highest_rate_first_and_cards_count_per_month():
    debts = [
        {"name": "Card", "kind": "card", "balance": 1_50_000, "rate": 3.5},
        {"name": "App loan", "kind": "loan", "balance": 80_000, "rate": 30, "min_payment": 6_000},
        {"name": "Personal loan", "kind": "loan", "balance": 4_00_000, "rate": 14, "min_payment": 12_000},
    ]
    a = loans.debt_plan(debts, 35_000)
    assert a.data["order"][0][0] == "Card"  # 3.5% a month with GST beats 30% a year
    assert "highest rate first" in a.headline


def test_budget_below_minimums_says_so():
    # A ₹1,00,000 card has a minimum due of 5%: ₹5,000. A ₹3,000 budget is ₹2,000 short.
    a = loans.debt_plan([{"name": "Card", "kind": "card", "balance": 1_00_000, "rate": 3.5}], 3_000)
    assert a.tone == "bad" and a.data["short"] == 2_000


def test_no_zero_months_sooner():
    a = loans.debt_plan([CARD], 17_000)
    assert not any("0 months sooner" in c for c in a.changes)
    assert "highest rate" not in a.headline  # one debt: no order to choose


def test_sip_value_matches_the_formula():
    # 10,000 × ((1.01^120 − 1) ÷ 0.01) × 1.01 = ₹23,23,391
    value, invested = grow.sip_value(10_000, 12, 10)
    assert round(value) == 23_23_391
    assert invested == 12_00_000


def test_sip_needed_reaches_the_goal():
    monthly = grow.sip_needed(20_00_000, 5, 10, have_now=1_00_000)
    value, _ = grow.sip_value(monthly, 10, 5)
    assert value + 1_00_000 * (1 + 10 / 1200) ** 60 == pytest.approx(20_00_000, rel=1e-6)


BILL = dict(room_cap_per_day=5_000, doctor_fees=40_000, surgery=1_00_000, nursing=8_000, medicines=25_000, tests=12_000, not_covered=3_000, copay_pct=10)


def test_hospital_bill_with_room_rent_cut():
    # Room ₹7,500 a day against a ₹5,000 cap for 4 days: linked charges paid at 2/3.
    # Paid: room 20,000 + doctor 26,667 + surgery 66,667 + nursing 5,333 + medicines 25,000 + tests 12,000
    # = 1,55,667; 10% co-pay leaves 1,40,100 from the insurer. The bill is 2,18,000.
    a = cover.hospital_bill(5_00_000, 7_500, 4, **BILL)
    assert a.data["insurer"] == pytest.approx(1_40_100, abs=1)
    assert a.data["you"] == pytest.approx(77_900, abs=1)
    assert cover.hospital_bill(5_00_000, 7_500, 4, cut_only_room=True, **BILL).data["you"] == pytest.approx(33_500, abs=1)


def test_hospital_bill_from_the_total_gives_a_range_around_the_exact_answer():
    exact = cover.hospital_bill(5_00_000, 7_500, 4, **BILL).data["insurer"]
    r = cover.hospital_bill(5_00_000, 7_500, 4, bill_total=2_18_000, room_cap_per_day=5_000, not_covered=3_000, copay_pct=10)
    assert r.data["low"] <= exact <= r.data["high"]
    assert "between" in r.headline


def test_a_cut_beyond_the_rules_is_flagged():
    # The rules allow at least the range's low end; paying ₹50,000 less than that is flagged.
    fair = cover.claim_cut(2_18_000, 1_40_000, 5_00_000, 7_500, 4, 5_000, 10, 3_000)
    unfair = cover.claim_cut(2_18_000, fair.data["low"] - 50_000, 5_00_000, 7_500, 4, 5_000, 10, 3_000)
    assert fair.tone == "warn"
    assert unfair.tone == "bad" and "less than your policy's limits allow" in unfair.headline


def test_policy_return_against_an_fd():
    # ₹50,000 a year for 10 years, ₹9 lakh at the end of year 15.
    # The same premiums at 7%: 50,000 × 1.07^6 × (1.07^10 − 1) ÷ 0.07 = ₹10,36,738
    a = cover.policy_return(50_000, 10, [{"year": 15, "amount": 9_00_000}], today=TODAY)
    assert 5 < a.data["irr"] < 6
    assert a.data["fd_value"] == pytest.approx(10_36_738, abs=1)


def test_free_look_deadline_is_30_days():
    a = cover.policy_return(50_000, 10, [{"year": 15, "amount": 9_00_000}], bought_on="2026-11-10", today=TODAY)
    assert any(s.when == "2026-12-10" for s in a.steps)


def test_scam_sign_for_guaranteed_monthly_return():
    a = scam.check(promised_return_pct=4, return_period="month", guaranteed=True)
    assert a.tone == "bad"
    assert a.data["yearly_return"] == pytest.approx(60.1, abs=0.1)


def test_scam_after_paying_puts_the_helpline_first():
    a = scam.check(["officials_video"], already_paid=True)
    assert a.headline.startswith("Call 1930 now")
    assert a.action == {"label": "Call 1930", "href": "tel:1930"}
    assert "Do not pay" not in a.headline


def test_first_salary_plan_orders_debt_then_cushion():
    a = moments.first_salary(60_000, 30_000, wants=10_000, savings=40_000, card_debt=25_000, today=TODAY)
    # ₹20,000 a month left: the card clears in 2 months, the ₹1,40,000 cushion gap in 7 more.
    assert a.data["start"] == "2027-08-26"
    assert a.headline.startswith("First, clear your ₹25,000 card")
    assert len(a.plan) == 3


def test_parents_safe_amount_lasts_to_the_planned_age():
    a = moments.parents_retiring(60_00_000, 40_000, monthly_pension=15_000, younger_parent_age=58)
    months = grow.months_money_lasts(60_00_000, a.data["safe"], 7, 6, 15_000, max_years=52)
    assert months >= (90 - 58) * 12 - 1
    assert a.chart["mark"]["label"].startswith("Runs out at")


def test_bank_lends_at_most_75_percent_above_75_lakh():
    a = moments.buy_house(1_00_00_000, 10_00_000, 2_00_000)
    assert a.tone == "warn" and "75%" in a.headline


def test_after_a_death_uses_the_money_file():
    a = moments.after_a_death(items=[{"kind": "bank", "name": "SBI", "nominee": ""}, {"kind": "mutual_fund", "nominee": "Asha"}, {"kind": "credit_card"}])
    assert a.data["groups"] == ["bank", "mutual_fund", "loans"]
    assert a.data["no_nominee"] == 1


def test_money_file_flags_gaps_in_date_order():
    file = {
        "schema": "taxiq/v1",
        "people": [{"id": "p1", "name": "Asha"}, {"id": "p2", "name": "Mother"}, {"id": "p3", "name": "Father"}],
        "items": [
            {"owner": "p1", "kind": "bank", "name": "SBI savings", "value": 1_50_000, "nominee": "Mother"},
            {"owner": "p2", "kind": "fd", "name": "Post office FD", "value": 4_00_000, "date": "2026-12-20"},
            {"owner": "p1", "kind": "credit_card", "name": "Card", "value": 40_000},
            {"owner": "p1", "kind": "health_cover", "name": "Family cover", "value": 5_00_000, "date": "2026-12-05", "covers": ["p1", "p2"]},
        ],
        "monthly": {"take_home": 80_000, "essentials": 40_000},
    }
    a = household.summary(file, today=TODAY)
    assert a.headline == "After debts, your family has ₹5.1 lakh."
    assert [s.when for s in a.steps if s.when] == ["2026-12-05", "2026-12-20"]
    text = " ".join(s.text for s in a.steps)
    assert "nominee to Post office FD" in text
    assert "listed for Father" in text and "listed for Mother" not in text


def test_home_loan_without_the_home_asks_for_it():
    file = {"schema": "taxiq/v1", "people": [{"id": "p1", "name": "You"}],
            "items": [{"owner": "p1", "kind": "home_loan", "value": 32_00_000, "emi": 32_000}]}
    assert any("Add the home" in s.text for s in household.summary(file, today=TODAY).steps)
    file["items"].append({"owner": "p1", "kind": "property", "value": 60_00_000})
    a = household.summary(file, today=TODAY)
    assert not any("Add the home" in s.text for s in a.steps)
    assert a.data["net"] == 28_00_000


def test_engine_links_open_real_pages():
    import pathlib
    import re

    root = pathlib.Path(__file__).resolve().parents[2]
    ids = set(re.findall(r'\bid: "([a-z-]+)"', (root / "web" / "src" / "situations.ts").read_text(encoding="utf-8")))
    code = "".join(p.read_text(encoding="utf-8") for p in (root / "src" / "taxiq_money").glob("*.py"))
    links = re.findall(r'link="(#/[^"]*)"', code)
    assert links
    for link in links:
        parts = link[2:].split("/")
        assert parts[0] in ("money", "about") or (parts[0] == "s" and len(parts) > 1 and parts[1] in ids), link


def test_api_returns_plain_errors_never_python():
    assert "error" in api.call("nope", {})
    missing = api.call("card_minimum", {})
    assert "card_minimum()" not in missing["error"] and "argument" not in missing["error"]
    assert api.call("emi", {"principal": 0, "rate_pct": 8, "years": 5})["error"].startswith("The loan amount")


def test_no_answer_repeats_its_headline_numbers():
    samples = [
        api.call("emi", {"principal": 50_00_000, "rate_pct": 8.5, "years": 20}),
        api.call("prepay", {"outstanding": 30_00_000, "rate_pct": 8.5, "emi_now": 30_000, "amount": 3_00_000}),
        api.call("goal", {"goal_today": 15_00_000, "years": 5}),
        api.call("debt_plan", {"debts": [CARD], "monthly_budget": 10_000}),
        api.call("first_salary", {"take_home": 65_000, "essentials": 38_000, "card_debt": 40_000}),
        api.call("hospital_bill", {"sum_insured": 5_00_000, "room_rent_per_day": 7_500, "days": 4, "bill_total": 2_18_000, "room_cap_per_day": 5_000}),
    ]
    for a in samples:
        for f in a["figures"]:
            assert f["value"] not in a["headline"], (a["title"], f["value"])


def test_every_link_is_named_inside_its_step():
    calls = [
        ("hospital_bill", {"sum_insured": 5_00_000, "room_rent_per_day": 7_500, "days": 4, "room_cap_per_day": 5_000, "surgery": 1_00_000}),
        ("claim_cut", {"bill_total": 2_00_000, "insurer_paid": 1_20_000, "sum_insured": 5_00_000}),
        ("rate_reset", {"outstanding": 25_00_000, "old_rate": 6.9, "new_rate": 9.2, "emi_now": 20_000}),
        ("debt_plan", {"debts": [{"name": "Card", "kind": "card", "balance": 1_00_000, "rate": 3.5}], "monthly_budget": 3_000}),
        ("scam_check", {"signs": ["urgency"]}),
        ("scam_check", {"signs": ["urgency"], "already_paid": True}),
        ("policy_return", {"yearly_premium": 50_000, "pay_years": 10, "payouts": [{"year": 15, "amount": 9_00_000}]}),
        ("after_a_death", {"kinds": ["bank", "mutual_fund", "epf"]}),
        ("first_salary", {"take_home": 65_000, "essentials": 38_000}),
        ("parents_retiring", {"corpus": 60_00_000, "monthly_need": 40_000}),
    ]
    for name, args in calls:
        r = api.call(name, args)
        assert "error" not in r, (name, r)
        for s in r["steps"]:
            if s["link"]:
                assert s["link_label"] in s["text"], (name, s["link_label"])


def test_mcp_server_lists_every_engine_tool():
    pytest.importorskip("mcp")
    import asyncio

    from taxiq_money.mcp_server import app

    tools = {t.name: t for t in asyncio.run(app.list_tools())}
    assert set(tools) == set(api.TOOLS)
    assert "today" not in tools["rate_reset"].input_schema["properties"]
    assert "min_payment" in tools["debt_plan"].description


def test_one_loan_is_compared_at_the_same_payment():
    # ₹40,000 on a card at 3.6% a month plus GST: paying ₹15,000 a month clears it in 3 months
    # for about ₹3,400 of interest. The same ₹15,000 a month on a 14% loan (₹40,944 with the
    # 2% fee and GST) clears it in 3 months for about ₹900 of interest plus ₹944 of fee.
    a = loans.consolidate([CARD], 14, 3, 2, 15_000)
    assert a.data["own_interest"] < 4_000
    assert a.data["loan_cost"] < 2_000 < a.data["new_cost"]
    assert "costs less than your own plan" in a.headline


def test_one_loan_loses_to_your_own_plan():
    # A 10% loan is cheaper to clear yourself than to move into a 16% loan with a 3% fee.
    cheap = {"name": "Car loan", "kind": "loan", "balance": 2_00_000, "rate": 10, "min_payment": 10_000}
    a = loans.consolidate([cheap], 16, 2, 3, 12_000)
    assert "Skip the loan" in a.headline
    assert not any(f.label == "New EMI" for f in a.figures)
    assert not any("new money" in s.text for s in a.steps)


def test_policy_beats_an_fd_after_30_percent_tax():
    # The plan earns about 5.6%. An FD at 7% earns 4.9% after 30% tax.
    plan = [{"year": 15, "amount": 9_00_000}]
    assert cover.policy_return(50_000, 10, plan, today=TODAY).tone == "warn"
    taxed = cover.policy_return(50_000, 10, plan, tax_rate=30, today=TODAY)
    assert "4.8%" in taxed.headline and "locked in for 15 years" in taxed.headline


def test_bill_parts_that_do_not_add_up_are_flagged():
    a = cover.hospital_bill(5_00_000, 7_500, 4, bill_total=3_00_000, **BILL)
    assert "₹2,18,000" in a.warning and "less than the total" in a.warning
    assert not cover.hospital_bill(5_00_000, 7_500, 4, bill_total=2_18_000, **BILL).warning


def test_a_cut_claim_comes_with_a_letter():
    fair = cover.claim_cut(2_18_000, 1_40_000, 5_00_000, 7_500, 4, 5_000, 10, 3_000)
    unfair = cover.claim_cut(2_18_000, fair.data["low"] - 50_000, 5_00_000, 7_500, 4, 5_000, 10, 3_000)
    assert "₹50,000 short" in unfair.letter
    assert "explain each deduction" in fair.letter


def test_claim_cut_with_bill_parts_gives_one_amount():
    parts = {k: BILL[k] for k in ("doctor_fees", "surgery", "nursing", "medicines", "tests")}
    a = cover.claim_cut(2_18_000, 1_00_000, 5_00_000, 7_500, 4, 5_000, 10, 3_000, **parts)
    assert a.data["low"] == a.data["high"] == pytest.approx(1_40_100, abs=1)


def test_people_without_health_cover_share_one_line():
    file = {
        "schema": "taxiq/v1",
        "people": [{"id": "p1", "name": "You"}, {"id": "p2", "name": "Mother"}, {"id": "p3", "name": "Father"}],
        "items": [{"owner": "p1", "kind": "health_cover", "value": 5_00_000}],
    }
    steps = [s.text for s in household.summary(file, today=TODAY).steps if "health cover" in s.text]
    assert steps == ["No health cover is listed for Mother and Father. Add a policy, or tick them under Who it covers."]
    lone = household.summary({"schema": "taxiq/v1", "people": [{"id": "p1", "name": "You"}, {"id": "p2", "name": "Mother"}],
                              "items": [{"owner": "p2", "kind": "life_cover", "value": 50_00_000}]}, today=TODAY)
    assert lone.headline.startswith("Add a bank account") and not lone.figures
    assert any("listed for you and Mother" in s.text for s in lone.steps)


# ---------- models: the investing forecast ----------

from pathlib import Path  # noqa: E402

from taxiq_money import forecast, messages, spending  # noqa: E402

SAMPLE_STATEMENT = (Path(__file__).resolve().parents[2] / "web" / "src" / "sample-statement.csv").read_text(encoding="utf-8")


def test_forecast_all_in_fds_has_no_spread():
    # 7% a year is 0.56541% a month. ₹1,000 a month for 12 months, in at the start of each month:
    # 1000 × 1.0056541 × (1.07 − 1) / 0.0056541 = 1000 × 1.0056541 × 12.3804 = ₹12,450.
    f = forecast.run(1000, 1, 0, fd_pct=7)
    assert f.low[-1] == pytest.approx(f.high[-1]) == pytest.approx(12_450, abs=2)


def test_forecast_is_repeatable_and_ordered():
    a = forecast.run(10_000, 15, 70)
    b = forecast.run(10_000, 15, 70)
    assert a.finals == b.finals  # fixed seed: the same numbers give the same answer
    assert a.low[-1] < a.mid[-1] < a.high[-1]
    assert a.invested[-1] == 18_00_000


def test_monthly_for_a_chance_reaches_it():
    unit = forecast.run(1, 10, 70, have_now=1_00_000)
    target = 25_00_000
    m = unit.monthly_for(target, 1_00_000, 0.75)
    f = forecast.run(m, 10, 70, have_now=1_00_000)
    assert f.chance_at_least(target) == pytest.approx(0.75, abs=0.01)


def test_short_goals_pick_fewer_shares():
    assert forecast.shares_for(2) == 0 and forecast.shares_for(4) == 30 and forecast.shares_for(10) == 70
    a = grow.goal_answer(8_00_000, 2)
    assert a.data["shares_pct"] == 0 and "3 in 4 chance" in a.headline


def test_sip_answer_warns_when_shares_are_needed_soon():
    a = grow.sip_answer(10_000, 2, shares_pct=100)
    assert a.tone == "warn" and "3 years" in a.warning


def test_real_return_matches_a_known_rate():
    # ₹10,000 a month for 24 months growing at exactly 1% a month is worth
    # 10,000 × 1.01 × (1.01^24 − 1) / 0.01 = ₹2,72,432; 1% a month is 12.68% a year.
    a = grow.real_return(2_72_432, 24, monthly_amount=10_000)
    assert a.data["yearly_pct"] == pytest.approx(12.68, abs=0.02)
    assert "12.7% a year" in a.headline


# ---------- models: messages ----------

def test_scam_message_is_caught():
    a = messages.message_check("Dear customer your electricity will be disconnected tonight at 9.30pm. Call our officer 9876501234 immediately")
    assert a.tone == "bad" and a.data["score"] >= 0.7


def test_hard_sign_overrides_the_model():
    a = messages.message_check("Hello sir, please share the OTP you just received so I can stop the refund problem.")
    assert a.data["hard"] >= 1 and a.data["score"] >= 0.95


def test_genuine_bank_otp_is_not_a_hard_sign():
    assert messages.hard_signs("482910 is your OTP. Do not share it with anyone. -SBI") == []
    assert messages.hard_signs("Share OTP 5521 with the delivery agent only when you receive the item.") == []


def test_open_model_score_is_averaged_in():
    text = "Your Airtel bill of Rs 799 is generated. Pay using the Airtel Thanks app by 15 Dec."
    own = messages.message_check(text).data["own"]
    both = messages.message_check(text, model_score=0.0).data["score"]
    assert both == pytest.approx(own / 2)


# ---------- models: spending and cash flow ----------

def test_categories_for_common_payees():
    assert spending.categorise("UPI/DR/412345678901/SWIGGY/HDFC/swiggy@icici/Payment")[0] == "food"
    assert spending.categorise("NACH DR BAJAJ FINANCE LTD 12345678")[0] == "emi"
    assert spending.categorise("POS 4386XXXXXXXX1234 SHARMA MEDICAL STORE")[0] == "health"


def test_statement_reading_csv_and_text():
    rows = spending.parse_statement(SAMPLE_STATEMENT)
    salary = [t for t in rows if t.credit and "SALARY" in t.desc]
    assert len(rows) > 500 and len(salary) == 12 and salary[0].amount == 1_30_000 and salary[-1].amount == 1_40_000
    pasted = spending.parse_statement("05/11/2026 NACH DR BAJAJ FINANCE 6,850.00 Dr 40,150.00\n07/11/2026 SALARY ACME 1,04,000.00 Cr 1,44,150.00")
    assert [(t.amount, t.credit, t.balance) for t in pasted] == [(6850, False, 40150), (104000, True, 144150)]


def test_spending_forecast_on_the_sample():
    a = spending.spending_forecast(SAMPLE_STATEMENT)
    assert 60_000 < a.data["total"] < 90_000
    assert a.data["repeats"] >= 5
    assert any("Croma" in s.text for s in a.steps)  # the one-off is flagged by the isolation forest


def test_safe_to_save_covers_a_costly_month():
    a = spending.spending_forecast(SAMPLE_STATEMENT)
    d = a.data
    assert d["safe"] > 0 and d["safe"] % 500 == 0
    # The SIP of ₹5,000 is already saved, and money is set aside for the costs that are coming.
    assert d["safe"] <= d["income"] - d["high"] - 5_000 - d["set_aside"] < d["safe"] + 500
    save = next(s for s in a.steps if s.link.startswith("#/s/invest"))
    assert save.link == f"#/s/invest?monthly_amount={d['safe']}&years=10&step_up_pct=0" and save.link_label in save.text


def test_coming_costs_from_a_year_of_statement():
    a = spending.spending_forecast(SAMPLE_STATEMENT)
    plan = " ".join(f"{p.label} {p.value}" for p in a.plan)
    assert "April 2027 DPS School Fees, like April 2026" in plan  # paid in April 2026, so due again next April
    assert "Star Health Insurance" in plan and "Diwali on 29 October" in plan
    # Each cost is spread over the months until it is due: ₹42,000 in April is 5 months from December.
    assert 42_000 / 5 < a.data["set_aside"] < 1_50_000 / 5
    assert a.steps[0].text.startswith("Before payday: Bajaj Finance")  # the EMI at risk comes first
    # The set-aside is high only until the April fees are paid; then safe to save rises.
    by_month = a.data["set_aside_by_month"]
    assert by_month[0] > 1.5 * by_month[6] and a.data["safe_later"] > a.data["safe"]
    assert a.warning.startswith("Bajaj Finance, ₹6,850 on 5 Dec, may bounce") and "salary comes around day 7" in a.warning
    assert a.plan_title and a.plan[1].note == "₹42,000" and a.plan[1].value == "DPS School Fees, like April 2026"
    # The calendar: a payday reminder each month, each yearly cost, and a warning the day before the EMI.
    ics = a.data["calendar"]
    assert ics.startswith("BEGIN:VCALENDAR") and ics.count("BEGIN:VEVENT") == 12 + 5 + 1
    assert "DTSTART;VALUE=DATE:20261207" in ics and "SUMMARY:Payday: move ₹20\\,900 to the set-aside account and ₹17\\,500 to savings" in ics
    assert "SUMMARY:Due this month: DPS School Fees: about ₹42\\,000" in ics and "goes out tomorrow" in ics


def test_isolation_forest_flags_the_odd_point():
    pts = [[1.0 + (i % 5) * 0.01, 0.5] for i in range(60)] + [[9.0, 0.5]]
    scores = spending._isolation_scores(pts)
    assert scores[-1] > 0.6 > max(scores[:-1])


def test_cash_flow_sees_the_emi_before_salary():
    a = spending.cash_flow(SAMPLE_STATEMENT)
    assert 0.2 <= a.data["short_chance"] < 0.95
    assert any("Bajaj Finance" in s.text for s in a.steps)
    safe = spending.cash_flow(SAMPLE_STATEMENT, balance_now=1_50_000)
    assert safe.data["short_chance"] == 0 and safe.tone == "neutral"


def test_cash_flow_when_the_balance_is_already_below_the_minimum():
    a = spending.cash_flow(SAMPLE_STATEMENT, balance_now=2_000, keep_minimum=5_000)
    assert a.headline.startswith("Your balance of ₹2,000 is already below your minimum") and a.tone == "bad"


def test_lowest_balance_is_never_rounded_up():
    a = spending.cash_flow(SAMPLE_STATEMENT)
    shown = next(f.value for f in a.figures if f.label == "Lowest balance, most likely")
    assert float(shown.replace("about ", "").replace("₹", "").replace(",", "").replace("−", "-")) <= a.data["lowest_mid"]


ROWS = """Txn Date,Description,Debit,Credit,Balance
01/10/2026,NEFT CR ACME TECHNOLOGIES SALARY,,60000,80000
02/10/2026,IMPS RAMESH KUMAR RENT,15000,,65000
04/10/2026,UPI/DR/1/SWIGGY/HDFC/swiggy@icici/Payment,900,,64100
06/10/2026,UPI/DR/2/BIGBASKET/HDFC/bigbasket@axl/Payment,2400,,61700
09/10/2026,UPI/DR/3/ZOMATO/HDFC/zomato@hdfcbank/Payment,700,,61000
12/10/2026,UPI/DR/4/RAPIDO/HDFC/rapido@ybl/Payment,300,,60700
15/10/2026,BIL/ONL/5/HDFC CARD PAYMENT,12000,,48700
18/10/2026,UPI/CR/6/MUM/SBIN/mum@oksbi/Gift,,5000,53700
20/10/2026,UPI/DR/7/BLINKIT/HDFC/blinkit@hdfcbank/Payment,1100,,52600
24/10/2026,UPI/DR/8/SWIGGY/HDFC/swiggy@icici/Payment,800,,51800
28/10/2026,UPI/DR/9/DMART/HDFC/dmart@icici/Payment,2600,,49200
01/11/2026,NEFT CR ACME TECHNOLOGIES SALARY,,60000,109200
02/11/2026,IMPS RAMESH KUMAR RENT,15000,,94200
05/11/2026,UPI/DR/10/SWIGGY/HDFC/swiggy@icici/Payment,950,,93250
08/11/2026,UPI/DR/11/BIGBASKET/HDFC/bigbasket@axl/Payment,2500,,90750
12/11/2026,BIL/ONL/12/SBI CARD PAYMENT,9000,,81750
14/11/2026,UPI/DR/13/ZOMATO/HDFC/zomato@hdfcbank/Payment,650,,81100
"""


def test_spending_forecast_uses_the_part_month_and_says_so():
    a = spending.spending_forecast(ROWS)
    assert "October and the first 14 days of November" in a.subhead
    assert a.data["months_used"] == 2
    assert 9_000 <= a.data["by_category"]["card"] <= 12_000  # both card bills count
    assert a.data["low"] <= a.data["total"] <= a.data["high"]


def test_one_off_gift_is_not_income():
    a = spending.spending_forecast(ROWS)
    assert a.data["income"] == 60_000


def test_card_bills_keep_the_bank_name():
    a = spending.spending_forecast(SAMPLE_STATEMENT)
    names = " ".join(w.label for w in spending.cash_flow(SAMPLE_STATEMENT).working)
    assert "Debit" not in names and "Atm Wdl" not in names
    assert "Check that you still use" in " ".join(s.text for s in a.steps)
    assert not any("Ramesh" in s.text for s in a.steps)  # never tell people to stop the rent


def test_job_offer_on_whatsapp_is_a_hard_sign():
    a = messages.message_check("Hi, this is Neha from HR. We have a part time job, salary 8k-15k weekly. "
                               "Just like YouTube videos. Contact wa.me/919812345670")
    assert a.tone == "bad" and a.data["hard"] == 1


def test_low_scores_never_say_the_message_is_safe():
    a = messages.message_check("Dear customer, Rs 2,500 debited from A/c XX1234 on 12-Nov. Not you? Call 1800-1234-5678. -SBI")
    assert a.tone == "neutral" and "safe" not in a.headline and "normal" not in a.headline


def test_giveaway_words_skip_common_words():
    a = messages.message_check("Your electricity will be disconnected tonight at 9.30 pm to avoid this call officer 9876543210 immediately")
    gave = next(f for f in a.facts if f.startswith("What gave it away"))
    assert "will be" not in gave and "avoid" not in gave


def test_short_goal_leads_with_fds_when_they_cost_less():
    a = grow.goal_answer(8_00_000, 4, goal_name="a car")
    assert a.data["fd_first"] and "in FDs or RDs" in a.headline


def test_long_goal_keeps_shares():
    a = grow.goal_answer(25_00_000, 12, goal_name="college")
    assert not a.data["fd_first"] and "3 in 4 chance" in a.headline


def test_real_return_wording_for_losses_and_short_periods():
    assert "lost" in grow.real_return(1_00_000, 36, 3_500).headline
    short = grow.real_return(85_000, 8, 10_000)
    assert short.headline == "In 8 months your investment grew by 6.2%."


def test_backtest_on_held_out_years():
    inside, runs = forecast.backtest(5)
    assert runs == 21 and inside >= 15  # the 8 in 10 range holds on years the model did not see


# ---------- the next-month model ----------

from taxiq_money import next_month  # noqa: E402

THREE = lambda end: [(end[0], end[1] - 2), (end[0], end[1] - 1), end]  # noqa: E731


def test_festival_weeks_fall_before_diwali():
    assert next_month.festival(2026, 10) > next_month.festival(2026, 11) > 0 == next_month.festival(2026, 12)
    assert len(next_month.features("food", [1.0], [(2026, 1)], (2026, 2), (1.0, 1.0))) == len(next_month.NAMES)


def test_model_expects_more_shopping_before_diwali():
    flat = [8_000.0] * 3
    october = next_month.predict(next_month.features("shopping", flat, THREE((2025, 9)), (2025, 10), (1.0, 1.0)))[1]
    march = next_month.predict(next_month.features("shopping", flat, THREE((2026, 2)), (2026, 3), (1.0, 1.0)))[1]
    assert october > march + 0.1


def test_card_bill_follows_last_months_spending():
    busy = next_month.predict(next_month.features("card", [10_000.0] * 3, THREE((2025, 7)), (2025, 8), (1.2, 1.5)))[1]
    quiet = next_month.predict(next_month.features("card", [10_000.0] * 3, THREE((2025, 7)), (2025, 8), (0.9, 0.7)))[1]
    assert busy > 1.2 and quiet < 0.8


def test_no_school_fees_the_month_after_april():
    may = next_month.predict(next_month.features("education", [0.0, 0.0, 30_000.0], THREE((2025, 4)), (2025, 5), (1.0, 1.0)))[1]
    assert may < 0.2  # a plain average would expect a third of April's fees again


def test_model_beat_the_plain_average_in_its_test():
    ev = next_month._model().EVAL
    assert ev["model_error"] < ev["average_error"] and 75 <= ev["range_inside"] <= 88


def test_spending_forecast_names_the_festival():
    oct_rows = chr(10).join(line.replace("/10/2026", "/08/2025").replace("/11/2026", "/09/2025") for line in ROWS.splitlines())
    a = spending.spending_forecast(oct_rows)
    assert a.data["festival"] > 0 and any(f.startswith("Diwali is on 20 October") for f in a.facts)
