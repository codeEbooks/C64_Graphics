#!/usr/bin/env python3
"""fig27.py -- the figures of chapter 27, as the book prints them, and their
colour originals for the gallery.

    python3 fig27.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size.

Two figures are strips: from the debug photographs of budget.prg and
loop.prg, X 0-39 (the left border and the window's first column), each
strip lines 251-311 of one photograph above lines 0-250 of the next, so
that a strip runs from one frame interrupt to the next; four columns of
white between strips.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR              # noqa: E402

HALF_CM, FULL_CM = 7.44, 15.29
WIDE_CM = 12.0                  # a whole normal photograph alone
STRIP_CM = 9.0                  # budget.prg's eight strips; loop.prg's nine at the same scale
DEBUG_X0 = 112                  # the debug photograph's column of X 0
STRIP_X = (0, 40)               # X 0-39
GAP = 4
FRAME_LINE = 251


def lines_of(first, last, x0, x1):
    """lines first-last of a normal photograph, from the chip's X x0 to x1 - 1"""
    return (x0 + 8, first - 16, x1 + 8, last - 16 + 1)


def debug_lines_of(first, last, x0, x1):
    """the same in a debug photograph, where line 0 is the first row"""
    return (x0 + DEBUG_X0, first, x1 + DEBUG_X0, last + 1)


TOWER = lines_of(83, 178, 232, 312)          # balloon 1, its tower and the bridge
TOWER_DEBUG = debug_lines_of(83, 178, 232, 312)
# key: (photographs, crop, width in cm), in the order the text cites them
FIGS = [("world1", ["world1"], None, WIDE_CM),
        ("world0", ["world0"], TOWER, HALF_CM),
        ("world1c", ["world1"], TOWER, HALF_CM),
        ("budget", [f"budget{e}" for e in range(1, 10)], "strips", STRIP_CM),
        ("budget8", ["budget8"], None, FULL_CM),
        ("fixed1", ["fixed1"], None, WIDE_CM),
        ("loop", [f"loop{e}" for e in range(2, 12)], "strips",
         round(STRIP_CM * (9 * 40 + 8 * GAP) / (8 * 40 + 7 * GAP), 2)),
        ("loop9", ["loop9"], TOWER_DEBUG, HALF_CM),
        ("loop10", ["loop10"], TOWER_DEBUG, HALF_CM),
        ("early0", ["early0"], TOWER, HALF_CM),
        ("early1", ["early1"], TOWER, HALF_CM)]
NUMBER = {k: n for n, (k, _s, _c, _w) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, _c, _w in FIGS}
WIDTH = {k: w for k, _s, _c, w in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig27_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def strips(images):
    """one strip a pair of consecutive photographs: lines 251-311 of the
    first above lines 0-250 of the second, X 0-39"""
    x0, x1 = DEBUG_X0 + STRIP_X[0], DEBUG_X0 + STRIP_X[1]
    w = x1 - x0
    n = len(images) - 1
    mode = images[0].mode
    white = 255 if mode == "L" else (255, 255, 255)
    out = Image.new(mode, (n * w + (n - 1) * GAP, 312), white)
    for k in range(n):
        a, b = images[k], images[k + 1]
        out.paste(a.crop((x0, FRAME_LINE, x1, 312)), (k * (w + GAP), 0))
        out.paste(b.crop((x0, 0, x1, FRAME_LINE)), (k * (w + GAP), 312 - FRAME_LINE))
    return out


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch27")
    os.makedirs(gal, exist_ok=True)
    for key, srcs, crop, width in FIGS:
        greys = [GR.grey(source(s)) for s in srcs]
        colours = [Image.open(source(s)).convert("RGB") for s in srcs]
        if crop == "strips":
            im, colour = strips(greys), strips(colours)
        elif crop:
            im, colour = greys[0].crop(crop), colours[0].crop(crop)
        else:
            im, colour = greys[0], colours[0]
        w, h = im.size
        f = factor(w, width)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(
            os.path.join(gal, f"fig27_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (width / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
