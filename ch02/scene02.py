#!/usr/bin/env python3
"""scene02.py -- the picture of chapter 2, and what each display mode can
make of it.

The picture is drawn here, pixel by pixel, for this book: 320 x 200 pixels
in the eight colours 0-7, whose greys all differ. It is made to ask more
than any mode can give: a rainbow of four bands three pixels wide crossing
the cells, a fence of posts one pixel wide, big letters, a sun, a house.

Each converter below is the plainest rule that obeys one mode's limits, so
that the photograph shows the mode and not a clever converter (chapter 13
is about converters):

  * hires bitmap: the two commonest colours of each 8 x 8 cell;
  * multicolour bitmap: a pair of pixels takes the colour of its left one;
    then the background colour, and the three commonest others of each cell;
  * standard characters: one background for the screen, one ink for each
    cell, and no more than 256 different cells;
  * multicolour characters: three colours for the screen, one ink from 0-7
    for each cell, 256 different cells;
  * extended background: four backgrounds for the screen, one ink for each
    cell, 64 different cells.

Where a pixel's colour is not available, it takes the available colour
whose grey is nearest. Where there are too many different cells, the
rarest is replaced by the one nearest to it, until few enough are left.
"""
import math

import numpy as np

W, H = 320, 200
# the greys of the sixteen colours (tools/meas.py GREY, measured in chapter 7)
GREY = [0x00, 0xFF, 0x4E, 0xA4, 0x5D, 0x80, 0x3D, 0xC3,
        0x5D, 0x3D, 0x80, 0x4E, 0x76, 0xC3, 0x76, 0xA4]

SKY, SUN, LETTERS = 6, 7, 1
RAINBOW = [(2, 3), (7, 3), (5, 3), (3, 3)]   # outside in: colour, width in pixels
MOUNTAIN, SNOW, HILL, LAKE = 4, 1, 5, 3
WALL, ROOF, WINDOW, POST = 2, 0, 7, 0

# 5 x 7 letters, drawn three pixels to a dot
FONT = {"V": ["10001", "10001", "10001", "10001", "01010", "01010", "00100"],
        "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
        "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
        "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"]}
TITLE, TITLE_X, TITLE_Y, DOT = "VIC-II", 13, 13, 3


def picture():
    """the picture as a 200 x 320 array of colour numbers"""
    px = np.full((H, W), SKY, dtype=np.int16)
    yy, xx = np.mgrid[0:H, 0:W]
    # the sun, behind the mountains
    px[np.hypot(xx - 282, yy - 30) <= 19] = SUN
    # the mountains, far away: two peaks, snow on their tops
    ridge = np.minimum(64 + 0.95 * np.abs(xx - 206), 78 + 0.8 * np.abs(xx - 266))
    px[yy >= ridge] = MOUNTAIN
    px[(yy >= ridge) & (yy < 82 + 4 * np.sin(xx / 4.0)) & (np.abs(xx - 206) < 24)] = SNOW
    px[(yy >= ridge) & (yy < 92 + 3 * np.sin(xx / 3.0)) & (np.abs(xx - 266) < 20)] = SNOW
    # the rainbow, over the sky and the mountains, under the hills
    r = np.hypot(xx - 120, (yy - 178) * 1.0)
    outer = 132
    for colour, width in RAINBOW:
        px[(r <= outer) & (r > outer - width) & (yy < 150)] = colour
        outer -= width
    # the hills, near
    hill = 132 + 10 * np.sin(xx / 37.0) + 6 * np.sin(xx / 13.0 + 1)
    px[yy >= hill] = HILL
    # the lake, bottom right
    px[((xx - 250) / 58.0) ** 2 + ((yy - 178) / 13.0) ** 2 <= 1] = LAKE
    # the house: walls, a roof, two windows, a door
    hx, hy = 44, 136
    px[hy:hy + 32, hx:hx + 48] = WALL
    for k in range(18):                      # the roof, row by row from its top
        half = 4 + (5 * k) // 3
        px[hy - 18 + k, hx + 24 - half: hx + 24 + half] = ROOF
    px[hy + 8: hy + 18, hx + 6: hx + 16] = WINDOW
    px[hy + 8: hy + 18, hx + 32: hx + 42] = WINDOW
    px[hy + 14: hy + 32, hx + 20: hx + 28] = ROOF
    # the fence: posts one pixel wide, on odd columns, and two rails
    for x in range(105, 181, 4):
        top = int(hill[0, x]) + 4
        px[top: top + 14, x] = POST
    for x in range(105, 178):
        top = int(hill[0, x]) + 4
        px[top + 3, x] = POST
        px[top + 9, x] = POST
    # the title
    x0 = TITLE_X
    for ch in TITLE:
        for j, row in enumerate(FONT[ch]):
            for i, bit in enumerate(row):
                if bit == "1":
                    px[TITLE_Y + DOT * j: TITLE_Y + DOT * (j + 1),
                       x0 + DOT * i: x0 + DOT * (i + 1)] = LETTERS
        x0 += DOT * 6
    return px


# ---------------------------------------------------------------------------
# helpers

def commonest(values, n, exclude=(), allowed=None):
    """the n commonest colours among values, commonest first; ties go to
    the lower colour number"""
    counts = np.bincount(np.asarray(values).ravel(), minlength=16)
    order = sorted(range(16), key=lambda c: (-counts[c], c))
    out = [c for c in order if counts[c] and c not in exclude
           and (allowed is None or c in allowed)]
    return out[:n]


def nearest(colour, choices):
    """the choice whose grey is nearest to the colour's; ties go to the
    first choice"""
    if colour in choices:
        return colour
    return min(choices, key=lambda c: (abs(GREY[c] - GREY[colour]), choices.index(c)))


def cells(img, cw):
    """img (200 x 40*cw) cut into 1,000 cells of 8 x cw, row by row"""
    return img.reshape(25, 8, 40, cw).transpose(0, 2, 1, 3).reshape(1000, 8, cw)


def uncells(cs, cw):
    return cs.reshape(25, 40, 8, cw).transpose(0, 2, 1, 3).reshape(200, 40 * cw)


def reduce_patterns(pats, limit):
    """pats: 1000 x k array of small integers. Returns (index of each cell,
    the patterns kept): while there are more than `limit` different
    patterns, the rarest (ties: the last in sorted order) is replaced
    everywhere by the kept pattern with the fewest different positions
    (ties: the commoner, then the first in sorted order)."""
    uniq, inv, counts = np.unique(pats, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    alive = np.ones(len(uniq), bool)
    counts = counts.copy()
    while alive.sum() > limit:
        idx = np.flatnonzero(alive)
        # the rarest; among equals, the last
        rare = idx[np.lexsort((-idx, counts[idx]))[0]]
        alive[rare] = False
        rest = np.flatnonzero(alive)
        dist = (uniq[rest] != uniq[rare]).sum(axis=1)
        best = rest[np.lexsort((rest, -counts[rest], dist))[0]]
        inv[inv == rare] = best
        counts[best] += counts[rare]
        counts[rare] = 0
    kept = np.flatnonzero(alive)
    remap = {old: new for new, old in enumerate(kept)}
    return np.array([remap[i] for i in inv]), uniq[kept]


# ---------------------------------------------------------------------------
# the five modes. Each returns the data the program needs and the picture
# the VIC-II should show, as 200 x 320 colour numbers.

def hires_bitmap(px):
    cs = cells(px, 8)
    screen, bitmap, out = [], [], np.zeros_like(cs)
    for k, c in enumerate(cs):
        two = commonest(c, 2)
        fg = two[0]
        bg = two[1] if len(two) > 1 else (0 if fg else 1)
        m = np.vectorize(lambda v: nearest(int(v), [fg, bg]))(c)
        out[k] = m
        screen.append(fg << 4 | bg)
        for j in range(8):
            bitmap.append(sum(0x80 >> i for i in range(8) if m[j, i] == fg))
    return {"screen": bytes(screen), "bitmap": bytes(bitmap)}, uncells(out, 8)


def halve(px):
    """multicolour: each pair of pixels takes the colour of its left pixel"""
    return px[:, 0::2]


def double(half):
    return np.repeat(half, 2, axis=1)


def multi_bitmap(px):
    half = halve(px)
    bg = commonest(half, 1)[0]
    cs = cells(half, 4)
    screen, colour, bitmap, out = [], [], [], np.zeros_like(cs)
    for k, c in enumerate(cs):
        three = commonest(c, 3, exclude=(bg,))
        three += [bg] * (3 - len(three))
        choices = [bg] + three
        m = np.vectorize(lambda v: nearest(int(v), choices))(c)
        out[k] = m
        screen.append(three[0] << 4 | three[1])
        colour.append(three[2])
        code = {bg: 0}
        for bits, cc in ((3, three[2]), (2, three[1]), (1, three[0])):
            code[cc] = bits           # a colour that appears twice takes the lowest pair
        for j in range(8):
            b = 0
            for i in range(4):
                b |= code[int(m[j, i])] << (6 - 2 * i)
            bitmap.append(b)
    return ({"screen": bytes(screen), "colour": bytes(colour), "bitmap": bytes(bitmap),
             "background": bg}, double(uncells(out, 4)))


def text_chars(px, limit=256):
    bg = commonest(px, 1)[0]
    cs = cells(px, 8)
    inks, pats = [], []
    for c in cs:
        ink = (commonest(c, 1, exclude=(bg,)) or [1 if bg != 1 else 0])[0]
        m = np.vectorize(lambda v: nearest(int(v), [ink, bg]))(c)
        inks.append(ink)
        pats.append((m == ink).astype(np.uint8).ravel())
    index, kept = reduce_patterns(np.array(pats), limit)
    out = np.zeros_like(cs)
    for k in range(1000):
        out[k] = np.where(kept[index[k]].reshape(8, 8) == 1, inks[k], bg)
    chars = bytearray(2048)
    for n, p in enumerate(kept):
        for j in range(8):
            chars[8 * n + j] = sum(0x80 >> i for i in range(8) if p[8 * j + i])
    return ({"screen": bytes(int(i) for i in index), "colour": bytes(inks),
             "chars": bytes(chars), "background": bg, "used": len(kept)}, uncells(out, 8))


def multi_chars(px, limit=256):
    half = halve(px)
    bg, mc1, mc2 = commonest(half, 3)
    cs = cells(half, 4)
    inks, pats = [], []
    for c in cs:
        ink = (commonest(c, 1, exclude=(bg, mc1, mc2), allowed=range(8)) or [0])[0]
        choices = [bg, mc1, mc2, ink]
        m = np.vectorize(lambda v: nearest(int(v), choices))(c)
        code = {bg: 0, mc1: 1, mc2: 2, ink: 3}
        if ink in (bg, mc1, mc2):
            code[ink] = [bg, mc1, mc2].index(ink)
        inks.append(ink)
        pats.append(np.vectorize(lambda v: code[int(v)])(m).astype(np.uint8).ravel())
    index, kept = reduce_patterns(np.array(pats), limit)
    out = np.zeros_like(cs)
    for k in range(1000):
        lut = np.array([bg, mc1, mc2, inks[k]])
        out[k] = lut[kept[index[k]].reshape(8, 4)]
    chars = bytearray(2048)
    for n, p in enumerate(kept):
        for j in range(8):
            chars[8 * n + j] = sum(int(p[4 * j + i]) << (6 - 2 * i) for i in range(4))
    return ({"screen": bytes(int(i) for i in index), "colour": bytes(8 | i for i in inks),
             "chars": bytes(chars), "background": bg, "mc1": mc1, "mc2": mc2,
             "used": len(kept)}, double(uncells(out, 4)))


def extended(px, limit=64):
    bgs = commonest(px, 4)
    cs = cells(px, 8)
    inks, backs, pats = [], [], []
    for c in cs:
        back = commonest(c, 1, allowed=bgs)
        back = back[0] if back else bgs[0]
        ink = (commonest(c, 1, exclude=(back,)) or [back])[0]
        m = np.vectorize(lambda v: nearest(int(v), [ink, back]))(c)
        inks.append(ink)
        backs.append(bgs.index(back))
        pats.append(((m == ink) & (ink != back)).astype(np.uint8).ravel())
    index, kept = reduce_patterns(np.array(pats), limit)
    out = np.zeros_like(cs)
    for k in range(1000):
        out[k] = np.where(kept[index[k]].reshape(8, 8) == 1, inks[k], bgs[backs[k]])
    chars = bytearray(512)
    for n, p in enumerate(kept):
        for j in range(8):
            chars[8 * n + j] = sum(0x80 >> i for i in range(8) if p[8 * j + i])
    return ({"screen": bytes(backs[k] << 6 | int(index[k]) for k in range(1000)),
             "colour": bytes(inks), "chars": bytes(chars), "backgrounds": bgs,
             "used": len(kept)}, uncells(out, 8))


MODES = {"text": text_chars, "multi": multi_chars, "ecm": extended,
         "bitmap": hires_bitmap, "mcbitmap": multi_bitmap}


def kept(px, shown):
    """the share of the picture's pixels the mode shows in their own colour"""
    return float((px == shown).mean())


if __name__ == "__main__":
    from PIL import Image
    import sys
    sys.path.insert(0, "../tools")
    import meas as M
    rgb = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in M.PALETTE], np.uint8)
    px = picture()
    import os
    os.makedirs("preview", exist_ok=True)          # pictures to look at, not used by the book
    Image.fromarray(rgb[px]).resize((960, 600), Image.NEAREST).save("preview/scene.png")
    print("colours", np.bincount(px.ravel(), minlength=16))
    for name, f in MODES.items():
        data, shown = f(px)
        Image.fromarray(rgb[shown]).resize((960, 600), Image.NEAREST).save(f"preview/scene_{name}.png")
        print(name, f"{kept(px, shown):.3f}", data.get("used"))
