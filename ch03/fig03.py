#!/usr/bin/env python3
"""fig03.py -- the figures of chapter 3, as the book prints them, and their
colour originals for the gallery.

    python3 fig03.py

Every figure is a photograph from shots/ (one from ../instr/shots) printed
in grey with tools/grey.py; the last is the same test card printed as an
index photograph, hatched, with its legend: the two ways this book prints a
photograph, side by side with the first figure. Some figures are a part of
the photograph, named in the caption, cut on cell boundaries of the window.
Each is enlarged by a whole number, pixel by pixel, to at least 300 dpi at
its printed width. The originals, whole, go to ../gallery/ch03 under the
figure's number.
"""
import json
import math
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as G               # noqa: E402
import meas as M               # noqa: E402
import gen03                   # noqa: E402

HALF_CM, SINGLE_CM, FULL_CM = 7.44, 10.0, 15.29
COUNTER = (7, gen03.COUNT_AT[0], 22, 1)       # the counter's row: columns 7-28
INSTR = os.path.join(HERE, "..", "instr", "shots")


def clock_pair():
    """the two photographs of the clock with the lowest and the highest count"""
    m = json.load(open(os.path.join(HERE, "meas03.json")))
    runs = sorted(m["unfixed"]["clock"], key=lambda r: r["counter"])
    return runs[0]["name"], runs[-1]["name"]


LOW, HIGH = clock_pair() if os.path.exists(os.path.join(HERE, "meas03.json")) else ("lab_clock1", "lab_clock2")
# key, photograph, part (cells of the window: column, row, columns, rows; or
# None for the whole photograph), printed width, how it is printed; in the
# order the text cites them
FIGS = [("lab", "lab", None, SINGLE_CM, "grey"),
        ("lab_text", "lab_text", None, SINGLE_CM, "grey"),
        ("clock_low", LOW, COUNTER, HALF_CM, "grey"),
        ("clock_high", HIGH, COUNTER, HALF_CM, "grey"),
        ("lab_full", "lab_full", None, HALF_CM, "grey"),
        ("lab_debug", "lab_debug", None, HALF_CM, "grey"),
        ("where", "where_debug", None, FULL_CM, "grey"),
        ("instrument", os.path.join(INSTR, "cycles_s0"), (0, 0, 40, 18), SINGLE_CM, "grey"),
        ("lab_index", "lab", None, SINGLE_CM, "index")]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}
PART = {k: part for k, _s, part, _w, _h in FIGS}
SHOT = {k: s for k, s, *_r in FIGS}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig03_{NUMBER[key]:02d}_{key}.png")


def source(shot):
    return (shot if os.path.isabs(shot) else os.path.join(HERE, "shots", shot)) + ".png"


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch03")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm, how in FIGS:
        src = source(shot)
        if how == "index":
            w = Image.open(src).width
            G.index_photo(src, path(key), factor(w, cm))
            f = factor(w, cm)
        else:
            im = G.grey(src)
            if part:
                c, r, w, h = part
                x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
                im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
            w, h = im.size
            f = factor(w, cm)
            im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        shutil.copy(src, os.path.join(gal, f"fig03_{NUMBER[key]:02d}_{key}.png"))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
