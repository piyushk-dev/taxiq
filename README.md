# TaxIQ

## The product we build now

Live site: https://taxiq-money.vercel.app

TaxIQ forecasts money for Indian families. Its models predict next month's spending and the bank balance before payday, what a SIP can grow to and the chance of reaching a goal, and whether a message is a scam. It also checks hospital bills, loans, policies being sold and scam calls. Every answer shows how sure it is, the working, and what to do next. It sells nothing.

| Model | What it predicts | How it works | Tested |
| --- | --- | --- | --- |
| Investing forecast | What a SIP, goal or retirement fund can grow to | Replays real Nifty 50 years (2000 to 2024) in random order: 2,000 futures per answer | Back-tested on years it did not see: the real result fell inside its 8 in 10 range in 18 of 21 five-year runs and 13 of 16 ten-year runs |
| Payment categories | The category of each bank statement line | Naive Bayes on words and three-letter groups, trained on 3,800 descriptions from 317 Indian payees | 98.3% on known shops, 48% on shops held back |
| Next month's spending | Each category next month, with a range | Gradient-boosted trees (scikit-learn, quantile loss) that adjust the weighted average for festival months, card bills, school fees and busy months; the range is conformally calibrated. Trained on 2,000 generated Indian households ([scripts/households.py](scripts/households.py)) | On 500 households held back: 16.7% error on the total against 23% for a plain average; 82% of months inside the 8 in 10 range. Not yet tested on real statements |
| Cash flow | The balance day by day | 1,000 simulated months from real weeks of your statement; an isolation forest for one-off payments | Worked cases in the tests |
| Scam messages | The chance a message is a scam | TaxIQ's own logistic regression plus the open-source all-MiniLM-L6-v2 model, averaged; trained on 206 Indian messages | 87% right in 5-fold tests (82% own model, 83% MiniLM) |

- Train the models: `python scripts/train_models.py` (needs `onnxruntime tokenizers huggingface_hub numpy scikit-learn`). It prints every test result.
- Product, research and where we stand: [docs/product.md](docs/product.md)
- Run the app (React): [web/README.md](web/README.md)
- Deploy the site to Vercel: `python scripts/deploy.py`
- Engine: `src/taxiq_money`, tests in `tests/money`, MCP server `taxiq-money-mcp`

The tax engine below was the first rule engine we built. It stays in the repo.


**Check your income tax return before the department does.**

TaxIQ is Indian income tax written as code you can check. It reads a first-time filer's documents (AIS, Form 26AS, Form 16), finds what they missed, picks the right ITR form, and shows the law behind every number, under both the Income-tax Act, 1961 and the new Income-tax Act, 2025. The same rules also run in a solver that answers questions about every taxpayer at once, and an MCP server lets any AI assistant use TaxIQ instead of guessing.

Mini project, Group 30, IIIT Lucknow. Supervisor: Dr. Sushil Kumar Tiwari.

> TaxIQ is a student research project, not tax advice. It never logs in to the e-filing portal or files for anyone.

## Try it

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use .venv/bin/activate on macOS and Linux
pip install -e ".[dev]"
pytest
```

```bash
python -m taxiq --salary 1285000
```

```
Tax year 2026-27, new regime, under the Income-tax Act, 2025:
- Standard deduction: ₹75,000 (section 19)
- Income from salary: ₹12,10,000
- Gross total income: ₹12,10,000
- Total income, rounded to ₹10: ₹12,10,000
- Tax at slab rates: ₹61,500 (section 202)
- Tax after rebate and marginal relief: ₹10,000 (section 156)
- Health and education cess, 4%: ₹400
- Tax payable, rounded to ₹10: ₹10,400
Tax still to pay: ₹10,400.
```

Ask the solver about every taxpayer at once:

```python
from taxiq.solver import queries as q

q.find_raise_that_lowers_take_home()   # a salary pair where earning more leaves you with less
q.take_home_dip(12_75_000)             # the whole band of salaries that take home less than ₹12,75,000
q.prove_tax_never_negative()           # a proof over every salary up to ₹50 lakh
```

Run the MCP server for an AI assistant: `taxiq-mcp`.

## How it works

Each rule is written once, against a tiny arithmetic interface (`src/taxiq/rules/backend.py`), and runs two ways:

- **Evaluator**: exact fractions for one taxpayer, recording every step with its section in both Acts.
- **Solver (Z3)**: the same code builds equations, so we can prove properties, find flaws in the law, and decide which questions actually matter.

The language model never computes. It asks questions and explains, and the **number guard** rejects any explanation containing a number that isn't in the engine's working. More in [docs/architecture.md](docs/architecture.md).

## What's here

| Path | What it is | Owner |
| --- | --- | --- |
| `src/taxiq/rules/` | Rule packs per tax year, citations for both Acts, the shared computation | Hitarth |
| `src/taxiq/engine/` | Evaluator: one taxpayer's tax with the working | Hitarth |
| `src/taxiq/solver/` | Z3 queries: flaws, proofs, which questions matter | Akshat |
| `src/taxiq/ingest/`, `src/taxiq/checks/` | Document import, matching, pre-filing checks, ITR form choice | Aryam |
| `src/taxiq/llm/`, `src/taxiq/mcp_server/` | Explanations, number guard, MCP server | Piyush |
| `web/`, `bench/` | Web app, TaxIQ-Bench, user study | Priyanshu |
| `tests/` | Test cases worked out by hand. Every rule change keeps them green | Everyone |

## Status

Milestone 1 is under way. Working now:
- Tax under both regimes, for tax years 2025-26 and 2026-27.
- The step-by-step working with sections from both Acts.
- Solver queries.
- Pre-filing checks on the Riya example.
- ITR-1 and ITR-4 choice.
- The number guard.
- MCP tools.
- The benchmark case generator.

Next steps are in [docs/roadmap.md](docs/roadmap.md).

Scope: resident individuals under 60 with salary, stipends, interest and presumptive professional income (44ADA). Capital gains, surcharge, senior citizens and non-residents are flagged as out of scope, never guessed.

## Rules for contributors

Read [CONTRIBUTING.md](CONTRIBUTING.md). The short version:
- No rule change merges without a test case worked out by hand.
- Never commit a real PAN, AIS or Form 16.

## License

MIT
