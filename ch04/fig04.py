#!/usr/bin/env python3
"""fig04.py -- the figures of chapter 4, as the book prints them, and their
colour originals for the gallery.

    python3 fig04.py

Every figure is a photograph from shots/, printed in grey with
tools/grey.py, whole or a part of it named in the caption, cut on cell
boundaries of the window. One is made of six photographs: the same part,
where the bar begins, of six consecutive frames of bar_irq.prg, one under
the other, with three rows of black between them. Each figure is enlarged by a
whole number, pixel by pixel, to at least 300 dpi at its printed width. The
originals, whole, go to ../gallery/ch04 under the figure's number.
"""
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
import cap04 as C              # noqa: E402

HALF_CM, SINGLE_CM, FULL_CM = 7.44, 10.0, 15.29
SPRITE_CELLS = (17, 11, 6, 4)                  # the sprite and a cell around it
STACK = [f"bar_irq_f{f}" for f in list(C.SERIES)[:6]]
STACK_PART = (0, 147, 256, 154)                # columns 0-255, lines 147-153: where the bar begins
STACK_GAP = 3                                  # rows of black between two frames
# key, photograph (or a list of them, for the stack), part, printed width;
# in the order the text cites them
FIGS = [("typed", "typed", None, SINGLE_CM),
        ("hello", "hello", None, HALF_CM),
        ("pokes", "pokes_bas", None, HALF_CM),
        ("sprite", "sprite", None, HALF_CM),
        ("sprite_zoom", "sprite", SPRITE_CELLS, HALF_CM),
        ("bar", "bar", None, HALF_CM),
        ("bar_debug", "bar_debug", None, HALF_CM),
        ("trembles", STACK, STACK_PART, FULL_CM),
        ("gone", "bar_irq_gone", None, HALF_CM),
        ("flood", "bar_irq_flood", None, HALF_CM),
        ("twice", "bar_twice", None, HALF_CM),
        ("top", "bar_top", None, HALF_CM)]
NUMBER = {k: n for n, (k, *_r) in enumerate(FIGS, start=1)}


def factor(width_px, width_cm):
    return math.ceil(300 * (width_cm / 2.54) / width_px)


def path(key):
    return os.path.join(HERE, "figures", f"fig04_{NUMBER[key]:02d}_{key}.png")


def source(shot):
    return os.path.join(HERE, "shots", shot + ".png")


def stack(shots, box):
    parts = [G.grey(source(s)).crop(box) for s in shots]
    w, h = parts[0].size
    out = Image.new("L", (w, len(parts) * h + (len(parts) - 1) * STACK_GAP), 0)
    for k, p in enumerate(parts):
        out.paste(p, (0, k * (h + STACK_GAP)))
    return out


def main():
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    gal = os.path.join(HERE, "..", "gallery", "ch04")
    os.makedirs(gal, exist_ok=True)
    for key, shot, part, cm in FIGS:
        if isinstance(shot, list):
            im = stack(shot, part)
            for k, s in enumerate(shot):
                shutil.copy(source(s), os.path.join(gal, f"fig04_{NUMBER[key]:02d}_{key}_{k + 1}.png"))
        else:
            im = G.grey(source(shot))
            if part:
                c, r, w, h = part
                x0, y0 = M.WINDOW_X0 + 8 * c, M.WINDOW_Y0 + 8 * r
                im = im.crop((x0, y0, x0 + 8 * w, y0 + 8 * h))
            shutil.copy(source(shot), os.path.join(gal, f"fig04_{NUMBER[key]:02d}_{key}.png"))
        w, h = im.size
        f = factor(w, cm)
        im.resize((w * f, h * f), Image.NEAREST).save(path(key))
        print(os.path.basename(path(key)), f"x{f}", f"{w * f / (cm / 2.54):.0f} dpi")


if __name__ == "__main__":
    main()
