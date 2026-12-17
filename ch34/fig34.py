#!/usr/bin/env python3
"""fig34.py -- the figures of chapter 34, as the book prints them, and their
colour originals for the gallery.

    python3 fig34.py            (after meas34.py)

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7); a part about colours as an index photograph, with a hatch on
the higher-numbered colour of each pair of equal grey and a legend. The two
figures of a pair are the same size. One figure is not a photograph:
planet.png, the converters' input, drawn by gen34.py in the palette's own
colours, and printed in the same greys.

A film puts the same part of several photographs side by side, or one under
the other, four lines of white between them.
"""
import json
import math
import os
import shutil
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR              # noqa: E402

HALF_CM, FULL_CM = 7.44, 15.29
WIDE_CM = 12.0                  # a whole photograph alone
GAP = 4
X0, LINE0 = 8, 16               # the photograph's column of X 0 and the line of its first row
MEAS = json.load(open(os.path.join(HERE, "meas34.json")))


def part(lines, xs):
    """lines lines[0]-lines[1] and X xs[0]-xs[1] of a photograph, as a box"""
    return (xs[0] + X0, lines[0] - LINE0, xs[1] + 1 + X0, lines[1] + 1 - LINE0)


def cells(rows, cols):
    """rows and columns of cells of the window, as (lines, X)"""
    return ((51 + 8 * rows[0], 51 + 8 * rows[1] + 7), (24 + 8 * cols[0], 24 + 8 * cols[1] + 7))


EDGE = ((51, 62), (24, 87))                     # lines 51-62, characters 0-7
CYCLES = ((51, 58), (24, 87))                   # lines 51-58, characters 0-7
MOON = ((75, 122), (24, 87))                    # the moon's lines, characters 0-7
FIRSTS = ((51, 56), (24, 103))                  # lines 51-56, characters 0-9
WINDOW = ((51, 250), (24, 343))                 # the whole window: the picture alone
WORST = cells(MEAS["koala_worst"]["rows"], MEAS["koala_worst"]["columns"])
HIRES = cells(MEAS["hires_worst"]["rows"], MEAS["hires_worst"]["columns"])
# key: (sources, part, layout, how, width in cm), in the order the text cites them
FIGS = [("lines", ["lines"], None, "one", "grey", WIDE_CM),
        ("edge", ["lines"], EDGE, "one", "index", FULL_CM),
        ("cycles", ["lines13", "lines", "lines15", "lines16"], CYCLES, "rows", "grey", FULL_CM),
        ("planet", ["planet.png"], None, "one", "grey", HALF_CM),
        ("koala", ["koala"], WINDOW, "one", "grey", HALF_CM),
        ("fli", ["fli"], None, "one", "grey", WIDE_CM),
        ("worst", ["koala", "fli"], WORST, "side", "grey", FULL_CM),
        ("moon", ["flibug", "fli"], MOON, "side", "grey", FULL_CM),
        ("afli", ["afli"], None, "one", "grey", WIDE_CM),
        ("hires", ["fli", "afli"], HIRES, "side", "grey", FULL_CM),
        ("early", ["early"], None, "one", "grey", WIDE_CM),
        ("firsts", ["unstable128", "unstable129"], FIRSTS, "rows", "grey", FULL_CM)]
PAIRS = [("planet", "koala")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, *_r in FIGS}
WIDTH = {f[0]: f[-1] for f in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig34_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, src) if src.endswith(".png") else \
        os.path.join(HERE, "shots", src + ".png")


def film(images, box, across):
    parts = [im.crop(box) if box else im for im in images]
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
    return film(ims, box, across=1 if layout == "rows" else len(ims))


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch34")
    os.makedirs(gal, exist_ok=True)
    sizes = {}
    for key, srcs, crop, layout, how, width in FIGS:
        colour = picture(srcs, crop, layout, colour=True)
        name = f"fig34_{NUMBER[key]:02d}_{key}.png"
        if how == "index":
            with tempfile.TemporaryDirectory() as td:
                p = os.path.join(td, "part.png")
                colour.save(p)
                f = factor(colour.width, width)
                GR.index_photo(p, path(key), f, legend=True,
                               legend_factor=factor(384, HALF_CM))
            w, h = colour.size
        else:
            im = picture(srcs, crop, layout)
            w, h = im.size
            f = factor(w, width)
            im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(os.path.join(gal, name))
        sizes[key] = (w * f, h * f)
        print(name, f"x{f}", f"{w * f / (width / 2.54):.0f} dpi", f"{w * f}x{h * f}")
    for a, b in PAIRS:
        assert WIDTH[a] == WIDTH[b] and sizes[a] == sizes[b], (a, b)
    shutil.copy(source("planet.png"), os.path.join(gal, "planet.png"))


if __name__ == "__main__":
    main()
