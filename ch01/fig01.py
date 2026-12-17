#!/usr/bin/env python3
"""fig01.py -- the figures of chapter 1, as the book prints them, and their
colour originals for the gallery.

    python3 fig01.py

Every figure is a photograph from shots/ printed in grey with tools/grey.py
(no figure of this chapter needs two colours of a pair told apart). Some are
a part of the window, cut out on cell boundaries and named in the caption.
Each is enlarged by a whole number, pixel by pixel, to at least 300 dpi at
its printed width. The originals, whole, go to ../gallery/ch01 under the
figure's number.
"""
import math
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as G
import meas as M

HALF_CM, SINGLE_CM, FULL_CM = 7.44, 10.0, 15.29
# key, photograph, part of the window in cells (column, row, columns, rows) or
# None for the whole photograph, printed width; in the order the text cites them
FIGS = [("beam", "beam", None, HALF_CM),
        ("beam_debug", "beam_debug", None, HALF_CM),
        ("beam_ntsc", "beam_ntsc_debug", None, HALF_CM),
        ("beam_slow", "beam_slow_debug", None, HALF_CM),
        ("bits", "bits", (1, 1, 20, 9), FULL_CM),
        ("pairs", "pairs", (1, 1, 13, 4), HALF_CM),
        ("cells", "cells", (3, 5, 35, 11), HALF_CM),
        ("erase", "erase", (15, 9, 12, 5), HALF_CM),
        ("erase_bad", "erase_bad", (15, 9, 12, 5), HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
PART = {k: part for k, _s, part, _w in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig01_{NUMBER[key]:02d}_{key}.png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch01")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm in FIGS:
        src = os.path.join(HERE, "shots", shot + ".png")
        im = G.grey(src)
        if part:
            c, r, w, h = part
            x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
            im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig01_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
