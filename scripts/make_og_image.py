"""Render frontend/public/og.png, the image shown when the site link is shared (WhatsApp, Telegram…).

Usage:
    uv run python scripts/make_og_image.py
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app.services.match_image import (
    CREAM,
    DISPLAY_FONT,
    GOLD,
    PINE,
    PINE_DARK,
    TEXT_FONT,
    _font,
    _snowflake,
    _star,
)

WIDTH, HEIGHT = 1200, 630
OUT = Path(__file__).resolve().parent.parent / "frontend" / "public" / "og.png"


def gift(draw: ImageDraw.ImageDraw, cx: float, top: float) -> None:
    red, red_light = (192, 57, 43), (214, 72, 56)
    draw.rounded_rectangle([cx - 95, top + 60, cx + 95, top + 190], radius=10, fill=red)
    draw.rounded_rectangle([cx - 110, top + 30, cx + 110, top + 72], radius=10, fill=red_light)
    draw.rectangle([cx - 14, top + 30, cx + 14, top + 190], fill=GOLD)
    for side in (-1, 1):
        x = cx + side * 34
        draw.ellipse([x - 32, top - 8, x + 32, top + 34], outline=GOLD, width=12)


def main() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), PINE)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line(
            [(0, y), (WIDTH, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(PINE, PINE_DARK, strict=True))
        )
    snow = Image.new("RGBA", (WIDTH, HEIGHT))
    flakes = ImageDraw.Draw(snow)
    for i in range(14):
        _snowflake(flakes, (i * 397) % WIDTH, (i * 211) % HEIGHT, 16 + (i * 7) % 14)
    for i in range(110):
        x, y, r = (i * 173) % WIDTH, (i * 97) % HEIGHT, 1.5 + (i % 4)
        flakes.ellipse([x - r, y - r, x + r, y + r], fill=(253, 246, 227, 70))
    image = Image.alpha_composite(image.convert("RGBA"), snow)
    draw = ImageDraw.Draw(image)

    gift(draw, 300, 200)
    text_x = 470
    draw.text((text_x, 230), "Amico Segreto", font=_font(DISPLAY_FONT, 110), fill=GOLD, anchor="lm")
    draw.text(
        (text_x + 4, 330),
        "Scopri a chi devi fare il regalo…",
        font=_font(TEXT_FONT, 38, weight=600),
        fill=CREAM,
        anchor="lm",
    )
    draw.text((text_x + 4, 382), "…e acqua in bocca!", font=_font(TEXT_FONT, 38, weight=600), fill=CREAM, anchor="lm")
    for dx, r in ((0, 12), (45, 18), (90, 12)):
        _star(draw, text_x + 20 + dx, 470, r)

    image.convert("RGB").save(OUT, optimize=True)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
