# Web app (milestone 3, owner: Priyanshu)

The screen a first-time filer uses. Plan:

1. **Upload**: AIS (JSON) and Form 26AS from the e-filing portal, Form 16 from the employer.
2. **Confirm**: every extracted number is shown; the user fixes anything misread.
3. **Questions**: only the ones that can change the answer (`solver.can_change_answer`).
4. **Report**: things to fix before filing (findings from `checks.prefiling`), the right ITR form, tax under both regimes, refund or tax due.
5. **Working**: every number with its section in both Acts, in English or Hindi.

Privacy: the evaluator is pure Python, so the plan is to run it in the browser with Pyodide and keep documents on the device. Only masked facts (no PAN, no names) ever go to a language model.

Stack to decide in week 1: a static Vite + React app calling the engine through Pyodide, or a thin FastAPI backend for the first version.
