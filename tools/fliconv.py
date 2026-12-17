#!/usr/bin/env python3
"""fliconv.py -- chapter 34's converter: chapter 13's mcconv.py taken to FLI,
where each line of a cell has a screen byte of its own. A picture in RGB,
320 pixels across or 160, 200 down, to the book's FLI file: a load address
of $3C00, then the Color RAM (1,024 bytes, 1,000 used), the eight screens
(1,024 bytes each, 1,000 used), the bitmap (8,000 bytes) and the background,
17,219 bytes in all, every part where chapter 34's programs show it.

    python3 fliconv.py IN.png OUT.fli [--hires] [--no-cover] [--background N]
                       [--report FILE] [--preview OUT.png]

The steps, in this order:

  1. wide pixels and sixteen colours, as mcconv.py's steps 1 and 2; with
     --hires the picture keeps all 320 columns;
  2. the background: the commonest colour of step 1 (--background to choose
     another). In multicolour it is the one colour every line can show for
     nothing: pair 00 of every byte;
  3. the lines that share a screen byte: lines 0-7 of a cell each have their
     own, screen k for line k, except in row 24, where lines 4-7 (the
     picture's lines 196-199) all show screen 4's, because no line after 247
     can be a bad line;
  4. multicolour: each cell's Color RAM colour, pair 11, is the one of the
     cell's own colours that changes the cell least; then each group of
     step 3 keeps its two commonest colours that are neither the background
     nor the Color RAM's, for pairs 01 and 10, and if it has more, the two
     that change it least, tried two by two. A pixel of a colour it cannot
     keep takes the nearest of the four it has.
     --hires: each group keeps the two of its colours that change it least,
     the commonest for bit 0, the next for bit 1;
  5. the cover (not with --hires, nor --no-cover): columns 0-2, where an FLI
     picture shows what the chip read instead of its screen bytes, are given
     pair 00 everywhere: the background;
  6. the report: the background, the groups that had more colours than they
     can show, the pixels changed, and the pixels the cover took.

"Changes least" is mcconv.py's: the sum of the squared distances in RGB
between the colour of step 1 and the colour a pixel gets. Nothing is random.
"""
import argparse
import itertools
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcconv as MC             # noqa: E402

LOAD = 0x3C00
COLOUR, SCREENS, BITMAP, BACK = 0x0000, 0x0400, 0x2400, 0x4340   # after the load address
SIZE = 2 + BACK + 1
COVER = 3                       # columns 0-2
LAST_BAD = 196                  # the picture's line 196 is raster line 247
assert SIZE == 17219 and LOAD + SCREENS == 0x4000 and LOAD + BITMAP == 0x6000


def groups(row):
    """step 3: the lines of a cell of `row` (0-7) that share a screen byte"""
    if 8 * row + 7 <= LAST_BAD:
        return [[k] for k in range(8)]
    n = LAST_BAD - 8 * row
    return [[k] for k in range(n)] + [list(range(n, 8))]


def full(rgb):
    """--hires's step 1: 200 x 320 x 3, floats"""
    a = np.asarray(rgb, float)
    assert a.shape[:2] == (200, 320), a.shape
    return a


def best_pair(idx, d, fixed):
    """the two colours a group keeps besides `fixed` (a list): (pair, error,
    colours given). idx: the group's colours, d: their distances, ... x 16"""
    count = {}
    for k in idx.ravel():
        if int(k) not in fixed:
            count[int(k)] = count.get(int(k), 0) + 1
    own = sorted(count, key=lambda k: (-count[k], k))
    if len(own) <= 2:
        return own, 0.0, idx
    best = None
    for two in itertools.combinations(sorted(own), 2):
        allowed = list(fixed) + list(two)
        alt = np.array(allowed)[d[..., allowed].argmin(-1)]
        got = np.where(np.isin(idx, allowed), idx, alt)
        err = float(np.take_along_axis(d, got[..., None], -1).sum())
        if best is None or err < best[1]:
            best = (two, err, got)
    two, err, got = best
    after = {k: int((got == k).sum()) for k in two}
    return sorted(two, key=lambda k: (-after[k], k)), err, got


def cell_mc(idx, d, bg, row):
    """step 4 for one multicolour cell, 8 x 4: (Color RAM, [pair of each
    group], error, groups over, the colours given, [colours of each group
    besides the background and Color RAM])"""
    own = {}
    for k in idx.ravel():
        if k != bg:
            own[int(k)] = own.get(int(k), 0) + 1
    cands = sorted(own) or [bg]
    best = None
    for k in cands:
        err, over, pairs, got = 0.0, 0, [], idx.copy()
        for g in groups(row):
            pair, e, gg = best_pair(idx[g], d[g], [bg, k])
            err += e
            over += len(set(idx[g].ravel().tolist()) - {bg, k}) > 2
            pairs.append(pair)
            got[g] = gg
        key = (err, -own.get(k, 0), k)
        if best is None or key < best[0]:
            best = (key, k, pairs, err, over, got)
    _key, k, pairs, err, over, got = best
    extra = [len(set(idx[g].ravel().tolist()) - {bg, k}) for g in groups(row)]
    return k, pairs, err, over, got, extra


def cell_hires(idx, d, row):
    """step 4 with --hires for one cell, 8 x 8: ([pair of each group], error,
    groups over, the colours given, [colours of each group])"""
    err, over, pairs, got = 0.0, 0, [], idx.copy()
    for g in groups(row):
        pair, e, gg = best_pair(idx[g], d[g], [])
        err += e
        over += len(set(idx[g].ravel().tolist())) > 2
        pairs.append(pair)
        got[g] = gg
    extra = [len(set(idx[g].ravel().tolist())) for g in groups(row)]
    return pairs, err, over, got, extra


def convert(rgb, background=None, cover=True, hires=False):
    """the whole conversion: a dict with the file's bytes and what the report
    says"""
    a = full(rgb) if hires else MC.wide(rgb)
    d0 = MC.distances(a)
    idx = MC.nearest(d0)
    d = MC.APART[idx]
    counts = np.bincount(idx.ravel(), minlength=16)
    bg = int(np.argmax(counts)) if background is None else background
    w = 8 if hires else 4
    final = idx.copy()
    bitmap = bytearray(8000)
    screens = [bytearray(1000) for _ in range(8)]
    colour = bytearray(1000)
    over, err, colours = 0, 0.0, {}
    for r in range(25):
        for c in range(40):
            ys, xs = slice(8 * r, 8 * r + 8), slice(w * c, w * c + w)
            if hires:
                pairs, e, o, got, extra = cell_hires(idx[ys, xs], d[ys, xs], r)
                k = 0
            else:
                k, pairs, e, o, got, extra = cell_mc(idx[ys, xs], d[ys, xs], bg, r)
            for n in extra:
                colours[n] = colours.get(n, 0) + 1
            over += o
            err += e
            n = 40 * r + c
            colour[n] = k
            for g, pair in zip(groups(r), pairs):
                if hires:
                    lo = pair[0] if pair else 0
                    hi = pair[1] if len(pair) > 1 else lo
                    code = {hi: 1}
                    code[lo] = 0
                else:
                    hi = pair[0] if pair else bg
                    lo = pair[1] if len(pair) > 1 else bg
                    code = {k: 3}
                    code.update({p: v for p, v in zip(pair, (1, 2))})
                    code[bg] = 0            # the background before all: pair 00
                for line in g:
                    screens[line][n] = hi << 4 | lo
                    v = 0
                    for x in range(w):
                        v = v << (1 if hires else 2) | code[int(got[line, x])]
                    bitmap[8 * n + line] = v
            final[ys, xs] = got
    covered = 0
    if cover and not hires:
        cols = slice(0, 4 * COVER)
        covered = int((final[:, cols] != bg).sum())
        final[:, cols] = bg
        for r in range(25):
            for c in range(COVER):
                n = 40 * r + c
                colour[n] = bg
                for line in range(8):
                    screens[line][n] = bg << 4 | bg
                    bitmap[8 * n + line] = 0
    body = bytearray(SIZE - 2)
    body[COLOUR:COLOUR + 1000] = colour
    for s in range(8):
        body[SCREENS + 0x400 * s: SCREENS + 0x400 * s + 1000] = screens[s]
    body[BITMAP:BITMAP + 8000] = bitmap
    body[BACK] = 0 if hires else bg
    data = bytes([LOAD & 255, LOAD >> 8]) + bytes(body)
    assert len(data) == SIZE
    q0 = np.take_along_axis(d0, idx[:, :, None], -1)[:, :, 0]
    q1 = np.take_along_axis(d0, final[:, :, None], -1)[:, :, 0]
    out = {"fli": data, "hires": hires, "background": None if hires else bg,
           "nearest": idx, "final": final, "over": over, "error": err,
           "colours": colours,
           "changed": int((final != idx).sum()), "covered": covered,
           "pixels": final.size,
           "distance_nearest": float(np.sqrt(q0).mean()),
           "distance_final": float(np.sqrt(q1).mean())}
    assert (decode(data, hires) == final).all()
    return out


def decode(data, hires=False):
    """an FLI file -> the colours it shows, 200 x 160 (or 200 x 320 with
    --hires), as the screen bytes say: without the chip's three columns"""
    assert len(data) == SIZE and data[0] == LOAD & 255 and data[1] == LOAD >> 8
    b = data[2:]
    bg = b[BACK] & 15
    w = 8 if hires else 4
    out = np.zeros((200, 40 * w), np.uint8)
    for y in range(200):
        s = min(y, LAST_BAD) & 7
        for n in range(40 * (y // 8), 40 * (y // 8) + 40):
            c = n % 40
            sb = b[SCREENS + 0x400 * s + n]
            v = b[BITMAP + 8 * n + (y & 7)]
            if hires:
                for x in range(8):
                    out[y, 8 * c + x] = (sb >> 4) if v >> (7 - x) & 1 else sb & 15
            else:
                src = (bg, sb >> 4, sb & 15, b[COLOUR + n] & 15)
                for x in range(4):
                    out[y, 4 * c + x] = src[v >> (6 - 2 * x) & 3]
    return out


def preview(colours):
    """200 x 160 or 200 x 320 colours -> an RGB picture 320 x 200"""
    rgb = MC.PALETTE.astype(np.uint8)[colours]
    if colours.shape[1] == 160:
        rgb = np.repeat(rgb, 2, axis=1)
    return Image.fromarray(rgb)


def report(res):
    L = []
    if not res["hires"]:
        bg = res["background"]
        L.append(f"background: {bg}, {MC.NAMES[bg]}")
    L.append(f"groups of lines with more colours than they can show: {res['over']}")
    L.append(f"pixels changed: {res['changed']} of {res['pixels']}")
    if res["covered"]:
        L.append(f"pixels under the cover, columns 0-{COVER - 1}: {res['covered']}")
    L.append(f"mean distance in RGB: {res['distance_nearest']:.2f} after step 1, "
             f"{res['distance_final']:.2f} at the end")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("fli")
    ap.add_argument("--hires", action="store_true")
    ap.add_argument("--no-cover", action="store_true")
    ap.add_argument("--background", type=int)
    ap.add_argument("--report")
    ap.add_argument("--preview")
    a = ap.parse_args()
    rgb = Image.open(a.png).convert("RGB")
    if a.hires and rgb.size[0] == 160:
        rgb = rgb.resize((320, 200), Image.NEAREST)
    res = convert(rgb, a.background, not a.no_cover, a.hires)
    open(a.fli, "wb").write(res["fli"])
    text = report(res)
    if a.report:
        open(a.report, "w").write(text)
    if a.preview:
        preview(res["final"]).save(a.preview)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
