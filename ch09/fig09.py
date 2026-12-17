#!/usr/bin/env python3
"""fig09.py -- the figures of chapter 9, as the book prints them, and their
colour originals for the gallery.

    python3 fig09.py

The same rules as chapter 8 (ch08/fig08.py): every figure is a photograph
from shots/, printed in grey with tools/grey.py, whole or a part of it named
in the caption, cut on cell boundaries of the window, and enlarged by a
whole number, pixel by pixel, to at least 300 dpi at its printed width. The
originals, whole, go to ../gallery/ch09 under the figure's number.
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
ANIM_PART = (8, 9, 28, 13)     # the belt, the waterfall, the fire and the surf
MOVER_PART = (0, 3, 40, 20)
# key, photograph, part (column, row, width, height in cells of the window;
# None: the whole photograph), printed width; in the order the text cites them
FIGS = [("glyph", "glyph", (0, 0, 40, 17), SINGLE_CM),
        ("partial", "partial", WINDOW, SINGLE_CM),
        ("ours", "ours", (0, 0, 40, 23), SINGLE_CM),
        ("room", "room", None, SINGLE_CM),
        ("anim", "anim", ANIM_PART, HALF_CM),
        ("anim_later", "anim_later", ANIM_PART, HALF_CM),
        ("anim_debug", "anim_debug", None, SINGLE_CM),
        ("mover", "mover", MOVER_PART, HALF_CM),
        ("mover_later", "mover_later", MOVER_PART, HALF_CM),
        ("mover_debug", "mover_debug", None, SINGLE_CM),
        ("copy", "copy", (0, 0, 40, 24), HALF_CM),
        ("broken", "broken", (0, 0, 40, 24), HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig09_{NUMBER[key]:02d}_{key}.png")


def source(shot):
    return os.path.join(HERE, "shots", shot + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch09")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm in FIGS:
        im = G.grey(source(shot))
        if part:
            c, r, w, h = part
            x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
            im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
        shutil.copy(source(shot), os.path.join(gal, f"fig09_{NUMBER[key]:02d}_{key}.png"))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
