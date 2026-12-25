#!/usr/bin/env python3
"""Generate the favicon, apple-touch and app icons from assets/seal.png.

assets/seal.png is the client's seal, used exactly as delivered (no recolour,
no redraw). The 16px and 32px icons are crops of that same art: the full seal
turns to mush below 32px, so the tiny sizes crop to the shield + M.

Usage:  python3 _cms/make_favicons.py
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "seal.png")
OUT = os.path.join(ROOT, "assets", "logo")

BURGUNDY = (50, 25, 35, 255)

# crop boxes as fractions of the seal, square-corrected afterwards
CROPS = {
    "m": (0.34, 0.34, 0.66, 0.72),      # the M and its scales, for 16px
    "shield": (0.24, 0.24, 0.76, 0.78),  # shield + M, for 32/48px
}


def square(im):
    w, h = im.size
    s = max(w, h)
    canvas = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    canvas.paste(im, ((s - w) // 2, (s - h) // 2))
    return canvas


def main():
    if not os.path.exists(SRC):
        sys.exit("missing %s" % SRC)
    src = Image.open(SRC).convert("RGBA")
    W, H = src.size
    crops = {k: square(src.crop((int(W * a), int(H * b), int(W * c), int(H * d))))
             for k, (a, b, c, d) in CROPS.items()}
    full = square(src)

    jobs = [
        ("favicon-16.png", 16, crops["m"]),
        ("favicon-32.png", 32, crops["shield"]),
        ("favicon-48.png", 48, crops["shield"]),
        ("apple-touch-icon-180.png", 180, full),
        ("app-icon-192.png", 192, full),
        ("app-icon-512.png", 512, full),
    ]
    for name, size, art in jobs:
        art.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name), "PNG", optimize=True)
        print("wrote", os.path.join("assets", "logo", name))

    inner = int(512 * 0.8)
    art = full.resize((inner, inner), Image.LANCZOS)
    canvas = Image.new("RGBA", (512, 512), BURGUNDY)
    canvas.paste(art, ((512 - inner) // 2, (512 - inner) // 2), art)
    canvas.save(os.path.join(OUT, "app-icon-maskable-512.png"), "PNG", optimize=True)
    print("wrote assets/logo/app-icon-maskable-512.png")

    crops["m"].resize((64, 64), Image.LANCZOS).save(
        os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    print("wrote assets/logo/favicon.ico")


if __name__ == "__main__":
    main()
