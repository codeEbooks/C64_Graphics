#!/usr/bin/env python3
"""fig18.py -- the figures of chapter 18, as the book prints them, and their
colour originals for the gallery.

    python3 fig18.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, cut on cell boundaries of the
window, and enlarged by a whole number, pixel by pixel, to at least 300 dpi
at its printed width. Every one is printed in grey, the greys of the 6569
(chapter 7). The two figures of a pair are cut to the same size. The
originals go to ../gallery/ch18. The two bar figures are the whole
photograph: what they show is in the border.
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
FIGS = [("forms", "forms", (0, 0, 40, 6), SINGLE_CM, "grey"),
        ("chars", "chars", (0, 9, 16, 3), HALF_CM, "grey"),
        ("bitmap", "bitmap", (0, 0, 40, 25), SINGLE_CM, "grey"),
        ("frame", "frame", None, HALF_CM, "grey"),
        ("caught", "caught", None, HALF_CM, "grey")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig18_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def cut(im, part):
    if not part:
        return im
    c, r, w, h = part
    x0 = M.WINDOW_X0 + 8 * c
    y0 = M.WINDOW_Y0 + 8 * r
    return im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch18")
    os.makedirs(gal, exist_ok=True)
    for key, src_name, part, cm, _how in FIGS:
        src = source(src_name)
        im = cut(G.grey(src), part)
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig18_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
