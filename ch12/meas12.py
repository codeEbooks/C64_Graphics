#!/usr/bin/env python3
"""meas12.py -- the measurements of chapter 12, "Multicolour bitmap: 160 x 200
and four colours per cell".

    python3 meas12.py            (after cap12.py)

Writes meas12.json. The part "versions" changes from computer to computer,
the rest must not. Three models, each against VICE:

  * tools/vicmem.py draws, from the RAM, the registers and the bank that
    VICE's monitor saved, the photograph each program should give; for
    panel.asm it draws the picture's mode above line 205 and the text mode
    below;
  * gen12.py draws every picture again in Python: the pairs mcplot sets,
    the colours mcpen finds a place for, the landscape cell by cell;
  * tools/sim6502.py runs the programs cycle by cycle and must reach every
    measured label at the clock the monitor printed; run again with the bad
    lines left out, it gives each routine's own cycles.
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
import gen12 as G                # noqa: E402
import cap12 as C                # noqa: E402
import meas as M                 # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402
import meas11 as M11             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = M11.STOP
X0, Y0 = M.GEOMETRY["pal", "normal"][2:]


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def clocks(job):
    """{label: [clock, ...]} for the labels the job traced"""
    prog, *_r, trace = C.JOBS[job]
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


where = M11.where
stats = M11.stats


def where_t(fl):
    """(frame, line, cycle) -> the clock"""
    f, line, c = fl
    return f * M.FRAME_PAL + line * M.CYCLES_PER_LINE_PAL + c


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytes(ram), [b & 15 for b in col[2:]], vic[2:], cia[2:]


def model(job):
    """the photograph the RAM, the registers and the bank say"""
    ram, col, vic, cia = memory(job)
    bank = V.bank_of(cia[0])
    v = V.view(ram, bank)
    win, _fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    return V.photo(win, vic[0x20] & 15), bank, v


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def base_checks(job, photo=None):
    if photo is None:
        photo, bank, v = model(job)
    else:
        bank, v = None, None
    a = shot(job)
    wrong = V.wrong(photo, a)
    assert wrong == 0, (job, wrong)
    return photo, bank, v, a


def mc_pairs(v, d018):
    """the bitmap as the VIC-II reads it in multicolour: 200 x 160 pairs, 0-3"""
    mem = np.frombuffer(v, np.uint8)
    bb = V.bitmap_base(d018)
    b = mem[bb:bb + 8000].reshape(25, 40, 8)                    # row, column, line
    p = np.stack([(b >> s) & 3 for s in (6, 4, 2, 0)], axis=-1)  # row, column, line, pair
    return p.transpose(0, 2, 1, 3).reshape(200, 160)


def wide(a):
    """the photograph's window as wide pixels, 200 x 160: each one two pixels alike"""
    w = a[Y0:Y0 + 200, X0:X0 + 320]
    assert (w[:, 0::2] == w[:, 1::2]).all()
    return w[:, 0::2]


def _run(prog, start, end, labels=(), calls=(), badlines=True, limit=None):
    """meas11's run_sim; with end None it runs to the limit"""
    lab = C.labels(prog)
    at = {}
    for k in labels:
        at.setdefault(lab[k], []).append(k)
    entry = {lab[r]: r for r in calls}
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    if not badlines:
        m.bad_line = lambda line, t: False
    m.ram[1] = 0x37
    m.pc, m.t = 0x810, start
    out, durations, stack = {}, {r: [] for r in calls}, []
    stop = lab[end] if end is not None else None
    limit = limit or start + 400 * M.FRAME_PAL
    while m.t < limit:
        pc = m.pc
        if stack and pc == stack[-1][2]:
            name, t0, _ret = stack.pop()
            durations[name].append(m.t - t0)
        if pc == stop:
            break
        for name in at.get(pc, []):
            out.setdefault(name, []).append(m.t)
        if m.ram[pc] == 0x20:
            target = m.ram[pc + 1] | m.ram[pc + 2] << 8
            if target in entry:
                stack.append((entry[target], m.t, pc + 3))
        m.step()
    if end is not None:
        assert m.pc == stop, (prog, end)
        out.setdefault(end, []).append(m.t)
    return out, durations, m


def check(prog, k, labels, end, calls=()):
    """the simulation against the monitor's clocks, label by label; then
    the same without bad lines: (calls with, own clocks, own calls)"""
    sim, dur, m = _run(prog, k["start"][0], end, labels, calls)
    for name in list(labels) + ([end] if end in k else []):
        assert sim.get(name, []) == k.get(name, []), (prog, name, sim.get(name, [])[:3],
                                                      k.get(name, [])[:3])
    own, odur, _m = _run(prog, k["start"][0], end, labels, calls, badlines=False)
    return dur, own, odur


def cells_of(ram, col):
    """the screen's 1,000 bytes at $0400 and Color RAM's 1,000 nybbles"""
    return bytes(ram[0x400:0x400 + 1000]), bytes(col[:1000])


# --- 12.1 ------------------------------------------------------------------------------
def pairs():
    _p, _b, v, a = base_checks("pairs")
    ram, col, vic, _cia = memory("pairs")
    scr, colr = cells_of(ram, col)
    want = G.pairs_model()
    for (r, c), (s, k) in want.items():
        n = 40 * r + c
        assert scr[n] == s and colr[n] == k, (r, c)
    p = mc_pairs(v, vic[0x18])
    w = wide(a)
    inside = np.zeros((200, 160), bool)
    for (r, c), (s, cr) in want.items():
        ys, xs = slice(8 * r, 8 * r + 8), slice(4 * c, 4 * c + 4)
        assert (p[ys, xs] == [0, 1, 2, 3]).all()
        assert (w[ys, xs] == [G.PAIRS_BG, s >> 4, s & 15, cr]).all()
        inside[ys, xs] = True
    # every pixel outside the blocks shows the background
    assert (w[~inside] == G.PAIRS_BG).all()
    blocks = G.pairs_blocks()
    upper = {int(w[8 * u, 4 * c + 3]) for _k, u, _l, c in blocks}
    lower = {int(w[8 * lo, 4 * c + 1]) for _k, _u, lo, c in blocks}
    k = clocks("pairs")
    return {"wrong": 0, "blocks": 32, "cells": len(want),
            "colour_ram_shown": len(upper), "high_nybble_shown": len(lower),
            "pixel_width": 2, "cycles": k["done"][0] - k["start"][0]}


# --- 12.2 ------------------------------------------------------------------------------
def wide_prog():
    _p, _b, v, a = base_checks("wide")
    vic = memory("wide")[2]
    p = mc_pairs(v, vic[0x18])
    got = {(x, y): int(p[y, x]) for y, x in zip(*np.nonzero(p))}
    want = G.wide_pixels()
    assert got == want
    w = wide(a)
    shown = {pen: sorted({int(w[y, x]) for (x, y), q in want.items() if q == pen})
             for pen in (1, 2, 3)}
    k = clocks("wide")
    dur, own, odur = check("wide", k, ["diag", "axis", "curve"], "wide_end", ["mcplot", "line"])
    lines = [len(G.line_pixels(*ln)) for ln in G.WIDE_LINES]
    seg = {}
    for a_, b_ in (("diag", "axis"), ("axis", "curve"), ("curve", "wide_end")):
        seg[a_] = {"cycles": k[b_][0] - k[a_][0], "own": own[b_][0] - own[a_][0]}
    lab = C.labels("wide")
    # the same 160 wide pixels as 320 hires ones of chapter 11's curve
    return {"wrong": 0, "pixels": len(got), "pens_shown": shown,
            "line_pixels": lines, "segments": seg,
            "mcplot": stats(dur["mcplot"]), "mcplot_own": stats(odur["mcplot"]),
            "mcplot_bytes": lab["line"] - lab["mcplot"] if lab["line"] > lab["mcplot"] else None,
            "curve_per_pixel": round(seg["curve"]["cycles"] / 160, 2),
            "curve_own_per_pixel": round(seg["curve"]["own"] / 160, 2),
            "line_own_per_pixel": round(sum(odur["line"]) / sum(lines), 2)}


# --- 12.3 ------------------------------------------------------------------------------
def slots():
    _p, _b, v, a = base_checks("slots")
    ram, col, vic, _cia = memory("slots")
    scr, colr = cells_of(ram, col)
    pix, screen, colour, wanted, events = G.slots_model()
    bg = G.SLOTS_BG
    for n in range(1000):
        cell = divmod(n, 40)
        assert scr[n] == screen.get(cell, bg << 4 | bg), cell
        assert colr[n] == colour.get(cell, bg), cell
    p = mc_pairs(v, vic[0x18])
    got = {(x, y): int(p[y, x]) for y, x in zip(*np.nonzero(p))}
    assert got == {xy: q for xy, q in pix.items() if q}
    w = wide(a)
    differ = {(x, y) for (x, y), c in wanted.items() if int(w[y, x]) != c}
    cells_differ = sorted({(y >> 3, x >> 2) for x, y in differ})
    clash_cells = sorted({cell for cell, _old, _new in events})
    assert set(cells_differ) <= set(clash_cells)
    own = {}
    for n in range(1000):
        r, c = divmod(n, 40)
        cs = {scr[n] >> 4, scr[n] & 15, colr[n]} - {bg}
        own[len(cs)] = own.get(len(cs), 0) + 1
    k = clocks("slots")
    dur, owncl, odur = check("slots", k, ["draw0"], "draw_end", ["mcpen", "mcplot"])
    paths = ["pen0", "pen1", "pen2", "pen3", "take1", "take2", "take3"]
    visits, _d, _m = _run("slots", k["start"][0], "draw_end", paths)
    n_ = {p_: len(visits.get(p_, [])) for p_ in paths}
    found = {"1": n_["pen1"] - n_["take1"], "2": n_["pen2"] - n_["take2"],
             "3": n_["pen3"] - n_["take3"], "0": n_["pen0"]}
    took = {"1": n_["take1"], "2": n_["take2"], "3": n_["take3"]}
    turned = {}
    for (x, y), c in wanted.items():
        s_ = int(w[y, x])
        if s_ != c:
            turned[f"{c}>{s_}"] = turned.get(f"{c}>{s_}", 0) + 1
    sp = G.spans()
    npix = sum(b - a_ + 1 for _y, a_, b, _c in sp)
    assert len(dur["mcpen"]) == npix
    t = k["draw_end"][0] - k["draw0"][0]
    return {"wrong": 0, "spans": len(sp), "calls": npix, "pixels": len(wanted),
            "centres": G.DISC_CENTRES, "differ": len(differ), "cells_differ": len(cells_differ),
            "events": len(events), "clash_cells": len(clash_cells),
            "event_list": [[list(cell), old, new] for cell, old, new in events[:12]],
            "own_colours": {str(n): own[n] for n in sorted(own)},
            "cycles": t, "own": owncl["draw_end"][0] - owncl["draw0"][0],
            "frames": round(t / M.FRAME_PAL, 3), "per_pixel": round(t / npix, 2),
            "mcpen": stats(dur["mcpen"]), "mcpen_own": stats(odur["mcpen"]),
            "found": found, "took": took, "turned": turned,
            "taken_over": sum(1 for _c, old, _n in events if old != bg)}


# --- 12.4 ------------------------------------------------------------------------------
def landscape():
    _p, _b, v, a = base_checks("landscape")
    ram, col, vic, _cia = memory("landscape")
    img = np.array(G.landscape(), np.uint8)
    w = wide(a)
    assert (w == img).all()
    bm, sc, co, cells = G.convert(G.landscape(), G.LAND_BG)
    scr, colr = cells_of(ram, col)
    assert scr == sc and list(colr) == list(co)
    assert ram[G.BITMAP:G.BITMAP + 8000] == bm
    own = {}
    for c in cells:
        own[len(c)] = own.get(len(c), 0) + 1
    colours = sorted({int(q) for q in np.unique(img)})
    p = mc_pairs(v, vic[0x18])
    pair_count = {str(q): int((p == q).sum()) for q in range(4)}
    k = clocks("landscape")
    dur, owncl, odur = check("landscape", k, ["copy"], "copy_end")
    # the same picture with each of its colours as the background
    pic = G.landscape()
    backgrounds = {}
    for bg in colours:
        d = G.own_counts(pic, bg)
        backgrounds[str(bg)] = {"over": sum(n for k_, n in d.items() if k_ > 3), "three": d.get(3, 0)}
    return {"wrong": 0, "colours": colours, "cells_by_own": {str(n): own[n] for n in sorted(own)},
            "pairs": pair_count, "copy": k["copy_end"][0] - k["copy"][0],
            "copy_own": owncl["copy_end"][0] - owncl["copy"][0],
            "bytes": len(bm) + len(sc) + len(co), "backgrounds": backgrounds}


# --- 12.5 ------------------------------------------------------------------------------
def panel():
    ram, col, vic, cia = memory("panel")
    bank = V.bank_of(cia[0])
    v = V.view(ram, bank)
    assert (vic[0x11] & 0x7F, vic[0x16] | 0xC0, vic[0x18] | 1) == \
        (G.CTRL1_BITMAP, G.CTRL2_MC | 0xC0, G.MEMPTR_BITMAP | 1)
    pic, _f = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    txt, _f = V.display(v, col, G.CTRL1_TEXT, G.CTRL2_TEXT, G.MEMPTR_TEXT, vic[0x21:0x25])
    split = G.PANEL_TEXT_LINE - 51              # the window's first line is raster line 51
    win = np.vstack([pic[:split], txt[split:]])
    photo = V.photo(win, vic[0x20] & 15)
    base_checks("panel", photo)
    # row 19 is empty in both modes and in the two states between them, the
    # stores of line 205 one by one: so the cycle of the change cannot be seen
    r19 = slice(8 * G.PANEL_ROWS, 8 * G.PANEL_ROWS + 8)
    states = [(G.CTRL1_BITMAP, G.CTRL2_MC, G.MEMPTR_BITMAP),
              (G.CTRL1_TEXT, G.CTRL2_MC, G.MEMPTR_BITMAP),
              (G.CTRL1_TEXT, G.CTRL2_TEXT, G.MEMPTR_BITMAP),
              (G.CTRL1_TEXT, G.CTRL2_TEXT, G.MEMPTR_TEXT)]
    for c1, c2, d18 in states:
        st, _f = V.display(v, col, c1, c2, d18, vic[0x21:0x25])
        assert (st[r19] == G.LAND_BG).all(), (c1, c2, d18)
    k = clocks("panel")
    n = len(k["text_on"])
    assert len(k["frame"]) >= n and len(k["pic_on"]) >= n - 1
    # every frame: the three stores of each change end one cycle before the label
    text_at = [where(t - 1) for t in k["text_on"]]
    pic_at = [where(t - 1) for t in k["pic_on"]]
    assert {ln for _f, ln, _c in text_at} == {G.PANEL_TEXT_LINE}
    assert {ln for _f, ln, _c in pic_at} == {G.PANEL_PICTURE_LINE}
    frames = sorted({f for f, _l, _c in text_at})
    assert frames == list(range(frames[0], frames[0] + len(frames)))
    # the simulation, ten frames, store by store
    t0 = k["start"][0]
    sim, _d, m = _run("panel", t0, None, ["frame", "text_on", "pic_on"],
                      limit=k["text_on"][0] + 10 * M.FRAME_PAL)
    for name in ("text_on", "pic_on"):
        got = sim[name]
        assert got == k[name][:len(got)], name
    stores = [(t, a_, val) for t, a_, val in m.writes
              if a_ in (0xD011, 0xD016, 0xD018) and t > k["frame"][0]]
    first = [where(t) for t, a_, val in stores if a_ == 0xD011 and val == G.CTRL1_TEXT]
    last = [where(t) for t, a_, val in stores if a_ == 0xD018 and val == G.MEMPTR_TEXT]
    assert last == text_at[:len(last)] and len(first) == len(last)
    assert all(where_t(f) + 12 == where_t(l_) for f, l_ in zip(first, last))
    return {"wrong": 0, "frames": len(frames), "first_frame": frames[0],
            "text_line": G.PANEL_TEXT_LINE, "picture_line": G.PANEL_PICTURE_LINE,
            "text_cycles": sorted({c for _f, _l, c in text_at}),
            "picture_cycles": sorted({c for _f, _l, c in pic_at}),
            "first_store_cycles": sorted({c for _f, _l, c in first}),
            "last_store_cycles": sorted({c for _f, _l, c in last}),
            "split_window_line": split}


# --- Where it breaks ---------------------------------------------------------------------
def broken():
    _p, _b, v, a = base_checks("broken")
    ram, col, vic, _cia = memory("broken")
    img = np.array(G.landscape(), np.uint8)
    w = wide(a)
    p = mc_pairs(v, vic[0x18])
    held = sorted(set(col[:1000]))
    eleven = p == 3
    differ = w != img
    assert (differ <= eleven).all()                   # only pair 11 is wrong
    cells = {(y >> 3, x >> 2) for y, x in zip(*np.nonzero(eleven))}
    return {"wrong": 0, "colour_ram_held": held, "pixels_11": int(eleven.sum()),
            "pixels_wrong": int(differ.sum()), "cells_11": len(cells),
            "shown_there": sorted({int(q) for q in np.unique(w[eleven])}),
            "share": round(float(differ.sum()) / 32000, 3)}


def main():
    out = {"versions": versions(), "pairs": pairs(), "wide": wide_prog(), "slots": slots(),
           "landscape": landscape(), "panel": panel(), "broken": broken()}
    json.dump(out, open(os.path.join(HERE, "meas12.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions",)})[:5000])


if __name__ == "__main__":
    main()
