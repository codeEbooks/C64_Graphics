#!/usr/bin/env python3
"""fig05.py -- the figures of chapter 5, as the book prints them, and their
colour originals for the gallery.

    python3 fig05.py

Every figure is a photograph from shots/, printed in grey with
tools/grey.py, whole or a part of it named in the caption, cut on cell
boundaries of the window. Each figure is enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width. The originals, whole, go
to ../gallery/ch05 under the figure's number.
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
REPORT = (0, 0, 40, 18)                        # the key and rows 2-17 of a report
# key, photograph, part (column, row, width, height in cells of the window),
# printed width; in the order the text cites them
FIGS = [("raster", "raster_pal", (0, 0, 40, 24), SINGLE_CM),
        ("vernier", "vernier_pal", REPORT, HALF_CM),
        ("vernier_ntsc", "vernier_ntsc", REPORT, HALF_CM),
        ("lock", "lock_19656", (0, 0, 40, 15), HALF_CM),
        ("lock_late", "lock_19657", (0, 0, 40, 15), HALF_CM),
        ("window", "window_11_pal", None, HALF_CM),
        ("window_small", "window_00_pal", None, HALF_CM),
        ("covered", "covered", None, SINGLE_CM),
        ("den_cleared", "den_cleared", REPORT, HALF_CM),
        ("den_set", "den_set", REPORT, HALF_CM),
        ("screen_cleared", "screen_cleared", None, HALF_CM),
        ("screen_set", "screen_set", None, HALF_CM),
        ("box", "box", None, HALF_CM),
        ("box_small", "box_small", None, HALF_CM),
        ("box_fit", "box_fit", None, HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig05_{NUMBER[key]:02d}_{key}.png")


def source(shot):
    return os.path.join(HERE, "shots", shot + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch05")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm in FIGS:
        im = G.grey(source(shot))
        if part:
            c, r, w, h = part
            x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
            im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
        shutil.copy(source(shot), os.path.join(gal, f"fig05_{NUMBER[key]:02d}_{key}.png"))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
