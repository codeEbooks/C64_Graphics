#!/usr/bin/env python3
"""fig29.py -- the figures of chapter 29, as the book prints them, and their
colour originals for the gallery.

    python3 fig29.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size.

One figure puts the same part of four photographs one under the other, four
lines of white between them: the frames of a film, read from the top.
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
GAP = 4
X0 = {"normal": 8, "debug": 112}            # the photograph's column of X 0
LINE0 = {"normal": 16, "debug": 0}          # the line of its first row


def part(lines, xs, geometry="normal"):
    """lines lines[0]-lines[1] and X xs[0]-xs[1] of a photograph, as a box"""
    return (xs[0] + X0[geometry], lines[0] - LINE0[geometry],
            xs[1] + 1 + X0[geometry], lines[1] + 1 - LINE0[geometry])


BAND = ((108, 145), (24, 343))              # crowd.asm: the band, the whole width
# key: (photographs, part, geometry, layout, width in cm), in the order the text cites them
FIGS = [("reuse128", ["reuse128"], None, "normal", "one", HALF_CM),
        ("reuse134", ["reuse134"], None, "normal", "one", HALF_CM),
        ("mux24129", ["mux24129"], None, "normal", "one", HALF_CM),
        ("lean32128", ["lean32128"], None, "normal", "one", HALF_CM),
        ("crowd128", ["crowd128"], None, "normal", "one", HALF_CM),
        ("crowd129", ["crowd129"], None, "normal", "one", HALF_CM),
        ("band", [f"crowd{n}" for n in range(128, 132)], BAND, "normal", "rows", FULL_CM),
        ("game135", ["game135"], None, "normal", "one", WIDE_CM),
        ("zones128", ["zones128"], None, "normal", "one", WIDE_CM),
        ("mux24128", ["mux24128"], None, "normal", "one", HALF_CM),
        ("hasty128", ["hasty128"], None, "normal", "one", HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, *_r in FIGS}
WIDTH = {k: f[-1] for f in FIGS for k in [f[0]]}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig29_{NUMBER[key]:02d}_{key}.png")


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
    gal = os.path.join(HERE, "..", "gallery", "ch29")
    os.makedirs(gal, exist_ok=True)
    for key, srcs, crop, geometry, layout, width in FIGS:
        im = picture(srcs, crop, geometry, layout)
        colour = picture(srcs, crop, geometry, layout, colour=True)
        w, h = im.size
        f = factor(w, width)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(
            os.path.join(gal, f"fig29_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (width / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
