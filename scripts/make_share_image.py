"""Draw the link preview (web/public/og.png, 1200 x 630) that WhatsApp, Reddit and X show.

    pip install pillow
    python scripts/make_share_image.py [path/to/bold.ttf] [path/to/regular.ttf]
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BOLD = sys.argv[1] if len(sys.argv) > 1 else "C:/Windows/Fonts/segoeuib.ttf"
REGULAR = sys.argv[2] if len(sys.argv) > 2 else "C:/Windows/Fonts/segoeui.ttf"
INK, MUTED, BRAND, BG, LINE = "#141b2d", "#5f6b80", "#1c4fa8", "#f4f6f9", "#e1e6ee"


def main() -> None:
    img = Image.new("RGB", (1200, 630), BG)
    d = ImageDraw.Draw(img)
    font = lambda size, bold=False: ImageFont.truetype(BOLD if bold else REGULAR, size)

    d.rounded_rectangle((80, 80, 140, 140), 16, fill=BRAND)
    w = 5
    d.line((98, 98, 122, 98), fill="white", width=w)
    d.line((98, 108, 122, 108), fill="white", width=w)
    d.arc((89, 98, 116, 125), -90, 90, fill="white", width=w)
    d.line((98, 125, 103, 125), fill="white", width=w)
    d.line((101, 125, 118, 139), fill="white", width=w)
    d.text((160, 86), "TaxIQ", font=font(52, True), fill=INK)

    d.text((80, 200), "What's going on with", font=font(72, True), fill=INK)
    d.text((80, 285), "your money?", font=font(72, True), fill=INK)
    d.text((80, 400), "Hospital bills, loans, scams, policies and savings.", font=font(34), fill=MUTED)
    d.text((80, 448), "The answer, how it was worked out, and what to do next.", font=font(34), fill=MUTED)

    d.rounded_rectangle((80, 528, 1120, 530), 1, fill=LINE)
    d.text((80, 548), "Free. Works on your phone. Your numbers never leave it.", font=font(28, True), fill=BRAND)
    out = ROOT / "web" / "public" / "og.png"
    img.save(out, optimize=True)
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
