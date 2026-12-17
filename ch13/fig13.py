#!/usr/bin/env python3
"""fig13.py -- the figures of chapter 13, as the book prints them, and their
colour originals for the gallery.

    python3 fig13.py

The rules of chapters 8-12 (ch12/fig12.py): every photograph is printed
whole or in a part named in the caption, cut on cell boundaries of the
window, and enlarged by a whole number, pixel by pixel, to at least 300 dpi
at its printed width. A whole picture is printed in grey, the greys of the
6569 (chapter 7); a part about colours, and the broken picture, as an index
photograph, with a hatch on the higher-numbered colour of each pair of equal
grey and a legend. The first figure is not a photograph: it is the input of
the converter, sunset.png, drawn by gen13.py, in the grey of its luminance
(0.299 R + 0.587 G + 0.114 B). The originals go to ../gallery/ch13.
"""
import math
import os
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as G               # noqa: E402
import meas as M               # noqa: E402

HALF_CM, SINGLE_CM = 7.44, 10.0
BIRDS = (13, 4, 7, 5)          # columns 13-19, rows 4-8: the three birds
# key, source, part (column, row, width, height in cells of the window; None:
# the whole photograph), printed width, how; in the order the text cites them
FIGS = [("input", "sunset.png", None, SINGLE_CM, "input"),
        ("flat", "flat", None, HALF_CM, "grey"),
        ("sunset", "sunset", None, HALF_CM, "grey"),
        ("birds", "sunset", BIRDS, HALF_CM, "index"),
        ("birds_fixed", "fixed", BIRDS, HALF_CM, "index"),
        ("fade1", "fade1", None, HALF_CM, "grey"),
        ("fade2", "fade2", None, HALF_CM, "grey"),
        ("fade3", "fade3", None, HALF_CM, "grey"),
        ("fade4", "fade4", None, HALF_CM, "grey"),
        ("broken", "broken", None, SINGLE_CM, "index")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


LEGEND = {cm: factor(M.GEOMETRY["pal", "normal"][0], cm) for cm in (HALF_CM, SINGLE_CM)}


def path(key):
    return os.path.join(HERE, "figures", f"fig13_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, src) if src.endswith(".png") else \
        os.path.join(HERE, "shots", src + ".png")


def cut(im, part):
    if not part:
        return im
    c, r, w, h = part
    x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
    return im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))


def luminance(src):
    a = np.asarray(Image.open(src).convert("RGB"), float)
    y = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    return Image.fromarray(y.round().clip(0, 255).astype(np.uint8), "L")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch13")
    os.makedirs(gal, exist_ok=True)
    for key, src_name, part, cm, how in FIGS:
        src = source(src_name)
        if how == "index":
            with tempfile.TemporaryDirectory() as td:
                part_png = os.path.join(td, "part.png")
                cut(Image.open(src).convert("RGB"), part).save(part_png)
                w = Image.open(part_png).width
                f = factor(w, cm)
                G.index_photo(part_png, path(key), f, legend=True, legend_factor=LEGEND[cm])
        else:
            im = luminance(src) if how == "input" else cut(G.grey(src), part)
            w, h = im.size
            f = factor(w, cm)
            im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig13_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
