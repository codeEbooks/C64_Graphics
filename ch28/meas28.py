#!/usr/bin/env python3
"""meas28.py -- chapter 28's photographs, built again and measured.

    python3 meas28.py           (after cap28.py)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached n (the RAM the VIC-II sees,
$0000-$3FFF; the Color RAM; the VIC-II's registers) and from every store the
monitor printed after it, each with its cycle, and paints the photograph's
frame line by line with the rules of this chapter and the ones before it:

  * the rows of text follow Christian Bauer's counters (chapter 2): in
    cycle 14 of every line VC = VCBASE, and in a bad line RC = 0 and the
    chip is in display state; a bad line is a line from 48 to 247 whose
    three low bits are YSCROLL, in the line's cycle 14; it fetches 40 codes
    from the screen at VC, and 40 colours from the Color RAM, in cycle 15;
    in cycle 58, if RC is 7, VCBASE = VC and the chip goes idle unless the
    line is a bad line; in display state RC goes up by one. A display line
    shows glyph line RC of its codes, an idle line the byte at $3FFF;
  * with RSEL 0 the window is lines 55-246, with RSEL 1 lines 51-250; with
    38 columns X 31-334, with 40 columns X 24-343; XSCROLL x starts column c
    at X 24 + 8c + x; $D016, $D018 and the mode bits of $D011 are taken in
    the line's cycle 15;
  * ECM and BMM together are a mode that is not valid: the window is black
    (chapter 10);
  * in multicolour ($D016 bit 4) a cell whose Color RAM has bit 3 set shows
    its glyph in pairs of bits, two pixels each: 00 $D021, 01 $D022,
    10 $D023, 11 the Color RAM's colour AND 7 (chapter 10);
  * a sprite's top row is on the line after its Y; it covers the window,
    sprite 0 in front; the border covers it (chapter 14);
  * a store to $D020 in cycle c of a line colours that line's border from
    debug column 8c + 1 on (chapter 25).

Then it compares the painting with the photograph, pixel by pixel, and
measures what the chapter prints. Results in meas28.json.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import cap28 as C                # noqa: E402
import gen28 as G                # noqa: E402
import vicmem as V               # noqa: E402
import sim6502 as S              # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
# w, h, first line, the column of X 0
GEOMETRY = {"normal": (384, 272, 16, 8), "debug": (504, 312, 0, 112)}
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


def prog_of(name):
    return C.JOBS[name][0]


def count_of(name):
    return C.JOBS[name][1]


class Machine:
    """the memory the monitor saved, and the stores after it, replayed in
    order: advance(t) applies every store before clock t"""

    def __init__(self, name):
        self.name = name
        lab = C.labels(prog_of(name))
        self.stops = stops(name)
        dumps = [s for s in self.stops if s[0] == "exec" and s[1] == lab["dump0"]]
        self.t0 = dumps[-1][5]
        assert self.t0 // FRAME == photo_frame(name) - 1, name     # the count's frame
        ram = open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]
        io = open(os.path.join(SHOTS, name + "_io.bin"), "rb").read()[2:]
        assert len(ram) == 0x4000 and len(io) == 0xC00
        self.mem = np.zeros(0x10000, np.uint8)
        self.mem[:0x4000] = np.frombuffer(ram, np.uint8)
        self.mem[0xD000:0xD02F] = np.frombuffer(io[:0x2F], np.uint8)
        self.mem[0xD011] &= 0x7F
        self.mem[0xD800:0xDC00] = np.frombuffer(io[0x800:0xC00], np.uint8) & 15
        self.first = self.mem.copy()
        self.later = [(clk, a, v) for k, a, ln, c, v, clk in self.stops
                      if k == "store" and clk > self.t0]
        self.i = 0

    def advance(self, t):
        while self.i < len(self.later) and self.later[self.i][0] < t:
            _clk, a, v = self.later[self.i]
            self.mem[a] = v & 15 if 0xD800 <= a < 0xDC00 or 0xD020 <= a <= 0xD02E else v
            self.i += 1
        return self.mem


# --------------------------------------------------------------------------- the model

RULES = {"counters": True, "invalid_black": True, "top0": 55, "left38": 31,
         "sprite_line": 1, "border_from": 1, "regs_cycle": 15}
MOVED = {"a row is the one under line 48 + YSCROLL + 8r, without Bauer's counters":
         {"counters": False},
         "the invalid mode is ignored: the band shows row 18 as text": {"invalid_black": False},
         "with 24 rows the window opens at line 51, not 55": {"top0": 51},
         "the 38-column window starts at X 30, not 31": {"left38": 30},
         "a sprite's top row is on the line of its Y": {"sprite_line": 0},
         "$D016, $D018 and $D011 are taken at the line's end": {"regs_cycle": 63},
         "a store to $D020 shows from column 8c, not 8c + 1": {"border_from": 0}}


def paint(name, rules=None):
    """the photograph of the frame, painted: colour numbers, H x W"""
    rl = dict(RULES, **(rules or {}))
    w, h, line0, xoff = GEOMETRY[C.JOBS[name][2]]
    m = Machine(name)
    start = photo_frame(name) * FRAME
    X = np.arange(w) - xoff                     # the chip's X of each column
    debug = X + 112                             # its debug column
    out = np.zeros((h, w), np.uint8)
    d020 = [(clk, v) for clk, a, v in m.later if a == 0xD020]
    vcbase, rc, display, buf = 0, 0, False, None
    for line in range(LINES):
        t_line = start + line * CYC
        mem = m.advance(t_line + 14)
        ys = int(mem[0xD011] & 7)
        den = bool(int(mem[0xD011]) & 0x10)
        bad = 48 <= line <= 247 and (line & 7) == ys and den
        vc = vcbase
        if bad:
            display, rc = True, 0
        mem = m.advance(t_line + rl["regs_cycle"])
        if bad:
            vm = (int(mem[0xD018]) >> 4) * 0x400
            buf = (vm, mem[vm + vc: vm + vc + 40].copy(),
                   mem[0xD800 + vc: 0xD800 + vc + 40].copy())
        if not rl["counters"]:                  # the row under the line, fetched there
            r = (line - 48 - ys) // 8
            if 48 + ys <= line and r < 25:
                vm = (int(mem[0xD018]) >> 4) * 0x400
                buf = (vm, mem[vm + 40 * r: vm + 40 * r + 40].copy(),
                       mem[0xD800 + 40 * r: 0xD800 + 40 * r + 40].copy())
                display, rc = True, (line - 48 - ys) % 8
            else:
                display = False
        y = line - line0
        if 0 <= y < h:
            out[y] = paint_line(mem, rl, X, debug, d020, t_line, line, display, rc, buf)
        if display:
            vc += 40
        if rl["counters"]:
            if rc == 7:
                vcbase = vc
                display = bad
            if display:
                rc = (rc + 1) & 7
    return out


def paint_line(mem, rl, X, debug, d020, t_line, line, display, rc, buf):
    w = len(X)
    border = np.full(w, int(mem[0xD020]) & 15, np.uint8)
    for clk, v in d020:
        if t_line < clk <= t_line + CYC:
            border[debug >= 8 * (clk - t_line) + rl["border_from"]] = v & 15
    rsel = int(mem[0xD011]) & 8
    top, bottom = (51, 250) if rsel else (rl["top0"], 246)
    if not top <= line <= bottom:
        return border
    x = int(mem[0xD016] & 7)
    mcm = bool(int(mem[0xD016]) & 0x10)
    csel = int(mem[0xD016]) & 8
    ecm_bmm = int(mem[0xD011]) & 0x60
    left, right = (24, 343) if csel else (rl["left38"], 334)
    inside = (X >= left) & (X <= right)
    bg = int(mem[0xD021]) & 15
    p_ = X - 24 - x
    ok = (p_ >= 0) & (p_ < 320)
    c = np.where(ok, p_ // 8, 0)
    bit = np.where(ok, p_ % 8, 0)
    if display:
        _vm, codes, cols = buf
        cb = (int(mem[0xD018]) & 0x0E) * 0x400
        byte = mem[cb + 8 * codes.astype(int) + rc][c]
        colour = cols[c]
    else:
        byte = np.full(w, mem[0x3FFF], np.uint8)
        colour = np.zeros(w, np.uint8)
        ok = np.ones(w, bool)
    hires_bit = (byte >> (7 - bit)) & 1
    pair = (byte >> (6 - 2 * (bit // 2))) & 3
    multi = mcm & (colour >= 8)
    shared = np.array([bg, int(mem[0xD022]) & 15, int(mem[0xD023]) & 15, 0], np.uint8)
    mc_px = np.where(pair == 3, colour & 7, shared[pair])
    fg = colour & 7 if mcm else colour
    hi_px = np.where(hires_bit == 1, fg, bg)
    px = np.where(ok, np.where(multi, mc_px, hi_px), bg).astype(np.uint8)
    if ecm_bmm == 0x60 and rl["invalid_black"]:
        px[:] = 0
    # the sprites, sprite 0 in front
    vm_now = (int(mem[0xD018]) >> 4) * 0x400
    for n in reversed(range(8)):
        if not int(mem[0xD015]) >> n & 1:
            continue
        sr = line - (int(mem[0xD001 + 2 * n]) + rl["sprite_line"])
        if not 0 <= sr < 21:
            continue
        sx = int(mem[0xD000 + 2 * n]) + 256 * (int(mem[0xD010]) >> n & 1)
        if sx >= 504:
            continue
        ptr = int(mem[vm_now + 0x3F8 + n])
        bits = np.unpackbits(mem[64 * ptr + 3 * sr: 64 * ptr + 3 * sr + 3])
        for b in np.nonzero(bits)[0]:
            col = np.nonzero(X == sx + b)[0]
            if len(col):
                px[col] = int(mem[0xD027 + n]) & 15
    row = border.copy()
    row[inside] = px[inside]
    return row


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


# --------------------------------------------------------------------------- measures

def region(name, lines, xs):
    """the photograph's pixels of lines lines[0]-lines[1] and X xs[0]-xs[1]"""
    w, h, line0, xoff = GEOMETRY[C.JOBS[name][2]]
    return shot(name)[lines[0] - line0: lines[1] - line0 + 1, xs[0] + xoff: xs[1] + xoff + 1]


def camera_moves(a, b, d=2):
    """the (dx, dy) for which b is a seen from a camera moved dx right and dy
    down: b(x, y) = a(x + dx, y + dy), d pixels round the edge left out"""
    h, w = a.shape
    B = b[d:h - d, d:w - d]
    return [(dx, dy) for dy in range(-d, d + 1) for dx in range(-d, d + 1)
            if (a[d + dy:h - d + dy, d + dx:w - d + dx] == B).all()]


PLAY = {"vertical": ((55, 246), (31, 334)), "eight": ((55, 198), (31, 334)),
        "jumpy": ((55, 198), (31, 334)), "charpar": ((55, 246), (31, 334))}
BANDS = [((51, 114), (31, 334)), ((115, 170), (31, 334)), ((171, 250), (31, 334))]


def expected_move(prog, n):
    """the camera's move in the interrupt of count n"""
    return G.path(prog)[n % G.LOOP]


def motion(prog, kind="normal"):
    """for each pair of photographs of consecutive counts: the camera's move
    measured, and the program's"""
    names = sorted((C.JOBS[k][1], k) for k in C.JOBS
                   if C.JOBS[k][0] == prog and C.JOBS[k][2] == kind)
    out = []
    for (n, a), (n1, b) in zip(names, names[1:]):
        if n1 != n + 1:
            continue
        lines, xs = PLAY[prog]
        got = camera_moves(region(a, lines, xs), region(b, lines, xs))
        out.append({"count": n1, "measured": got, "program": list(expected_move(prog, n1))})
    return out


def band_motion():
    names = sorted((C.JOBS[k][1], k) for k in C.JOBS
                   if C.JOBS[k][0] == "parallax" and C.JOBS[k][2] == "normal")
    out = []
    for (n, a), (n1, b) in zip(names, names[1:]):
        got = [camera_moves(region(a, *band), region(b, *band)) for band in BANDS]
        out.append({"count": n1, "measured": got,
                    "program": [int(n1 % (1 << shift) == 0) for _r, shift, _c in G.BANDS]})
    return out


def frame_regs(name):
    """$D011 and $D016 as the photograph's frame starts"""
    m = Machine(name)
    mem = m.advance(photo_frame(name) * FRAME)
    return int(mem[0xD011]), int(mem[0xD016])


def stores_in(name, regs, lines, frame=0):
    """stores to regs in lines lines[0]-lines[1] of the photograph's frame
    (+ frame): (register, line, cycle, value)"""
    p = photo_frame(name) + frame
    return [[f"${a:04X}", ln, c, v] for k, a, ln, c, v, clk in stops(name)
            if k == "store" and a in regs and clk // FRAME == p and lines[0] <= ln <= lines[1]]


def marks():
    """vertical.asm: the line and cycle of the white border's store, by YSCROLL"""
    out = []
    for name in C.JOBS:
        if C.JOBS[name][0] != "vertical":
            continue
        ys = frame_regs(name)[0] & 7
        st = [s for s in stores_in(name, [0xD020], (0, 311)) if s[3] == G.MARK_COLOUR]
        out.append({"photo": name, "yscroll": ys, "bad_198": (198 & 7) == ys,
                    "line": st[0][1], "cycle": st[0][2]})
    return out


DIGITS_X = (88, 127)             # the panel's numbers, columns 8-10, XSCROLL 7, left out


def panel_offset(name, ref="eight167"):
    """the lines the panel is moved down from eight.asm's panel, lines 207-238
    of ref, the numbers left out; its first line is not compared (jumpy.asm
    sets the panel's XSCROLL late in it)"""
    keep = np.ones(334 - 31 + 1, bool)
    keep[DIGITS_X[0] - 31:DIGITS_X[1] - 31 + 1] = False
    want = region(ref, (208, 238), (31, 334))[:, keep]
    return [d for d in range(-9, 9) if
            (region(name, (208 + d, 238 + d), (31, 334))[:, keep] == want).all()]


def black_band(name):
    """pixels of lines 199-206 in the window that are not black"""
    return int((region(name, G.BAND, (31, 334)) != 0).sum())


CUT_LABELS = {"eight": ["black", "ys6", "ys7", "show"], "jumpy": ["ys0", "show"]}


def cut_stores(prog):
    """the cut's stores in the photographs of counts 166-174 (YSCROLL 0-7)"""
    out = []
    for n in range(166, 175):
        name = f"{prog}{n}"
        out.append({"photo": name, "yscroll": frame_regs(name)[0] & 7,
                    "stores": stores_in(name, [0xD011, 0xD016], (190, 210))})
    return out


def first_cycle(line, cycle):
    """an exec stop's line and cycle are those before the instruction's
    first cycle (chapter 22): the first cycle itself, numbered from 1"""
    return (line, cycle + 1) if cycle < CYC else ((line + 1) % LINES, 1)


def execs(name):
    """{label: [(clock, line, cycle)]} of the routines the monitor stopped at"""
    lab = C.labels(prog_of(name))
    by = {}
    for v, k in sorted(((v, k) for k, v in lab.items()), reverse=True):
        by.setdefault(v, k)
    out = {}
    for k, a, ln, c, v, clk in stops(name):
        if k == "exec" and a in by:
            out.setdefault(by[a], []).append((clk, ln, c))
    return out


def span(name, begin, end, after=None):
    """the first begin...end of the run (after clock after): its start line
    and cycle, its end line, its cycles"""
    ex = execs(name)
    for clk, ln, c in ex.get(begin, []):
        if after is not None and clk < after:
            continue
        fin = next(((t, l2, c2) for t, l2, c2 in ex.get(end, []) if t > clk), None)
        if fin:
            st = sum(1 for k, a, l2, c2, v, t in stops(name) if k == "store" and
                     clk < t <= fin[0])     # a store's cycle is the next exec stop's
            return {"from": list(first_cycle(ln, c)), "to": list(first_cycle(fin[1], fin[2])),
                    "cycles": fin[0] - clk, "stores": st, "clock": clk}
    return None


PRELUDE, POSTLUDE = 24, 22      # irq to dump0, and out to the end of the RTI


def handler(name):
    """the interrupt of count n, from its first instruction to the end of its
    RTI; the copy in it, if any; and the same handler run again in sim6502
    from dump0, with the RAM and the registers the monitor saved there"""
    ex = execs(name)
    m = Machine(name)
    t0 = m.t0
    d0 = [e for e in ex["dump0"] if e[0] == t0][0]
    fin = next(e for e in ex["out"] if e[0] > t0)
    out = {"from": list(first_cycle(d0[1], d0[2])), "to_line": fin[1],
           "cycles": fin[0] - t0 + PRELUDE + POSTLUDE, "monitor": fin[0] - t0}
    for begin, end in (("jump", "copied"), ("ahead", "done"), ("putcol", "therow"),
                       ("putrowx", "done"), ("copy0", "copy0x"), ("copy1", "copy1x"),
                       ("copy2", "copy2x"), ("turn", "turned")):
        s = span(name, begin, end, t0)
        if s and s["from"] and s["cycles"] < fin[0] - t0:
            if [e for e in ex.get(begin, []) if t0 < e[0] < fin[0]]:
                out[begin] = s
    out["sim"] = sim_handler(name, d0)
    return out


def sim_handler(name, d0):
    prog = prog_of(name)
    lab = C.labels(prog)
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    mm = Machine(name)
    for a in range(0x4000):
        m.ram[a] = int(mm.first[a])
    m.ram[1] = 0x35
    for r in range(0x2F):
        m.vic[r] = int(mm.first[0xD000 + r])
    m.vic[0x11] &= 0x7F
    m.den30 = True
    line, cycle = first_cycle(d0[1], d0[2])
    m.t = t0 = line * CYC + cycle - 1
    m.pc = lab["dump0"]
    m.sp = 0xF0
    while m.pc != lab["out"]:
        m.step()
    return m.t - t0


def corner(name):
    """the stores to the corner cell of a diagonal step, in the screen behind,
    during the interrupt of count n: (row, column, stores)"""
    m = Machine(name)
    h = handler(name)
    p = G.simulate(prog_of(name))[count_of(name) + 1]
    cdx, cdy = p[4], p[5]
    row = G.PANEL_ROWS - 1 if cdy > 0 else 0
    col = 0 if cdx < 0 else 39
    front = [v for clk, a, v in m.later if a == 0xD018 and clk < h["jump"]["clock"]]
    back = G.SCREEN_B if (front[-1] if front else int(m.first[0xD018])) == G.MEMPTR_A \
        else G.SCREEN_A
    a = back + 40 * row + col
    end = h["jump"]["clock"] + h["cycles"]
    n = sum(1 for clk, a_, v in m.later if a_ == a and h["jump"]["clock"] <= clk < end)
    return {"row": row, "column": col, "stores": n}


def code_bytes(prog):
    """the bytes of the six copies and of the new row and column"""
    lab = C.labels(prog)
    out = {}
    for r in ("ab_m", "ba_m", "ab_0", "ba_0", "ab_p", "ba_p"):
        out[r] = lab[r + "x"] + 1 - lab[r]
    out["putrowx"] = lab["putcol"] - lab["putrowx"]
    out["putcol"] = lab["ab_m"] - lab["putcol"]
    return out


def front_stores(prog):
    """stores to the screen shown, while the beam is in the window: none"""
    n = 0
    for name in C.JOBS:
        if C.JOBS[name][0] != prog:
            continue
        m = Machine(name)
        start = photo_frame(name) * FRAME
        mem = m.advance(start + 48 * CYC)
        vm = (int(mem[0xD018]) >> 4) * 0x400
        n += sum(1 for clk, a, v in m.later if start + 48 * CYC <= clk < start + 251 * CYC
                 and vm <= a < vm + 1000)
    return n


def pillars(name):
    """charpar.asm: the X of the window's columns lit on every line of rows
    0-19 (the pillars' edges; the wall never lights a whole column)"""
    a = region(name, (55, 55 + 8 * G.WALL_ROWS - 1), (31, 334))
    return [int(x) + 31 for x in np.nonzero((a != 0).all(axis=0))[0]]


def wall_phase(name):
    """charpar.asm: X mod 8 of the left edges of the wall's windows, in the
    glyph's line 1 (.####...) of row 0, away from the pillars"""
    a = region(name, (56, 56), (31, 334))[0] != 0
    edges = [x + 31 for x in range(1, len(a) - 4) if a[x] and not a[x - 1]
             and a[x:x + 4].all() and not a[x + 4]]
    return sorted({e % 8 for e in edges})


def charpar_motion():
    names = [f"charpar{n}" for n in range(128, 133)]
    out = []
    for a, b in zip(names, names[1:]):
        pa, pb = pillars(a), pillars(b)
        out.append({"photo": b, "pillars": sorted({x - y for x in pb for y in pa
                                                  if abs(x - y) <= 2 and x - y != 0} |
                                                 ({0} if pa == pb else set())),
                    "pillar_edges": pb, "wall_phase": [wall_phase(a), wall_phase(b)]})
    return out


def stars_seen(name):
    """the character stars (far: grey, near: white) and the sprites' centres
    in the photograph: {kind: [(X, line)]}"""
    a = region(name, (51, 250), (24, 343))
    out = {}
    for kind, colour in (("far", G.STAR_COLOURS[0]), ("near", G.STAR_COLOURS[1])):
        ys, xs = np.nonzero(a == colour)
        out[kind] = sorted((int(x) + 24, int(y) + 51) for y, x in zip(ys, xs))
    s = a == G.SPRITE_COLOUR
    ys, xs = np.nonzero(s[1:-1, 1:-1] & s[:-2, 1:-1] & s[2:, 1:-1] & s[1:-1, :-2] & s[1:-1, 2:])
    out["sprites"] = sorted((int(x) + 25, int(y) + 52) for y, x in zip(ys, xs))
    return out


def star_motion():
    """for each pair of photographs, the moves of each kind of star: the X
    differences between a star and the nearest one on its line in the next
    photograph (wraps at the edges left out)"""
    out = []
    names = [f"stars{n}" for n in range(128, 133)]
    for a, b in zip(names, names[1:]):
        sa, sb = stars_seen(a), stars_seen(b)
        got = {}
        for kind in sa:
            moves = []
            for x, y in sa[kind]:
                near = [x2 - x for x2, y2 in sb[kind] if y2 == y and -6 <= x2 - x <= 2]
                if near:
                    moves.append(max(near))
            got[kind] = {"stars": len(sa[kind]), "moves": sorted(set(moves))}
        out.append({"photo": b, "count": C.JOBS[b][1], **got})
    return out


def results():
    res = {"versions": versions(), "photos": check()}
    moved = {k: {n: int((shot(n) != paint(n, v)).sum()) for n in C.JOBS}
             for k, v in MOVED.items()}
    res["moved"] = {k: sum(v.values()) for k, v in moved.items()}
    res["moved_in"] = {k: [n for n, x in v.items() if x] for k, v in moved.items()}
    res["motion"] = {p: motion(p) for p in ("vertical", "eight", "jumpy")}
    res["bands"] = band_motion()
    res["marks"] = marks()
    res["panel_offset"] = {n: panel_offset(n) for n in C.JOBS if C.JOBS[n][0] in ("eight", "jumpy")
                        and C.JOBS[n][2] == "normal"}
    res["black_band"] = {n: black_band(n) for n in C.JOBS if C.JOBS[n][0] == "eight"
                         and C.JOBS[n][2] == "normal"}
    res["cut_stores"] = {p: cut_stores(p) for p in ("eight", "jumpy")}
    res["splits"] = {n: stores_in(n, [0xD016], (100, 200)) for n in C.JOBS
                     if C.JOBS[n][0] == "parallax"}
    res["handlers"] = {n: handler(n) for n in C.JOBS if C.JOBS[n][2] == "normal"}
    res["corner"] = {n: corner(n) for n in ("eight182", "eight239")}
    res["code_bytes"] = {p: code_bytes(p) for p in ("vertical", "eight")}
    res["front_stores"] = {p: front_stores(p) for p in ("vertical", "eight", "jumpy",
                                                         "charpar")}
    res["cut_spans"] = {n: span(n, "cut", "show") for n in C.JOBS
                        if C.JOBS[n][0] in ("eight", "jumpy") and C.JOBS[n][2] == "normal"}
    res["charpar"] = charpar_motion()
    res["stars"] = star_motion()
    res["simulate"] = {p: {str(n): list(v) for n, v in G.simulate(p).items()
                           if 100 <= n <= 255} for p in ("vertical", "eight")}
    return res


def check(names=None):
    out = {}
    for name in names or C.JOBS:
        out[name] = int((shot(name) != paint(name)).sum())
    return out


def main():
    res = results()
    with open(os.path.join(HERE, "meas28.json"), "w") as f:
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
    for n, h in res["handlers"].items():
        assert h["sim"] == h["monitor"], (n, h)


if __name__ == "__main__":
    if sys.argv[1:]:
        for k, v in check(sys.argv[1:]).items():
            print(k, v)
    else:
        main()
