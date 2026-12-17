#!/usr/bin/env python3
"""fig15.py -- the figures of chapter 15, as the book prints them, and their
colour originals for the gallery.

    python3 fig15.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, cut on cell boundaries of the
window, and enlarged by a whole number, pixel by pixel, to at least 300 dpi
at its printed width. Every one is printed in grey, the greys of the 6569
(chapter 7). The two figures of a pair are cut to the same size. The
originals go to ../gallery/ch15.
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
FIGS = [("mcview", "mcview", None, SINGLE_CM, "grey"),
        ("flock", "flock", (0, 0, 40, 18), HALF_CM, "grey"),
        ("expand", "expand", (0, 3, 40, 18), HALF_CM, "grey"),
        ("order", "order", (2, 0, 36, 14), HALF_CM, "grey"),
        ("big", "big", (2, 0, 36, 14), HALF_CM, "grey"),
        ("prio_text", "prio_text", (0, 2, 40, 12), HALF_CM, "grey"),
        ("prio_mc", "prio_mc", (0, 2, 40, 12), HALF_CM, "grey"),
        ("layers", "layers", (0, 0, 40, 17), SINGLE_CM, "grey"),
        ("pillar", "pillar", (10, 11, 20, 14), HALF_CM, "grey"),
        ("broken", "broken", (10, 11, 20, 14), HALF_CM, "grey")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig15_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def cut(im, part):
    if not part:
        return im
    c, r, w, h = part
    x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
    return im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch15")
    os.makedirs(gal, exist_ok=True)
    for key, src_name, part, cm, _how in FIGS:
        src = source(src_name)
        im = cut(G.grey(src), part)
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig15_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
