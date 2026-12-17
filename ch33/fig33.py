#!/usr/bin/env python3
"""fig33.py -- the figures of chapter 33, as the book prints them, and their
colour originals for the gallery.

    python3 fig33.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size.

A film puts the same part of several photographs one under the other, four
lines of white between them: the frames in order, read from the top; a grid
puts them two a row, read like a page.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR              # noqa: E402

HALF_CM, FULL_CM = 7.44, 15.29
WIDE_CM = 12.0                  # a whole photograph alone
GAP = 4
# the photograph's column of X 0 and the line of its first row
X0 = {("pal", "normal"): 8}
LINE0 = {("pal", "normal"): 16}


def part(lines, xs, geometry=("pal", "normal")):
    """lines lines[0]-lines[1] and X xs[0]-xs[1] of a photograph, as a box"""
    return (xs[0] + X0[geometry], lines[0] - LINE0[geometry],
            xs[1] + 1 + X0[geometry], lines[1] + 1 - LINE0[geometry])


LOGO = ((47, 154), (24, 343))           # bounce.asm: lines 47-154, rows 6 and 7 too
TT = ((111, 150), (-8, 375))            # techtech.asm: the logo's 32 lines and a few more
DY = ((127, 174), (-8, 375))            # dycp.asm: rows 10-14 and a few lines more
# key: (photographs, part, geometry, layout, width in cm), in the order the text cites them
FIGS = [("fld128", ["fld128"], None, ("pal", "normal"), "one", WIDE_CM),
        ("bounce", ["bounce128", "bounce136", "bounce144", "bounce160"], LOGO,
         ("pal", "normal"), "grid", FULL_CM),
        ("edge128", ["edge128"], None, ("pal", "normal"), "one", HALF_CM),
        ("late128", ["late128"], None, ("pal", "normal"), "one", HALF_CM),
        ("techtech128", ["techtech128"], None, ("pal", "normal"), "one", WIDE_CM),
        ("ttlogo", ["techtech128", "techtech129"], TT, ("pal", "normal"), "rows", FULL_CM),
        ("dycp128", ["dycp128"], None, ("pal", "normal"), "one", WIDE_CM),
        ("dyrows", ["dycp128", "dycp129"], DY, ("pal", "normal"), "rows", FULL_CM),
        ("plasma128", ["plasma128"], None, ("pal", "normal"), "one", HALF_CM),
        ("plasma129", ["plasma129"], None, ("pal", "normal"), "one", HALF_CM)]
PAIRS = [("edge128", "late128"), ("plasma128", "plasma129")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, *_r in FIGS}
WIDTH = {k: f[-1] for f in FIGS for k in [f[0]]}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig33_{NUMBER[key]:02d}_{key}.png")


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


def picture(srcs, crop, geometry, layout, colour=False):
    ims = [Image.open(source(s)).convert("RGB") if colour else GR.grey(source(s))
           for s in srcs]
    box = part(*crop, geometry) if crop else None
    if layout == "one":
        return ims[0].crop(box) if box else ims[0]
    if layout == "rows":
        return film(ims, box, across=1)
    if layout == "grid":
        return film(ims, box, across=2)
    return film(ims, box)


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch33")
    os.makedirs(gal, exist_ok=True)
    sizes = {}
    for key, srcs, crop, geometry, layout, width in FIGS:
        im = picture(srcs, crop, geometry, layout)
        colour = picture(srcs, crop, geometry, layout, colour=True)
        w, h = im.size
        f = factor(w, width)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(
            os.path.join(gal, f"fig33_{NUMBER[key]:02d}_{key}.png"))
        sizes[key] = (w * f, h * f)
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (width / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")
    # the two figures of a pair are the same size
    for a, b in PAIRS:
        assert sizes[a] == sizes[b] and WIDTH[a] == WIDTH[b], (a, b)


if __name__ == "__main__":
    main()
