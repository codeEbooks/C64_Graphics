#!/usr/bin/env python3
"""fig23.py -- the figures of chapter 23, as the book prints them, and their
colour originals for the gallery.

    python3 fig23.py            (after cap23.py)

Every figure is a photograph from shots/, printed with tools/grey.py, as in
chapter 7: a grey photograph, or an index photograph where two colours of a
pair must be told apart. Some are a part of the photograph (a box, in its
pixels), and each is enlarged by a whole number, pixel by pixel, to at least
300 dpi at its printed width. The whole photographs, in colour, go to
../gallery/ch23 under the figure's number.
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
WINDOW_ROWS_2_13 = (32, 35 + 16, 32 + 320, 35 + 14 * 8)      # rows 2 to 13 of the window
BANDS = (0, 56 - 16, 384, 164 - 16)                           # lines 56 to 163
# key, photograph, kind, printed width, box; in the order the text cites them
FIGS = [("bars", "bars", "grey", HALF_CM, None),
        ("bars_debug", "bars_debug", "grey", HALF_CM, None),
        ("bars_mid", "bars_mid", "grey", HALF_CM, None),
        ("bars_bad", "bars_bad", "grey", HALF_CM, None),
        ("moving", "moving", "grey", HALF_CM, None),
        ("moving_later", "moving_later", "grey", HALF_CM, None),
        ("naive", "naive", "grey", SINGLE_CM, WINDOW_ROWS_2_13),
        ("behind", "behind", "grey", SINGLE_CM, WINDOW_ROWS_2_13),
        ("full", "full", "grey", SINGLE_CM, None),
        ("inline", "inline", "grey", SINGLE_CM, BANDS),
        ("sky_grey", "sky", "grey", HALF_CM, None),
        ("sky_index", "sky", "index", HALF_CM, None),
        ("bars_on_ntsc", "bars_on_ntsc", "grey", HALF_CM, None),
        ("bars_ntsc", "bars_ntsc", "grey", HALF_CM, None)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig23_{NUMBER[key]:02d}_{key}.png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch23")
    os.makedirs(gal, exist_ok=True)
    tmp = os.path.join(HERE, "figures", "_crop.png")
    for key, shot, kind, cm, box in FIGS:
        src = os.path.join(HERE, "shots", shot + ".png")
        if box:
            Image.open(src).convert("RGB").crop(box).save(tmp)
            use = tmp
        else:
            use = src
        w, h = Image.open(use).size
        f = factor(w, cm)
        if kind == "index":
            G.index_photo(use, path(key), f)
        else:
            G.grey(use).resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig23_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}")
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
