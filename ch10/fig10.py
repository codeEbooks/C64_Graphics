#!/usr/bin/env python3
"""fig10.py -- the figures of chapter 10, as the book prints them, and their
colour originals for the gallery.

    python3 fig10.py

The rules of chapters 8 and 9 (ch09/fig09.py): every figure is a photograph
from shots/, whole or a part of it named in the caption, cut on cell
boundaries of the window, and enlarged by a whole number, pixel by pixel, to
at least 300 dpi at its printed width. In this chapter the colours are the
subject, so most figures are index photographs (tools/grey.py, chapter 7):
the greys, a hatch on the higher-numbered colour of each pair of equal
luminance, and a legend of the colours present (the enlarged part of the
room has none: the room's own legend serves it). The originals, whole, go to
../gallery/ch10 under the figure's number.
"""
import math
import os
import shutil
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as G               # noqa: E402
import meas as M               # noqa: E402

HALF_CM, SINGLE_CM = 7.44, 10.0
STATUS = (0, 22, 40, 3)
ZOOM = (4, 14, 14, 10)         # the ladder, the fire, the ground
BEHIND_ZOOM = (0, 7, 20, 18)   # the wall, the ladder, the fire, the earth, the status line
KERNAL = (0, 0, 35, 5)         # the five lines the KERNAL printed
# key, photograph, part (column, row, width, height in cells of the window;
# None: the whole photograph), printed width, grey or index; in the order
# the text cites them
FIGS = [("cells_blocks", "cells", (0, 0, 40, 13), SINGLE_CM, "index"),
        ("cells_text", "cells", (0, 13, 40, 10), SINGLE_CM, "index"),
        ("mcroom", "mcroom", None, SINGLE_CM, "index"),
        ("mcroom_zoom", "mcroom", ZOOM, SINGLE_CM, "index, no legend"),
        ("behind", "behind", None, SINGLE_CM, "index"),
        ("behind_zoom", "behind", BEHIND_ZOOM, SINGLE_CM, "index, no legend"),
        ("menu", "menu", None, SINGLE_CM, "index"),
        ("kernal_mcm", "kernal_mcm", KERNAL, SINGLE_CM, "index"),
        ("kernal_ecm", "kernal_ecm", KERNAL, SINGLE_CM, "index"),
        ("inv_text", "inv_text", None, HALF_CM, "grey"),
        ("inv_ecm_mcm", "inv_ecm_mcm", None, HALF_CM, "grey"),
        ("inv_ecm_bmm", "inv_ecm_bmm", None, HALF_CM, "grey"),
        ("inv_ecm_bmm_mcm", "inv_ecm_bmm_mcm", None, HALF_CM, "grey"),
        ("hide", "hide", None, SINGLE_CM, "grey"),
        ("status", "mcroom", STATUS, HALF_CM, "index"),
        ("broken", "broken", STATUS, HALF_CM, "index")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig10_{NUMBER[key]:02d}_{key}.png")


def source(shot):
    return os.path.join(HERE, "shots", shot + ".png")


def cut(im, part):
    if not part:
        return im
    c, r, w, h = part
    x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
    return im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch10")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm, how in FIGS:
        src = source(shot)
        if how.startswith("index"):
            with tempfile.TemporaryDirectory() as td:
                part_png = os.path.join(td, "part.png")
                cut(Image.open(src).convert("RGB"), part).save(part_png)
                w = Image.open(part_png).width
                f = factor(w, cm)
                G.index_photo(part_png, path(key), f, legend="no legend" not in how)
        else:
            im = cut(G.grey(src), part)
            w, h = im.size
            f = factor(w, cm)
            im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig10_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
