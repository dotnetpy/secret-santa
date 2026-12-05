"""The match image: the only place a person's Secret Santa match ever leaves the server.

An 800x500 PNG: pine-green background with snowflakes, the draw name as a header,
"Your Secret Santa is…" in the viewer's language, and the match's name large in gold.
Long names shrink to fit. Fonts are bundled (Vercel has no system fonts):
Mountains of Christmas (Apache 2.0) and Nunito (OFL).
"""

import io
import math
import random
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 800, 500
MARGIN = 48

PINE = (15, 59, 46)
PINE_DARK = (10, 42, 32)
GOLD = (232, 184, 74)
CREAM = (253, 246, 227)
SNOW = (253, 246, 227, 70)

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
DISPLAY_FONT = FONTS / "MountainsofChristmas-Bold.ttf"
TEXT_FONT = FONTS / "Nunito-Variable.ttf"

INTRO: dict[str, str] = {
    "it": "Il tuo amico segreto è…",
    "pt": "Você tirou…",
    "en": "You're buying for…",
}


@cache
def _font(path: Path, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(path, size)
    if weight is not None:
        font.set_variation_by_axes([weight])
    return font


def _fit(text: str, path: Path, max_size: int, min_size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    """The largest font size (down to min_size) at which text fits the width."""
    for size in range(max_size, min_size - 1, -2):
        font = _font(path, size, weight)
        if font.getlength(text) <= WIDTH - 2 * MARGIN:
            return font
    return _font(path, min_size, weight)


def _ellipsize(text: str, font: ImageFont.FreeTypeFont) -> str:
    if font.getlength(text) <= WIDTH - 2 * MARGIN:
        return text
    while text and font.getlength(text + "…") > WIDTH - 2 * MARGIN:
        text = text[:-1]
    return text.rstrip() + "…"


def _background() -> Image.Image:
    image = Image.new("RGBA", (WIDTH, HEIGHT), PINE)
    draw = ImageDraw.Draw(image)
    # Soft vertical gradient towards the bottom.
    for y in range(HEIGHT):
        t = y / HEIGHT
        color = tuple(round(a + (b - a) * t) for a, b in zip(PINE, PINE_DARK, strict=True))
        draw.line([(0, y), (WIDTH, y)], fill=color)

    snow = Image.new("RGBA", (WIDTH, HEIGHT))
    flakes = ImageDraw.Draw(snow)
    rng = random.Random(25)  # Same snow every time: decoration, not secrets.
    for _ in range(70):
        x, y, r = rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), rng.uniform(1.5, 4)
        flakes.ellipse([x - r, y - r, x + r, y + r], fill=SNOW)
    for _ in range(6):
        _snowflake(flakes, rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), rng.uniform(14, 26))
    return Image.alpha_composite(image, snow)


def _snowflake(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float) -> None:
    for i in range(6):
        a = math.pi / 3 * i
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        draw.line([(cx, cy), (x, y)], fill=SNOW, width=2)
        for side in (-1, 1):
            b = a + side * math.pi / 5
            mx, my = cx + r * 0.6 * math.cos(a), cy + r * 0.6 * math.sin(a)
            draw.line([(mx, my), (mx + r * 0.3 * math.cos(b), my + r * 0.3 * math.sin(b))], fill=SNOW, width=2)


def _split_in_two(text: str) -> tuple[str, str] | None:
    """Split at the space closest to the middle, or None for a single word."""
    spaces = [i for i, c in enumerate(text) if c == " "]
    if not spaces:
        return None
    cut = min(spaces, key=lambda i: abs(i - len(text) / 2))
    return text[:cut], text[cut + 1 :]


def _draw_name(draw: ImageDraw.ImageDraw, name: str, center: float) -> None:
    """The match's name, large and gold: one line if it fits at a readable size, else two."""
    lines = [name]
    font = _fit(name, DISPLAY_FONT, max_size=120, min_size=72)
    halves = _split_in_two(name)
    if font.getlength(name) > WIDTH - 2 * MARGIN and halves:
        lines = list(halves)
        font = _fit(max(lines, key=len), DISPLAY_FONT, max_size=72, min_size=44)
    line_height = font.size * 1.05
    top = 320 - line_height * (len(lines) - 1) / 2
    for i, line in enumerate(lines):
        text = _ellipsize(line, font)
        y = top + i * line_height
        draw.text((center + 3, y + 3), text, font=font, fill=PINE_DARK, anchor="mm")  # Shadow.
        draw.text((center, y), text, font=font, fill=GOLD, anchor="mm")


def _star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float) -> None:
    points = [
        (
            cx + (r if i % 2 == 0 else r * 0.42) * math.sin(math.pi / 5 * i),
            cy - (r if i % 2 == 0 else r * 0.42) * math.cos(math.pi / 5 * i),
        )
        for i in range(10)
    ]
    draw.polygon(points, fill=GOLD)


def render_match_image(draw_name: str, match_name: str, lang: str) -> bytes:
    """PNG bytes showing the draw name and who the viewer is buying for."""
    image = _background()
    draw = ImageDraw.Draw(image)
    center = WIDTH / 2

    header_font = _font(TEXT_FONT, 30, weight=700)
    draw.text((center, 70), _ellipsize(draw_name, header_font), font=header_font, fill=CREAM, anchor="mm")
    draw.line([(center - 60, 110), (center + 60, 110)], fill=GOLD, width=3)

    intro_font = _font(DISPLAY_FONT, 52)
    draw.text((center, 190), INTRO.get(lang, INTRO["it"]), font=intro_font, fill=CREAM, anchor="mm")

    _draw_name(draw, match_name, center)

    for dx, r in ((-50, 9), (0, 14), (50, 9)):
        _star(draw, center + dx, 440, r)

    out = io.BytesIO()
    image.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()
