"""Build the site and put it on Vercel: project "taxiq", https://taxiq-money.vercel.app

The site is static. The engine, the models and the pages are built here and uploaded as
files, so Vercel runs no build and needs no Python. Before the first deploy:

    npx vercel login
    python scripts/train_models.py    # copies the open-source scam model into web/public/models

Then:

    python scripts/deploy.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
PROJECT = "taxiq"


def run(*cmd: str) -> None:
    subprocess.run(cmd, cwd=WEB, check=True, shell=sys.platform == "win32")


def main() -> None:
    if not (WEB / "public" / "models" / "Xenova").exists():
        print("The open-source scam model is not in web/public/models. The site will load it from Hugging Face.")
    run("npm", "run", "engine")
    run("npm", "run", "build")
    shutil.copyfile(WEB / "vercel.json", WEB / "dist" / "vercel.json")  # cache and security headers
    run("npx", "--yes", "vercel@latest", "deploy", "dist", "--prod", "--yes", "--project", PROJECT)


if __name__ == "__main__":
    main()
