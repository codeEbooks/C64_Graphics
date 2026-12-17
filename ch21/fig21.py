#!/usr/bin/env python3
"""fig21.py -- the figures of chapter 21, as the book prints them, and their
colour originals for the gallery.

    python3 fig21.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size. A part is given
here by its lines and its cells: the window's first line is 51, its first
cell starts at pixel 32 of the photograph (chapter 5). crooked.prg and
level.prg are photographed in VICE's debug geometry, the whole frame, and
printed whole.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as GR              # noqa: E402
import gen21 as G              # noqa: E402
import meas as M               # noqa: E402

HALF_CM, SINGLE_CM = 7.44, 10.0
X0, Y0 = M.GEOMETRY["pal", "normal"][2:]


def part(first_line, last_line, first_cell=0, last_cell=39):
    """lines and cells of the window, counted from its own first line and cell:
    (left, top, right, bottom) in the photograph"""
    return (X0 + 8 * first_cell, Y0 + first_line,
            X0 + 8 * (last_cell + 1), Y0 + last_line + 1)


COST_PART = (0, 8 * 23 - 1, 0, 39)                    # rows 0-22 of the window
SPRITE_BLOCKS = (76, 135)                             # the blocks around the sprites' lines
SPRITE_PART = (G.ROW0 + SPRITE_BLOCKS[0], G.ROW0 + SPRITE_BLOCKS[1], 0, 15)
# key, source, printed width, part of the window (None: whole); in the order the text cites them
FIGS = [("cost", "cost", SINGLE_CM, COST_PART),
        ("meter", "meter", SINGLE_CM, None),
        ("spr1", "spr1", HALF_CM, SPRITE_PART),
        ("spr8", "spr8", HALF_CM, SPRITE_PART),
        ("crooked", "crooked", HALF_CM, None),
        ("level", "level", HALF_CM, None)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig21_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch21")
    os.makedirs(gal, exist_ok=True)
    for key, src_name, cm, box in FIGS:
        src = source(src_name)
        im = GR.grey(src)
        colour = Image.open(src)
        if box:
            im, colour = im.crop(part(*box)), colour.crop(part(*box))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.save(os.path.join(gal, f"fig21_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
