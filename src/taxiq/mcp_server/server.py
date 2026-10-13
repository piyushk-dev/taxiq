"""MCP server: lets ChatGPT, Claude, Gemini or any MCP client use the engine instead of guessing.

Run it with `taxiq-mcp` (stdio). Every tool returns the engine's working, so the
assistant can explain the answer and cite sections without doing any maths.
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from taxiq.checks.itr_form import choose_itr_form as _choose_form
from taxiq.engine.evaluator import compare_regimes as _compare
from taxiq.engine.evaluator import compute
from taxiq.engine.model import Profile
from taxiq.rules.citations import map_section as _map_section

app = MCPServer(
    "taxiq",
    instructions=(
        "Use these tools for any Indian income tax number instead of computing it yourself. "
        "Quote amounts and sections exactly as the tools return them."
    ),
)


def _profile(salary, professional_receipts, savings_interest, deposit_interest, other_income, deductions_80c, deductions_80d, tds) -> Profile:
    return Profile(
        salary=salary,
        professional_receipts=professional_receipts,
        savings_interest=savings_interest,
        deposit_interest=deposit_interest,
        other_income=other_income,
        deductions_80c=deductions_80c,
        deductions_80d=deductions_80d,
        tds=tds,
    )


@app.tool()
def compute_tax(
    salary: int = 0,
    professional_receipts: int = 0,
    savings_interest: int = 0,
    deposit_interest: int = 0,
    other_income: int = 0,
    deductions_80c: int = 0,
    deductions_80d: int = 0,
    tds: int = 0,
    tax_year: str = "2026-27",
    regime: str = "new",
) -> dict:
    """Indian income tax for a resident individual under 60, in rupees.

    tax_year is "2025-26" (Income-tax Act, 1961) or "2026-27" (Income-tax Act, 2025).
    regime is "new" or "old". professional_receipts are fees taxed under section
    194J, such as many internship stipends. Returns the tax, the refund (negative
    means tax to pay) and every step of the working with its sections in both Acts.
    """
    p = _profile(salary, professional_receipts, savings_interest, deposit_interest, other_income, deductions_80c, deductions_80d, tds)
    return compute(p, tax_year, regime).to_dict()


@app.tool()
def compare_regimes(
    salary: int = 0,
    professional_receipts: int = 0,
    savings_interest: int = 0,
    deposit_interest: int = 0,
    other_income: int = 0,
    deductions_80c: int = 0,
    deductions_80d: int = 0,
    tax_year: str = "2026-27",
) -> dict:
    """Tax under the new and the old regime, and which one is lower."""
    p = _profile(salary, professional_receipts, savings_interest, deposit_interest, other_income, deductions_80c, deductions_80d, 0)
    return _compare(p, tax_year)


@app.tool()
def choose_itr_form(
    salary: int = 0,
    professional_receipts: int = 0,
    savings_interest: int = 0,
    deposit_interest: int = 0,
    other_income: int = 0,
    capital_gains: int = 0,
    resident: bool = True,
) -> dict:
    """The ITR form this person should file, with the reasons."""
    p = Profile(
        salary=salary,
        professional_receipts=professional_receipts,
        savings_interest=savings_interest,
        deposit_interest=deposit_interest,
        other_income=other_income,
        capital_gains=capital_gains,
        resident=resident,
    )
    choice = _choose_form(p)
    return {"form": choice.form, "reasons": choice.reasons, "in_scope": choice.in_scope}


@app.tool()
def map_section(section: str, from_act: str = "1961") -> dict:
    """Translate a section number between the Income-tax Act, 1961 and the Income-tax Act, 2025."""
    return _map_section(section, from_act)


def main() -> None:
    app.run()


if __name__ == "__main__":
    main()
