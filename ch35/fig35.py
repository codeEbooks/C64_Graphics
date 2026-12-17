#!/usr/bin/env python3
"""fig35.py -- the figures of chapter 35, as the book prints them, and their
colour originals for the gallery.

    python3 fig35.py            (after meas35.py)

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7); a part about colours as an index photograph, with a hatch on
the higher-numbered colour of each pair of equal grey and a legend. The two
figures of a pair are the same size.

A film puts the same part of several photographs side by side, or one under
the other, four lines of white between them.
"""
import json
import math
import os
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR              # noqa: E402
import gen35 as G              # noqa: E402

HALF_CM, FULL_CM = 7.44, 15.29
WIDE_CM = 12.0                  # a whole photograph alone
GAP = 4
X0, LINE0 = 8, 16               # the photograph's column of X 0 and the line of its first row
MEAS = json.load(open(os.path.join(HERE, "meas35.json")))


def part(lines, xs):
    """lines lines[0]-lines[1] and X xs[0]-xs[1] of a photograph, as a box"""
    return (xs[0] + X0, lines[0] - LINE0, xs[1] + 1 + X0, lines[1] + 1 - LINE0)


WINDOW = ((51, 250), (24, 343))                 # the whole window
LETTERS = ((G.OVER_Y - 2, G.OVER_Y + G.ROW_H + 2), (G.LOGO_X, G.LOGO_X + 95))
J = G.YS[1]
JOIN = ((J - 6, J + 5), (G.LOGO_X, G.LOGO_X + 191))
EDGES = ((G.MIXED_LINES["hires"] - 5, G.MIXED_LINES["text"] + 9), (24, 183))
BLEND_BANDS = 3                                  # the first three pairs: enough to see
BLEND = ((51 + G.PAIR_TOP, 51 + G.PAIR_TOP + G.PAIR_H * BLEND_BANDS - 5),
         (24 + 2 * G.PANEL_C[0], 343))
# key: (sources, part, layout, how, width in cm), in the order the text cites them
FIGS = [("overlay", ["overlay"], None, "one", "grey", WIDE_CM),
        ("letters", ["overlay"], LETTERS, "one", "grey", FULL_CM),
        ("rows", ["rows"], None, "one", "grey", WIDE_CM),
        ("join", ["rows", "early"], JOIN, "rows", "grey", FULL_CM),
        ("frame_a", ["interlace128"], WINDOW, "one", "index", HALF_CM),
        ("frame_b", ["interlace129"], WINDOW, "one", "index", HALF_CM),
        ("mixed", ["mixed"], None, "one", "grey", WIDE_CM),
        ("edges", ["mixed"], EDGES, "one", "grey", FULL_CM),
        ("dither", ["dither"], None, "one", "grey", WIDE_CM),
        ("blend", ["dither"], BLEND, "one", "index", HALF_CM),
        ("flicker_a", ["flicker128"], WINDOW, "one", "grey", HALF_CM),
        ("flicker_b", ["flicker129"], WINDOW, "one", "grey", HALF_CM)]
PAIRS = [("frame_a", "frame_b"), ("flicker_a", "flicker_b")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
SOURCE = {k: s for k, s, *_r in FIGS}
WIDTH = {f[0]: f[-1] for f in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig35_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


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
    gal = os.path.join(HERE, "..", "gallery", "ch35")
    os.makedirs(gal, exist_ok=True)
    sizes = {}
    for key, srcs, crop, layout, how, width in FIGS:
        colour = picture(srcs, crop, layout, colour=True)
        name = f"fig35_{NUMBER[key]:02d}_{key}.png"
        if how == "index":
            with tempfile.TemporaryDirectory() as td:
                p = os.path.join(td, "part.png")
                colour.save(p)
                f = factor(colour.width, width)
                GR.index_photo(p, path(key), f, legend=True,
                               legend_factor=factor(384, HALF_CM))
            w, h = colour.size
            sizes[key] = Image.open(path(key)).size
        else:
            im = picture(srcs, crop, layout)
            w, h = im.size
            f = factor(w, width)
            im.resize((w * f, h * f), Image.NEAREST).save(path(key))
            sizes[key] = (w * f, h * f)
        colour.resize((w * f, h * f), Image.NEAREST).save(os.path.join(gal, name))
        print(name, f"x{f}", f"{w * f / (width / 2.54):.0f} dpi", f"{w * f}x{h * f}")
    for a, b in PAIRS:
        assert WIDTH[a] == WIDTH[b] and sizes[a] == sizes[b], (a, b)


if __name__ == "__main__":
    main()
