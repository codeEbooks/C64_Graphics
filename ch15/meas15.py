#!/usr/bin/env python3
"""meas15.py -- the measurements of chapter 15, "Multicolour, expansion, and
priority".

    python3 meas15.py            (after cap15.py)

Writes meas15.json. The part "versions" changes from computer to computer,
the rest must not. The models, each against VICE:

  * tools/vicmem.py draws, from the RAM, the registers and the bank that
    VICE's monitor saved, the photograph each program should give: the
    multicolour sprites with their bits in pairs, the expanded ones with
    their pixels doubled, the order of the eight, and the priority of each
    against the picture's foreground, mode by mode; every photograph of
    the chapter must agree with its model to the pixel;
  * tools/sim6502.py runs cost.prg cycle by cycle, PAL, and must leave in
    memory the counts VICE left, and reach every traced label at the clock
    the monitor printed; run again without bad lines, the cycles it stood
    still while each count ran are what the sprites took.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch11"))
sys.path.insert(0, HERE)
import gen15 as G                # noqa: E402
import cap15 as C                # noqa: E402
import meas as M                 # noqa: E402
import sim6502 as S              # noqa: E402
import sprites as SP             # noqa: E402
import vicmem as V               # noqa: E402
import meas11 as M11             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = M11.STOP
X0, Y0 = M.WINDOW_X0, M.WINDOW_Y0


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def clocks(job):
    """{label: [clock, ...]} for the labels the job traced"""
    prog, _std, _f, _s, trace = C.JOBS[job]
    lab = C.labels(prog)
    names = {}
    for t in trace:
        names.setdefault(lab[t], []).append(t)
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = {}
    for a, _l, _c, _ra, _rx, _ry, _sp, clock in STOP.findall(log):
        for name in names.get(int(a, 16), []):
            seen = out.setdefault(name, [])
            if not seen or seen[-1] != int(clock):
                seen.append(int(clock))
    return out


def where(clock):
    """a clock -> (frame, line, cycle from 1), PAL"""
    f, p = divmod(clock, M.FRAME_PAL)
    return f, p // 63, p % 63 + 1


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytearray(ram), [b & 15 for b in col[2:]], vic[2:], cia[2:]


def parts(job):
    """everything the model needs: the bank's view, the window and its
    foreground, the sprites, the registers"""
    ram, col, vic, cia = memory(job)
    v = V.view(bytes(ram), V.bank_of(cia[0]))
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    return {"ram": ram, "col": col, "vic": vic, "v": v, "win": win, "fg": fg,
            "sprites": V.sprites_of(v, vic)}


def model(p, sprites=None, foreground=True):
    spr = p["sprites"] if sprites is None else sprites
    return V.photo(p["win"], p["vic"][0x20] & 15, spr, p["fg"] if foreground else None)


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def checked(job):
    """the photograph and its parts, once the model has drawn it exactly"""
    a, p = shot(job), parts(job)
    assert V.wrong(model(p), a) == 0, job
    return a, p


def shapes_in(ram):
    sh = G.shapes()
    for b, data in sh.items():
        assert bytes(ram[64 * b:64 * b + 63]) == data, b
    return sh


def pairs_of(data):
    """how many pairs of a sprite's 252 are 00, 01, 10, 11"""
    out = [0, 0, 0, 0]
    for r in SP.mc_rows_of(data):
        for ch in r:
            out[SP.PAIR[ch]] += 1
    return out


def layer(sprites):
    """for every pixel of the photograph, the front sprite there, -1 for none"""
    w, h, x0, y0 = M.GEOMETRY["pal", "normal"]
    first, _c = V._sprite_layer(sprites, w, h, x0, y0)
    inside = np.zeros((h, w), bool)
    inside[y0:y0 + 200, x0:x0 + 320] = True
    return np.where(inside, first, -1)


def box(where_):
    ys, xs = np.nonzero(where_)
    return [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]


def chip_xy(px, py):
    """a pixel of the photograph -> (sprite X, line)"""
    return px - X0 + M.WINDOW_X, py - Y0 + M.WINDOW_LINE


# --- 15.1 -------------------------------------------------------------------------
def mcview():
    a, p = checked("mcview")
    sh = shapes_in(p["ram"])
    data = sh[G.FISH]
    vic = p["vic"]
    assert vic[0x1C] & 3 == 1 and vic[0x15] & 3 == 3
    colours = [None, vic[0x25] & 15, vic[0x27] & 15, vic[0x26] & 15]
    rows = SP.mc_rows_of(data)
    wrong = 0
    for r, row in enumerate(rows):
        for i, ch in enumerate(row):
            pair = SP.PAIR[ch]
            for c2 in (0, 1):
                y = Y0 + 8 * (G.GRID_ROW + r)
                x = X0 + 8 * (G.GRID_COL + 2 * i + c2)
                cell = a[y:y + 8, x:x + 8]
                if pair == 0:
                    dot = V.rom("chargen")[8 * G.PAIR_CODES[0]:8 * G.PAIR_CODES[0] + 8]
                    ok = (cell != G.GREY).sum() == sum(bin(b).count("1") for b in dot)
                else:
                    ok = (cell == colours[pair]).all()
                wrong += not ok
    assert wrong == 0
    # the two readings of the same block
    lay = layer(p["sprites"])
    mc_px, hi_px = int((lay == 0).sum()), int((lay == 1).sum())
    bits = sum(bin(b).count("1") for b in data)
    pc = pairs_of(data)
    assert mc_px == 2 * (252 - pc[0]) and hi_px == bits
    return {"wrong": 0, "cells_wrong": wrong, "pairs": pc, "bits_at_1": bits,
            "pixels_pairs": mc_px, "pixels_bits": hi_px,
            "colours": colours[1:], "first_rows": [list(data[3 * r:3 * r + 3]) for r in (4, 8)],
            "rows": [rows[r] for r in (4, 8)]}


def flock():
    a, p = checked("flock")
    vic = p["vic"]
    lay = layer(p["sprites"])
    own = []
    for n in range(8):
        own.append(int(((lay == n) & (a == G.FLOCK_OWN[n])).sum()))
    return {"wrong": 0, "spmc": vic[0x1C], "mc0": vic[0x25] & 15, "mc1": vic[0x26] & 15,
            "own": [vic[0x27 + n] & 15 for n in range(8)], "own_pixels": own,
            "read_back": [vic[0x1C], vic[0x25], vic[0x26]]}


# --- 15.2 -------------------------------------------------------------------------
def expand():
    a, p = checked("expand")
    lay = layer(p["sprites"])
    out = []
    for n, (x, y, wide, tall, label) in enumerate(G.EXPAND):
        b = box(lay == n)
        cx, line = chip_xy(b[0], b[1])
        out.append({"label": label, "wide": wide, "tall": tall, "pixels": int((lay == n).sum()),
                    "box": [b[2], b[3]], "left": cx, "top_line": line, "x": x, "y": y})
    base = out[0]["pixels"]
    assert [o["pixels"] for o in out] == [base, 2 * base, 2 * base, 4 * base]
    return {"wrong": 0, "sprites": out}


def counts_of(ram):
    at = C.labels("cost")["counts"]
    return [ram[at + 2 * i] | ram[at + 2 * i + 1] << 8 for i in range(len(G.COST))]


def run_cost(badlines=True, start=None):
    lab = C.labels("cost")
    m = S.Machine(os.path.join(HERE, "cost.prg"))
    if not badlines:
        m.bad_line = lambda line, t: False
    m.ram[1] = 0x37
    m.pc, m.t = 0x810, start
    hits = {"phase": [], "count": [], "cloop": [], "done": []}
    want = {lab[k]: k for k in hits}
    while m.pc != lab["done"]:
        name = want.get(m.pc)
        if name:
            hits[name].append(m.t)
        m.step()
    hits["done"].append(m.t)
    return m, hits, lab


def cost():
    ram, _c, _v, _cia = memory("cost")
    pal = counts_of(ram)
    k = clocks("cost")
    m, hits, _lab = run_cost(start=k["start"][0])
    assert counts_of(m.ram) == pal, (counts_of(m.ram), pal)
    for name in ("phase", "count"):
        assert hits[name] == k[name], (name, hits[name][:3], k[name][:3])
    m2, hits2, _l = run_cost(badlines=False, start=k["start"][0])
    took = []
    for i in range(len(G.COST)):
        t0 = hits2["count"][i]
        t1 = hits2["phase"][i + 1] if i + 1 < len(G.COST) else hits2["done"][0]
        loops = [t for t in hits2["cloop"] if t0 < t < t1]
        took.append(sum(v for line, v in m2.waited.items()
                        if loops[0] // 63 <= line <= loops[-1] // 63))
    return {"phases": [c[0] for c in G.COST], "pal": pal, "less": [pal[0] - c for c in pal],
            "took": took, "sim_agrees": True, "count_at": [list(where(t)) for t in k["count"]]}


# --- 15.3 -------------------------------------------------------------------------
def order():
    a, p = checked("order")
    lay = layer(p["sprites"])
    disc = int(sum(bin(b).count("1") for b in G.shapes()[G.DISC]))
    shown = [int((lay == n).sum()) for n in range(8)]
    # and the other way round: sprite 7 in front, as the order would be if it
    # went by the number the other way; the model draws it, VICE does not
    rev = layer(list(reversed(p["sprites"])))
    shown_rev = [int((rev == 7 - n).sum()) for n in range(8)]
    return {"wrong": 0, "disc": disc, "shown": shown, "hidden": [disc - s for s in shown],
            "if_reversed": shown_rev,
            "reversed_differs": int((model(p, list(reversed(p["sprites"]))) != a).sum())}


def big():
    a, p = checked("big")
    sh = G.shapes()
    lay = layer(p["sprites"])
    four = np.isin(lay, [0, 1, 2, 3])
    one = lay == 4
    want = np.array([[c == "#" for c in r] for r in G.big_rows()])
    b4 = box(four)
    b1 = box(one)
    cut4 = four[b4[1]:b4[1] + b4[3], b4[0]:b4[0] + b4[2]]
    # the four quarters, where the program put them, against the drawing
    x0 = X0 + G.BIG_X - M.WINDOW_X
    y0 = Y0 + G.BIG_Y + 1 - M.WINDOW_LINE
    drawn = four[y0:y0 + 42, x0:x0 + 48]
    assert (drawn == want).all()
    x1 = X0 + G.SMALL_X - M.WINDOW_X
    y1 = Y0 + G.SMALL_Y + 1 - M.WINDOW_LINE
    expanded = one[y1:y1 + 42, x1:x1 + 48]
    small = sum(bin(b).count("1") for b in sh[G.SMALL])
    assert expanded.sum() == 4 * small
    return {"wrong": 0, "four_pixels": int(drawn.sum()), "one_pixels": int(expanded.sum()),
            "small_bits": small, "box_four": b4[2:], "box_one": b1[2:],
            "differ": int((drawn != expanded).sum()), "cut_shape": list(cut4.shape),
            "quarters": [int((lay == n).sum()) for n in range(4)]}


# --- 15.4 -------------------------------------------------------------------------
KIND = {"prio_text": "bits", "prio_mc": "pairs", "prio_ecm": "bits", "prio_bitmap": "bits",
        "prio_mcbitmap": "pairs"}


def kinds(job, p):
    """for every pixel of the window, what it is in the picture: a bit, 0 or
    1, or a pair, 00-11; and for ECM the background of its cell, 0-3"""
    win = p["win"]
    c = G.BAND_COLOURS
    if KIND[job] == "pairs":
        names = {c["00"]: "00", c["01"]: "01", c["10"]: "10", c["11"]: "11"}
    elif job == "prio_ecm":
        names = {b: f"0 on $d02{1 + k}" for k, b in enumerate(G.ECM_BACKS)}
        names[c["11"]] = "1"
    else:
        names = {0: "0", c["11"]: "1"}
    return win, names


def prio(job):
    a, p = checked(job)
    win, names = kinds(job, p)
    spr = p["sprites"]
    lay = layer(spr)
    band = np.zeros_like(win, bool)
    band[8 * G.BAND[0]:8 * (G.BAND[1] + 1), :] = True
    wa = a[Y0:Y0 + 200, X0:X0 + 320]
    wl = lay[Y0:Y0 + 200, X0:X0 + 320]
    fg = p["fg"]
    out = {"wrong": 0}
    for n, what in ((2, "behind"), (3, "in front")):
        colour = spr[n][3]
        rows = {}
        for c, name in names.items():
            under = (wl == n) & band & (win == c)
            rows[name] = [int(under.sum()), int((under & (wa == colour)).sum()),
                          bool(fg[under].all()) if under.any() else None]
        out[what] = rows
    # the disc behind the picture, laid on the block in front of it
    disc = (wl == 0) & band
    block = (wl == 1) & band
    out["hole"] = {"disc": int(disc.sum()),
                   "disc_on_foreground": int((disc & fg).sum()),
                   "picture_shown_there": int((disc & fg & (wa == win)).sum()),
                   "disc_colour_shown": int((wa == spr[0][3]).sum()),
                   "block_white": int((block & (wa == spr[1][3])).sum())}
    # without the rule: if the block in front decided alone, no hole
    out["fg_pixels_in_band"] = int((fg & band).sum())
    out["band_pixels"] = int(band.sum())
    return out


# --- 15.5 -------------------------------------------------------------------------
def layers():
    a, p = checked("layers")
    spr = p["sprites"]
    lay = layer(spr)
    both = (lay == 0) | (lay == 1)
    b = box(both)
    cut = a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]]
    cols = sorted(int(c) for c in np.unique(cut[both[b[1]:b[1] + b[3], b[0]:b[0] + b[2]]]))
    outline = int((lay == 0).sum())
    body = int((lay == 1).sum())
    alone_outline = int((lay == 2).sum())
    alone_body = int((lay == 3).sum())
    # outline pixels laid on the body: the eyes and the mouth
    lay_body = layer([spr[1]])
    over = int(((lay == 0) & (lay_body >= 0)).sum())
    return {"wrong": 0, "colours": cols, "outline": outline, "body_shown": body,
            "alone_outline": alone_outline, "alone_body": alone_body, "outline_on_body": over,
            "box": b[2:]}


# --- Where it breaks --------------------------------------------------------------
def room():
    out = {}
    pics = {}
    for job in ("pillar", "broken"):
        a, p = checked(job)
        spr = p["sprites"]
        lay = layer(spr)
        x0, x1 = 8 * G.PILLAR_COLS[0], 8 * (G.PILLAR_COLS[1] + 1)
        y0, y1 = 8 * G.PILLAR_ROWS[0], 8 * (G.PILLAR_ROWS[1] + 1)
        pil = np.zeros((200, 320), bool)
        pil[y0:y1, x0:x1] = True
        wl = lay[Y0:Y0 + 200, X0:X0 + 320]
        wa = a[Y0:Y0 + 200, X0:X0 + 320]
        fig = wl >= 0
        win = p["win"]
        shown = fig & (wa != win)
        pics[job] = (p["win"], p["fg"])
        out[job] = {"figure": int(fig.sum()), "figure_in_pillar": int((fig & pil).sum()),
                    "shown_in_pillar": int((shown & pil).sum()),
                    "shown_outside": int((shown & ~pil).sum()),
                    "on_bricks": int((fig & pil & (win == G.BRICK)).sum()),
                    "on_mortar": int((fig & pil & (win == G.MORTAR)).sum()),
                    "foreground_in_pillar": int((p["fg"] & pil).sum()),
                    "pillar_pixels": int(pil.sum())}
    (w1, f1), (w2, f2) = pics["pillar"], pics["broken"]
    out["same_picture"] = bool((w1 == w2).all())
    out["foreground_differs"] = int((f1 != f2).sum())
    return out


def main():
    m = {"versions": versions(), "mcview": mcview(), "flock": flock(), "expand": expand(),
         "cost": cost(), "order": order(), "big": big(),
         **{job: prio(job) for job in G.MODES}, "layers": layers(), "room": room()}
    with open(os.path.join(HERE, "meas15.json"), "w") as f:
        json.dump(m, f, indent=1)
    print(json.dumps({k: v for k, v in m.items() if k != "versions"}, indent=None)[:6000])


if __name__ == "__main__":
    main()
