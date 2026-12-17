#!/usr/bin/env python3
"""meas20.py -- the measurements of chapter 20, "Split screens: two modes,
two character sets, one frame".

    python3 meas20.py            (after cap20.py)

Writes meas20.json. The part "versions" changes from computer to computer,
the rest must not.

Every photograph is drawn here, pixel by pixel, from the RAM, Color RAM and
registers the monitor saved at `done`, and from every store the monitor saw
after it, each with its clock. A split changes registers while the beam is
drawing, so the model follows the chip's three clocks:

  * the row's codes and colours are read on its bad line, from the screen
    $D018 names then (the c-accesses), and kept for its eight lines;
  * the eight bits of a cell's line are read a little before the cell is
    drawn (the g-access), from the address the mode and $D018 give then: a
    store to $D018 in cycle c is seen by the cells that start at pixel
    8c + FETCH18 of the whole frame or later, a store to $D011 from pixel
    8c + FETCH11, a cell later: the chip takes ECM and BMM for its
    address a cycle late;
  * the bits are turned into colours by the mode of the moment: ECM and BMM
    from pixel 8c + MODE11, MCM from pixel 8c + MODE16; and the colour
    registers, $D020-$D02E, from pixel 8c + 1 (chapter 4's rule).

The pixel x of the debug photograph of line L in frame f is pixel
(f x lines + L) x 8 x cycles + x of the whole run, the frame's pixels
counted from line 0, cycle 0. The constants are measured: FETCH11 and
MODE11 on dirty.prg, whose stores land in the middle of a line, FETCH18 on
badcut.prg, and checked on every other photograph, which must come out the
same, pixel for pixel. MODE16 is VICE's (vicii-draw-cycle.c, MCM taken four
pixels before ECM and BMM); no store of this chapter tests it.
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import gen20 as G                # noqa: E402
import cap20 as C                # noqa: E402
import meas as M                 # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC = {"pal": M.CYCLES_PER_LINE_PAL, "ntsc": M.CYCLES_PER_LINE_NTSC}
LINES = {"pal": M.LINES_PAL, "ntsc": M.LINES_NTSC}
FRAME = {s: CYC[s] * LINES[s] for s in CYC}
CLOCK = {"pal": M.CLOCK_PAL, "ntsc": M.CLOCK_NTSC}
FIRST = {("pal", "normal"): M.FIRST_LINE_PAL, ("ntsc", "normal"): M.FIRST_LINE_NTSC,
         ("pal", "debug"): M.DEBUG_FIRST_LINE_PAL, ("ntsc", "debug"): M.DEBUG_FIRST_LINE_NTSC}
DEBUG_X0 = M.GEOMETRY["pal", "debug"][2]           # 136: the window's first pixel, both chips
SEQUENCE, RTI = 7, 6
FETCH11, FETCH18, MODE11, MODE16, COLOUR = 24, 16, 6, 2, 1   # pixel = 8c + these
WINDOW = (51, 250)                                 # the lines of the 25 rows
BAD_C = 14                                         # a bad line's codes: read after this cycle

# a stop of the monitor: the registers too, for STX and STY
HIT = re.compile(r"#\d+ \(Stop on\s+(store|exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                 r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:([0-9a-f]{4})\s.*?- A:([0-9A-F]{2}) "
                 r"X:([0-9A-F]{2}) Y:([0-9A-F]{2}).*?(\d+)\s*$", re.M)
STA = {0x8D, 0x85, 0x99, 0x9D, 0x91, 0x81, 0x95}
STX, STY, INC = {0x8E, 0x86, 0x96}, {0x8C, 0x84, 0x94}, {0xEE, 0xE6, 0xFE, 0xF6}


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def std(job):
    return C.JOBS[job][4]


def borders(job):
    return C.JOBS[job][5]


def where(job, clock):
    f, p = divmod(clock, FRAME[std(job)])
    return f, p // CYC[std(job)], p % CYC[std(job)]


_LABELS, _HITS, _MEM = {}, {}, {}


def labels(job):
    prog = C.JOBS[job][0]
    if prog not in _LABELS:
        _LABELS[prog] = C.labels(prog)
    return _LABELS[prog]


def hits(job):
    """every stop after `start`: (kind, address, clock, pc, A, X, Y)"""
    if job not in _HITS:
        log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
        out = []
        for kind, a, line, cycle, pc, acc, x, y, clk in HIT.findall(log):
            clk = int(clk)
            assert clk % FRAME[std(job)] == int(line) * CYC[std(job)] + int(cycle)
            out.append((kind, int(a, 16), clk, int(pc, 16), int(acc, 16), int(x, 16), int(y, 16)))
        start = labels(job)["start"]
        first = [n for n, h in enumerate(out) if h[0] == "exec" and h[1] == start]
        assert len(first) == 1, job
        _HITS[job] = out[first[0]:]
    return _HITS[job]


def execs(job, at):
    a = labels(job)[at] if isinstance(at, str) else at
    return [h[2] for h in hits(job) if h[0] == "exec" and h[1] == a]


def memory(job):
    if job not in _MEM:
        ram = V.ram(os.path.join(SHOTS, job + ".bin"))
        col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
        vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
        cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
        assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
        assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
        _MEM[job] = (bytes(ram), [b & 15 for b in col[2:]], bytes(vic[2:]), cia[2:])
    return _MEM[job]


def stores(job, lo, hi=None):
    """(clock, address, value) of the program's stores into lo..hi: A, X or
    Y as the instruction names; an INC adds 1 to what was there"""
    hi = lo if hi is None else hi
    ram, _col, vic, _cia = memory(job)
    last, out = {}, []
    for kind, a, clk, pc, acc, x, y in hits(job):
        if kind != "store" or not lo <= a <= hi:
            continue
        op = ram[pc]
        if op in STA:
            v = acc
        elif op in STX:
            v = x
        elif op in STY:
            v = y
        elif op in INC:
            v = (last.get(a, vic[a - 0xD000] if 0xD000 <= a < 0xD040 else ram[a]) + 1) & 0xFF
        else:
            raise AssertionError((job, hex(pc), hex(op)))
        last[a] = v
        out.append((clk, a, v))
    return out


def after_done(job, st):
    done = execs(job, "done_vic")[0]
    return [s for s in st if s[0] > done]


class Register:
    """one register's values in time: as saved at `done`, then each store"""

    def __init__(self, job, addr, k):
        st = after_done(job, stores(job, addr))
        self.start = memory(job)[2][addr - 0xD000]
        self.clocks = np.array([c for c, _a, _v in st], np.int64)
        self.at = 8 * self.clocks + k
        self.values = np.array([v for _c, _a, v in st] or [0], np.uint8)

    def by_pixel(self, pix):
        k = np.searchsorted(self.at, pix, side="right") - 1
        return np.where(k >= 0, self.values[np.maximum(k, 0)], self.start)

    def by_clock(self, clk):
        """the value a read in cycle clk finds: every store before it"""
        k = np.searchsorted(self.clocks, clk, side="left") - 1
        return np.where(k >= 0, self.values[np.maximum(k, 0)], self.start)


def frame_of(job):
    return C.JOBS[job][1] - 1


COLORS = ["d021", "d021", "cbuf", "cbuf", "d021", "d022", "d023", "cbuf_mc",
          "vbuf_l", "vbuf_l", "vbuf_h", "vbuf_h", "d021", "vbuf_h", "vbuf_l", "cbuf",
          "ext", "ext", "cbuf", "cbuf"] + ["none"] * 12


def model(job):
    """the photograph, from the memory at `done` and every store after it"""
    s, b = std(job), borders(job)
    ram, colram, vic, cia = memory(job)
    v = np.frombuffer(V.view(ram, V.bank_of(cia[0])), np.uint8)
    w, h, x0, y0 = M.GEOMETRY[s, b]
    cyc, f = CYC[s], frame_of(job)
    reg = {}
    for a in range(0xD020, 0xD02F):
        reg[a] = Register(job, a, COLOUR)
    fetch11, fetch18 = Register(job, 0xD011, FETCH11), Register(job, 0xD018, FETCH18)
    mode11, mode16 = Register(job, 0xD011, MODE11), Register(job, 0xD016, MODE16)
    codes18 = Register(job, 0xD018, 0)
    screen_stores = after_done(job, stores(job, 0x0000, 0xCFFF))
    for c in codes18.clocks:                       # a store while the codes are read
        _f, line, cycle = where(job, int(c))
        assert not (bad_line(line) and BAD_C - 4 <= cycle <= 58), (job, line, cycle)
    out = np.zeros((h, w), np.uint8)
    fg_all = np.zeros((h, w), bool)
    dx = np.arange(w) + (DEBUG_X0 - x0)            # each column's pixel in the debug photograph
    inside = (dx >= DEBUG_X0) & (dx < DEBUG_X0 + 320)
    wx = dx[inside] - DEBUG_X0
    cell, bit = wx // 8, wx % 8
    for row in range(h):
        line = row + FIRST[s, b]
        base = (f * LINES[s] + line) * 8 * cyc
        pix = base + dx
        out[row] = reg[0xD020].by_pixel(pix) & 15
        if not WINDOW[0] <= line <= WINDOW[1]:
            continue
        r, rc = divmod(line - WINDOW[0], 8)
        bad = (f * LINES[s] + WINDOW[0] + 8 * r) * cyc + BAD_C
        sb = V.screen_base(int(codes18.by_clock(bad)))
        vbuf = v[sb + 40 * r: sb + 40 * r + 40].astype(int)
        bank = V.bank_of(cia[0]) * 0x4000
        for clk, a, val in screen_stores:          # the codes as the bad line reads them
            if clk < bad and 0 <= a - bank - sb - 40 * r < 40:
                vbuf[a - bank - sb - 40 * r] = val
        cbuf = np.array(colram[40 * r: 40 * r + 40]) & 15
        start = base + DEBUG_X0 + 8 * np.arange(40)          # each cell's first pixel
        c11, c18 = fetch11.by_pixel(start).astype(int), fetch18.by_pixel(start).astype(int)
        ecm, bmm = (c11 & 0x40) != 0, (c11 & 0x20) != 0
        n = 40 * r + np.arange(40)
        bm_addr = (c18 & 0x08) * 0x400 + 8 * np.where(ecm, n & 0x33F, n) + rc
        ch_addr = (c18 & 0x0E) * 0x400 + 8 * np.where(ecm, vbuf & 0x3F, vbuf) + rc
        gbuf = v[np.where(bmm, bm_addr, ch_addr) & 0x3FFF].astype(int)
        p = pix[inside]
        vm11 = (mode11.by_pixel(p).astype(int) & 0x60) >> 2
        vm16 = (mode16.by_pixel(p).astype(int) & 0x10) >> 2
        g, cb, vb = gbuf[cell], cbuf[cell], vbuf[cell]
        one = (g >> (7 - bit)) & 1
        pair = (g >> (6 - 2 * (bit // 2))) & 3
        wide = ((vm11 & 8) != 0) | ((cb & 8) != 0)
        px = np.where(vm16 != 0, np.where(wide, pair, one * 3), np.where(wide, one * 2, one * 3))
        kind = np.array(COLORS)[vm11 | vm16 | px]
        bg = [reg[0xD021 + k].by_pixel(p) & 15 for k in range(4)]
        colour = np.select(
            [kind == "d021", kind == "d022", kind == "d023", kind == "cbuf", kind == "cbuf_mc",
             kind == "vbuf_l", kind == "vbuf_h", kind == "ext"],
            [bg[0], bg[1], bg[2], cb, cb & 7, vb & 15, vb >> 4,
             np.choose(vb >> 6, bg)], 0)
        out[row, inside] = colour
        fg_all[row, inside] = (px & 2) != 0
    if b == "normal":
        sprites_over(job, out, fg_all, reg)
    return out, fg_all


def sprites_over(job, out, fg, reg):
    """the sprites, in front of the window or behind its foreground, never
    over the border (chapters 14 and 15). Their places and shapes as the
    registers hold them when the window's first line starts; their colours
    pixel by pixel, $D025-$D02E by chapter 4's rule"""
    s = std(job)
    ram, _col, _vic, cia = memory(job)
    v = V.view(ram, V.bank_of(cia[0]))
    w, h, x0, y0 = M.GEOMETRY[s, "normal"]
    f, cyc = frame_of(job), CYC[s]
    top = (f * LINES[s] + WINDOW[0]) * cyc
    vic = bytearray(memory(job)[2])
    enabled = Register(job, 0xD015, 0)
    if not enabled.start and not enabled.values.any():
        return
    for a in list(range(0xD000, 0xD011)) + [0xD015, 0xD017, 0xD018, 0xD01B, 0xD01C, 0xD01D]:
        r = Register(job, a, 0)
        if a == 0xD018:                            # the pointers: one screen for every zone
            assert len({int(x) >> 4 for x in r.values[r.clocks > 0]} | {r.start >> 4}) == 1
        else:
            assert not any(top <= c < top + 200 * cyc for c in r.clocks), (job, hex(a))
        vic[a - 0xD000] = int(r.by_clock(top))
    code = np.zeros((h, w), np.int8)               # 0 none, 1 $D025, 2 its own, 3 $D026
    who = np.full((h, w), -1, int)
    for n in reversed(range(8)):
        if not vic[0x15] >> n & 1:
            continue
        bits, _block = V.sprite(v, vic[0x18], n)
        if vic[0x1C] >> n & 1:
            c = (bits[:, 0::2].astype(int) * 2 + bits[:, 1::2]).repeat(2, axis=1)
            c = np.array([0, 1, 2, 3])[c]
        else:
            c = bits.astype(int) * 2
        if vic[0x1D] >> n & 1:
            c = c.repeat(2, axis=1)
        if vic[0x17] >> n & 1:
            c = c.repeat(2, axis=0)
        x = vic[2 * n] + 256 * (vic[0x10] >> n & 1)
        px, py = x - M.WINDOW_X + x0, vic[2 * n + 1] + 1 - M.WINDOW_LINE + y0
        for rr, cc in zip(*np.nonzero(c)):
            if 0 <= py + rr < h and 0 <= px + cc < w:
                code[py + rr, px + cc] = c[rr, cc]
                who[py + rr, px + cc] = n
    inside = np.zeros((h, w), bool)
    inside[y0:y0 + 200, x0:x0 + 320] = True
    behind = np.array([vic[0x1B] >> n & 1 for n in range(8)] + [0], bool)
    show = (who >= 0) & inside & ~(behind[who] & fg)
    if not show.any():
        return
    rows, cols = np.nonzero(show)
    line = rows + FIRST[s, "normal"]
    pix = (f * LINES[s] + line) * 8 * cyc + cols + (DEBUG_X0 - x0)
    k = code[rows, cols]
    n = who[rows, cols]
    own = np.zeros(len(pix), np.uint8)
    for m in range(8):
        sel = n == m
        if sel.any():
            own[sel] = reg[0xD027 + m].by_pixel(pix[sel]) & 15
    out[rows, cols] = np.select([k == 1, k == 2, k == 3],
                                [reg[0xD025].by_pixel(pix) & 15, own,
                                 reg[0xD026].by_pixel(pix) & 15])


def bad_line(line):
    return G.bad_line(line)


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def checked(job):
    a, (m, _fg) = shot(job), model(job)
    wrong = V.wrong(m, a)
    assert wrong == 0, (job, wrong)
    return a


# --- the measurements -------------------------------------------------------------------
def places(job, clocks):
    """{line: sorted list of the cycles}"""
    out = {}
    for c in clocks:
        _f, line, cycle = where(job, c)
        out.setdefault(line, set()).add(cycle)
    return {k: sorted(v) for k, v in sorted(out.items())}


def store_places(job, addr):
    return places(job, [c for c, _a, _v in after_done(job, stores(job, addr))])


def first_cycles(job):
    return places(job, execs(job, "irq"))


def window_row(a, job, line):
    """the 320 pixels of a window line in a photograph"""
    w, h, x0, y0 = M.GEOMETRY[std(job), borders(job)]
    return a[line - WINDOW[0] + y0, x0:x0 + 320]


def runs(row):
    """[(first x, last x, colour)] of a row of pixels"""
    out, start = [], 0
    for x in range(1, len(row) + 1):
        if x == len(row) or row[x] != row[start]:
            out.append((start, x - 1, int(row[start])))
            start = x
    return out


def renders(job, memptrs):
    """the window drawn whole with each $D018: {value: 200 x 320}"""
    ram, col, vic, cia = memory(job)
    v = V.view(ram, V.bank_of(cia[0]))
    return {d: V.display(v, col, vic[0x11], vic[0x16], d, vic[0x21:0x25])[0] for d in memptrs}


def line_states(job, memptrs, lines):
    """for each line, every $D018 whose whole-window drawing it matches"""
    a = shot(job)
    r = renders(job, memptrs)
    return {line: [d for d in memptrs if (r[d][line - WINDOW[0]] == window_row(a, job, line)).all()]
            for line in lines}


def first_cell(job, line, old, new):
    """a line drawn with one $D018 up to a cell and another from it: that
    cell (every cell before it matches old, every cell from it new)"""
    a = shot(job)
    r = renders(job, [old, new])
    row = window_row(a, job, line)
    ok = [c for c in range(41)
          if all((r[old][line - WINDOW[0], 8 * k:8 * k + 8] == row[8 * k:8 * k + 8]).all()
                 for k in range(c))
          and all((r[new][line - WINDOW[0], 8 * k:8 * k + 8] == row[8 * k:8 * k + 8]).all()
                  for k in range(c, 40))]
    assert ok, (job, line)
    return ok


def split():
    """20.1: the cut in the border"""
    out = {}
    for job in ("split", "split_ntsc"):
        out[job] = {"first": first_cycles(job), "d011": store_places(job, 0xD011),
                    "d018": store_places(job, 0xD018), "frames": len(execs(job, "irq")) // 2}
    st = out["split"]
    cut = G.CUT
    assert all(c >= G.BORDER_CYCLE for c in st["d011"][cut])
    assert all(c < G.BA_CYCLE for c in st["d018"][cut + 1])
    out["wait"] = G.wait_cycles(G.wait_for(True))
    out["first_store"] = G.first_store(G.wait_for(True))
    out["border"] = [G.BORDER_CYCLE, CYC["pal"] - 1]
    # the edge of the cut, in the photograph: every line of the window, one colour or two
    a = shot("split")
    out["text_from"] = min(line for line in range(*WINDOW)
                           if (window_row(a, "split", line) != 0).sum() > 0
                           and line > 150 and (window_row(a, "split", line) == G.TEXT_BACK).any())
    return out


def dirty():
    """20.3 and 20.4: the stores in the middle of line 194"""
    job = "dirty"
    a = shot(job)
    st = after_done(job, stores(job, 0xD011))
    cut = [c for c in st if where(job, c[0])[1] == G.CUT]
    seq = [where(job, c)[2] for c, _a, _v in cut]
    photo = [c for c, _a, _v in cut if where(job, c)[0] == frame_of(job)]
    assert len(photo) == 1
    c11 = where(job, photo[0])[2]
    c18 = [where(job, c)[2] for c, _a, _v in after_done(job, stores(job, 0xD018))
           if where(job, c)[:2] == (frame_of(job), G.CUT)][0]
    line = runs(window_row(a, job, G.CUT))
    mode_x = 8 * c11 + MODE11 - DEBUG_X0
    fetch_cell = c11 - 14
    assert [r[0] for r in line[-2:]] == [mode_x, 8 * fetch_cell]
    return {"first": first_cycles(job)[G.CUT], "d011": sorted(set(seq)),
            "d018": store_places(job, 0xD018)[G.CUT], "frames": dict(Counter(seq)),
            "sequence": seq[:12], "photo": {"d011": c11, "d018": c18, "runs": line,
                                             "mode_x": mode_x, "fetch_cell": fetch_cell,
                                             "set_cell": c18 - 15},
            "tremble_px": 8 * (max(seq) - min(seq)),
            "first_store": G.first_store(0)}


def gap():
    job = "gap"
    a = shot(job)
    line = runs(window_row(a, job, G.CUT))
    assert line == [(0, 319, G.TEXT_BACK)]
    rows = {ln: runs(window_row(a, job, ln)) for ln in range(G.CUT - 7, G.CUT + 1)}
    return {"d011": store_places(job, 0xD011)[G.CUT], "line": line,
            "row17_one_colour": all(r == [(0, 319, G.TEXT_BACK)] for r in rows.values())}


def sets():
    """20.2 and Where it breaks: which screen and which set, line by line,
    against what each program means to show"""
    top, rom1, low = G.MEMPTR_TOP, G.MEMPTR_TEXT, G.MEMPTR_LOW
    r12 = G.row_line(G.SETS_ROW)                       # 147
    r13 = G.row_line(G.SETS_ROW + 1)                   # 155
    lines = range(G.row_line(G.SETS_ROW - 1), G.row_line(G.SETS_ROW + 2))
    meant = {"sets": lambda ln: top if ln < r12 else low,
             "midrow": lambda ln: top if ln <= G.MIDROW_CUT else rom1 if ln < r13 else low,
             "badcut": lambda ln: (top if ln <= G.BADCUT else None if ln == G.BADCUT + 1
                                   else rom1 if ln < r13 else low)}
    out = {}
    for job in ("sets", "midrow", "badcut"):
        states = line_states(job, [top, rom1, low], lines)
        for ln in lines:
            want = meant[job](ln)
            assert (want in states[ln]) if want is not None else not states[ln], (job, ln)
        out[job] = {"store": store_places(job, 0xD018), "first": first_cycles(job)}
    f = frame_of("badcut")
    st = [c for c, _a, _v in after_done("badcut", stores("badcut", 0xD018))
          if where("badcut", c)[0] == f and where("badcut", c)[1] > 100][0]
    cells = first_cell("badcut", G.BADCUT + 1, top, rom1)
    assert where("badcut", st)[2] - 15 in cells
    out["badcut"]["mixed"] = {"line": G.BADCUT + 1, "cells": cells,
                              "from_cell": where("badcut", st)[2] - 15}
    irq = [c for c in execs("badcut", "irq") if where("badcut", c)[:2] == (f, G.BADCUT)][0]
    out["badcut_late"] = {"irq": list(where("badcut", irq)[1:]),
                          "store": list(where("badcut", st)[1:]),
                          "cycles": st - irq, "work": G.first_store(0, two=False),
                          "stopped": st - irq - G.first_store(0, two=False)}
    return out


def bars():
    """20.4: where 40 bars start, with two main programs"""
    out = {}
    for job in ("short", "long"):
        st = after_done(job, stores(job, 0xD021))
        whites = [c for c, _a, v in st if v == G.BAR_COLOUR]
        cyc = Counter(where(job, c)[2] for c in whites)
        frames = {}
        for c in whites:
            frames.setdefault(where(job, c)[0], []).append(where(job, c)[2])
        whole = [tuple(v) for _k, v in sorted(frames.items()) if len(v) == len(G.BARS)]
        photo = frames[frame_of(job)]
        first = Counter(where(job, c)[2] for c in execs(job, "irq"))
        out[job] = {"start": sorted(cyc), "counts": {str(k): v for k, v in sorted(cyc.items())},
                    "first": sorted(first), "photo": photo, "px": 8 * (max(cyc) - min(cyc)),
                    "places": len(cyc), "frames": len(whole), "patterns": len(set(whole)),
                    "photo_places": len(set(photo)), "photo_px": 8 * (max(photo) - min(photo))}
    return out


def panel():
    """20.5: the panel, PAL and NTSC"""
    out = {}
    for job in ("panel", "panel_ntsc"):
        s = std(job)
        ram = memory(job)[0]
        cut = G.PANEL_CUT
        x = [v for c, a, v in after_done(job, stores(job, 0xD000))]
        work = execs(job, "frame")
        cost = Counter()
        backs = execs(job, "back")
        for i in execs(job, "irq"):
            nxt = [b for b in backs if b > i]
            if nxt:
                cost[(where(job, i)[1], SEQUENCE + nxt[0] - i + RTI)] += 1
        a = shot(job)
        w, h, x0, y0 = M.GEOMETRY[s, "normal"]
        row, col = G.COUNT_AT
        out[s] = {"first": first_cycles(job),
                  "d016": store_places(job, 0xD016), "d018": store_places(job, 0xD018),
                  "d021": store_places(job, 0xD021), "work": places(job, work),
                  "steps": sorted(set(b - a_ for a_, b in zip(x, x[1:]) if b > a_)),
                  "cost": {f"{k[0]}": sorted(v for (ln, v) in cost if ln == k[0]) for k in cost},
                  "frames_counted": len(work)}
    return out


def cross():
    """20.6: four sprites on the cut"""
    out = {}
    for job, cut in (("cross", G.CROSS_CUT), ("cross2", G.CROSS2_CUT)):
        a = shot(job)
        right = {}
        for line in range(cut - 1, cut + 4):
            px = {int(a[line - FIRST["pal", "normal"], G.CROSS_X[0] - M.WINDOW_X + 32 + k])
                  for k in range(32, 48)}         # the right stripe: pairs 11, $D026
            assert len(px) == 1
            right[str(line)] = px.pop()
        out[job] = {"first": first_cycles(job), "d021": store_places(job, 0xD021),
                    "d025": store_places(job, 0xD025), "d026": store_places(job, 0xD026),
                    "right": right}
    # cross.prg: where $D025 lands, against the cycle its handler started on
    st = [c for c, _a, _v in after_done("cross", stores("cross", 0xD025))]
    pairs = Counter()
    for c in execs("cross", "irq"):
        if where("cross", c)[1] != G.CROSS_CUT:
            continue
        nxt = min(x for x in st if x > c)
        pairs[(where("cross", c)[2],) + tuple(where("cross", nxt)[1:])] += 1
    out["cross"]["d025_by_start"] = [[*k, n] for k, n in sorted(pairs.items())]
    panel_first = store_places("panel", 0xD016)[G.PANEL_CUT]
    c = min(out["cross"]["d021"][G.CROSS_CUT + 1]) + CYC["pal"]
    out["late"] = [c - max(panel_first), c - min(panel_first)]
    return out


def pinned():
    """how far each constant of the model may move before a photograph
    disagrees: MODE11 by dirty.prg, FETCH11 by dirty.prg, FETCH18 by badcut.prg"""
    global MODE11, FETCH11, FETCH18
    out = {}
    for name, rng, job in (("MODE11", range(0, 16), "dirty"), ("FETCH11", range(8, 41), "dirty"),
                           ("FETCH18", range(0, 33), "badcut")):
        keep = globals()[name]
        ok = []
        for k in rng:
            globals()[name] = k
            if V.wrong(model(job)[0], shot(job)) == 0:
                ok.append(k)
        globals()[name] = keep
        out[name] = [min(ok), max(ok)]
        assert ok == list(range(min(ok), max(ok) + 1)) and keep in ok
    return out


def main():
    for job in C.JOBS:
        checked(job)
    out = {"versions": versions(), "photos": len(C.JOBS), "constants":
           {"FETCH11": FETCH11, "FETCH18": FETCH18, "MODE11": MODE11, "MODE16": MODE16,
            "COLOUR": COLOUR}, "pinned": pinned(), "split": split(), "dirty": dirty(),
           "gap": gap(), "sets": sets(), "bars": bars(), "panel": panel(), "cross": cross()}
    json.dump(out, open(os.path.join(HERE, "meas20.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "versions"}, indent=None)[:6000])


if __name__ == "__main__":
    main()
