#!/usr/bin/env python3
"""fig24.py -- the figures of chapter 24, as the book prints them, and their
colour originals for the gallery.

    python3 fig24.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size. This chapter is
about the border, so it prints the whole frame: VICE's debug geometry, all
312 lines and 504 pixels of each, and once the normal geometry, the part a
monitor shows.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR              # noqa: E402

HALF_CM, SINGLE_CM = 7.44, 10.0
# key, printed width; in the order the text cites them
FIGS = [("closed", HALF_CM), ("topbottom", HALF_CM), ("ghost", SINGLE_CM),
        ("sides", HALF_CM), ("sidesta", HALF_CM), ("open", SINGLE_CM),
        ("opennormal", SINGLE_CM), ("sidecycle", SINGLE_CM)]
NUMBER = {k: n for n, (k, _c) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig24_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch24")
    os.makedirs(gal, exist_ok=True)
    for key, cm in FIGS:
        src = source(key)
        im = GR.grey(src)
        colour = Image.open(src)
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.save(os.path.join(gal, f"fig24_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
