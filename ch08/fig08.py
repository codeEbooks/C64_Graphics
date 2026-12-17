#!/usr/bin/env python3
"""fig08.py -- the figures of chapter 8, as the book prints them, and their
colour originals for the gallery.

    python3 fig08.py

Every figure is a photograph from shots/, printed in grey with
tools/grey.py, whole or a part of it named in the caption, cut on cell
boundaries of the window. Each figure is enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width. The originals, whole, go
to ../gallery/ch08 under the figure's number.
"""
import math
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as G               # noqa: E402
import meas as M               # noqa: E402

HALF_CM, SINGLE_CM, FULL_CM = 7.44, 10.0, 15.29
WINDOW = (0, 0, 40, 25)
# key, photograph, part (column, row, width, height in cells of the window),
# printed width; in the order the text cites them
FIGS = [("codes", "codes", WINDOW, SINGLE_CM),
        ("petscii", "petscii", (0, 0, 40, 21), SINGLE_CM),
        ("cells", "cells", (0, 0, 26, 25), HALF_CM),
        ("print", "print", (0, 2, 40, 20), SINGLE_CM),
        ("clear_pages", "clear_pages", None, HALF_CM),
        ("clear_unrolled", "clear_unrolled", None, HALF_CM),
        ("box", "box", (4, 2, 32, 17), SINGLE_CM),
        ("codes_lower", "codes_lower", WINDOW, SINGLE_CM),
        ("title", "title", None, SINGLE_CM),
        ("broken", "broken", (0, 0, 40, 13), SINGLE_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig08_{NUMBER[key]:02d}_{key}.png")


def source(shot):
    return os.path.join(HERE, "shots", shot + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch08")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm in FIGS:
        im = G.grey(source(shot))
        if part:
            c, r, w, h = part
            x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
            im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
        shutil.copy(source(shot), os.path.join(gal, f"fig08_{NUMBER[key]:02d}_{key}.png"))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
