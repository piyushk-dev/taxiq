# TaxIQ

Money forecasts for Indian families. Live site: https://taxiq-money.vercel.app

Paste a bank statement. TaxIQ forecasts next month's spending by category, with a range and the reasons. From a year of statement it finds the costs that come once a year, such as school fees, insurance premiums and Diwali, and says how much to set aside each month. Then it says how much is safe to save, even if next month is costly, and shows what that saving can grow to, with a bad case and a good case. It also warns before the balance runs short before payday, and checks whether a message is a scam. The models run in the browser, so the statement never leaves the device. TaxIQ sells nothing.

Mini project, Group 30, IIIT Lucknow. Supervisor: Dr. Sushil Kumar Tiwari.
Team: Aryam Agarwal, Hitarth Singh Rajput, Priyanshu Agarwal, Akshat Singh, Piyush Kumar.

## How it works

```mermaid
flowchart LR
  A[Bank statement, CSV] --> B[Sort payments<br/>naive Bayes]
  B --> C[Leave out one-offs<br/>isolation forest]
  C --> D[Monthly totals<br/>by category]
  D --> E[Next month, with a range<br/>gradient-boosted trees]
  D --> H[Costs coming up<br/>yearly payments and Diwali, from the statement]
  E --> F[Safe to save<br/>income less the top of the range and the set-aside]
  H --> F
  F --> G[What it can grow to<br/>2,000 futures from real Nifty 50 years]
```

## The models

| Model | What it predicts | How it works | Tested |
| --- | --- | --- | --- |
| Next month's spending | Each category next month, with a range | Gradient-boosted trees (scikit-learn, quantile loss) adjust the weighted average of your months for festival months, card bills, school fees and busy months. The range is conformally calibrated. Trained on 2,000 generated Indian households ([scripts/households.py](scripts/households.py)) | On 500 households held back: 16.7% error on spending without rent, EMIs and SIPs, against 26.7% for last month's pace and 23.0% for a weighted average; 82% of months inside the 8 in 10 range. Details in [docs/evaluation.md](docs/evaluation.md). Not yet tested on real statements |
| Investing forecast | What a SIP, goal or retirement fund can grow to | Replays real Nifty 50 years (2000 to 2024) in random order: 2,000 futures per answer | Back-tested on years it did not see: the real result fell inside its 8 in 10 range in 18 of 21 five-year runs and 13 of 16 ten-year runs |
| Payment categories | The category of each bank statement line | Naive Bayes on words and three-letter groups, trained on 3,804 descriptions from 317 Indian payees | 98.3% on known shops, 48.4% on shops held back |
| Cash flow | The balance day by day | 1,000 simulated months from real weeks of your statement | Worked cases in the tests |
| Scam messages | The chance a message is a scam | TaxIQ's own logistic regression plus the open-source all-MiniLM-L6-v2 model, averaged; trained on 206 Indian messages | 87.4% right in 5-fold tests (82.0% own model, 83.0% MiniLM) |

## Run it

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use .venv/bin/activate on macOS and Linux
pip install -e ".[dev]"
pytest
```

- Train the models and print every test result: `python scripts/train_models.py` (needs `onnxruntime tokenizers huggingface_hub numpy scikit-learn`).
- Compare the spending model with simpler methods, with an ablation and a stress test: `python scripts/evaluate_spending.py`. It writes [docs/evaluation.md](docs/evaluation.md).
- Compare saving plans on 500 generated families: `python scripts/simulate_saving.py`. Saving all that the average leaves ran short in 8.0 months of a year. Setting money aside, then saving what is safe, ran short in 0.3 months, but saved less.
- Test the spending forecast on real statements: `python scripts/check_statement.py private/statement.csv`. Keep real statements in `private/`, which git ignores.
- Run the web app: [web/README.md](web/README.md). Deploy it to Vercel: `python scripts/deploy.py`.
- MCP server for AI assistants: `taxiq-money-mcp`.

## What is where

| Path | What it holds |
| --- | --- |
| `src/taxiq_money/` | The engine: the forecasts, the models and every situation the app answers |
| `scripts/` | Generated households, training, evaluation, the real-statement check, build and deploy |
| `data/messages.tsv` | The scam and normal messages the scam model learns from |
| `web/` | The React app. Python runs inside the browser with Pyodide |
| `tests/money/` | Tests for the engine |
| `docs/` | [Product and research](docs/product.md), [market and defensibility](docs/market.md), [evaluation](docs/evaluation.md) |

## Earlier work: the tax engine

TaxIQ began as a rule engine for Indian income tax, with a Z3 solver and an MCP server. It stays in `src/taxiq`, with its own tests. See [docs/tax-engine.md](docs/tax-engine.md).

## Rules for contributors

Read [CONTRIBUTING.md](CONTRIBUTING.md). Never commit a real bank statement, PAN, AIS or Form 16.

## License

MIT
