"""A guided terminal demo of TaxIQ, for presentations.

    taxiq-demo              # pauses between scenes; press Enter to continue
    taxiq-demo --no-pause   # runs straight through
    taxiq-demo --scene 3    # one scene only
"""

from __future__ import annotations

import argparse
import sys
from fractions import Fraction
from pathlib import Path

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from taxiq import Profile, compute
from taxiq.checks.prefiling import FIX, INFO, STOP, profile_from_documents, run_checks
from taxiq.engine.evaluator import take_home
from taxiq.ingest.ais import load_documents
from taxiq.llm.explain import rupees
from taxiq.llm.number_guard import check

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
BLUE, RED, MUTED = "#4F8FE8", "#E5534B", "grey62"


def _title(c: Console, n: int, text: str) -> None:
    c.print()
    c.rule(f"[bold]{n}. {text}[/]", style=BLUE)
    c.print()


def _working_table(result) -> Table:
    t = Table(box=box.SIMPLE_HEAD, header_style=f"bold {BLUE}")
    t.add_column("Step")
    t.add_column("Amount", justify="right")
    t.add_column("2025 Act", style=MUTED)
    t.add_column("1961 Act", style=MUTED)
    for line in result.trace:
        if line.amount == 0 and line.key not in {"tax_after_rebate", "tax_payable"}:
            continue
        bold = line.key == "tax_payable"
        amount = f"[bold]{rupees(line.amount)}[/]" if bold else rupees(line.amount)
        label = f"[bold]{line.label}[/]" if bold else line.label
        t.add_row(label, amount, line.sections.get("2025") or "", line.sections.get("1961") or "")
    return t


def scene_trap(c: Console) -> None:
    _title(c, 1, "A quick answer vs the law")
    salary = 12_85_000
    r = compute(Profile(salary=salary), "2026-27", "new")
    skipped = int(r.value("slab_tax") * Fraction(104, 100))
    c.print(f"Salary {rupees(salary)}, new regime, tax year 2026-27 (Income-tax Act, 2025)\n")
    c.print(f"  Skip one rule, marginal relief:   [{RED} strike]{rupees(skipped)}[/]   six times too high")
    c.print(f"  TaxIQ:                            [bold {BLUE}]{rupees(r.tax)}[/]\n")
    c.print(_working_table(r))
    c.print(f"[{MUTED}]A salary of {rupees(12_75_000)} pays {rupees(compute(Profile(salary=12_75_000)).tax)}.[/]")


def scene_riya(c: Console) -> None:
    _title(c, 2, "Riya's return, checked before she files")
    docs = load_documents(EXAMPLES / "riya.json")
    c.print("Riya is a final-year student. What the department already knows, from her AIS:\n")
    ais = Table(box=box.SIMPLE_HEAD, header_style=f"bold {BLUE}")
    for col, just in (("Income", "left"), ("Reported by", "left"), ("Amount", "right"), ("TDS", "right")):
        ais.add_column(col, justify=just)
    for e in docs["ais"]:
        tds = f"{rupees(e.tds)} under {e.tds_section}" if e.tds else ""
        ais.add_row(e.category.replace("_", " ").capitalize(), e.source, rupees(e.amount), tds)
    c.print(ais)
    c.print(f"Her draft return: [bold]{docs['draft'].form}[/], with her savings interest entered twice and no FD interest.\n")

    findings = run_checks(docs["ais"], docs["form26as"], docs["draft"], docs["form16"])
    style = {FIX: (f"bold {RED}", "Fix"), INFO: (f"bold {BLUE}", "Done"), STOP: ("bold magenta", "Stop")}
    t = Table(box=box.SIMPLE_HEAD, header_style=f"bold {BLUE}", show_lines=False)
    t.add_column("", width=5)
    t.add_column("What TaxIQ found")
    for f in findings:
        colour, word = style[f.severity]
        t.add_row(f"[{colour}]{word}[/]", f.message)
    c.print(t)

    profile = profile_from_documents(docs["ais"], docs["form26as"])
    result = compute(profile, docs["tax_year"], "new")
    c.print(
        Panel(
            f"File [bold]ITR-4[/]. Tax: [bold]{rupees(result.tax)}[/]. Refund due: [bold {BLUE}]{rupees(result.refund)}[/]",
            border_style=BLUE,
            expand=False,
        )
    )


def scene_solver(c: Console) -> None:
    _title(c, 3, "Questions only a solver can answer")
    from taxiq.solver import queries as q

    c.print("The same rules, turned into equations for Z3. Each answer covers every salary up to ₹50 lakh.\n")

    with c.status("Is there a raise that lowers your take-home pay?"):
        a, b = q.find_raise_that_lowers_take_home()
    c.print("[bold]Is there a raise that lowers your take-home pay?[/]")
    c.print(f"  Yes. {rupees(a)} takes home {rupees(take_home(a))}; {rupees(b)} takes home only {rupees(take_home(b))}.\n")

    with c.status("Finding the whole band..."):
        lo, hi = q.take_home_dip(12_75_000)
        worst = min(range(lo, hi + 1), key=take_home)
    loss = take_home(12_75_000) - take_home(worst)
    c.print("[bold]Which salaries take home less than someone on ₹12,75,000?[/]")
    c.print(f"  Every salary from [bold]{rupees(lo)}[/] to [bold]{rupees(hi)}[/]. Worst case: {rupees(worst)}, {rupees(loss)} less in hand.")
    c.print(f"  [{MUTED}]Cause: 4% cess on top of marginal relief, so each extra rupee there costs ₹1.04.[/]\n")

    with c.status("Proving tax is never negative..."):
        proof = q.prove_tax_never_negative()
    verdict = "Proved" if proof.holds else f"False, for {proof.counterexample}"
    c.print(f"[bold]Is tax ever negative, for any salary?[/]\n  {verdict}: never, for any salary up to ₹50 lakh.\n")

    riya = Profile(professional_receipts=2_40_000, deposit_interest=18_240, savings_interest=3_100)
    with c.status("Can Riya's 80C investments change her tax?"):
        witness = q.can_change_answer(riya, "deductions_80c", 0, 1_50_000, "2025-26", "new")
    answer = "No, for any amount up to ₹1,50,000, so TaxIQ never asks her." if witness is None else f"Yes: {witness}"
    c.print(f"[bold]Can Riya's 80C investments change her tax?[/]\n  {answer}")


def scene_guard(c: Console) -> None:
    _title(c, 4, "The number guard")
    r = compute(Profile(salary=12_85_000), "2026-27", "new")
    c.print("The language model explains; it never computes. Every number it writes must be in the engine's working.\n")
    drafts = [
        "Your tax is ₹63,960.",
        "Your tax is ₹10,400: your income is over the ₹12 lakh limit, so marginal relief caps the tax at ₹10,000, plus 4% cess (section 156).",
    ]
    for draft in drafts:
        g = check(draft, r)
        c.print(f"  [italic]\"{draft}\"[/]")
        if g.ok:
            c.print(f"  [bold {BLUE}]Shown[/]: every number matches the working.\n")
        else:
            c.print(f"  [bold {RED}]Blocked[/]: {', '.join(g.unknown_numbers + g.unknown_sections)} is not in the working, so the model rewrites it.\n")


def scene_mcp(c: Console) -> None:
    _title(c, 5, "Any AI assistant can call TaxIQ")
    from taxiq.mcp_server import server

    c.print("Tools served over MCP: [bold]compute_tax[/], [bold]compare_regimes[/], [bold]choose_itr_form[/], [bold]map_section[/]\n")
    c.print(f"[{MUTED}]An assistant asked \"I earn 12.85 lakh, what's my tax?\" calls:[/]  compute_tax(salary=1285000)\n")
    out = server.compute_tax(salary=12_85_000)
    summary = {k: out[k] for k in ("tax_year", "act", "regime", "tax", "refund")}
    summary["trace"] = f"{len(out['trace'])} steps, each with its sections"
    c.print_json(data=summary)
    c.print(f"\n[{MUTED}]Same engine, same answer, whichever model calls it.[/]")


SCENES = [scene_trap, scene_riya, scene_solver, scene_guard, scene_mcp]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="taxiq-demo")
    ap.add_argument("--no-pause", action="store_true", help="run all scenes without waiting for Enter")
    ap.add_argument("--scene", type=int, choices=range(1, len(SCENES) + 1), help="run one scene only")
    a = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    c = Console()
    c.print(Panel.fit(f"[bold]TaxIQ[/]\nCheck your income tax return before the department does.", border_style=BLUE, padding=(1, 4)))

    scenes = [SCENES[a.scene - 1]] if a.scene else SCENES
    for i, scene in enumerate(scenes):
        scene(c)
        if not a.no_pause and i < len(scenes) - 1:
            c.input(f"\n[{MUTED}]Press Enter for the next part[/]")
    c.print()


if __name__ == "__main__":
    main()
