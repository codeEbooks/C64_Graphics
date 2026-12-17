#!/usr/bin/env python3
"""fig26.py -- the figures of chapter 26, as the book prints them, and their
colour originals for the gallery.

    python3 fig26.py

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
WIN = (32, 35)                  # the window of a normal PAL photograph


def rows_of(first, last, col0=0, cols=40):
    x, y = WIN
    return (x + 8 * col0, y + 8 * first, x + 8 * (col0 + cols), y + 8 * (last + 1))


def lines_of(first, last, x0=0, x1=384):
    """lines of the photograph, the border included, from column x0 to x1 - 1"""
    return (x0, first - 16, x1, last - 16 + 1)


# key: (photograph, crop or None for the whole), in the order the text cites them
FIGS = [("bands", "bands", None),
        ("bands40", "bands40", None),
        ("scroller7", "scroller7", rows_of(11, 13, 12, 20)),
        ("scroller8", "scroller8", rows_of(11, 13, 12, 20)),
        ("coarse", "coarse", rows_of(0, 7, 20, 20)),
        ("columns", "columns", rows_of(0, 7, 20, 20)),
        ("vscroll2", "vscroll2", lines_of(92, 115, 0, 96)),
        ("vscroll3", "vscroll3", lines_of(92, 115, 0, 96)),
        ("colours", "colours", None),
        ("stuck", "stuck", None),
        ("wrongway0", "wrongway0", None),
        ("wrongway", "wrongway", None)]
NUMBER = {k: n for n, (k, _s, _c) in enumerate(FIGS, start=1)}
CROP = {k: c for k, _s, c in FIGS}
SOURCE = {k: s for k, s, _c in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig26_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch26")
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
            os.path.join(gal, f"fig26_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (HALF_CM / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
