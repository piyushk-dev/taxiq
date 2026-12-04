"""Draw the link preview (web/public/og.png, 1200 x 630) that WhatsApp, Reddit and X show.

Uses the site's own font, Anek Latin, from web/node_modules (run `npm ci` in web first).

    pip install pillow
    python scripts/make_share_image.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "web" / "node_modules" / "@fontsource-variable" / "anek-latin" / "files" / "anek-latin-latin-wght-normal.woff2"
# The colours in web/src/styles.css.
INK, MUTED, PEACOCK, PEACOCK_50, MARIGOLD, NIGHT, LINE = "#13282b", "#5a6f71", "#0b6b70", "#e3f1f0", "#f4a51c", "#062a2e", "#dbe5e4"


def font(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT), size)
    f.set_variation_by_axes([weight])
    return f


def logo(d: ImageDraw.ImageDraw, x: int, y: int, s: float) -> None:
    """The header logo (web/src/components/Icon.tsx): a rupee sign and a marigold dot, on a 32-unit grid."""
    p = lambda a, b: (x + a * s, y + b * s)  # noqa: E731
    w = round(2.6 * s)
    d.rounded_rectangle((*p(0, 0), *p(32, 32)), round(9 * s), fill=PEACOCK)
    d.line((*p(10, 9), *p(22, 9)), fill="white", width=w)
    d.line((*p(10, 14), *p(22, 14)), fill="white", width=w)
    d.arc((*p(10, 9), *p(19, 18)), -90, 90, fill="white", width=w)
    d.line((*p(10, 9), *p(14.5, 9)), fill="white", width=w)
    d.line((*p(10, 18), *p(14.5, 18)), fill="white", width=w)
    d.line((*p(10, 18), *p(18.5, 25)), fill="white", width=w)
    d.ellipse((*p(22, 21.5), *p(28, 27.5)), fill=MARIGOLD)


def chart(d: ImageDraw.ImageDraw) -> None:
    """Three months spent and next month's forecast with its likely range."""
    base, left, width, gap, scale = 430, 790, 62, 30, 2.6
    months = [("Sep", 74), ("Oct", 96), ("Nov", 81)]
    small = font(24, 500)
    for i, (name, v) in enumerate(months):
        x = left + i * (width + gap)
        d.rounded_rectangle((x, base - v * scale, x + width, base), 8, fill=PEACOCK_50)
        d.text((x + width / 2, base + 14), name, font=small, fill=MUTED, anchor="mt")
    x = left + 3 * (width + gap)
    mid, low, high = 85, 62, 104
    d.rounded_rectangle((x, base - mid * scale, x + width, base), 8, fill=PEACOCK)
    cx = x + width / 2
    d.line((cx, base - high * scale, cx, base - low * scale), fill=MARIGOLD, width=5)
    for v in (low, high):
        d.line((cx - 16, base - v * scale, cx + 16, base - v * scale), fill=MARIGOLD, width=5)
    d.text((cx, base + 14), "Dec", font=font(24, 700), fill=INK, anchor="mt")
    d.line((left - 10, base, x + width + 10, base), fill=LINE, width=2)


def main() -> None:
    img = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(img)

    logo(d, 80, 64, 1.9)
    d.text((158, 92), "TaxIQ", font=font(50, 700), fill=INK, anchor="lm")

    head = font(74, 800)
    for i, line in enumerate(["Forecast your", "spending, savings", "and investments"]):
        d.text((80, 160 + i * 78), line, font=head, fill=INK)
    body = font(30, 500)
    d.text((80, 412), "Next month's spending from your bank statement,", font=body, fill=MUTED)
    d.text((80, 450), "with a range and the reasons.", font=body, fill=MUTED)

    chart(d)

    d.rectangle((0, 540, 1200, 630), fill=NIGHT)
    d.text((80, 585), "Free, with no sign-up. Your statement stays in your browser.", font=font(30, 600), fill="white", anchor="lm")

    out = ROOT / "web" / "public" / "og.png"
    img.save(out, optimize=True)
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
