#!/usr/bin/env python3
"""fig32.py -- the figures of chapter 32, as the book prints them, and their
colour originals for the gallery.

    python3 fig32.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size.

A film puts the same part of several photographs side by side, or one under
the other, four lines of white between them, in the order of the caption.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as GR              # noqa: E402
import gen32 as G              # noqa: E402

HALF_CM, FULL_CM = 7.44, 15.29
WIDE_CM = 12.0                  # a whole photograph alone
GAP = 4
X0, LINE0 = 8, 16               # the photograph's column of X 0, and its first line


def part(lines, xs):
    """lines lines[0]-lines[1] and X xs[0]-xs[1] of a photograph, as a box"""
    return (xs[0] + X0, lines[0] - LINE0, xs[1] + 1 + X0, lines[1] + 1 - LINE0)


def cells(rows, cols):
    """screen rows and columns, first and last, as (lines, X)"""
    return ((51 + 8 * rows[0], 51 + 8 * rows[1] + 7), (24 + 8 * cols[0], 24 + 8 * cols[1] + 7))


BIG_W, BIG_H = 48, 42           # the big preview: twice as wide and tall
BIG = ((G.BIG[1] + 1, G.BIG[1] + BIG_H), (G.BIG[0], G.BIG[0] + BIG_W - 1))
HIRES_CELLS = cells((2, 7), (4, 15))            # the balloon's top
MC_CELLS = cells((7, 12), (1, 12))              # the fish's eye and fin
MESSAGE = cells((G.MSG_ROW, G.MSG_ROW), (0, 39))
GRID = cells((G.BOX_ROW, G.GRID_ROW + G.ROWS), (G.BOX_COL, G.BOX_COL + G.COLS + 1))
POSES = [f"walk_pose{k % 8}" for k in range(1, 9)]
# key: (photographs, part, layout, width in cm), in the order the text cites them
FIGS = [("balloon", ["balloon_balloon"], None, "one", WIDE_CM),
        ("hirescells", ["balloon_balloon"], HIRES_CELLS, "one", HALF_CM),
        ("mccells", ["fish_fish"], MC_CELLS, "one", HALF_CM),
        ("fish", ["fish_fish"], None, "one", HALF_CM),
        ("break", ["balloon_break"], None, "one", HALF_CM),
        ("messages", ["balloon_typed", "balloon_saved", "balloon_exists"], MESSAGE,
         "rows", FULL_CM),
        ("loaded", ["walk_loaded"], None, "one", HALF_CM),
        ("poses", POSES, BIG, "film", FULL_CM),
        ("chars", ["chars_chars"], None, "one", HALF_CM),
        ("charsmc", ["chars_charsmc"], None, "one", HALF_CM),
        ("mirror", ["mirror_fish", "mirror_mirrored", "mirror_wrong"], GRID, "film",
         FULL_CM)]
PAIRS = [("hirescells", "mccells"), ("fish", "break"), ("chars", "charsmc")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, *_r in FIGS}
WIDTH = {f[0]: f[-1] for f in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig32_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def film(images, box, across=None):
    """the same box of each photograph, side by side, GAP white columns
    between; across: photographs a row, rows GAP white lines apart"""
    across = across or len(images)
    parts = [im.crop(box) for im in images]
    w, h = parts[0].size
    rows = math.ceil(len(parts) / across)
    mode = images[0].mode
    white = 255 if mode == "L" else (255, 255, 255)
    out = Image.new(mode, (across * w + (across - 1) * GAP, rows * h + (rows - 1) * GAP), white)
    for k, p in enumerate(parts):
        out.paste(p, ((k % across) * (w + GAP), (k // across) * (h + GAP)))
    return out


def picture(srcs, crop, layout, colour=False):
    ims = [Image.open(source(s)).convert("RGB") if colour else GR.grey(source(s))
           for s in srcs]
    box = part(*crop) if crop else None
    if layout == "one":
        return ims[0].crop(box) if box else ims[0]
    if layout == "rows":
        return film(ims, box, across=1)
    return film(ims, box)


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch32")
    os.makedirs(gal, exist_ok=True)
    sizes = {}
    for key, srcs, crop, layout, width in FIGS:
        im = picture(srcs, crop, layout)
        colour = picture(srcs, crop, layout, colour=True)
        w, h = im.size
        f = factor(w, width)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(
            os.path.join(gal, f"fig32_{NUMBER[key]:02d}_{key}.png"))
        sizes[key] = (w * f, h * f)
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (width / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")
    for a, b in PAIRS:
        assert sizes[a] == sizes[b] and WIDTH[a] == WIDTH[b] == HALF_CM, (a, b)


if __name__ == "__main__":
    main()
