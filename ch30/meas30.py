#!/usr/bin/env python3
"""meas30.py -- chapter 30's photographs, built again, and the intro measured.

    python3 meas30.py           (after cap30.py)
    python3 meas30.py NAME...   (how many pixels of those photographs the
                                 model paints wrong)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached n, in the frame's interrupt
at line 249 of the frame before the photograph (logo.asm counts in its main
program, at line 251): the RAM the VIC-II sees ($0000-$3FFF), the Color RAM
and the VIC-II's registers. Then it replays every store the monitor printed
after that, each at its cycle, and runs the VIC-II line by line, with the
rules of the chapters before:

  * the text, chapter 28's: a bad line where the low three bits of the line
    are YSCROLL, in lines 48-247 with the screen on; VC, VCBASE and RC as
    Christian Bauer counts them; multicolour characters where the colour is
    8 or more;
  * the bitmap, chapter 12's: the byte at the bitmap's base + 8 x (VC +
    column) + RC; in multicolour, 00 the background, 01 the screen byte's
    high nibble, 10 its low nibble, 11 the Color RAM;
  * the mode bits, $D016 and $D018 as they are in cycle 15 of the line; the
    background ($D021) and the border ($D020) column by column, a store in
    cycle c from debug column 8c + 1 on;
  * the border, chapter 24's: Bauer's two flip-flops, cycle by cycle, with
    the compare lines 51/55 and 251/247 and the compare cycles 17/18 and
    57/56; a check sees the stores up to its own cycle;
  * the sprites, chapter 29's: Y compared in the cycles of the chip
    (55-56 on the 6569), DMA, MC and MCBASE as Bauer has them, fetched in
    the chip's sprite cycles (from 58 on the 6569, from 59 on the 6567R8,
    two cycles a sprite); multicolour sprites in pairs of pixels, 01
    $D025, 10 the sprite's colour, 11 $D026; sprite 0 in front, the
    sprites in front of the picture, the border in front of them.

Sprites whose DMA was already on when the monitor saved the memory (the
intro's sprites on the 6567R8, whose bottom border is only 263 - 249 lines
from the top) start from their Y: a sprite whose Y is a line from 1 to 21
before the save line is on, its MCBASE three a line on since then.

Then it compares the painting with the photograph, pixel by pixel, and moves
the rules one at a time to show that each one is needed.

Then it measures what the chapter prints. Results in meas30.json.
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
import cap30 as C                # noqa: E402
import gen30 as G                # noqa: E402
import vicmem as V               # noqa: E402
import sim6502 as S              # noqa: E402

SHOTS = os.path.join(HERE, "shots")
# cycles a line, lines a frame, the sprites' Y compares, MC loaded, MCBASE
# counted, sprite 0's first fetch cycle
CHIP = {"pal": {"cyc": 63, "lines": 312, "ycmp": (55, 56), "mc_load": 58, "dma_off": 16,
                "fetch": 58},
        "ntsc": {"cyc": 65, "lines": 263, "ycmp": (56, 57), "mc_load": 59, "dma_off": 16,
                 "fetch": 59}}
# w, h, first line, the column of X 0
GEOMETRY = {("pal", "normal"): (384, 272, 16, 8), ("pal", "debug"): (504, 312, 0, 112),
            ("ntsc", "normal"): (384, 247, 28, 8)}
DEBUG0 = 112                    # the debug column of X 0
SAVE_LINE = G.BORDER_LINE       # the line of the frame's interrupt, where the memory is saved

# Bauer's border (chapter 24): compare lines for RSEL 1 and 0, compare
# cycles for CSEL 1 and 0, counted from 1
TOP = {1: 51, 0: 55}
BOTTOM = {1: 251, 0: 247}
LEFT = {1: 17, 0: 18}
RIGHT = {1: 57, 0: 56}

STOP = re.compile(r"\(Stop on\s+(store|exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                  r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s+(?:[0-9A-F]{2} )+"
                  r"\s*([A-Z]{3})[^\n]*?- A:([0-9A-F]{2}) X:([0-9A-F]{2}) Y:([0-9A-F]{2})"
                  r"[^\n]*?(\d+)\s*$", re.M)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    return {"acme": acme.splitlines()[0], "numpy": np.__version__}


# --------------------------------------------------------------------------- the logs

def prog_of(name):
    return C.JOBS[name][0]


def std_of(name):
    return C.JOBS[name][3]


def chip(name):
    return CHIP[std_of(name)]


def frame_len(name):
    c = chip(name)
    return c["cyc"] * c["lines"]


def labels_of(name):
    return C.labels_of(prog_of(name), std_of(name))


def stops(name):
    """(kind, address, line, cycle, value, clock): a store's value from the
    register its instruction stores"""
    log = open(os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()
    cyc, frame = chip(name)["cyc"], frame_len(name)
    out = []
    for k, a, ln, c, ins, ra, rx, ry, clk in STOP.findall(log):
        v = {"STA": ra, "STX": rx, "STY": ry}.get(ins, ra)
        out.append((k, int(a, 16), int(ln), int(c), int(v, 16), int(clk)))
        if k == "store":
            assert ins in ("STA", "STX", "STY"), (name, ins)
        assert int(clk) % frame == int(ln) * cyc + int(c), (name, ln, c, clk)
    return out


def photo_frame(name):
    return int(open(os.path.join(SHOTS, name + ".frame")).read())


class Machine:
    """the memory the monitor saved, and the stores after it, replayed in
    order: advance(t) applies every store before clock t"""

    def __init__(self, name):
        self.name = name
        lab = labels_of(name)
        self.stops = stops(name)
        dumps = [s for s in self.stops if s[0] == "exec" and s[1] == lab["dump0"]]
        self.t0 = dumps[-1][5]
        assert self.t0 // frame_len(name) == photo_frame(name) - 1, name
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

    def stores(self, t, u, regs):
        """the stores to regs in clocks t <= clk < u"""
        return [(clk, a, v) for clk, a, v in self.later if t <= clk < u and a in regs]


# --------------------------------------------------------------------------- the model

RULES = {"regs_cycle": 15, "colour_from": 1, "bg_from": 1, "flipflops": True,
         "mc_bitmap": True, "mc_sprites": True, "busy": True, "SEES": 1,
         "TOP": TOP, "BOTTOM": BOTTOM, "LEFT": LEFT, "RIGHT": RIGHT, "chip": None,
         "prime": True}
MOVED = {
    "the border closed from line 251 to line 50, as in chapters 28 and 29":
        {"flipflops": False},
    "the bottom compared in line 250, not 251": {"BOTTOM": {1: 250, 0: 246}},
    "the multicolour bitmap's 01 and 10 swapped": {"mc_bitmap": "swapped"},
    "the sprites drawn one pixel a bit, not in pairs": {"mc_sprites": False},
    "XSCROLL taken in cycle 11, before the kernel's store in cycle 12":
        {"regs_cycle": 11},
    "the sprites off when the memory is saved, whatever their Y": {"prime": False},
}


def column_values(base, stores, t_line, frm, columns):
    """a register's value at each debug column of a line"""
    out = np.full(columns, base, np.int32)
    for clk, _a, v in stores:
        c = clk - t_line                    # the store's cycle
        if 8 * c + frm < columns:
            out[max(8 * c + frm, 0):] = v
    return out


def x_of_columns(cyc):
    """the X of each debug column: 0 at column 112; the 6567R8's 520 pixels
    pass X $1F8-$1FF twice, the 6569's 504 count 0-$1F7"""
    col = np.arange(8 * cyc)
    if cyc == 63:
        return (col - DEBUG0) % 504
    x = (col - DEBUG0) % 520
    return np.where(x >= 512, x - 8, x)


class Sprites:
    def __init__(self, ch):
        self.ch = ch
        self.dma = [False] * 8
        self.display = [False] * 8
        self.mcbase = [0] * 8
        self.mc = [0] * 8
        self.row = [None] * 8               # the bytes fetched for the next line
        self.shown = [None] * 8             # the bytes the line draws
        self.start = [None] * 8             # the line its DMA started

    def when(self, n):
        """(0 this line or 1 the next, cycle) of sprite n's fetch"""
        c = self.ch["fetch"] + 2 * n
        cyc = self.ch["cyc"]
        return (0, c) if c <= cyc else (1, c - cyc)

    def fetch(self, mem, n):
        if not self.dma[n]:
            self.row[n] = None
            return
        vm = (int(mem[0xD018]) >> 4) * 0x400
        ptr = int(mem[vm + 0x3F8 + n])
        a = 64 * ptr + self.mc[n]
        self.row[n] = (bytes(mem[a:a + 3]), self.display[n], self.start[n])
        self.mc[n] += 3

    def prime(self, mem, line, gl):
        """the sprites whose DMA is on at the start of line `line`: their Y
        a line from 1 to 21 before it"""
        for n in range(8):
            y = int(mem[0xD001 + 2 * n])
            k = (line - 1 - y) % 256               # the lines since the compare's
            if int(mem[0xD015]) >> n & 1 and k <= 20:
                self.dma[n] = self.display[n] = True
                self.mcbase[n] = self.mc[n] = 3 * k
                self.start[n] = gl - 1 - k
                if self.when(n)[0] == 0:
                    self.fetch(mem, n)


def border_line(state, line, d011, d016, stores, t_line, rl, cyc):
    """Bauer's two flip-flops through one line, cycle by cycle (chapter 24):
    True where the border is, column by column. state: [main, vertical,
    the vertical one's next value]"""
    main, vert, setv = state
    row = np.zeros(8 * cyc, bool)
    k = 0
    for c in range(1, cyc + 1):
        while k < len(stores) and stores[k][0] <= t_line + c - rl["SEES"]:
            _t, a, v = stores[k]
            if a == 0xD011:
                d011 = v
            else:
                d016 = v
            k += 1
        rsel, csel, den = d011 >> 3 & 1, d016 >> 3 & 1, d011 >> 4 & 1
        before = main
        if c == rl["LEFT"][csel]:
            if line == rl["BOTTOM"][rsel]:
                setv = 1
            vert = setv
            if not vert:
                main = 0
        if c == rl["RIGHT"][csel]:
            main = 1
        row[8 * (c - 1): 8 * c - 1] = before
        row[8 * c - 1] = before if csel else main
        if line == rl["TOP"][rsel] and den:
            vert = setv = 0
        if line == rl["BOTTOM"][rsel]:
            setv = 1
        if c == 1:
            vert = setv
    state[:] = [main, vert, setv]
    return row


def paint(name, rules=None, trace=None):
    """the photograph of the frame, painted: colour numbers, H x W. trace, a
    dict, gets the sprites' DMA starts (sprite, line) and the lines each
    sprite drew (sprite, line, X)"""
    rl = dict(RULES, **(rules or {}))
    std = std_of(name)
    ch = dict(CHIP[rl["chip"] or std])
    ch["cyc"], ch["lines"] = CHIP[std]["cyc"], CHIP[std]["lines"]
    cyc, lines = ch["cyc"], ch["lines"]
    w, h, line0, xoff = GEOMETRY[std, C.JOBS[name][2]]
    m = Machine(name)
    start = photo_frame(name) * cyc * lines
    out = np.zeros((h, w), np.uint8)
    sp = Sprites(ch)
    vcbase, rc, display, buf = 0, 0, False, None
    X = x_of_columns(cyc)
    flip = [1, 0, 0]                        # main set, the vertical one clear: line 249
    gl0 = SAVE_LINE - lines                 # line 249 of the frame before
    if rl["prime"]:
        sp.prime(m.advance(start + gl0 * cyc + 1), SAVE_LINE, gl0)
    for gl in range(gl0, lines):
        t_line = start + gl * cyc
        line = gl % lines
        pre = m.advance(t_line)[0xD000:0xD02F].astype(np.int32).copy()
        base = m.advance(t_line + 1)[0xD000:0xD02F].astype(np.int32).copy()
        for n in range(8):                  # the fetches of the line before, in this one
            nxt, c = sp.when(n)
            if nxt:
                m.advance(t_line + c)
                sp.fetch(m.mem, n)
        sp.shown = list(sp.row)
        sp.row = [None] * 8
        brow = border_line(flip, line, int(base[0x11]), int(base[0x16]),
                           m.stores(t_line + 1, t_line + cyc, {0xD011, 0xD016}), t_line,
                           rl, cyc)
        early = rl["regs_cycle"] <= 14
        if early:
            regs = m.advance(t_line + rl["regs_cycle"])[0xD000:0xD02F].astype(np.int32).copy()
        mem = m.advance(t_line + 14)
        ys = int(mem[0xD011] & 7)
        den = bool(int(mem[0xD011]) & 0x10)
        inframe = gl >= 0
        bad = inframe and 48 <= line <= 247 and (line & 7) == ys and den
        vc = vcbase
        if bad:
            display, rc = True, 0
        if not early:
            regs = m.advance(t_line + rl["regs_cycle"])[0xD000:0xD02F].astype(np.int32).copy()
        if bad:
            vm = (int(regs[0x18]) >> 4) * 0x400
            buf = (mem[vm + vc: vm + vc + 40].copy(), mem[0xD800 + vc: 0xD800 + vc + 40].copy())
        mem = m.advance(t_line + ch["dma_off"])
        for n in range(8):
            if sp.dma[n]:
                sp.mcbase[n] += 3
                if sp.mcbase[n] >= 63:
                    sp.dma[n] = sp.display[n] = False
        y = (line - line0) % lines
        if inframe and y < h:
            row = paint_line(m, mem, rl, pre, base, regs, t_line, line, display, rc, vc, buf, sp,
                             brow, X, cyc, trace)
            out[y] = row[DEBUG0 - xoff: DEBUG0 - xoff + w]
        if inframe:
            if display:
                vc += 40
            if rc == 7:
                vcbase = vc
                display = bad
            if display:
                rc = (rc + 1) & 7
        for c in ch["ycmp"]:
            mem = m.advance(t_line + c)
            for n in range(8):
                if (int(mem[0xD015]) >> n & 1 and int(mem[0xD001 + 2 * n]) == line & 255
                        and (not sp.dma[n] or not rl["busy"])):
                    sp.dma[n], sp.mcbase[n] = True, 0
                    sp.start[n] = gl
                    if trace is not None and gl >= 0:
                        trace.setdefault("starts", []).append((n, line))
        mem = m.advance(t_line + ch["mc_load"])
        for n in range(8):
            sp.mc[n] = sp.mcbase[n]
            if sp.dma[n] and int(mem[0xD001 + 2 * n]) == line & 255:
                sp.display[n] = True
        for n in range(8):
            nxt, c = sp.when(n)
            if not nxt:
                m.advance(t_line + c)
                sp.fetch(m.mem, n)
    return out


def paint_line(m, mem, rl, pre, base, regs, t_line, line, display, rc, vc, buf, sp, brow, X,
               cyc, trace=None):
    """a whole line in debug columns. The colours from pre, the registers
    before the line's cycle 0, and the line's stores; X from base, after
    cycle 0"""
    W = 8 * cyc
    d020 = m.stores(t_line, t_line + cyc, {0xD020})
    border = column_values(int(pre[0x20]) & 15, d020, t_line, rl["colour_from"], W)
    d021 = m.stores(t_line, t_line + cyc, {0xD021})
    bg = column_values(int(pre[0x21]) & 15, d021, t_line, rl["bg_from"], W)
    if not rl["flipflops"]:
        brow = brow.copy()
        if not 51 <= line <= 250:
            brow[:] = True
    row = border.astype(np.uint8)
    if brow.all():
        return row
    d011, d016, d018 = int(regs[0x11]), int(regs[0x16]), int(regs[0x18])
    xs = d016 & 7
    mcm = bool(d016 & 0x10)
    bmm = bool(d011 & 0x20)
    ecm = bool(d011 & 0x40)
    p_ = X - 24 - xs
    ok = (p_ >= 0) & (p_ < 320)
    c = np.where(ok, p_ // 8, 0)
    bit = np.where(ok, p_ % 8, 0)
    if display:
        codes, cols = buf
        codes = codes.astype(np.int32)[c]
        cols = cols.astype(np.int32)[c]
        if bmm:
            bb = (d018 & 8) * 0x400
            byte = mem[bb + 8 * (vc + c) + rc].astype(np.int32)
        else:
            cb = (d018 & 0x0E) * 0x400
            byte = mem[cb + 8 * codes + rc].astype(np.int32)
    else:
        byte = np.full(W, int(mem[0x39FF if ecm else 0x3FFF]), np.int32)
        codes = np.zeros(W, np.int32)
        cols = np.zeros(W, np.int32)
        ok = np.ones(W, bool)
    hires_bit = (byte >> (7 - bit)) & 1
    pair = (byte >> (6 - 2 * (bit // 2))) & 3
    if ecm:
        assert bmm or mcm, "ECM text: not in this chapter"
        px = np.zeros(W, np.int32)              # the invalid modes: black
    elif bmm:
        lo, hi = codes & 15, codes >> 4
        if mcm:
            one, two = (lo, hi) if rl["mc_bitmap"] == "swapped" else (hi, lo)
            px = np.select([pair == 0, pair == 1, pair == 2], [bg, one, two], cols)
        else:
            px = np.where(hires_bit == 1, hi, lo)
    else:
        multi = mcm & (cols >= 8)
        shared = [bg, int(regs[0x22]) & 15, int(regs[0x23]) & 15]
        mc_px = np.select([pair == 0, pair == 1, pair == 2], shared, cols & 7)
        fg = cols & 7 if mcm else cols
        hi_px = np.where(hires_bit == 1, fg, bg)
        px = np.where(multi, mc_px, hi_px)
    px = np.where(ok, px, bg).astype(np.uint8)
    # the sprites, sprite 0 in front
    assert int(regs[0x17]) == 0 and int(regs[0x1D]) == 0 and int(regs[0x1B]) == 0
    for n in reversed(range(8)):
        if sp.shown[n] is None or not sp.shown[n][1]:
            continue
        data, _disp, began = sp.shown[n]
        sx = int(base[2 * n]) + 256 * (int(base[0x10]) >> n & 1)
        starts = np.nonzero(sx == X)[0]
        if not len(starts):
            continue
        s0 = starts[0]
        if trace is not None:
            trace.setdefault("rows", []).append((n, line, sx, began))
        stores = m.stores(t_line, t_line + cyc, {0xD027 + n, 0xD025, 0xD026})
        col = [column_values(int(pre[a]) & 15, [s for s in stores if s[1] == 0xD000 + a],
                             t_line, rl["colour_from"], W) & 15 for a in (0x25, 0x27 + n, 0x26)]
        bits = np.unpackbits(np.frombuffer(data, np.uint8))
        multi = int(regs[0x1C]) >> n & 1 and rl["mc_sprites"]
        for b in range(24):
            d = s0 + b
            if d >= W:
                break
            if multi:
                v = 2 * bits[b & ~1] + bits[b | 1]
                if v:
                    px[d] = col[v - 1][d]
            elif bits[b]:
                px[d] = col[1][d]
    row[~brow] = px[~brow]
    return row


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


def wrong(name, rules=None):
    return int((paint(name, rules) != shot(name)).sum())


# --------------------------------------------------------------------------- the frame, from the logs

def line_cycle(name, clk):
    c = chip(name)
    p = clk % frame_len(name)
    return p // c["cyc"], p % c["cyc"]


def frame_window(name):
    """the photograph's frame: its first clock and the next frame's"""
    t = photo_frame(name) * frame_len(name)
    return t, t + frame_len(name)


def execs(name, t0=None, t1=None):
    """the exec stops by label, [(clock, label)], polls of main once"""
    inv = {}
    for k, v in labels_of(name).items():
        if k in C.STEPS:
            inv[v] = k
    out = []
    for k, a, _ln, _c, _v, clk in stops(name):
        if k == "exec" and a in inv and (t0 is None or t0 <= clk < t1):
            if out and out[-1][1] == "main" and inv[a] == "main":
                continue
            out.append((clk, inv[a]))
    return out


def ram_of(name):
    return open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]


def io_of(name):
    return open(os.path.join(SHOTS, name + "_io.bin"), "rb").read()[2:]


# --------------------------------------------------------------------------- the logo

def unpacked(name):
    """the program a photograph shows: onefile's, the one it unpacked"""
    return prog_of(name) if prog_of(name) != "onefile" else C.UNPACKED[std_of(name)]


def logo():
    """the converter's report, and the photograph's logo against logo.png"""
    _bm, _s, _c, res = G.logo_bytes()
    want = np.repeat(G.logo_indices(), 2, axis=1)            # 80 x 320
    w, h, line0, xoff = GEOMETRY["pal", "normal"]
    ph = shot("logo128")[G.FIRST - line0: G.FIRST - line0 + G.LOGO_H]
    cols = slice(31 - 24, 335 - 24)                          # X 31-334: 38 columns
    got = ph[:, xoff + 31: xoff + 335]
    return {"cells": {str(k): v for k, v in sorted(res["cells"].items())},
            "over": len(res["over"]), "changed": res["changed"],
            "background": res["background"], "colours": sorted(int(c) for c in
                                                                np.unique(want)),
            "bytes": {"bitmap": 320 * G.LOGO_ROWS, "screen": 40 * G.LOGO_ROWS,
                      "colour": 40 * G.LOGO_ROWS},
            "photo_wrong": int((got != want[:, cols]).sum()),
            "photo_pixels": int(got.size)}


# --------------------------------------------------------------------------- the kernel and the bars

def kernel(name):
    """the kernel's stores, as gen30's Kernel placed them, against the
    monitor's in the photograph's frame"""
    prog = prog_of(name) if prog_of(name) != "onefile" else C.UNPACKED[std_of(name)]
    k = G.KERNELS.get(prog) or G.kernel(prog)
    want = [(ln, c) for ln, c, what in k.writes]
    t0, t1 = frame_window(name)
    regs = {"d021": 0xD021, "ctrl2": 0xD016}
    got = [(ln, c) for kd, a, ln, c, v, clk in stops(name)
           if kd == "store" and t0 <= clk < t1 and G.KERNEL_LINE <= ln <= G.LAST + 1
           and a in (0xD021,) + ((0xD016,) if G.has(prog, "wavy") else ())
           and not (a == 0xD016 and ln == G.LAST)]
    out = {"planned": len(want), "stored": len(got),
           "same": sum(a == b for a, b in zip(want, got)),
           "cycles": sorted({c for _l, c in got})}
    return out


def kernel_drift(name):
    """introntsc: where the kernel's background stores land on the 6567R8"""
    t0, t1 = frame_window(name)
    got = [(ln, c) for kd, a, ln, c, v, clk in stops(name)
           if kd == "store" and t0 <= clk < t1 and a == 0xD021 and ln < 200]
    modes = [(ln, c, v) for kd, a, ln, c, v, clk in stops(name)
             if kd == "store" and t0 <= clk < t1 and a in (0xD011, 0xD018) and ln < 200]
    lines = [ln for ln, _c in got]
    span = range(G.FIRST, G.LAST)
    return {"first": got[0], "last": got[-1], "count": len(got),
            "none": [ln for ln in span if ln not in lines],
            "two": sorted({ln for ln in lines if lines.count(ln) > 1}),
            # a store in cycle c shows from debug column 8c + 1: inside the
            # 38 columns (143-446) from cycle 18 to 55
            "inside": sum(18 <= c <= 55 for _l, c in got), "modes": modes}


def scroller(name):
    """XSCROLL as the scroller's interrupt stores it in the photograph's
    frame, against 6 - 2n, n the count, kept to 0-7"""
    n = C.JOBS[name][1]
    t0, t1 = frame_window(name)
    got = [v for kd, a, ln, c, v, clk in stops(name) if kd == "store" and a == 0xD016
           and t0 <= clk < t1 and ln == G.SCROLL_ON]
    return {"xs": got[0] & 7, "same": got[0] & 7 == (6 - G.SPEED * n) & 7,
            "store": [(ln, c) for kd, a, ln, c, v, clk in stops(name) if kd == "store"
                      and a == 0xD016 and t0 <= clk < t1 and ln in (G.SCROLL_ON, G.SCROLL_OFF)]}


def bars(name):
    """the background of lines 51-130 in the photograph's frame: the table
    the main program drew for the count n"""
    n = C.JOBS[name][1]
    t0, t1 = frame_window(name)
    got = {ln: v for kd, a, ln, c, v, clk in stops(name)
           if kd == "store" and a == 0xD021 and t0 <= clk < t1 and G.FIRST <= ln < G.LAST}
    want = G.bars_of(n)
    return {"lines": len(got),
            "same": sum(got.get(G.FIRST + i) == v for i, v in enumerate(want))}


# --------------------------------------------------------------------------- the main program in sim6502

class Sim(S.Machine):
    """sim6502, with the SID's stores kept"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.sid = []

    def write(self, addr, value, t):
        if 0xD400 <= addr <= 0xD418:
            self.sid.append((t, addr, value & 0xFF))
        super().write(addr, value, t)


TRAP = 0xFFF0                   # a call's return address: the simulation stops there


def call(m, addr, a=0, limit=5_000_000):
    """a subroutine in the simulator: its cycles, the JSR not counted"""
    ret = TRAP - 1
    m.ram[0x100 + m.sp] = ret >> 8
    m.sp = (m.sp - 1) & 0xFF
    m.ram[0x100 + m.sp] = ret & 0xFF
    m.sp = (m.sp - 1) & 0xFF
    m.pc, m.a = addr, a
    t0 = m.t
    while m.pc != TRAP:
        m.step()
        assert m.t - t0 < limit, hex(m.pc)
    return m.t - t0


ROUTINES = ("scroll", "recolour", "wave", "bars", "waving")


def from_photo(name):
    """the simulator with the RAM and the I/O of the photograph's save"""
    prog = prog_of(name) if prog_of(name) != "onefile" else C.UNPACKED[std_of(name)]
    m = Sim(os.path.join(HERE, prog + ".prg"), S.PAL if std_of(name) == "pal" else S.NTSC)
    m.ram[:0x4000] = ram_of(name)
    io = io_of(name)
    m.vic[:0x2F] = io[:0x2F]
    m.ram[0xD800:0xDC00] = bytes(b & 15 for b in io[0x800:0xC00])
    m.vic[0x11] = m.vic[0x15] = 0                     # no bad lines, no sprites: own cycles
    m._bad_cache = {}
    return m, C.labels(prog)


def main_pass(m, lab, prog):
    """one pass of the main program's work, routine by routine: {routine: cycles}"""
    out = {}
    for r in ROUTINES:
        if r in lab and (r != "recolour" or G.has(prog, "cycle")) and \
                (r != "waving" or G.has(prog, "wavy")):
            out[r] = call(m, lab[r])
    return out


def main_sim(name, passes=256):
    """from the photograph's save: pass after pass, the frame count one up
    before each but the first. Returns the cycles of each pass's routines
    and the memory after the first"""
    prog = prog_of(name)
    m, lab = from_photo(name)
    out, first = [], None
    for p in range(passes):
        if p:
            m.ram[G.ZP["frames"]] = (m.ram[G.ZP["frames"]] + 1) & 0xFF
        out.append(main_pass(m, lab, prog))
        if p == 0:
            first = (bytes(m.ram[:0x4000]), bytes(m.vic[:0x2F]), bytes(m.ram[0xD800:0xDC00]))
    return out, first


def agree(name, nxt):
    """the simulator's first pass from photograph name's save, against the
    save of photograph nxt (the next count): the screen, Color RAM, the zero
    page the program keeps and the sprites' Y"""
    _ps, (ram, vic, col) = main_sim(name, 1)
    r2, io2 = ram_of(nxt), io_of(nxt)
    zp = [v for k, v in G.ZP.items() if k not in ("frames", "flag", "za", "zx", "zy", "tmp")]
    same = {"screen": ram[0x400:0x7E8] == r2[0x400:0x7E8],
            "zero page": all(ram[z] == r2[z] for z in zp),
            "colour": col[:1000] == bytes(b & 15 for b in io2[0x800:0x800 + 1000]),
            "sprites' Y": vic[1:16:2] == io2[1:16:2]}
    return same


def routine_cycles(name, passes=256):
    ps, _f = main_sim(name, passes)
    out = {}
    for r in ps[0]:
        v = sorted(p[r] for p in ps)
        out[r] = {"min": v[0], "max": v[-1], "mean": round(sum(v) / len(v), 1)}
    tot = sorted(sum(p.values()) for p in ps)
    out["pass"] = {"min": tot[0], "max": tot[-1], "mean": round(sum(tot) / len(tot), 1)}
    return out


def main_on_machine(name):
    """the main program's pass after the save, from the logs: where each
    routine starts, and the machine's cycles from the first to the next
    poll of main"""
    t0 = Machine(name).t0
    ex = execs(name, t0, t0 + frame_len(name))
    seq = [(clk, lab) for clk, lab in ex if lab in ROUTINES or lab == "main"]
    first = next(i for i, (_c, lab) in enumerate(seq) if lab in ROUTINES)
    end = next(i for i in range(first, len(seq)) if seq[i][1] == "main")
    return {"starts": {lab: line_cycle(name, clk) for clk, lab in seq[first:end]},
            "end": line_cycle(name, seq[end][0]),
            "cycles": seq[end][0] - seq[first][0]}


# --------------------------------------------------------------------------- the sprites and the border

def sprites(name):
    """the sprites' Y in the photograph's frame, against gen30's wave; the
    rows each drew, and how many in the open border"""
    n = C.JOBS[name][1]
    prog = prog_of(name) if prog_of(name) != "onefile" else C.UNPACKED[std_of(name)]
    t0 = Machine(name).t0
    ys = {}
    for kd, a, ln, c, v, clk in stops(name):
        if kd == "store" and 0xD001 <= a <= 0xD00F and a & 1 and t0 < clk < t0 + frame_len(name):
            ys.setdefault((a - 0xD001) // 2, v)
    want = G.sprite_ys(n, G.mid_of(prog))
    tr = {}
    paint(name, trace=tr)
    rows = [(s, ln) for s, ln, _x, _b in tr.get("rows", [])]
    border = [(s, ln) for s, ln in rows if not G.FIRST <= ln <= 250]
    return {"ys": [ys.get(i) for i in range(8)], "same": [ys.get(i) for i in range(8)] == want,
            "rows": len(rows), "in_border": len(border),
            "starts": sorted({ln for _s, ln in tr.get("starts", [])})}


def rsel_stores(name):
    t0, t1 = frame_window(name)
    return [(ln, c, v) for kd, a, ln, c, v, clk in stops(name)
            if kd == "store" and a == 0xD011 and t0 - frame_len(name) <= clk < t1
            and v in (G.CTRL_24, G.CTRL_TEXT) and ln >= 240]


def moved_store(name, old, new):
    """how many pixels of the photograph the model paints differently with
    the store at clock old moved to clock new"""
    class Moved(Machine):
        def __init__(self, nm):
            super().__init__(nm)
            k = [i for i, s in enumerate(self.later) if s[0] == old]
            assert len(k) == 1 and self.later[k[0]][1] == 0xD011
            _clk, a, v = self.later.pop(k[0])
            self.later.append((new, a, v))
            self.later.sort()
    old_machine = globals()["Machine"]
    globals()["Machine"] = Moved
    try:
        return int((paint(name) != shot(name)).sum())
    finally:
        globals()["Machine"] = old_machine


def edge(name, old, fixed, far):
    """the farthest clock from old, towards far, that the store at old can
    move to and leave the photograph as it is: halving between old (kept)
    and far (not kept)"""
    def ok(t):
        return moved_store(name, old, t) == 0
    assert ok(fixed) and not ok(far)
    a, b = fixed, far
    while abs(b - a) > 1:
        m_ = (a + b) // 2
        a, b = (m_, b) if ok(m_) else (a, m_)
    return a


def rsel_window(name="intro128"):
    """the two $D011 stores round the bottom border, each moved in the model
    until the photograph changes: CTRL_24 in the photograph's frame both
    ways; CTRL_TEXT earlier in the photograph's frame (the bottom border of
    this frame) and later from the frame before (the top border of this
    one)"""
    t0, t1 = frame_window(name)
    cyc = chip(name)["cyc"]
    later = Machine(name).later
    s24 = [c for c, a, v in later if a == 0xD011 and v == G.CTRL_24 and t0 <= c < t1][0]
    stx = [c for c, a, v in later if a == 0xD011 and v == G.CTRL_TEXT and t0 <= c < t1][-1]
    stp = [c for c, a, v in later if a == 0xD011 and v == G.CTRL_TEXT and c < t0][-1]
    first24 = edge(name, s24, s24, t0 + 240 * cyc)
    last24 = edge(name, s24, s24, t0 + 254 * cyc)
    firstx = edge(name, stx, stx, s24 + 1)
    lastx = edge(name, stp, stp, t0 + 60 * cyc)
    return {"ctrl24": {"store": line_cycle(name, s24), "first": line_cycle(name, first24),
                       "last": line_cycle(name, last24), "clocks": last24 - first24 + 1},
            "ctrltext": {"store": line_cycle(name, stx), "first": line_cycle(name, firstx),
                         "last": line_cycle(name, lastx),
                         "clocks": lastx + frame_len(name) - firstx + 1}}


# --------------------------------------------------------------------------- the song

SONG = os.path.join(HERE, "song.sid")


def song_alone(ticks, std=S.PAL):
    """song.sid in the simulator: init with song 0, then play once for each
    tick. Returns, for each tick, its own cycles and its SID stores"""
    import tempfile
    sid = open(SONG, "rb").read()
    off = sid[6] << 8 | sid[7]
    init, play = sid[10] << 8 | sid[11], sid[12] << 8 | sid[13]
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "song.prg")
        open(p, "wb").write(sid[off:])
        m = Sim(p, std)
    m.vic[0x11] = 0
    m._bad_cache = {}
    call(m, init, 0)
    out = []
    for _ in range(ticks):
        m.sid = []
        c = call(m, play)
        out.append((c, [(a, v) for _t, a, v in m.sid]))
    return out, {"init": init, "play": play, "load": sid[off] | sid[off + 1] << 8}


def song():
    """intro.prg's ticks, counts 2 to 301, against the song alone"""
    log = open(os.path.join(SHOTS, "song.log"), encoding="latin-1").read()
    lab = C.labels("intro")
    cyc = 63
    ticks, cur = [], None
    for k, a, ln, c, ins, ra, rx, ry, clk in STOP.findall(log):
        a, clk = int(a, 16), int(clk)
        if k == "exec" and a == lab["music"]:
            cur = {"start": (int(ln), int(c)), "t": clk, "stores": []}
        elif k == "exec" and a == lab["played"] and cur:
            cur["cycles"] = clk - cur["t"]
            cur["end"] = (int(ln), int(c))
            ticks.append(cur)
            cur = None
        elif k == "store" and cur:
            v = {"STA": ra, "STX": rx, "STY": ry}[ins]
            cur["stores"].append((a, int(v, 16)))
    # the count is a byte: counts 256 and 257 are 0 and 1, below the
    # condition, and their frames are not in the log. A tick's place is its
    # frame's
    f0 = ticks[0]["t"] // (cyc * 312)
    k = [t["t"] // (cyc * 312) - f0 for t in ticks]
    alone, info = song_alone(k[-1] + 8)
    shift = next(s for s in range(8) if all(t["stores"] == alone[s + k[i]][1]
                                            for i, t in enumerate(ticks)))
    mc = sorted(t["cycles"] for t in ticks)
    own = sorted(alone[shift + k[i]][0] for i in range(len(ticks)))
    stalls = [t["cycles"] - alone[shift + k[i]][0] for i, t in enumerate(ticks)]
    return {"ticks": len(ticks), "frames": k[-1] + 1, "shift": shift,
            "starts": sorted({t["start"] for t in ticks}),
            "machine": {"min": mc[0], "max": mc[-1], "mean": round(sum(mc) / len(mc), 1)},
            "own": {"min": own[0], "max": own[-1], "mean": round(sum(own) / len(own), 1)},
            "stalls": sorted(set(stalls)),
            "last_end": max(t["end"] for t in ticks),
            "stores": sum(len(t["stores"]) for t in ticks), **info}


# --------------------------------------------------------------------------- the budget

BUDGET_NAMES = {v: k for k, v in G.BUDGET.items()}


def budget(name="budget128"):
    """the border's colour through the photograph's frame, from the logs:
    for each piece, its spans (line, cycle, cycles) and its cycles"""
    t0, t1 = frame_window(name)
    st = [(clk, v) for kd, a, ln, c, v, clk in stops(name) if kd == "store" and a == 0xD020]
    before = [v for clk, v in st if clk < t0]
    cur, since = before[-1] if before else G.BORDER_COLOUR, t0
    spans = []
    for clk, v in [(c, v) for c, v in st if t0 <= c < t1] + [(t1, None)]:
        if cur != G.BORDER_COLOUR:
            spans.append((cur, since, clk))
        cur, since = v, clk
    out = {}
    for colour, a, b in spans:
        k = BUDGET_NAMES[colour]
        e = out.setdefault(k, {"cycles": 0, "spans": []})
        e["cycles"] += b - a
        e["spans"].append(line_cycle(name, a) + (b - a,))
    used = sum(e["cycles"] for e in out.values())
    return {"pieces": out, "used": used, "frame": frame_len(name),
            "free": frame_len(name) - used}


# --------------------------------------------------------------------------- one file

def unpack_log(name):
    log = open(os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()
    own = C.labels("onefile")
    hits = [(int(a, 16), int(clk)) for _k, a, _ln, _c, clk in
            re.findall(r"\(Stop on\s+(exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                       r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$",
                       log, re.M)]
    hits = [h for h in hits if h[0] != 0xFCE2]
    seq = [a for a, _c in hits]
    assert seq == [own["start"], own["go"], own["unpack"], own["start"], 0x4000], seq
    t = [c for _a, c in hits]
    return {"move": t[1] - t[0], "detect": t[2] - t[1], "unpack": t[3] - t[2],
            "unpack_clock": t[2]}


def unpack_sim(std, log):
    """onefile.prg in the simulator: the move, then from go on with the
    machine named by hand (detect.inc counts with a CIA timer, which the
    simulator does not have), from unpack to START. With the screen's bad
    lines, in step with the machine's lines (the clock of unpack from the
    log), and with none"""
    import pack
    own = C.labels("onefile")
    out = {}
    for label, d011 in (("machine", 0x1B), ("own", 0)):
        m = Sim(os.path.join(HERE, "onefile.prg"), S.PAL if std == "pal" else S.NTSC)
        m.vic[0x11] = d011
        m._bad_cache = {}
        m.pc = own["start"]
        while m.pc != own["go"]:
            m.step()
        m.pc, m.a = own["go"] + 3, 0 if std == "pal" else 1
        while m.pc != own["unpack"]:
            m.step()
        m.t = log["unpack_clock"]             # the machine's clock: the same lines
        t0 = m.t
        while m.pc != 0x0810:
            m.step()
        out[label] = m.t - t0
        prg = open(os.path.join(HERE, G.PACKED[std] + ".prg"), "rb").read()
        assert bytes(m.ram[0x0801:0x0801 + len(prg) - 2]) == prg[2:], std
    pak = open(os.path.join(HERE, G.PACKED[std] + ".pak"), "rb").read()
    r, rb, c, cb = pack.counts(pak)
    out.update({"runs": r, "run_bytes": rb, "copies": c, "copy_bytes": cb})
    return out


def sizes():
    def size(f):
        return os.path.getsize(os.path.join(HERE, f))
    return {f: size(f) for f in ("intro.prg", "intro65.prg", "intro.pak", "intro65.pak",
                                 "onefile.prg", "logo.prg", "bars.prg", "scroll.prg",
                                 "border.prg", "wavy.prg", "cycle.prg", "twice.prg")}


# --------------------------------------------------------------------------- the variations

def wavy(name):
    t0, t1 = frame_window(name)
    n = C.JOBS[name][1]
    got = [(ln, c, v & 7) for kd, a, ln, c, v, clk in stops(name)
           if kd == "store" and a == 0xD016 and t0 <= clk < t1 and G.FIRST <= ln < G.LAST]
    want = [G.XWAVE[(n + i) & 31] for i in range(G.BAR_LINES)]
    return {"stores": len(got), "cycles": sorted({c for _l, c, _v in got}),
            "same": [v for _l, _c, v in got] == want}


def recolours(name):
    t0, t1 = frame_window(name)
    got = [(ln, c) for kd, a, ln, c, v, clk in stops(name)
           if kd == "store" and 0xD800 <= a < 0xDC00 and t0 - frame_len(name) <= clk < t0]
    return {"stores": len(got), "first": got[0] if got else None,
            "last": got[-1] if got else None}


def differ(a, b):
    return int((shot(a) != shot(b)).sum())


# --------------------------------------------------------------------------- all of it

def results():
    res = {"versions": versions()}
    res["photos"] = {n: wrong(n) for n in C.JOBS}
    moved = {k: {n: wrong(n, v) for n in C.JOBS} for k, v in MOVED.items()}
    res["moved"] = {k: sum(v.values()) for k, v in moved.items()}
    res["moved_in"] = {k: [n for n, x in v.items() if x] for k, v in moved.items()}
    res["logo"] = logo()
    res["kernel"] = {n: kernel(n) for n in C.JOBS if G.has(unpacked(n), "bars")
                     and n != "introntsc128"}
    res["drift"] = kernel_drift("introntsc128")
    res["bars"] = {n: bars(n) for n in C.JOBS if G.has(unpacked(n), "bars")
                   and n != "introntsc128"}
    res["agree"] = {f"{a} {b}": agree(a, b) for a, b in
                    (("intro128", "intro129"), ("intro129", "intro130"),
                     ("intro130", "intro131"), ("scroll128", "scroll129"),
                     ("cycle128", "cycle129"), ("wavy128", "wavy129"),
                     ("intro65_128", "intro65_129"))}
    res["scroller"] = {n: scroller(n) for n in C.JOBS if G.has(unpacked(n), "scroll")
                       and n != "introntsc128"}
    res["routines"] = {n: routine_cycles(n) for n in ("intro128", "cycle128", "wavy128",
                                                      "intro65_128")}
    res["main_machine"] = {n: main_on_machine(n) for n in
                           ("intro128", "intro129", "intro130", "intro131", "intro65_128",
                            "intro65_129", "cycle128", "cycle129", "wavy128", "wavy129")}
    res["sprites"] = {n: sprites(n) for n in C.JOBS if G.has(unpacked(n), "border")
                      and n != "introntsc128"}
    res["rsel"] = {n: rsel_stores(n) for n in ("border128", "intro128", "intro65_128")}
    res["rsel_window"] = rsel_window()
    res["song"] = song()
    res["budget"] = budget()
    res["unpack"] = {}
    for std, nm in (("pal", "unpack"), ("ntsc", "unpack65")):
        lg = unpack_log(nm)
        res["unpack"][std] = dict(unpack_sim(std, lg), log=lg)
    res["sizes"] = sizes()
    res["wavy"] = {n: wavy(n) for n in ("wavy128", "wavy129")}
    res["recolour"] = {n: recolours(n) for n in ("cycle128", "cycle129")}
    pairs = [("onefile128", "intro128"), ("onefilentsc128", "intro65_128"),
             ("introntsc128", "intro65_128"), ("intro128", "intro129"),
             ("logo128", "bars128"), ("bars128", "bars129")]
    res["differ"] = {f"{a} {b}": differ(a, b) for a, b in pairs if
                     shot(a).shape == shot(b).shape}
    return res


def main():
    res = results()
    with open(os.path.join(HERE, "meas30.json"), "w") as f:
        json.dump(res, f, indent=1)
    bad = sum(res["photos"].values())
    print(f"{len(res['photos'])} photographs; pixels painted wrong: {bad}")
    assert bad == 0
    for k, v in res["moved"].items():
        print(f"  {k}: {v} wrong")
        assert v > 0
    for k, v in res["agree"].items():
        assert all(v.values()), (k, v)
    assert res["logo"]["photo_wrong"] == 0 and res["logo"]["over"] == 0
    for n, k in res["kernel"].items():
        assert k["same"] == k["planned"] == k["stored"], (n, k)
    for n, b in res["bars"].items():
        assert b["same"] == b["lines"] == G.BAR_LINES, (n, b)
    for n, s in res["sprites"].items():
        assert s["same"], (n, s)
    for n, w in res["wavy"].items():
        assert w["same"], (n, w)
    for n, w in res["scroller"].items():
        assert w["same"], (n, w)
    assert res["differ"]["onefile128 intro128"] == 0
    assert res["differ"]["onefilentsc128 intro65_128"] == 0


if __name__ == "__main__":
    if sys.argv[1:]:
        for nm in sys.argv[1:]:
            print(nm, wrong(nm))
    else:
        main()
