#!/usr/bin/env python3
"""fig19.py -- the figures of chapter 19, as the book prints them, and their
colour originals for the gallery.

    python3 fig19.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size. Every figure of
this chapter is a whole photograph: what the interrupts do shows in the
border, or across the whole frame (the two debug photographs of ninth).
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

HALF_CM, SINGLE_CM = 7.44, 10.0
# key, source, printed width; in the order the text cites them
FIGS = [("wait", "wait", HALF_CM),
        ("called", "called", HALF_CM),
        ("kernal", "kernal", HALF_CM),
        ("hardware", "hardware", HALF_CM),
        ("chain", "chain", SINGLE_CM),
        ("ninth", "ninth", HALF_CM),
        ("ninth_ntsc", "ninth_ntsc", HALF_CM),
        ("skeleton", "skeleton", SINGLE_CM),
        ("noack", "noack", SINGLE_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig19_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch19")
    os.makedirs(gal, exist_ok=True)
    for key, src_name, cm in FIGS:
        src = source(src_name)
        im = G.grey(src)
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig19_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
