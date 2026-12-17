#!/usr/bin/env python3
"""figD.py -- the figures of appendix D, as the book prints them, and their
originals for the gallery.

    python3 figD.py

Two photographs of grid.prg, cut to the grid and its numbers, side by side
in the book: on the 6569, the book's palette printed with tools/grey.py
(the greys of the 6569: it is the photograph VICE takes at saturation 0,
and the script stops if it is not); and on the 6569R1, VICE's photograph at
saturation 0 as it is, because its five greys are not the book's nine.
Each is enlarged by a whole number to at least 300 dpi at its printed
width. The originals go to ../gallery/appD under the figure's number.
"""
import math
import os
import shutil
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as G
import meas as M
import genD as GEN

HALF_CM = 7.44
MARGIN = 1                      # cells of black round the numbers and the grid
# key, photograph, kind, printed width; in the order the text cites them
FIGS = [("grid", "grid", "grey", HALF_CM),
        ("grid_r1", "grid_int_palold_grey", "as is", HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def box():
    """the grid and its numbers, in pixels of a PAL photograph"""
    c0 = GEN.LABEL_COL - MARGIN
    c1 = GEN.COL0 + 16 * GEN.CELLS + MARGIN
    r0 = GEN.LABEL_ROW - MARGIN
    r1 = GEN.ROW0 + 16 + MARGIN
    return (M.WINDOW_X0 + 8 * c0, M.WINDOW_Y0 + 8 * r0,
            M.WINDOW_X0 + 8 * c1, M.WINDOW_Y0 + 8 * r1)


def path(key):
    return os.path.join(HERE, "figures", f"figD_{NUMBER[key]:02d}_{key}.png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "appD")
    os.makedirs(gal, exist_ok=True)
    shots = os.path.join(HERE, "shots")
    # the book's grey is VICE's own picture at saturation 0, pixel for pixel
    same = G.grey(os.path.join(shots, "grid.png"))
    vice = Image.open(os.path.join(shots, "grid_int_pal_grey.png")).convert("L")
    assert ImageChops.difference(same, vice).getbbox() is None, "grey.py is not the 6569"
    for key, shot, kind, cm in FIGS:
        src = os.path.join(shots, shot + ".png")
        im = G.grey(src) if kind == "grey" else Image.open(src).convert("L")
        im = im.crop(box())
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"figD_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"{w} x {h}, x{f}")


if __name__ == "__main__":
    main()
