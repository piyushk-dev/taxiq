# Architecture

```
 Documents                      Rules, written once                 What people get
 ---------                      -------------------                 ---------------
 AIS (JSON)  ─┐                 rules/packs.py   (numbers per year)  ┌─ Checks before filing
 Form 26AS   ─┼─ ingest ─ match ┤ rules/compute.py (the computation) ├─ Tax under both regimes
 Form 16     ─┤                 rules/citations.py (both Acts)       ├─ Working, with sections
 Answers     ─┘                        │                             └─ Summary for a CA
                         ┌─────────────┴─────────────┐
                    Concrete backend           Symbolic backend (Z3)
                    engine/evaluator.py        solver/queries.py
                    one taxpayer + trace       every taxpayer at once
                         │
              llm/  explains, never computes ── number guard checks every figure
              mcp_server/  the same engine as tools for any AI assistant
```

## Decisions

**One computation, two backends.** `rules/compute.py` is plain Python that only uses `+ - *`, comparisons and the backend's `ite`, `min`, `max`, `num` and `round_to_10`. With `Concrete` it returns exact `Fraction`s and records a trace; with `Symbolic` it returns Z3 expressions. This is why TaxIQ is more than if-else: the same rules can be asked "is there any salary where...", and the answer covers every input.

**Exact arithmetic and legal rounding.** Money is `Fraction`, never float. Total income and tax payable are rounded to the nearest ₹10 (sections 288A and 288B), in both backends.

**Python, no dependencies in the evaluator.** The evaluator needs only the standard library, so it can later run in the browser through Pyodide, keeping documents on the user's device. Z3 and MCP are optional extras.

**The language model never computes.** It reads messy documents (fallback only), asks the questions the engine needs, and explains. `llm/number_guard.py` rejects any explanation containing a number, percentage or section that is not in the working; after two failures, `llm/explain.template_explanation` is shown instead.

**Versioned rule packs.** Each tax year is a pack that cites one Act. 2025-26 cites the 1961 Act; 2026-27 cites the 2025 Act, with identical rates. A Budget adds a pack; it never edits one.

**Benchmark answers come from outside the engine.** `bench/generator.py` never computes tax; `bench/reference/` is written separately. See `bench/README.md`.
