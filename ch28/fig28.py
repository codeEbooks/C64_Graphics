#!/usr/bin/env python3
"""fig28.py -- the figures of chapter 28, as the book prints them, and their
colour originals for the gallery.

    python3 fig28.py

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7). The two figures of a pair are the same size.

Some figures put several photographs side by side, the same part of each,
four columns (or rows) of white between them: the frames of a film, read
from left to right.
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


WINDOW = ((55, 246), (31, 334))             # 24 rows, 38 columns
PLAY = ((55, 198), (31, 334))               # eight.asm's play area
MARK = ((190, 207), (296, 391))             # the right border round line 198, debug
CUT = ((183, 246), (31, 230))               # the last play rows, the band, the panel
FILM_BANDS = ((51, 250), (31, 62))          # parallax.asm: the left of each band
FILM_WALL = ((55, 102), (56, 103))          # charpar.asm: a pillar and the wall
FILM_STARS = ((56, 116), (56, 104))         # stars.asm: a sprite, near and far stars
LEGS = ["eight135", "eight150", "eight166", "eight182", "eight198", "eight214",
        "eight231", "eight239"]
# key: (photographs, part, geometry, layout, width in cm), in the order the text cites them
FIGS = [("vertical104", ["vertical104"], None, "normal", "one", WIDE_CM),
        ("mark5", ["vertical106d"], MARK, "debug", "one", HALF_CM),
        ("mark6", ["vertical105d"], MARK, "debug", "one", HALF_CM),
        ("legs", LEGS, PLAY, "normal", "grid", FULL_CM),
        ("eight167", ["eight167"], None, "normal", "one", WIDE_CM),
        ("band7", ["eight167d"], CUT, "debug", "one", HALF_CM),
        ("band6", ["eight168d"], CUT, "debug", "one", HALF_CM),
        ("parallax128", ["parallax128"], None, "normal", "one", WIDE_CM),
        ("bands", [f"parallax{n}" for n in range(128, 137)], FILM_BANDS, "normal", "film",
         FULL_CM),
        ("wall", [f"charpar{n}" for n in range(128, 133)], FILM_WALL, "normal", "film",
         FULL_CM),
        ("stars128", ["stars128"], None, "normal", "one", WIDE_CM),
        ("stars", [f"stars{n}" for n in range(128, 133)], FILM_STARS, "normal", "film",
         FULL_CM),
        ("jumpy173", ["jumpy173"], CUT, "normal", "one", HALF_CM),
        ("jumpy174", ["jumpy174"], CUT, "normal", "one", HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, *_r in FIGS}
WIDTH = {k: f[-1] for f in FIGS for k in [f[0]]}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig28_{NUMBER[key]:02d}_{key}.png")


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
    if layout == "grid":
        return film(ims, box, across=4)
    return film(ims, box)


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch28")
    os.makedirs(gal, exist_ok=True)
    for key, srcs, crop, geometry, layout, width in FIGS:
        im = picture(srcs, crop, geometry, layout)
        colour = picture(srcs, crop, geometry, layout, colour=True)
        w, h = im.size
        f = factor(w, width)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(
            os.path.join(gal, f"fig28_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (width / 2.54):.0f} dpi",
              f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
