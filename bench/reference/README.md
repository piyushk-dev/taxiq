# Reference implementation

A second, independent way to compute the correct tax for every benchmark case.

Rules for whoever writes it:

- Do not read `src/taxiq`. Work only from the Act, the Finance Act rates, and the department's own examples.
- Keep it as plain as possible: one function per tax year and regime, no shared code with the engine.
- Write `expected_tax` into each case in `bench/data/cases.jsonl`.
- When it disagrees with the engine, nobody "fixes" either side until the case is worked out by hand. The hand answer becomes a test in `tests/`.
