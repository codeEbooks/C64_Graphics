#!/usr/bin/env python3
"""fig31.py -- the figures of chapter 31, as the book prints them, and their
colour originals for the gallery.

    python3 fig31.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size.

A film puts the same part of several photographs one under the other, four
lines of white between them: the frames in order, read from the top.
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
X0 = {("pal", "normal"): 8, ("pal", "debug"): 112, ("ntsc", "normal"): 8}
LINE0 = {("pal", "normal"): 16, ("pal", "debug"): 0, ("ntsc", "normal"): 28}


def part(lines, xs, geometry=("pal", "normal")):
    """lines lines[0]-lines[1] and X xs[0]-xs[1] of a photograph, as a box"""
    return (xs[0] + X0[geometry], lines[0] - LINE0[geometry],
            xs[1] + 1 + X0[geometry], lines[1] + 1 - LINE0[geometry])


PANEL = ((203, 250), (24, 343))         # the panel: rows 19-24
SINK = ((118, 165), (150, 245))         # the player on his floor, the floor below him
H, P = ("pal", "normal"), ("pal", "debug")
# key: (photographs, part, geometry, layout, width in cm), in the order the text cites them
FIGS = [("game250", ["game250"], None, H, "one", WIDE_CM),
        ("map128", ["map128"], None, H, "one", HALF_CM),
        ("player112", ["player112"], None, H, "one", HALF_CM),
        ("player60", ["player60"], None, H, "one", HALF_CM),
        ("gamejoy128", ["gamejoy128"], None, H, "one", HALF_CM),
        ("enemies128", ["enemies128"], None, H, "one", HALF_CM),
        ("enemies129", ["enemies129"], None, H, "one", HALF_CM),
        ("game20", ["game20"], None, H, "one", HALF_CM),
        ("game70", ["game70"], None, H, "one", HALF_CM),
        ("panel", ["game20", "game112", "game250"], PANEL, H, "rows", FULL_CM),
        ("budget128", ["budget128"], None, P, "one", HALF_CM),
        ("budget131", ["budget131"], None, P, "one", HALF_CM),
        ("sink", ["game70", "sink70"], SINK, H, "film", FULL_CM),
        ("more128", ["more128"], None, H, "one", HALF_CM),
        ("more131", ["more131"], None, H, "one", HALF_CM),
        ("locked128", ["locked128"], None, H, "one", HALF_CM),
        ("locked185", ["locked185"], None, H, "one", HALF_CM),
        ("pixels20", ["pixels20"], None, H, "one", HALF_CM),
        ("pixels250", ["pixels250"], None, H, "one", HALF_CM)]
PAIRS = [("map128", "player112"), ("player60", "gamejoy128"), ("enemies128", "enemies129"),
         ("game20", "game70"), ("budget128", "budget131"), ("more128", "more131"),
         ("locked128", "locked185"), ("pixels20", "pixels250")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, *_r in FIGS}
WIDTH = {k: f[-1] for f in FIGS for k in [f[0]]}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig31_{NUMBER[key]:02d}_{key}.png")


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
    return film(ims, box)


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch31")
    os.makedirs(gal, exist_ok=True)
    sizes = {}
    for key, srcs, crop, geometry, layout, width in FIGS:
        im = picture(srcs, crop, geometry, layout)
        colour = picture(srcs, crop, geometry, layout, colour=True)
        w, h = im.size
        f = factor(w, width)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(
            os.path.join(gal, f"fig31_{NUMBER[key]:02d}_{key}.png"))
        sizes[key] = (w * f, h * f)
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (width / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")
    # the two figures of a pair are the same size
    for a, b in PAIRS:
        assert sizes[a] == sizes[b] and WIDTH[a] == WIDTH[b] == HALF_CM, (a, b)


if __name__ == "__main__":
    main()
