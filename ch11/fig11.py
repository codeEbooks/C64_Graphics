#!/usr/bin/env python3
"""fig11.py -- the figures of chapter 11, as the book prints them, and their
colour originals for the gallery.

    python3 fig11.py

The rules of chapters 8-10 (ch10/fig10.py): every figure is a photograph
from shots/, whole or a part of it named in the caption, cut on cell
boundaries of the window, and enlarged by a whole number, pixel by pixel, to
at least 300 dpi at its printed width. The photographs in white and black
print as they are, in grey; the two in colour are index photographs
(tools/grey.py, chapter 7), with a hatch on the higher-numbered colour of
each pair of equal luminance and a legend. The originals, whole, go to
../gallery/ch11 under the figure's number.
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
ORDER = (0, 0, 20, 3)          # columns 0-19 of the first three rows of cells
ORDER_ZOOM = (7, 1, 6, 2)      # cells 7-12 of rows 1-2: the end of the 723 bytes
CLASH_ZOOM = (14, 9, 12, 7)    # where the three lines cross
# key, photograph, part (column, row, width, height in cells of the window;
# None: the whole photograph), printed width, grey or index; in the order
# the text cites them
FIGS = [("order", "order", ORDER, SINGLE_CM, "index"),
        ("order_zoom", "order", ORDER_ZOOM, SINGLE_CM, "index, no legend"),
        ("rom", "rom", None, SINGLE_CM, "grey"),
        ("colours", "colours", None, SINGLE_CM, "index"),
        ("clash", "clash", None, HALF_CM, "index"),
        ("clash_zoom", "clash", CLASH_ZOOM, HALF_CM, "index, no legend"),
        ("plot", "plot", None, SINGLE_CM, "grey"),
        ("lines", "lines", None, SINGLE_CM, "grey"),
        ("shapes", "shapes", None, SINGLE_CM, "grey"),
        ("swap", "swap", None, SINGLE_CM, "grey"),
        ("text", "text", None, SINGLE_CM, "grey"),
        ("broken", "broken", None, SINGLE_CM, "grey")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


# the legend of a part is drawn as large as a whole photograph's at the same width
LEGEND = {cm: factor(M.GEOMETRY["pal", "normal"][0], cm) for cm in (HALF_CM, SINGLE_CM)}


def path(key):
    return os.path.join(HERE, "figures", f"fig11_{NUMBER[key]:02d}_{key}.png")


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
    gal = os.path.join(HERE, "..", "gallery", "ch11")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm, how in FIGS:
        src = source(shot)
        if how.startswith("index"):
            with tempfile.TemporaryDirectory() as td:
                part_png = os.path.join(td, "part.png")
                cut(Image.open(src).convert("RGB"), part).save(part_png)
                w = Image.open(part_png).width
                f = factor(w, cm)
                G.index_photo(part_png, path(key), f, legend="no legend" not in how,
                              legend_factor=LEGEND[cm])
        else:
            im = cut(G.grey(src), part)
            w, h = im.size
            f = factor(w, cm)
            im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig11_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
