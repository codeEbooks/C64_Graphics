#!/usr/bin/env python3
"""figF.py -- the figures of appendix F, as the book prints them, and their
originals for the gallery.

    python3 figF.py           (after capF.py)

The photographs of codes.bas and codes2.bas, cut to the title and the grid
with one cell of white round them, side by side in the book, printed in the
greys of the 6569 with tools/grey.py. Each is enlarged by a whole number to
at least 300 dpi at its printed width. The originals go to ../gallery/appF
under the figure's number.
"""
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR               # noqa: E402
import meas as M                # noqa: E402
import genF as GEN              # noqa: E402

HALF_CM = 7.44
MARGIN = 1                      # cells of white round the title and the grid
# key, photograph, printed width; in the order the text cites them
FIGS = [("codes", "codes", HALF_CM), ("codes2", "codes2", HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def box():
    """the title, the numbers and the grid, in pixels of a PAL photograph"""
    c0 = GEN.LABEL_COL - MARGIN
    c1 = GEN.COL0 + 2 * 15 + 1 + MARGIN
    r0 = GEN.TITLE_ROW - MARGIN
    r1 = GEN.ROW0 + 16 + MARGIN
    assert c0 >= 0 and r0 >= 0 and c1 <= 40 and r1 <= 25
    return (M.WINDOW_X0 + 8 * c0, M.WINDOW_Y0 + 8 * r0,
            M.WINDOW_X0 + 8 * c1, M.WINDOW_Y0 + 8 * r1)


def path(key):
    return os.path.join(HERE, "figures", f"figF_{NUMBER[key]:02d}_{key}.png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "appF")
    os.makedirs(gal, exist_ok=True)
    shots = os.path.join(HERE, "shots")
    for key, shot, cm in FIGS:
        src = os.path.join(shots, shot + ".png")
        im = GR.grey(src).crop(box())
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), resample=0).save(path(key))
        shutil.copy(src, os.path.join(gal, f"figF_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"{w} x {h}, x{f}")


if __name__ == "__main__":
    main()
