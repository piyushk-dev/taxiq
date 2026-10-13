"""Read Form 16 PDFs.

Plan: Part A (the TDS summary) has a standard layout, so plain PDF text
extraction is enough. Part B (salary break-up) differs by employer, so we try
rules first and fall back to a language model, always showing the extracted
numbers to the user to confirm. The tax arithmetic itself is a check: Part B's
totals must add up, which catches most extraction mistakes.
"""

from __future__ import annotations

from taxiq.checks.documents import Form16


def parse_form16_pdf(path) -> Form16:  # pragma: no cover - milestone 2
    raise NotImplementedError("Form 16 parsing is milestone 2 (owner: Aryam).")
