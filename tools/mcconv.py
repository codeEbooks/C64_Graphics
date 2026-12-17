#!/usr/bin/env python3
"""mcconv.py -- the book's converter (chapter 13): a picture in RGB, 320 or
160 pixels across and 200 down, to the multicolour bitmap, in the Koala
format: a load address of $6000, 8,000 bytes of bitmap, 1,000 screen bytes,
1,000 bytes of Color RAM and the background, 10,003 bytes in all.

    python3 mcconv.py IN.png OUT.koa [--background N] [--fixes FILE]
                      [--report FILE] [--preview OUT.png] [--dither]

The steps, in this order:

  1. wide pixels: a picture 320 across loses every other column's colour,
     each pair of pixels averaged into one; 160 across is kept as it is;
  2. sixteen colours: each wide pixel takes the nearest colour of the
     palette the book photographs with (pepto, chapter 7), by the distance
     between the two in RGB; with --dither, after a nudge by the Bayer
     matrix of chapter 12 (dither() below), so that a colour between two of
     the palette becomes a pattern of both;
  3. the fixes, if a file of them is given: one a line, "row column from to",
     and in that cell every pixel of colour `from` becomes `to`;
  4. the background: every one of the sixteen is tried, and the one kept is
     the one that leaves the fewest cells with more than three colours of
     their own; of those, the one that changes the picture least;
  5. each cell keeps its own colours if it has three or fewer. With more, it
     keeps the three that change the picture least, tried three by three,
     and every other pixel takes the nearest of the four it has;
  6. the places: the cell's commonest colour goes to Color RAM, pair 11, the
     next to the screen byte's high nybble, pair 01, the next to its low
     nybble, pair 10; a place left over holds the background;
  7. the report: the background and why, the cells by the number of their
     own colours, and every cell that had too many, with what it lost.

"Changes the picture least" is the sum, over the cell's pixels, of the
squared distance in RGB between the wide pixel of step 1 and the colour it
gets. Nothing is random: the same picture gives the same bytes.
"""
import argparse
import itertools
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meas as M                # noqa: E402

PALETTE = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in M.PALETTE], float)
NAMES = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow",
         "orange", "brown", "light red", "dark grey", "grey", "light green",
         "light blue", "light grey"]
LOAD = 0x6000                    # Koala's load address
BITMAP, SCREEN, COLOUR, BACK = 0, 8000, 9000, 10000     # offsets after the load address
SIZE = 10003                     # with the load address


def wide(rgb):
    """step 1: an array H x W x 3 -> 200 x 160 x 3, floats"""
    a = np.asarray(rgb, float)
    assert a.shape[0] == 200 and a.shape[1] in (160, 320), a.shape
    if a.shape[1] == 320:
        a = (a[:, 0::2] + a[:, 1::2]) / 2
    return a


def distances(a):
    """the squared distance of every wide pixel to every colour: 200 x 160 x 16"""
    return ((a[:, :, None, :] - PALETTE[None, None, :, :]) ** 2).sum(-1)


# the squared distance between every two colours of the palette: 16 x 16
APART = ((PALETTE[:, None, :] - PALETTE[None, :, :]) ** 2).sum(-1)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])


def nearest(d):
    """step 2: the nearest colour of each wide pixel; a tie goes to the lower number"""
    return d.argmin(-1)


SPREAD = 48                      # --dither: the reach of the Bayer matrix, in RGB


def dither(a):
    """step 2 with --dither: before the nearest colour is found, each wide pixel
    is moved by the 4 x 4 Bayer matrix of chapter 12, from -SPREAD/2 to
    +SPREAD/2 on all three channels: a colour between two of the palette
    comes out as a pattern of both"""
    y, x = np.mgrid[0:200, 0:160]
    shift = ((BAYER[y & 3, x & 3] + 0.5) / 16 - 0.5) * SPREAD
    return nearest(distances(a + shift[:, :, None]))


def read_fixes(path):
    out = []
    for line in open(path):
        line = line.split("#")[0].split()
        if line:
            r, c, a, b = (int(v) for v in line)
            out.append((r, c, a, b))
    return out


def apply_fixes(idx, fixes):
    """step 3: in cell (row, column), colour a becomes b; returns the pixels changed"""
    idx = idx.copy()
    changed = 0
    for r, c, a, b in fixes:
        cell = idx[8 * r:8 * r + 8, 4 * c:4 * c + 4]
        changed += int((cell == a).sum())
        cell[cell == a] = b
    return idx, changed


def cell_choice(idx_cell, d_cell, bg):
    """step 5 for one cell: (its own colours, kept, the error, the colour each
    pixel gets). idx_cell 8 x 4, d_cell 8 x 4 x 16"""
    count = {}
    for k in idx_cell.ravel():
        if k != bg:
            count[int(k)] = count.get(int(k), 0) + 1
    own = sorted(count, key=lambda k: (-count[k], k))
    if len(own) <= 3:
        return own, own, None, idx_cell
    best = None
    for three in itertools.combinations(sorted(own), 3):
        allowed = [bg, *three]
        # a pixel of an allowed colour keeps it; any other takes the nearest of the four
        alt = np.array(allowed)[d_cell[:, :, allowed].argmin(-1)]
        got = np.where(np.isin(idx_cell, allowed), idx_cell, alt)
        err = float(np.take_along_axis(d_cell, got[:, :, None], -1).sum())
        if best is None or err < best[0]:
            best = (err, three, got)
    err, three, got = best
    after = {k: int((got == k).sum()) for k in three}
    kept = sorted(three, key=lambda k: (-after[k], k))
    return own, kept, err, got


def own_counts(idx, bg):
    """{n: cells with n colours of their own} with this background"""
    out = {}
    for r in range(25):
        for c in range(40):
            n = len(set(np.unique(idx[8 * r:8 * r + 8, 4 * c:4 * c + 4]).tolist()) - {bg})
            out[n] = out.get(n, 0) + 1
    return out


def try_background(idx, d, bg):
    """(cells over the limit, the error of the limit) with background bg"""
    over, error = 0, 0.0
    for r in range(25):
        for c in range(40):
            ic = idx[8 * r:8 * r + 8, 4 * c:4 * c + 4]
            if len(set(np.unique(ic).tolist()) - {bg}) > 3:
                over += 1
                own, _k, err, got = cell_choice(ic, d[8 * r:8 * r + 8, 4 * c:4 * c + 4], bg)
                error += err
    return over, error


def choose_background(idx, d):
    """step 4: {bg: (over, error)} and the one kept"""
    tried = {bg: try_background(idx, d, bg) for bg in range(16)}
    best = min(tried, key=lambda bg: (tried[bg][0], tried[bg][1], bg))
    return best, tried


def convert(rgb, background=None, fixes=(), dithered=False):
    """the whole conversion: a dict with the Koala bytes and everything the
    report says"""
    a = wide(rgb)
    d = distances(a)
    idx0 = dither(a) if dithered else nearest(d)
    idx, fixed = apply_fixes(idx0, fixes)
    d = APART[idx]                  # from here on, the distance to the colour of step 2 or 3
    tried = None
    if background is None:
        background, tried = choose_background(idx, d)
    bg = background
    final = idx.copy()
    bitmap, screen, colour = bytearray(8000), bytearray(1000), bytearray(1000)
    cells, over = {}, []
    for r in range(25):
        for c in range(40):
            ys, xs = slice(8 * r, 8 * r + 8), slice(4 * c, 4 * c + 4)
            own, kept, err, got = cell_choice(idx[ys, xs], d[ys, xs], bg)
            final[ys, xs] = got
            cells[len(own)] = cells.get(len(own), 0) + 1
            if err is not None:
                lost = {k: int((idx[ys, xs] == k).sum()) for k in own if k not in kept}
                went = {}
                for k in lost:
                    for v in got[idx[ys, xs] == k].ravel():
                        went[(k, int(v))] = went.get((k, int(v)), 0) + 1
                over.append({"row": r, "column": c,
                             "own": {k: int((idx[ys, xs] == k).sum()) for k in own},
                             "kept": kept, "went": went, "pixels": sum(lost.values())})
            slot = {bg: 0}
            for pair, k in zip((3, 1, 2), kept):
                slot[k] = pair
            place = {p: k for k, p in slot.items()}
            n = 40 * r + c
            screen[n] = place.get(1, bg) << 4 | place.get(2, bg)
            colour[n] = place.get(3, bg)
            for line in range(8):
                v = 0
                for x in range(4):
                    v = v << 2 | slot[int(got[line, x])]
                bitmap[8 * n + line] = v
    data = bytes([LOAD & 255, LOAD >> 8]) + bytes(bitmap) + bytes(screen) + bytes(colour) \
        + bytes([bg])
    assert len(data) == SIZE
    d0 = distances(a)
    q0 = np.take_along_axis(d0, idx0[:, :, None], -1)[:, :, 0]
    q1 = np.take_along_axis(d0, final[:, :, None], -1)[:, :, 0]
    return {"koala": data, "background": bg, "tried": tried, "cells": cells, "over": over,
            "nearest": idx0, "final": final, "fixed_pixels": fixed,
            "changed": int((final != idx).sum()),
            "distance_nearest": float(np.sqrt(q0).mean()),
            "distance_final": float(np.sqrt(q1).mean())}


def decode(koala):
    """a Koala file -> the 200 x 160 colours it shows"""
    assert len(koala) == SIZE and koala[0] == LOAD & 255 and koala[1] == LOAD >> 8
    b = koala[2:]
    bg = b[BACK] & 15
    out = np.zeros((200, 160), np.uint8)
    for n in range(1000):
        r, c = divmod(n, 40)
        s, k = b[SCREEN + n], b[COLOUR + n] & 15
        src = (bg, s >> 4, s & 15, k)
        for line in range(8):
            v = b[BITMAP + 8 * n + line]
            for x in range(4):
                out[8 * r + line, 4 * c + x] = src[v >> (6 - 2 * x) & 3]
    return out


def preview(colours):
    """200 x 160 colours -> an RGB picture 320 x 200, each wide pixel twice"""
    rgb = PALETTE.astype(np.uint8)[colours]
    return Image.fromarray(np.repeat(rgb, 2, axis=1))


def report(res):
    L = []
    if res["tried"]:
        L.append("background   cells over the limit   error of the limit")
        for bg in range(16):
            o, e = res["tried"][bg]
            mark = "  <- kept" if bg == res["background"] else ""
            L.append(f"{bg:3d} {NAMES[bg]:<12} {o:6d} {e:22.0f}{mark}")
    L.append(f"background: {res['background']}, {NAMES[res['background']]}")
    L.append("cells by colours of their own: " +
             ", ".join(f"{n}: {res['cells'][n]}" for n in sorted(res["cells"])))
    if res["fixed_pixels"]:
        L.append(f"fixes: {res['fixed_pixels']} pixels changed by hand")
    L.append(f"cells over the limit: {len(res['over'])}")
    for o in res["over"]:
        own = ", ".join(f"{k} ({v})" for k, v in o["own"].items())
        went = ", ".join(f"{v} of {a} to {b}" for (a, b), v in sorted(o["went"].items()))
        L.append(f"  row {o['row']:2d} column {o['column']:2d}: {own}; kept "
                 f"{', '.join(map(str, o['kept']))}; {went}")
    L.append(f"pixels changed by the limit: {res['changed']} of 32000")
    L.append(f"mean distance in RGB: {res['distance_nearest']:.2f} after step 2, "
             f"{res['distance_final']:.2f} at the end")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("koa")
    ap.add_argument("--background", type=int)
    ap.add_argument("--fixes")
    ap.add_argument("--report")
    ap.add_argument("--preview")
    ap.add_argument("--dither", action="store_true")
    a = ap.parse_args()
    rgb = Image.open(a.png).convert("RGB")
    res = convert(rgb, a.background, read_fixes(a.fixes) if a.fixes else (), a.dither)
    open(a.koa, "wb").write(res["koala"])
    assert (decode(res["koala"]) == res["final"]).all()
    text = report(res)
    if a.report:
        open(a.report, "w").write(text)
    if a.preview:
        preview(res["final"]).save(a.preview)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
