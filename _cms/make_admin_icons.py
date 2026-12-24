#!/usr/bin/env python3
"""Generate the /admin PWA icons from assets/logo.svg.

assets/logo.svg is the single source of truth: whatever mark is in it (the MH
monogram today) is what the admin icons get. Nothing here redraws the logo by
hand any more, so the icons can never drift from the shipped mark again.

Usage:  python3 _cms/make_admin_icons.py
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "logo.svg")
OUT = os.path.join(ROOT, "admin")

BURGUNDY = (50, 25, 35, 255)

# file, pixel size, maskable (needs a safe zone: art inset to 80%)
TARGETS = [
    ("icon-192.png", 192, False),
    ("icon-512.png", 512, False),
    ("icon-maskable-512.png", 512, True),
]


def raster(size, maskable):
    inner = int(round(size * 0.8)) if maskable else size
    tmp = tempfile.mktemp(suffix=".png")
    subprocess.run(
        ["magick", "-background", "none", "-density", "900", SRC,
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
        raster(size, maskable).save(path, "PNG", optimize=True)
        print("wrote", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main()
