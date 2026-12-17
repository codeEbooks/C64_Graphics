#!/usr/bin/env python3
"""fig25.py -- the figures of chapter 25, as the book prints them, and their
colour originals for the gallery.

    python3 fig25.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR              # noqa: E402

HALF_CM = 7.44
# the window of a normal photograph: PAL (32, 35), NTSC (32, 23); text row r
# is 8 lines from its top
WIN = {"pal": (32, 35), "ntsc": (32, 23)}


def rows_of(std, first, last, cols=40):
    x, y = WIN[std]
    return (x, y + 8 * first, x + 8 * cols, y + 8 * (last + 1))


# key: (photograph, crop or None for the whole), in the order the text cites them
FIGS = [("detectpal", "detectpal", rows_of("pal", 0, 11, 32)),
        ("detectpaln", "detectpaln", rows_of("pal", 0, 11, 32)),
        ("greydotpalnew", "greydotpalnew", (80, 80, 136, 144)),
        ("greydotpal", "greydotpal", (80, 80, 136, 144)),
        ("fetchpal", "fetchpal", rows_of("pal", 0, 17)),
        ("fetchntsc", "fetchntsc", rows_of("ntsc", 0, 17)),
        ("anysidentsc", "anysidentsc", None),
        ("sidepalntsc", "sidepalntsc", None),
        ("speedpal", "speedpal", rows_of("pal", 0, 19)),
        ("speedntsc", "speedntsc", rows_of("ntsc", 0, 19))]
NUMBER = {k: n for n, (k, _s, _c) in enumerate(FIGS, start=1)}
CROP = {k: c for k, _s, c in FIGS}
SOURCE = {k: s for k, s, _c in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig25_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch25")
    os.makedirs(gal, exist_ok=True)
    for key, src, crop in FIGS:
        im = GR.grey(source(src))
        colour = Image.open(source(src)).convert("RGB")
        if crop:
            im, colour = im.crop(crop), colour.crop(crop)
        w, h = im.size
        f = factor(w, HALF_CM)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(
            os.path.join(gal, f"fig25_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (HALF_CM / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
