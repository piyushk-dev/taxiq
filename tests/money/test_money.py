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
    assert unfair.tone == "bad" and "less than IRDAI rules allow" in unfair.headline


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


def test_one_loan_loses_to_your_own_plan():
    # ₹40,000 on a card at 4.25% a month with GST. Paying ₹15,000 a month clears it in 3 months
    # for about ₹3,400 of interest. A 3-year loan at 14% with a 2% fee costs about ₹10,000.
    a = loans.consolidate([CARD], 14, 3, 2, 15_000)
    assert "Skip the loan" in a.headline
    assert a.data["own_interest"] < 4_000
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
