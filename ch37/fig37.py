#!/usr/bin/env python3
"""fig37.py -- the figures of chapter 37, as the book prints them, and their
colour originals for the gallery.

    python3 fig37.py            (after meas37.py)

The rules of chapters 8-14 (ch14/fig14.py): every photograph is printed
whole or in a part named in the caption, enlarged by a whole number, pixel
by pixel, to at least 300 dpi at its printed width, in the greys of the 6569
(chapter 7).
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import grey as GR              # noqa: E402
import gen37 as G              # noqa: E402

HALF_CM, FULL_CM = 7.44, 15.29
WIDE_CM = 12.0                  # a whole photograph alone
X0, LINE0 = 8, 16               # the photograph's column of X 0 and the line of its first row


def part(lines, xs):
    """lines lines[0]-lines[1] and X xs[0]-xs[1] of a photograph, as a box"""
    return (xs[0] + X0, lines[0] - LINE0, xs[1] + 1 + X0, lines[1] + 1 - LINE0)


STAIR_COLUMNS = 22              # columns 0-21 and the border to their left
STAIR = ((G.STAIR[0] - 4, G.STAIR[-1]), (16, 24 + 8 * STAIR_COLUMNS - 1))
# key: (sources, part, layout, width in cm), in the order the text cites them
FIGS = [("stair", ["ghost"], STAIR, "one", FULL_CM),
        ("lightpen", ["lightpen"], None, "one", WIDE_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig37_{NUMBER[key]:02d}_{key}.png")


def source(src):
    return os.path.join(HERE, "shots", src + ".png")


def picture(srcs, crop, layout, colour=False):
    assert layout == "one" and len(srcs) == 1
    im = Image.open(source(srcs[0])).convert("RGB") if colour else GR.grey(source(srcs[0]))
    return im.crop(part(*crop)) if crop else im


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch37")
    os.makedirs(gal, exist_ok=True)
    for key, srcs, crop, layout, width in FIGS:
        colour = picture(srcs, crop, layout, colour=True)
        name = f"fig37_{NUMBER[key]:02d}_{key}.png"
        im = picture(srcs, crop, layout)
        w, h = im.size
        f = factor(w, width)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        colour.resize((w * f, h * f), Image.NEAREST).save(os.path.join(gal, name))
        print(name, f"x{f}", f"{w * f / (width / 2.54):.0f} dpi", f"{w * f}x{h * f}")


if __name__ == "__main__":
    main()
