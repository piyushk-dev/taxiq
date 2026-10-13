# Contributing

## Workflow

1. Branch from `main`: `feature/<area>-<short-name>`, e.g. `feature/checks-form16-match`.
2. Open a pull request. CI runs `pytest`; it must pass before merging.
3. One teammate reviews every pull request.

## Rules

- **Tests first for tax rules.** Any change under `src/taxiq/rules/` comes with a test in `tests/test_evaluator.py` whose answer was worked out by hand, with the working in a comment if it isn't obvious.
- **Use AI tools, but check them.** AI is good at writing code and bad at tax law; that is the point of this project. Generated rules count as unverified until a hand-worked case and the solver's checks pass.
- **Never use Python `if` on a taxpayer's value inside `rules/compute.py`.** Use `B.ite`, `B.min`, `B.max`, otherwise the solver can't follow the rule.
- **New Budget, new pack.** Never edit an old year's numbers; add a pack in `rules/packs.py`.
- **Cite both Acts.** Every rule id in `rules/citations.py` has a 1961 and a 2025 section, or `None` with a note in `docs/rules-sources.md`.
- **No real data in git.** No real PAN, AIS, Form 16 or bank statement. Synthetic data only; keep anything real in `private/` (ignored).

## Running things

```bash
pytest                                   # everything
pytest tests/test_solver.py -q           # just the solver
python -m bench.generator --n 200        # benchmark cases into bench/data/
taxiq-mcp                                # MCP server over stdio
```
