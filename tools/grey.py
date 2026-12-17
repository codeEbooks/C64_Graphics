#!/usr/bin/env python3
"""grey.py -- how this book prints a photograph in black and white.

    python3 grey.py PHOTO.png OUT.png [--index] [--factor N]

The book is printed in black ink (scheda, section 9.5), so every photograph
is printed in one of two ways:

  * the grey photograph: each of the sixteen colours becomes the grey that
    VICE's model of the 6569 gives it with the colour turned off (meas.GREY,
    measured in chapter 7). It is what a monochrome monitor showed, and the
    checkup proves it is the very picture VICE takes at saturation 0;
  * the index photograph, for figures where the reader must tell two colours
    apart: the same greys, and on the higher-numbered colour of each of the
    seven pairs of equal luminance a diagonal hatch, with a legend of the
    colours that appear.

A photograph must use the book's palette (pepto-pal): a pixel of any other
colour stops the conversion, because it would mean the wrong palette.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meas as M

RGB = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in M.PALETTE]
INDEX = {rgb: c for c, rgb in enumerate(RGB)}
PAIRS = [(6, 9), (2, 11), (4, 8), (12, 14), (5, 10), (3, 15), (7, 13)]
HATCHED = {max(p) for p in PAIRS}            # 9 11 8 14 10 15 13
HATCH_PERIOD, HATCH_WIDTH = 9, 3             # print pixels (393 dpi: 0.58 and 0.19 mm)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def indices(src):
    """the photograph as colour numbers, row by row"""
    im = Image.open(src).convert("RGB")
    w, h = im.size
    data = list(im.getdata())
    try:
        idx = [INDEX[p] for p in data]
    except KeyError as e:
        sys.exit(f"{src}: a pixel of {e} is not in the book's palette")
    return idx, w, h


def grey(src, dst=None):
    idx, w, h = indices(src)
    out = Image.new("L", (w, h))
    out.putdata([M.GREY[c] for c in idx])
    if dst:
        out.save(dst)
    return out


def hatch_value(c):
    g = M.GREY[c]
    return g + 100 if g < 128 else g - 100


def index_photo(src, dst, factor=3, legend=True, legend_factor=None):
    """the index photograph, enlarged `factor` times, with its legend, drawn
    at `legend_factor` (by default the same): a narrow part of a photograph,
    enlarged more, keeps the legend of a whole one (chapter 11)"""
    idx, w, h = indices(src)
    W, H = w * factor, h * factor
    body = Image.new("L", (W, H))
    px = body.load()
    for y in range(h):
        for x in range(w):
            c = idx[y * w + x]
            g = M.GREY[c]
            for j in range(factor):
                for i in range(factor):
                    X, Y = x * factor + i, y * factor + j
                    v = g
                    if c in HATCHED and (X + Y) % HATCH_PERIOD < HATCH_WIDTH:
                        v = hatch_value(c)
                    px[X, Y] = v
    if not legend:
        body.save(dst)
        return dst, factor
    present = sorted(set(idx))
    lf = legend_factor or factor
    font = ImageFont.truetype(FONT, 11 * lf)
    sw = 14 * lf                              # a swatch, in print pixels
    gap = 4 * lf
    cell = sw + gap + 24 * lf                 # swatch, gap, number
    per_row = max(1, W // cell)
    rows = (len(present) + per_row - 1) // per_row
    LH = rows * (sw + gap) + gap
    out = Image.new("L", (W, H + LH), 255)
    out.paste(body, (0, 0))
    d = ImageDraw.Draw(out)
    x0 = (W - min(len(present), per_row) * cell) // 2
    for k, c in enumerate(present):
        r, i = divmod(k, per_row)
        X = x0 + i * cell
        Y = H + gap + r * (sw + gap)
        for yy in range(sw):
            for xx in range(sw):
                v = M.GREY[c]
                if c in HATCHED and (X + xx + Y + yy) % HATCH_PERIOD < HATCH_WIDTH:
                    v = hatch_value(c)
                out.putpixel((X + xx, Y + yy), v)
        d.rectangle([X, Y, X + sw - 1, Y + sw - 1], outline=0, width=max(1, lf // 2))
        d.text((X + sw + gap, Y + sw // 2), str(c), fill=0, font=font, anchor="lm")
    out.save(dst)
    return dst, factor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--index", action="store_true")
    ap.add_argument("--factor", type=int, default=3)
    a = ap.parse_args()
    if a.index:
        index_photo(a.src, a.dst, a.factor)
    else:
        grey(a.src, a.dst)
    print(a.dst)


if __name__ == "__main__":
    main()
