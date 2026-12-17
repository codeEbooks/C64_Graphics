#!/usr/bin/env python3
"""fig16.py -- the figures of chapter 16, as the book prints them, and their
colour originals for the gallery.

    python3 fig16.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, cut on cell boundaries of the
window, and enlarged by a whole number, pixel by pixel, to at least 300 dpi
at its printed width. Every one is printed in grey, the greys of the 6569
(chapter 7). The two figures of a pair are cut to the same size. The
originals go to ../gallery/ch16. An NTSC photograph is cut from its own
window, which starts 23 rows from the top instead of 35.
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

HALF_CM, SINGLE_CM = 7.44, 10.0
# key, source, part (column, row, width, height in cells of the window; None:
# the whole photograph), printed width, how; in the order the text cites them
FIGS = [("once", "once", (0, 0, 40, 14), HALF_CM, "grey"),
        ("again", "again", (0, 0, 40, 14), HALF_CM, "grey"),
        ("speeds", "speeds", (0, 0, 40, 25), HALF_CM, "grey"),
        ("gravity", "gravity", (0, 0, 40, 25), HALF_CM, "grey"),
        ("wave", "wave", (0, 0, 40, 25), HALF_CM, "grey"),
        ("orbit", "orbit", (0, 0, 40, 25), HALF_CM, "grey"),
        ("strip", "strip", (0, 5, 40, 5), SINGLE_CM, "grey"),
        ("stroll", "stroll", (0, 14, 40, 5), SINGLE_CM, "grey"),
        ("joy_right", "joy_right", (0, 0, 40, 25), HALF_CM, "grey"),
        ("joy_corner", "joy_corner", (0, 0, 40, 25), HALF_CM, "grey"),
        ("pace_pal", "pace_pal", (0, 0, 40, 18), HALF_CM, "grey"),
        ("pace_ntsc", "pace_ntsc", (0, 0, 40, 18), HALF_CM, "grey"),
        ("torn", "torn", (0, 0, 40, 13), HALF_CM, "grey"),
        ("whole", "whole", (0, 0, 40, 13), HALF_CM, "grey")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig16_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def cut(im, part, ntsc=False):
    if not part:
        return im
    c, r, w, h = part
    x0 = M.WINDOW_X0 + 8 * c
    y0 = (M.WINDOW_Y0_NTSC if ntsc else M.WINDOW_Y0) + 8 * r
    return im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch16")
    os.makedirs(gal, exist_ok=True)
    for key, src_name, part, cm, _how in FIGS:
        src = source(src_name)
        im = cut(G.grey(src), part, ntsc=src_name.endswith("ntsc"))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig16_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
