# TaxIQ-Bench

200 synthetic Indian taxpayers with known answers and planted mistakes. It measures three setups on the same cases:

1. An LLM alone, given the documents as text.
2. An LLM that can write and run Python.
3. An LLM that calls TaxIQ over MCP.

| Measure | How we score it |
| --- | --- |
| Exact tax | Final tax equals the known answer, to the rupee |
| Right form | Picks the correct ITR form |
| Mistakes caught | Share of planted mistakes it flags |
| Same answer every time | Each case runs 10 times; all 10 must agree (on a 100-case subset, to keep API costs down) |
| Right section | Cites the Act that applies to that tax year |

## Where the answers come from

Never from the engine. Each case's `expected_tax` comes from `bench/reference/`, an implementation written by a teammate who does not read `src/taxiq`. Fifty cases are also checked by hand and on the Income Tax Department's online calculator. Any disagreement is settled by hand and becomes a regression test.

## Files

- `generator.py` makes the cases: `python -m bench.generator --n 200 --seed 7`
- `reference/` is the independent implementation (to do)
- `run.py` will run the three setups and score them (to do, milestone 4)

All data is synthetic. No real PAN or financial data is ever used.
