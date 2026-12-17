#!/usr/bin/env python3
"""fig12.py -- the figures of chapter 12, as the book prints them, and their
colour originals for the gallery.

    python3 fig12.py

The rules of chapters 8-11 (ch11/fig11.py): every figure is a photograph
from shots/, whole or a part of it named in the caption, cut on cell
boundaries of the window, and enlarged by a whole number, pixel by pixel, to
at least 300 dpi at its printed width. Every photograph of this chapter is
in colour, so every one is an index photograph (tools/grey.py, chapter 7),
with a hatch on the higher-numbered colour of each pair of equal luminance
and a legend; a part drawn beside its whole has no legend of its own. The
originals, whole, go to ../gallery/ch12 under the figure's number.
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
PAIRS_UP = (5, 2, 11, 4)       # blocks 0-2 of the upper row: Color RAM 0-2
PAIRS_LOW = (5, 13, 11, 4)     # blocks 0-2 of the lower row: the high nybble 0-2
SLOTS_ZOOM = (17, 10, 7, 5)    # the cells where a fourth colour took Color RAM
SKY = (0, 2, 12, 6)            # the sky: two dithers and the clouds
HOUSE = (17, 14, 12, 6)        # the house: outlines, walls on whole cells, the roof
# key, photograph, part (column, row, width, height in cells of the window;
# None: the whole photograph), printed width, index with or without legend; in
# the order the text cites them
FIGS = [("pairs", "pairs", None, SINGLE_CM, "index"),
        ("pairs_up", "pairs", PAIRS_UP, HALF_CM, "index, no legend"),
        ("pairs_low", "pairs", PAIRS_LOW, HALF_CM, "index, no legend"),
        ("wide", "wide", None, SINGLE_CM, "index"),
        ("slots", "slots", None, HALF_CM, "index"),
        ("slots_zoom", "slots", SLOTS_ZOOM, HALF_CM, "index, no legend"),
        ("landscape", "landscape", None, SINGLE_CM, "index"),
        ("sky", "landscape", SKY, HALF_CM, "index, no legend"),
        ("house", "landscape", HOUSE, HALF_CM, "index, no legend"),
        ("panel", "panel", None, SINGLE_CM, "index"),
        ("broken", "broken", None, SINGLE_CM, "index")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


# the legend of a part is drawn as large as a whole photograph's at the same width
LEGEND = {cm: factor(M.GEOMETRY["pal", "normal"][0], cm) for cm in (HALF_CM, SINGLE_CM)}


def path(key):
    return os.path.join(HERE, "figures", f"fig12_{NUMBER[key]:02d}_{key}.png")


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
    gal = os.path.join(HERE, "..", "gallery", "ch12")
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
        shutil.copy(src, os.path.join(gal, f"fig12_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
