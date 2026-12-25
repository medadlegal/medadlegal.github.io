#!/usr/bin/env python3
"""Rasterise the favicon/app icons from assets/favicon.svg.

assets/favicon.svg is the single source of truth for the tab icon (the
simplified seal) and assets/seal-burgundy.svg for the square app icons. Nothing here redraws the mark by hand, so the icons can never
drift from the shipped one again.

The header/footer mark is separate: assets/seal-gold.svg (gold, transparent).

Usage:  python3 _cms/make_favicons.py
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "favicon.svg")
SRC_SEAL = os.path.join(ROOT, "assets", "seal-burgundy.svg")
OUT = os.path.join(ROOT, "assets", "logo")

BURGUNDY = (50, 25, 35, 255)

# file, pixel size, maskable (needs a safe zone: art inset to 80%)
TARGETS = [
    ("favicon-16.png", 16, False),
    ("favicon-32.png", 32, False),
    ("favicon-48.png", 48, False),
    ("apple-touch-icon-180.png", 180, False),
    ("app-icon-192.png", 192, False),
    ("app-icon-512.png", 512, False),
    ("app-icon-maskable-512.png", 512, True),
]


def raster(size, maskable, src=SRC):
    inner = int(round(size * 0.8)) if maskable else size
    tmp = tempfile.mktemp(suffix=".png")
    subprocess.run(
        ["magick", "-background", "none", "-density", "200", src,
         "-resize", "%dx%d" % (inner, inner), tmp],
        check=True,
    )
    art = Image.open(tmp).convert("RGBA")
    os.unlink(tmp)
    if not maskable:
        return art
    canvas = Image.new("RGBA", (size, size), BURGUNDY)
    canvas.paste(art, ((size - inner) // 2, (size - inner) // 2), art)
    return canvas


def main():
    if not os.path.exists(SRC):
        sys.exit("missing %s" % SRC)
    for name, size, maskable in TARGETS:
        path = os.path.join(OUT, name)
        raster(size, maskable, SRC_SEAL if size >= 180 else SRC).save(path, "PNG", optimize=True)
        print("wrote", os.path.relpath(path, ROOT))
    ico = os.path.join(OUT, "favicon.ico")
    raster(64, False, SRC).save(ico, sizes=[(16, 16), (32, 32), (48, 48)])
    print("wrote", os.path.relpath(ico, ROOT))


if __name__ == "__main__":
    main()
