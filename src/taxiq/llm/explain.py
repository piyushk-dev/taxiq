"""Explanations of a result.

`template_explanation` is deterministic and always safe: it is what we show if
the language model fails the number guard twice. `build_prompt` is what we send
to a language model; the model call itself is milestone 3 (owner: Piyush).
"""

from __future__ import annotations

import json

from taxiq.engine.evaluator import Result

SYSTEM = (
    "You explain Indian income tax results to first-time filers in plain, short sentences. "
    "Use ONLY numbers and section numbers that appear in the working you are given. "
    "Never calculate anything yourself. If something is not in the working, say you don't know."
)


def _rupees(x) -> str:
    n = int(round(x))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2) : i] for i in range(len(head), 0, -2)][::-1])
        s = f"{head},{tail}"
    return ("-" if n < 0 else "") + "₹" + s


def template_explanation(result: Result) -> str:
    act = "Income-tax Act, 2025" if result.act == "2025" else "Income-tax Act, 1961"
    lines = [f"Tax year {result.tax_year}, {result.regime} regime, under the {act}:"]
    for line in result.trace:
        if line.amount == 0 and line.key not in {"tax_after_rebate", "tax_payable"}:
            continue
        section = line.sections.get(result.act)
        cite = f" (section {section})" if section and section[0].isdigit() else ""
        lines.append(f"- {line.label}: {_rupees(line.amount)}{cite}")
    if result.refund > 0:
        lines.append(f"Refund due: {_rupees(result.refund)}.")
    elif result.refund < 0:
        lines.append(f"Tax still to pay: {_rupees(-result.refund)}.")
    return "\n".join(lines)


def build_prompt(result: Result, language: str = "English") -> list[dict]:
    working = json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
    user = f"Explain this result in {language}, in at most five sentences.\n\nWorking:\n{working}"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
