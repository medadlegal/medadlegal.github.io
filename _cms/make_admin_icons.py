#!/usr/bin/env python3
"""Generate the /admin PWA icons from the MEDAD logo geometry.

The logo lives in assets/logo.svg (200x200): a burgundy rounded square with the
gold bars and the cream "م" mark. This script redraws the same shapes with PIL
at 4x and downsamples, so the icons are crisp and match the brand exactly.

Usage:  python3 _cms/make_admin_icons.py
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "admin")

BURGUNDY = (50, 25, 35, 255)
GOLD = (177, 138, 85, 255)
CREAM = (237, 229, 217, 255)

# shapes from assets/logo.svg, in the 200x200 viewBox
BARS = [
    [(108, 40), (130, 40), (130, 150), (108, 150)],
    [(152, 40), (174, 40), (174, 150), (152, 150)],
]
MEEM = [(30, 150), (30, 40), (52, 40), (74, 78), (96, 40), (118, 40),
        (118, 150), (96, 150), (96, 86), (80, 112), (68, 112), (52, 86), (52, 150)]
CROSS = (108, 90, 174, 110)
GLYPH_SHIFT = (-2, 5)


def draw(size, art_scale=1.0, rounded=True, ss=4):
    """Render one icon at `size` px, art scaled to art_scale of the canvas."""
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if rounded:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=int(big * 36 / 200), fill=BURGUNDY)
    else:
        d.rectangle([0, 0, big, big], fill=BURGUNDY)

    unit = big / 200.0 * art_scale
    off = (big - 200 * unit) / 2.0
    sx, sy = GLYPH_SHIFT

    def pt(p):
        return (off + (p[0] + sx) * unit, off + (p[1] + sy) * unit)

    for poly in BARS:
        d.polygon([pt(p) for p in poly], fill=GOLD)

    stroke = max(1, int(5 * unit))
    d.polygon([pt(p) for p in MEEM], fill=CREAM, outline=BURGUNDY, width=stroke)

    x0, y0, x1, y1 = CROSS
    d.rectangle([pt((x0, y0)), pt((x1, y1))], fill=GOLD, outline=BURGUNDY, width=stroke)

    return img.resize((size, size), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    jobs = [
        ("icon-192.png", 192, 1.0, True),
        ("icon-512.png", 512, 1.0, True),
        ("icon-maskable-512.png", 512, 0.78, False),
    ]
    for name, size, scale, rounded in jobs:
        img = draw(size, art_scale=scale, rounded=rounded)
        path = os.path.join(OUT, name)
        img.save(path, "PNG", optimize=True)
        print("wrote %s (%dx%d)" % (path, size, size))


if __name__ == "__main__":
    main()
