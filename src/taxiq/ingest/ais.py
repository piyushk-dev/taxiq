"""Load AIS and Form 26AS data.

For now this reads TaxIQ's own normalised JSON (schema "taxiq-docs/v0", see
examples/riya.json). The e-filing portal's real AIS JSON uses a different,
richer layout; `from_portal_json` will map it once we have a sample with all
personal details removed. Never commit a real AIS file: use the private/ folder.
"""

from __future__ import annotations

import json
from pathlib import Path

from taxiq.checks.documents import CATEGORIES, AisEntry, DeclaredItem, DraftReturn, Form16, TdsEntry

SCHEMA = "taxiq-docs/v0"


def _read(source) -> dict:
    if isinstance(source, dict):
        return source
    return json.loads(Path(source).read_text(encoding="utf-8"))


def load_documents(source) -> dict:
    """Read a taxiq-docs/v0 file into AIS entries, 26AS entries, Form 16 and a draft return."""
    data = _read(source)
    if data.get("schema") != SCHEMA:
        raise ValueError(f"Expected schema {SCHEMA!r}, got {data.get('schema')!r}")

    ais = []
    for e in data.get("ais", []):
        if e["category"] not in CATEGORIES:
            raise ValueError(f"Unknown AIS category {e['category']!r}")
        ais.append(AisEntry(e["category"], e["source"], int(e["amount"]), int(e.get("tds", 0)), e.get("tds_section")))

    tds = [TdsEntry(t["deductor"], t["section"], int(t["amount_paid"]), int(t["tds"])) for t in data.get("form26as", [])]

    f16 = data.get("form16")
    form16 = Form16(f16["employer"], int(f16["gross_salary"]), int(f16["tds"])) if f16 else None

    draft = None
    if "draft" in data:
        dr = data["draft"]
        items = [DeclaredItem(i["category"], i["source"], int(i["amount"]), i.get("document", "self")) for i in dr.get("items", [])]
        draft = DraftReturn(dr["form"], items, int(dr.get("tds_claimed", 0)))

    return {"tax_year": data.get("tax_year"), "ais": ais, "form26as": tds, "form16": form16, "draft": draft}


def from_portal_json(source) -> list[AisEntry]:  # pragma: no cover - waiting on a scrubbed sample
    raise NotImplementedError("Map the portal's AIS JSON here once we have a sample with personal data removed.")
