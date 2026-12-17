#!/usr/bin/env python3
"""fig07.py -- the figures of chapter 7, as the book prints them, and their
colour originals for the gallery.

    python3 fig07.py

Every figure is a photograph from shots/, printed with tools/grey.py: a
grey photograph, or an index photograph where two colours of a pair must be
told apart. Each is enlarged by a whole number, pixel by pixel, to at least
300 dpi at its printed width. The originals go to ../gallery/ch07 under the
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

HALF_CM, SINGLE_CM = 7.44, 10.0
# key, photograph, kind, printed width; in the order the text cites them
FIGS = [("bars", "bars", "grey", HALF_CM),
        ("bars_r1", "bars_int_palold_grey", "as is", HALF_CM),
        ("mix_index", "mix", "index", HALF_CM),
        ("mix_grey", "mix", "grey", HALF_CM),
        ("ramp", "ramp", "grey", HALF_CM),
        ("ramp_bad", "ramp_bad", "grey", HALF_CM),
        ("text", "text", "grey", SINGLE_CM),
        ("pic_grey", "pic", "grey", HALF_CM),
        ("pic_index", "pic", "index", HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig07_{NUMBER[key]:02d}_{key}.png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch07")
    os.makedirs(gal, exist_ok=True)
    for key, shot, kind, cm in FIGS:
        src = os.path.join(HERE, "shots", shot + ".png")
        w, h = Image.open(src).size
        f = factor(w, cm)
        if kind == "index":
            G.index_photo(src, path(key), f)
        else:
            im = G.grey(src) if kind == "grey" else Image.open(src).convert("L")
            im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig07_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}")


if __name__ == "__main__":
    main()
