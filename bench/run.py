"""Run the three setups on TaxIQ-Bench and score them. Milestone 4 (owner: Priyanshu)."""

from __future__ import annotations

SETUPS = ("llm_alone", "llm_with_code", "llm_with_taxiq")
MEASURES = ("exact_tax", "right_form", "mistakes_caught", "consistency", "right_section")


def main() -> None:  # pragma: no cover
    raise SystemExit("Not built yet: see bench/README.md for the plan.")


if __name__ == "__main__":
    main()
