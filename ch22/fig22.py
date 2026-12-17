#!/usr/bin/env python3
"""fig22.py -- the figures of chapter 22, as the book prints them, and their
colour originals for the gallery.

    python3 fig22.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size. Every program of
this chapter is photographed in VICE's debug geometry, the whole frame;
the book prints the window and eight pixels of the border round it.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as GR              # noqa: E402
import meas as M               # noqa: E402

HALF_CM, SINGLE_CM = 7.44, 10.0
MARGIN = 8                     # pixels of border round the window
_W, _H, X0, Y0 = M.GEOMETRY["pal", "debug"]
PART = (X0 - MARGIN, Y0 - MARGIN, X0 + 320 + MARGIN, Y0 + 200 + MARGIN)
FIRST_LINE = M.WINDOW_LINE - MARGIN      # the line of the part's first row
# key, printed width; in the order the text cites them
FIGS = [("ragged", SINGLE_CM), ("double", HALF_CM), ("stable", HALF_CM),
        ("timer", SINGLE_CM), ("sprites", HALF_CM), ("tsprites", HALF_CM),
        ("badline", HALF_CM), ("counted", HALF_CM)]
NUMBER = {k: n for n, (k, _c) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig22_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch22")
    os.makedirs(gal, exist_ok=True)
    for key, cm in FIGS:
        src = source(key)
        im = GR.grey(src).crop(PART)
        colour = Image.open(src).crop(PART)
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.save(os.path.join(gal, f"fig22_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
