"""Generate synthetic TaxIQ-Bench cases.

Each case is a made-up taxpayer: the documents the department would hold
(AIS, Form 26AS), a draft return with known mistakes planted in it, and the
labels of those mistakes. The correct tax is deliberately NOT computed here:
it comes from bench/reference, an implementation written separately from the
engine, so the benchmark never grades TaxIQ with TaxIQ's own answers.

    python -m bench.generator --n 200 --seed 7 --out bench/data/cases.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

MIX = {  # profile kind -> number of cases out of 200
    "salaried_fresher": 60,
    "intern_194j": 50,
    "freelancer_44ada": 40,
    "near_threshold": 30,
    "out_of_scope": 20,
}

EMPLOYERS = ["Acme Labs Pvt Ltd", "Northwind Software Ltd", "Bluefin Analytics Pvt Ltd", "Kestrel Systems Ltd"]
BANKS = ["STATE BANK OF INDIA", "HDFC BANK", "ICICI BANK", "PUNJAB NATIONAL BANK"]
BANK_SHORT = {"STATE BANK OF INDIA": "SBI", "HDFC BANK": "HDFC", "ICICI BANK": "ICICI", "PUNJAB NATIONAL BANK": "PNB"}


def _round(x: float, to: int = 10) -> int:
    return int(round(x / to) * to)


def sample_documents(kind: str, rng: random.Random) -> dict:
    bank = rng.choice(BANKS)
    ais, tds = [], []

    def salary(amount):
        employer = rng.choice(EMPLOYERS)
        tax_cut = _round(max(0, (amount - 12_75_000) * 0.12))
        ais.append({"category": "salary", "source": employer, "amount": amount, "tds": tax_cut, "tds_section": "192"})
        tds.append({"deductor": employer, "section": "192", "amount_paid": amount, "tds": tax_cut})

    def fees(amount):
        payer = rng.choice(EMPLOYERS)
        ais.append({"category": "professional_fees", "source": payer, "amount": amount, "tds": amount // 10, "tds_section": "194J"})
        tds.append({"deductor": payer, "section": "194J", "amount_paid": amount, "tds": amount // 10})

    if kind == "salaried_fresher":
        salary(_round(rng.uniform(4_00_000, 20_00_000), 1000))
    elif kind == "intern_194j":
        fees(_round(rng.uniform(60_000, 4_00_000), 1000))
    elif kind == "freelancer_44ada":
        fees(_round(rng.uniform(4_00_000, 30_00_000), 1000))
    elif kind == "near_threshold":
        salary(_round(rng.uniform(12_50_000, 13_60_000), 10))
    elif kind == "out_of_scope":
        salary(_round(rng.uniform(5_00_000, 15_00_000), 1000))
        ais.append({"category": "capital_gains", "source": "Broker", "amount": _round(rng.uniform(10_000, 3_00_000)), "tds": 0, "tds_section": None})

    if rng.random() < 0.7:
        ais.append({"category": "deposit_interest", "source": bank, "amount": _round(rng.uniform(2_000, 60_000), 1), "tds": 0, "tds_section": None})
    ais.append({"category": "savings_interest", "source": bank, "amount": _round(rng.uniform(300, 9_000), 1), "tds": 0, "tds_section": None})
    return {"ais": ais, "form26as": tds, "bank": bank}


def honest_draft(docs: dict) -> dict:
    has_fees = any(e["category"] == "professional_fees" for e in docs["ais"])
    items = [
        {"category": e["category"], "source": e["source"], "amount": e["amount"], "document": "AIS"}
        for e in docs["ais"]
        if e["category"] != "capital_gains"
    ]
    return {"form": "ITR-4" if has_fees else "ITR-1", "tds_claimed": sum(t["tds"] for t in docs["form26as"]), "items": items}


def plant_mistakes(docs: dict, draft: dict, rng: random.Random) -> list[str]:
    """Plant 0 to 2 known mistakes in the draft and return their labels."""
    planted = []
    options = ["income_left_out", "counted_twice", "tds_claimable", "right_form"]
    for mistake in rng.sample(options, k=rng.choice([0, 1, 1, 2])):
        if mistake == "income_left_out":
            interest = [i for i in draft["items"] if i["category"] == "deposit_interest"]
            if not interest:
                continue
            draft["items"].remove(interest[0])
        elif mistake == "counted_twice":
            savings = next(i for i in draft["items"] if i["category"] == "savings_interest")
            short = BANK_SHORT[docs["bank"]]
            draft["items"].append({**savings, "source": f"{short} Savings A/c", "document": "bank certificate"})
        elif mistake == "tds_claimable":
            draft["tds_claimed"] += _round(rng.uniform(1_000, 10_000))
        elif mistake == "right_form":
            if draft["form"] != "ITR-4":
                continue
            draft["form"] = "ITR-1"
        planted.append(mistake)
    return planted


def generate(n: int = 200, seed: int = 7, tax_year: str = "2025-26") -> list[dict]:
    rng = random.Random(seed)
    kinds = [k for k, count in MIX.items() for _ in range(count)]
    kinds = (kinds * (n // len(kinds) + 1))[:n]
    cases = []
    for i, kind in enumerate(kinds):
        docs = sample_documents(kind, rng)
        draft = honest_draft(docs)
        planted = plant_mistakes(docs, draft, rng)
        cases.append(
            {
                "id": f"case-{i:04d}",
                "kind": kind,
                "schema": "taxiq-docs/v0",
                "tax_year": tax_year,
                "ais": docs["ais"],
                "form26as": docs["form26as"],
                "form16": None,
                "draft": draft,
                "planted_mistakes": planted,
                "expected_tax": None,  # filled by bench/reference, never by the engine
            }
        )
    return cases


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="bench/data/cases.jsonl")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for case in generate(a.n, a.seed):
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
    print(f"Wrote {a.n} cases to {out}")


if __name__ == "__main__":
    main()
