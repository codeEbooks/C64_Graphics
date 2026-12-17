#!/usr/bin/env python3
"""fig02.py -- the figures of chapter 2, as the book prints them, and their
colour originals for the gallery.

    python3 fig02.py

Every figure is a photograph from shots/ printed in grey with tools/grey.py
(no figure of this chapter needs two colours of a pair told apart). Some are
a part of the photograph, named in the caption: cut on cell boundaries of
the window, or, for the grey dots, a box of the debug photograph. Each is
enlarged by a whole number, pixel by pixel, to at least 300 dpi at its
printed width. The originals, whole, go to ../gallery/ch02 under the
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
WINDOW = (0, 0, 40, 25)
DOTS_BOX = ("px", 0, 100, 120, 30)       # x, y, width, height in the debug photograph
# key, photograph, part (cells of the window: column, row, columns, rows; or
# a box of pixels; None for the whole photograph), printed width; in the
# order the text cites them
FIGS = [("steal", "steal_debug", None, SINGLE_CM),
        ("regs", "regs", (0, 2, 30, 12), SINGLE_CM),
        ("control", "control", None, HALF_CM),
        ("control_small", "control_small", None, HALF_CM),
        ("mode_text", "mode_text", WINDOW, HALF_CM),
        ("mode_multi", "mode_multi", WINDOW, HALF_CM),
        ("mode_ecm", "mode_ecm", WINDOW, HALF_CM),
        ("mode_bitmap", "mode_bitmap", WINDOW, HALF_CM),
        ("mode_mcbitmap", "mode_mcbitmap", WINDOW, HALF_CM),
        ("mode_sprites", "mode_sprites", WINDOW, HALF_CM),
        ("dots_6569", "dots_pal", DOTS_BOX, HALF_CM),
        ("dots_8565", "dots_palnew", DOTS_BOX, HALF_CM),
        ("den", "den", None, HALF_CM),
        ("den_bad", "den_bad", None, HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
PART = {k: part for k, _s, part, _w in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig02_{NUMBER[key]:02d}_{key}.png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch02")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm in FIGS:
        src = os.path.join(HERE, "shots", shot + ".png")
        im = G.grey(src)
        if part and part[0] == "px":
            _p, x0, y0, w, h = part
            im = im.crop((x0, y0, x0 + w, y0 + h))
        elif part:
            c, r, w, h = part
            x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
            im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig02_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
