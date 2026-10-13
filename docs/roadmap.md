# Roadmap

## Milestone 1: rules and engines (under way)

- [x] Rule packs for tax years 2025-26 and 2026-27, both regimes
- [x] Evaluator with the working and sections from both Acts
- [x] Solver queries: take-home dip, proofs, can-this-question-matter, regime break-even
- [x] Hand-worked test cases for salary, stipend, interest and the old regime
- [ ] Verify every 1961-to-2025 section mapping against the CBDT concordance (`docs/rules-sources.md`)
- [ ] 30 hand-worked cases, reviewed once by a CA
- [ ] Senior citizen slabs, HRA worked out from rent (not just an entered amount)

## Milestone 2: documents and checks

- [x] TaxIQ's own document format and the Riya example
- [x] Pre-filing checks: right form, income left out, TDS claimable, salary matches, counted twice
- [ ] Importer for the portal's real AIS JSON (needs a scrubbed sample)
- [ ] Form 16 Part A parser, Part B with a language model fallback
- [ ] Matching as an assignment problem (Hungarian algorithm over similarity scores)

## Milestone 3: app and AI

- [x] MCP server: compute_tax, compare_regimes, choose_itr_form, map_section
- [x] Number guard and the template explanation
- [ ] Language model explanations in English and Hindi, retried through the number guard
- [ ] Follow-up questions chosen by `solver.can_change_answer`
- [ ] Web app (see `web/README.md`)

## Milestone 4: measure and report

- [x] Benchmark case generator
- [ ] Independent reference implementation (`bench/reference/`)
- [ ] Runner for the three setups and five measures (`bench/run.py`)
- [ ] User study with about 20 batchmates
- [ ] Report

## If time allows

Regime planner, tax-notice explainer (143(1) intimations), capital gains and ITR-2, and testing whether an LLM can write the rules itself (checked by the solver).
