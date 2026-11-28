"""One entry point for the web app and the MCP server: a tool name and JSON in, JSON out."""

from __future__ import annotations

import json

from taxiq_money import cover, grow, household, loans, messages, moments, scam, spending

TOOLS = {
    "first_salary": moments.first_salary,
    "windfall": moments.windfall,
    "goal": grow.goal_answer,
    "retirement": grow.retirement_answer,
    "sip": grow.sip_answer,
    "real_return": grow.real_return,
    "spending": spending.spending_forecast,
    "cash_flow": spending.cash_flow,
    "message_check": messages.message_check,
    "debt_plan": loans.debt_plan,
    "card_minimum": loans.card_minimum,
    "consolidate": loans.consolidate,
    "rate_reset": loans.rate_reset,
    "prepay": loans.prepay,
    "emi": loans.emi_answer,
    "true_cost": loans.true_cost,
    "buy_house": moments.buy_house,
    "hospital_bill": cover.hospital_bill,
    "claim_cut": cover.claim_cut,
    "life_cover": cover.life_cover,
    "policy_return": cover.policy_return,
    "parents_retiring": moments.parents_retiring,
    "after_a_death": moments.after_a_death,
    "scam_check": scam.check,
    "money_summary": household.summary,
}

# The example the home page shows, worked out by the engine at build time.
EXAMPLE = ("sip", {"monthly_amount": 10000, "years": 15, "step_up_pct": 10})


def model_cards() -> dict:
    """How each model was tested, for the home page and How TaxIQ works."""
    from taxiq_money import _message_model, _next_model, _spend_model, forecast

    inside5, runs5 = forecast.backtest(5)
    inside10, runs10 = forecast.backtest(10)
    return {"messages": _message_model.EVAL, "spending": _spend_model.EVAL, "next_month": _next_model.EVAL,
            "forecast": {"futures": forecast.FUTURES, "first": forecast.FIRST, "last": forecast.LAST,
                         "inside_5": inside5, "runs_5": runs5, "inside_10": inside10, "runs_10": runs10}}


def call(name: str, args: dict) -> dict:
    if name not in TOOLS:
        return {"error": f"Unknown tool {name!r}."}
    try:
        return TOOLS[name](**args).to_dict()
    except ValueError as e:
        return {"error": str(e)}
    except TypeError:
        return {"error": "Some answers are missing. Fill in the boxes that are not marked optional."}


def run(name: str, args_json: str) -> str:
    """The browser calls this through Pyodide."""
    return json.dumps(call(name, json.loads(args_json or "{}")), ensure_ascii=False)


def scam_signs() -> str:
    return json.dumps(scam.signs(), ensure_ascii=False)


def kinds() -> str:
    """Account types for the money file: kind, label and group (asset, debt or cover)."""
    return json.dumps([{"kind": k, "label": label, "group": group} for k, (label, group) in household.KINDS.items()], ensure_ascii=False)
