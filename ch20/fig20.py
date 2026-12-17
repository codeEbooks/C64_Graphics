#!/usr/bin/env python3
"""fig20.py -- the figures of chapter 20, as the book prints them, and their
colour originals for the gallery.

    python3 fig20.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size. A part is given
here by its lines and its cells: the window's first line is 51, its first
cell starts at pixel 32 of the photograph (chapter 5).
"""
import math
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as GR              # noqa: E402
import gen20 as G              # noqa: E402
import meas as M               # noqa: E402

HALF_CM, SINGLE_CM = 7.44, 10.0
X0, Y0 = M.GEOMETRY["pal", "normal"][2:]


def part(first_line, last_line, first_cell=0, last_cell=39, border=0):
    """the lines and the cells of the window, and `border` pixels of the
    right border: (left, top, right, bottom) in the photograph"""
    return (X0 + 8 * first_cell, Y0 + first_line - 51,
            X0 + 8 * (last_cell + 1) + border, Y0 + last_line - 51 + 1)


ROW12 = (G.row_line(G.SETS_ROW - 1), G.row_line(G.SETS_ROW + 2) - 1)       # rows 11-13
CUT_PART = part(G.CUT - 15, G.CUT + 16, 20, 39, 32)          # lines 179-210, cells 20-39
CROSS_PARTS = {cut: part(cut - 20, cut + 21, 0, 15)
               for cut in (G.CROSS_CUT, G.CROSS2_CUT)}        # two sprites, all their lines
# key, source, printed width, part (None: whole); in the order the text cites them
FIGS = [("split", "split", SINGLE_CM, None),
        ("sets", "sets", SINGLE_CM, None),
        ("midrow", "midrow", SINGLE_CM, part(*ROW12, 0, 19)),
        ("dirty", "dirty", HALF_CM, CUT_PART),
        ("gap", "gap", HALF_CM, CUT_PART),
        ("short", "short", HALF_CM, None),
        ("long", "long", HALF_CM, None),
        ("panel", "panel", SINGLE_CM, None),
        ("cross", "cross", HALF_CM, CROSS_PARTS[G.CROSS_CUT]),
        ("cross2", "cross2", HALF_CM, CROSS_PARTS[G.CROSS2_CUT]),
        ("badcut", "badcut", SINGLE_CM, part(*ROW12, 0, 19))]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig20_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch20")
    os.makedirs(gal, exist_ok=True)
    for key, src_name, cm, box in FIGS:
        src = source(src_name)
        im = GR.grey(src)
        colour = Image.open(src)
        if box:
            im, colour = im.crop(box), colour.crop(box)
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.save(os.path.join(gal, f"fig20_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
