#!/usr/bin/env python3
"""fig06.py -- the figures of chapter 6, as the book prints them, and their
colour originals for the gallery.

    python3 fig06.py

Every figure is a photograph from shots/, printed in grey with
tools/grey.py, whole or a part of it named in the caption, cut on cell
boundaries of the window. Each figure is enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width. The originals, whole, go
to ../gallery/ch06 under the figure's number.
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
SPRITE = (14, 6, 12, 8)                        # the cells round the sprite
# key, photograph, part (column, row, width, height in cells of the window),
# printed width; in the order the text cites them
FIGS = [("bank", "bank", (0, 0, 40, 13), SINGLE_CM),
        ("screen_0000", "screens_00", None, HALF_CM),
        ("screen_0800", "screens_02", None, HALF_CM),
        ("screen_1000", "screens_04", None, HALF_CM),
        ("screen_2400", "screens_09", None, HALF_CM),
        ("font_1800", "fonts_03", None, HALF_CM),
        ("font_2800", "fonts_05", None, HALF_CM),
        ("bitmap_0000", "fonts_08", None, HALF_CM),
        ("bitmap_2000", "fonts_09", None, HALF_CM),
        ("colour", "colour", (0, 0, 40, 17), SINGLE_CM),
        ("port", "port", (0, 0, 40, 22), SINGLE_CM),
        ("map_text", "map_text", None, SINGLE_CM),
        ("map_bitmap", "map_bitmap", None, HALF_CM),
        ("map_demo", "map_demo", None, HALF_CM),
        ("sprite_rom", "sprite_rom", SPRITE, HALF_CM),
        ("sprite_ram", "sprite_ram", SPRITE, HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig06_{NUMBER[key]:02d}_{key}.png")


def source(shot):
    return os.path.join(HERE, "shots", shot + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch06")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm in FIGS:
        im = G.grey(source(shot))
        if part:
            c, r, w, h = part
            x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
            im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
        shutil.copy(source(shot), os.path.join(gal, f"fig06_{NUMBER[key]:02d}_{key}.png"))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
