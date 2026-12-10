"""Pack the Python engine for the browser.

    python scripts/build_engine.py      (or: npm run engine, from web/)

Writes web/public/engine/taxiq_money.zip (the engine, run in the browser with
Pyodide) and web/public/engine/example.json (the answer the home page shows,
worked out by the same engine, and how each model was tested).
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "taxiq_money"
OUT = ROOT / "web" / "public" / "engine"
SKIP = {"mcp_server.py"}  # the browser does not need the MCP server


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in [*SRC.glob("*.py"), *SRC.glob("*.json")] if p.name not in SKIP)
    with zipfile.ZipFile(OUT / "taxiq_money.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, f"taxiq_money/{p.name}")
    sys.path.insert(0, str(ROOT / "src"))
    from taxiq_money.api import call, model_cards

    tool, args = "spending", {"statement": (ROOT / "web" / "src" / "sample-statement.csv").read_text(encoding="utf-8")}
    (OUT / "example.json").write_text(json.dumps({"tool": tool, "args": args, "answer": call(tool, args), "models": model_cards()}, ensure_ascii=False), encoding="utf-8")
    print(f"Packed {len(files)} files and the home-page example into {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
