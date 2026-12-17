#!/usr/bin/env python3
"""meas26.py -- chapter 26's photographs, built again and measured.

    python3 meas26.py           (after cap26.py)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached K (the screen, the Color RAM,
the VIC-II's registers) and from every store the monitor printed after it,
each with its cycle, and paints the photograph's frame with the rules of
this chapter and the ones before it:

  * a row of text is fetched in its bad line, the first line of the row,
    line 48 + YSCROLL + 8 r: the codes and the colours are those in memory in
    that line's cycle 15 (the processor is stopped from cycle 12 to 54, so no
    store falls in between);
  * the window is lines 51-250 with 25 rows, 55-246 with 24 (RSEL); X 24-343
    with 40 columns, 31-334 with 38 (CSEL), and the border elsewhere;
  * XSCROLL x delays the row's pixels by x: column c starts at X 24 + 8c + x,
    and X 24 to 23 + x show the background; a line of the window with no row
    shows the background (the ghost byte, $3FFF, is 0);
  * a store to $D020 in cycle c of a line colours that line's border from
    debug column 8c + 1 on (chapter 25).

Then it compares the painting with the photograph, pixel by pixel, and
measures what the chapter prints. Each copy is also run again in sim6502
(chapter 21), from the cycle of its first instruction: its cycles must be
the monitor's. Results in meas26.json.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch04"):
    sys.path.insert(0, os.path.join(ROOT, d))
sys.path.insert(0, HERE)
import cap26 as C                # noqa: E402
import gen26 as G                # noqa: E402
import meas04 as M04             # noqa: E402
import vicmem as V               # noqa: E402
import sim6502 as S              # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
W, H = 384, 272                  # the normal photograph
LINE0, X0 = 16, -8               # its first line, and the chip's X of its first column
DEBUG0 = 104                     # its first column in the debug geometry
FETCH_CYCLE = 15                 # the bad line's first c-access
FONT = np.frombuffer(V.rom("chargen"), np.uint8)
BITS = np.unpackbits(FONT[:2048]).reshape(256, 8, 8)

STOP = re.compile(r"\(Stop on\s+(store|exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                  r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s+(?:[0-9A-F]{2} )+"
                  r"\s*([A-Z]{3})[^\n]*?- A:([0-9A-F]{2}) X:([0-9A-F]{2}) Y:([0-9A-F]{2})"
                  r"[^\n]*?(\d+)\s*$", re.M)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    return {"acme": acme.splitlines()[0], "numpy": np.__version__}


# --------------------------------------------------------------------------- the logs

def stops(name):
    """(kind, address, line, cycle, value, clock): a store's value from the
    register its instruction stores"""
    log = open(os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()
    out = []
    for k, a, ln, c, ins, ra, rx, ry, clk in STOP.findall(log):
        v = {"STA": ra, "STX": rx, "STY": ry}.get(ins, ra)
        out.append((k, int(a, 16), int(ln), int(c), int(v, 16), int(clk)))
        if k == "store":
            assert ins in ("STA", "STX", "STY"), (name, ins)
        assert int(clk) % FRAME == int(ln) * CYC + int(c), (name, ln, c, clk)
    return out


def photo_frame(name):
    return int(open(os.path.join(SHOTS, name + ".frame")).read())


def state(name):
    """the saved memory and registers, the clock of the save, the stores after it"""
    prog = C.JOBS[name][0]
    lab = C.labels(prog)
    st = stops(name)
    dumps = [s for s in st if s[0] == "exec" and s[1] == lab["dump0"]]
    t0 = dumps[-1][5]
    ram = open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]
    io = open(os.path.join(SHOTS, name + "_io.bin"), "rb").read()[2:]
    mem = {i: b for i, b in enumerate(ram[:0x400])}     # the zero page, the stack...
    mem.update({0x0400 + i: b for i, b in enumerate(ram[0x400:0x400 + 1000])})
    mem.update({0xD800 + i: io[0x800 + i] & 15 for i in range(1000)})
    mem.update({0xD011: io[0x11] & 0x7F, 0xD016: io[0x16], 0xD020: io[0x20] & 15,
                0xD021: io[0x21] & 15})
    later = [(clk, a, v) for k, a, ln, c, v, clk in st if k == "store" and clk > t0]
    return mem, t0, later, st


def at(mem, later, t, addrs=None):
    """memory as it was before clock t"""
    m = dict(mem)
    for clk, a, v in later:
        if clk >= t:
            break
        if addrs is None or a in addrs:
            m[a] = v
    return m


# --------------------------------------------------------------------------- the model

RULES = {"delay": 0, "fetch_line": 0, "border_from": 1, "left38": 31}
MOVED = {"XSCROLL delays the row by x + 1 pixels": {"delay": 1},
         "the row is read in its last line, not its first": {"fetch_line": 7},
         "a store to $D020 shows from column 8c, not 8c + 1": {"border_from": 0},
         "the 38-column window starts at X 30, not 31": {"left38": 30}}


def paint(name, rules=None):
    """the photograph of the frame, painted: colour numbers, H x W"""
    rl = dict(RULES, **(rules or {}))
    mem, t0, later, _st = state(name)
    p = photo_frame(name)
    start = p * FRAME
    out = np.zeros((H, W), np.uint8)
    regs = (0xD011, 0xD016, 0xD020, 0xD021)
    m48 = at(mem, later, start + 48 * CYC + 1, regs)
    ys = m48[0xD011] & 7
    rsel = m48[0xD011] & 8
    top, bottom = (51, 250) if rsel else (55, 246)
    rows = {}
    for r in range(25):
        b = 48 + ys + 8 * r
        m = at(mem, later, start + (b + rl["fetch_line"]) * CYC + FETCH_CYCLE)
        codes = [m[0x0400 + 40 * r + c] for c in range(40)]
        cols = [m[0xD800 + 40 * r + c] & 15 for c in range(40)]
        rows[r] = (b, codes, cols)
    xs = np.arange(W) + X0                      # the chip's X of each column
    d = np.arange(W) + DEBUG0                   # its debug column
    for y in range(H):
        line = y + LINE0
        t_line = start + line * CYC
        # the border: its colour when the line starts, then each store in the line
        border = np.full(W, at(mem, later, t_line + 1, (0xD020,))[0xD020], np.uint8)
        for clk, a, v in later:
            if a == 0xD020 and t_line < clk <= t_line + CYC:
                border[d >= 8 * (clk - t_line) + rl["border_from"]] = v & 15
        m = at(mem, later, t_line + FETCH_CYCLE, regs)
        x = m[0xD016] & 7
        csel = m[0xD016] & 8
        left, right = (24, 343) if csel else (rl["left38"], 334)
        bg = m[0xD021] & 15
        row = border.copy()
        if top <= line <= bottom:
            inside = (xs >= left) & (xs <= right)
            px = np.full(W, bg, np.uint8)
            r = next((r for r, (b, _c, _k) in rows.items() if b <= line <= b + 7), None)
            if r is not None:
                b, codes, cols = rows[r]
                p_ = xs - 24 - x - rl["delay"]
                ok = (p_ >= 0) & (p_ < 320)
                c = np.where(ok, p_ // 8, 0)
                bit = BITS[np.array(codes)[c], line - b, np.where(ok, p_ % 8, 0)]
                fg = np.array(cols, np.uint8)[c]
                px = np.where(ok & (bit == 1), fg, bg).astype(np.uint8)
            row[inside] = px[inside]
        out[y] = row
    return out


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


# --------------------------------------------------------------------------- measures

def ypix(line):
    return line - LINE0


def xpix(X):
    return X - X0


def bands(name):
    a = shot(name)
    out = []
    for k in range(8):
        y_even = ypix(51 + 8 * (3 * k + 1))         # first line of the row of even blocks
        y_odd = ypix(51 + 8 * (3 * k + 2))
        ev, od = a[y_even], a[y_odd]
        black = lambda row, lo, hi: int(sum(row[xpix(X)] == G.INK  # noqa: E731
                                            for X in range(lo, hi + 1)))
        first = next(X for X in range(104, 344) if ev[xpix(X)] == G.INK)
        out.append({"xscroll": k, "shift": first - 104,
                    "col0": black(ev, 24 + k, 31 + k), "col38": black(ev, 328 + k, 335 + k),
                    "col39": black(od, 336 + k, 343 + k),
                    "gap": int(sum(ev[xpix(X)] == G.PAPER for X in range(24, 24 + k)))})
    return out


def scroller():
    names = [f"scroller{e}" for e in range(9)]
    shots = [shot(n) for n in names]
    y0, y1 = ypix(51 + 8 * G.SCROLL_ROW), ypix(51 + 8 * G.SCROLL_ROW + 7)
    lo, hi = xpix(31), xpix(334)
    moved = []
    for e in range(8):
        a, b = shots[e][y0:y1 + 1, lo:hi + 1], shots[e + 1][y0:y1 + 1, lo:hi + 1]
        best = [s for s in range(-8, 9) if (a[:, max(0, s):a.shape[1] + min(0, s)] ==
                                            b[:, max(0, -s):b.shape[1] + min(0, -s)]).all()]
        moved.append(best)
    frames = []
    for e, n in enumerate(names):
        mem, t0, later, st = state(n)
        p = photo_frame(n)
        start = p * FRAME
        b = 48 + 3 + 8 * G.SCROLL_ROW
        m = at(mem, later, start + b * CYC + FETCH_CYCLE)
        codes = [m[0x0400 + 40 * G.SCROLL_ROW + c] for c in range(40)]
        x = at(mem, later, start + b * CYC + FETCH_CYCLE, (0xD016,))[0xD016] & 7
        row_stores = [(ln, c) for k, a, ln, c, v, clk in st if k == "store" and
                      0x0400 + 40 * G.SCROLL_ROW <= a < 0x0400 + 40 * (G.SCROLL_ROW + 1)
                      and (p - 1) * FRAME <= clk < p * FRAME]
        frames.append({"frame": e, "xscroll": x, "codes": codes,
                       "stores_before": len(row_stores),
                       "store_lines": sorted({ln for ln, _c in row_stores})})
    d016 = [(ln, c) for k, a, ln, c, v, clk in stops(names[0])
            if k == "store" and a == 0xD016 and clk > state(names[0])[1]]
    return {"moved": moved, "frames": frames, "d016": sorted(set(d016))}


def coarse(name):
    """the copy: its cycles; each row's last store to cells 0-38 (column 39 is
    never seen) against the row's fetch in the photograph's frame; the cells
    0-38 the frame shows before their copy"""
    mem, t0, later, st = state(name)
    lab = C.labels(C.JOBS[name][0])
    p = photo_frame(name)
    start = p * FRAME
    ex = [(a, clk, ln, c) for k, a, ln, c, v, clk in st if k == "exec" and clk > t0]
    c0 = next(e for e in ex if e[0] == lab["copy"])
    c1 = next(e for e in ex if e[0] == lab["copied"] and e[1] > c0[1])
    ys = at(mem, later, start + 48 * CYC + 1, (0xD011,))[0xD011] & 7
    race, old = [], 0
    final = at(mem, later, start + FRAME)
    for r in range(25):
        fetch = start + (48 + ys + 8 * r) * CYC + FETCH_CYCLE
        addrs = {base + 40 * r + c for base in (0x0400, 0xD800) for c in range(39)}
        last = max(clk for clk, a, v in later if a in addrs and clk < start + FRAME)
        race.append(fetch - last)
        shown = at(mem, later, fetch)
        old += sum(shown[a] != final[a] for a in addrs)
    head = start + (48 + ys + 0) * CYC + FETCH_CYCLE - (c0[1] + 1)
    model, own = copy_model(name, first_cycle(c0), mem)
    return {"copy_cycles": c1[1] - c0[1], "copy_from": first_cycle(c0), "head": head,
            "model_cycles": model, "own_cycles": own,
            "yscroll": ys,
            "copy_to": first_cycle(c1), "copy_bytes": lab["copied"] - lab["copy"],
            "stores": sum(1 for clk, a, v in later if clk < start + FRAME and
                          (0x0400 <= a < 0x07E8 or 0xD800 <= a < 0xDBE8)),
            "race": race, "race_min": min(race), "race_row": int(np.argmin(race)),
            "old_cells": int(old)}


def first_cycle(stop):
    """an exec stop's line and cycle are those before the instruction's first
    cycle (chapter 22): the first cycle itself, numbered from 1"""
    _a, _clk, line, cycle = stop
    return [line, cycle + 1] if cycle < CYC else [(line + 1) % LINES, 1]


def copy_model(name, start, mem):
    """the copy run again in sim6502, from the line and cycle of its first
    instruction: with the screen on, the cycles it should take in
    the frame; with the screen off, the instructions' own cycles"""
    prog = C.JOBS[name][0]
    lab = C.labels(prog)
    out = []
    for den in (True, False):
        m = S.Machine(os.path.join(HERE, prog + ".prg"))
        for a in range(0x0002, 0x0100):          # the zero page as the monitor saved it
            m.ram[a] = mem[a]
        ctrl1 = 0x17 if prog == "vscroll" else 0x1B
        m.vic[0x11] = ctrl1 if den else ctrl1 & 0xEF
        m.den30 = den
        m.t = t0 = start[0] * CYC + start[1] - 1
        m.pc = lab["copy"]
        while m.pc != lab["copied"]:
            m.step()
        out.append(m.t - t0)
    return out


def column_cycles(name="coarse"):
    """the routine that brings a map's column into column 39, run in sim6502
    with the screen off: its own cycles, from its first instruction to the
    end of its RTS"""
    lab = C.labels(name)
    m = S.Machine(os.path.join(HERE, name + ".prg"))
    m.vic[0x11] = 0x0B
    m.a, m.x = 40, 39
    m.pc, m.t = lab["column"], 0
    while m.ram[m.pc] != 0x60:
        m.step()
    m.step()
    return m.t


def stuck_colours(name):
    """cells of the map that are not a space whose colour is not the map's"""
    mem, t0, later, st = state(name)
    p = photo_frame(name)
    m = at(mem, later, p * FRAME + FRAME)
    cols, colour = G.town()
    wrong = total = 0
    for c in range(39):
        screen_col = [m[0x0400 + 40 * r + c] for r in range(25)]
        k = cols.index(screen_col)
        for r in range(25):
            if screen_col[r] != G.SPACE:
                total += 1
                wrong += (m[0xD800 + 40 * r + c] & 15) != colour[k][r]
    return {"cells": total, "wrong_colour": int(wrong)}


def in_order(name):
    """the screen's columns 0-39 as the photograph's frame read them, each
    row in its bad line, against 40 columns of the map in a row, from every
    starting column: the most that agree"""
    mem, t0, later, st = state(name)
    start = photo_frame(name) * FRAME
    ys = at(mem, later, start + 48 * CYC + 1, (0xD011,))[0xD011] & 7
    shown = [at(mem, later, start + (48 + ys + 8 * r) * CYC + FETCH_CYCLE)
             for r in range(25)]
    cols, _colour = G.town()
    screen = [[shown[r][0x0400 + 40 * r + c] for r in range(25)] for c in range(40)]
    return max(sum(screen[c] == cols[(s + c) % G.MAP_COLUMNS] for c in range(40))
               for s in range(G.MAP_COLUMNS))


def wrongway(name):
    mem, t0, later, st = state(name)
    p = photo_frame(name)
    m = at(mem, later, p * FRAME + FRAME)
    uniform = sum(len({m[0x0400 + 40 * r + c] for c in range(1, 40)}) == 1 for r in range(25))
    return {"uniform_rows": int(uniform)}


def vscroll():
    out = []
    for e in range(8):
        n = f"vscroll{e}"
        mem, t0, later, st = state(n)
        p = photo_frame(n)
        start = p * FRAME
        ys = at(mem, later, start + 48 * CYC + 1, (0xD011,))[0xD011] & 7
        bar = [(ln, c) for k, a, ln, c, v, clk in st if k == "store" and a == 0xD020 and
               start <= clk < start + FRAME]
        a = shot(n)
        on = a[ypix(G.BAR_FROM)]
        first = int(np.argmax(on == G.BAR))
        out.append({"frame": e, "yscroll": ys,
                    "bad": [(ln - 48 - ys) % 8 == 0 for ln, _c in bar],
                    "bar": bar, "first_x": first})
    return out


def results():
    res = {"versions": versions(), "photos": {}}
    for name in C.JOBS:
        a, m = shot(name), paint(name)
        res["photos"][name] = int((a != m).sum())
    moved = {k: {n: int((shot(n) != paint(n, v)).sum()) for n in C.JOBS}
             for k, v in MOVED.items()}
    res["moved"] = {k: sum(v.values()) for k, v in moved.items()}
    res["moved_in"] = {k: [n for n, x in v.items() if x] for k, v in moved.items()}
    res["bands"] = bands("bands")
    res["bands40"] = bands("bands40")
    res["scroller"] = scroller()
    res["coarse"] = {n: coarse(n) for n in ("coarse", "unrolled", "columns", "colours",
                                            "stuck", "wrongway", "rightway", "vscroll0")}
    res["in_order"] = {n: in_order(n) for n in ("coarse", "unrolled", "columns",
                                                "wrongway0", "wrongway", "rightway")}
    res["column"] = column_cycles()
    res["stuck"] = stuck_colours("stuck")
    res["colours"] = stuck_colours("colours")
    res["wrongway"] = wrongway("wrongway")
    res["vscroll"] = vscroll()
    return res


def main():
    res = results()
    with open(os.path.join(HERE, "meas26.json"), "w") as f:
        json.dump(res, f, indent=1)
    wrong = sum(res["photos"].values())
    print(f"{len(res['photos'])} photographs; pixels painted wrong: {wrong}")
    for k, v in res["photos"].items():
        if v:
            print("  ", k, v)
    assert wrong == 0
    for k, v in res["moved"].items():
        print(f"  {k}: {v} wrong")
        assert v > 0
    for k, v in res["coarse"].items():
        assert v["model_cycles"] == v["copy_cycles"], k


if __name__ == "__main__":
    main()
