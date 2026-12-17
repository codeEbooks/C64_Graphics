#!/usr/bin/env python3
"""meas29.py -- chapter 29's photographs, built again and measured.

    python3 meas29.py           (after cap29.py)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached n (the RAM the VIC-II sees,
$0000-$3FFF; the Color RAM; the VIC-II's registers) in the frame's
interrupt, line 251 of the frame before the photograph, and from every store
the monitor printed after it, each with its cycle, and runs the VIC-II line
by line from there, with chapter 28's rules for the text and Christian
Bauer's for the sprites:

  * in the first phase of cycles 55 and 56, a sprite whose bit in $D015 is
    set and whose Y equals the line's low eight bits, and whose DMA is off,
    has its DMA turned on and MCBASE cleared;
  * in cycle 58, MC = MCBASE; if the DMA is on and Y equals the line, the
    sprite's display is turned on;
  * a sprite whose DMA is on reads its pointer from the screen in $D018 + $3F8
    + n, and three bytes of its shape at 64 x pointer + MC: sprites 0-2 in
    cycles 58-63 of the line, 3-7 in cycles 1-10 of the next, two cycles
    each; MC goes up by three; the bytes are drawn in the next line;
  * in cycle 16 MCBASE goes up by three; when it reaches 63, the DMA and the
    display are off;
  * a line's sprite starts at the first pixel whose X equals the sprite's X
    ($D000 + 2n and its bit in $D010) as the registers are at that pixel; a
    store to X in cycle c reaches the pixels from debug column 8c + 8 on
    (hasty.asm's photographs take any column from x_from_range in
    meas29.json); a store to a colour ($D027 + n) from 8c + 1, as the
    border's does (the photographs cannot tell 8c + 1 from 8c for the
    colours); sprite 0 is in front, the sprites in front of the window and
    the border in front of them.

Then it compares the painting with the photograph, pixel by pixel, and moves
the rules one at a time to show that each one is needed.

The main program's routines run again in sim6502, pass by pass from the
setup, with the frame's swap of the lists done by hand: their own cycles,
with no bad lines and no sprites, and the arrays and lists they leave, the
same bytes as the RAM of every photograph whose pass had finished.

Then it measures what the chapter prints. Results in meas29.json.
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
import cap29 as C                # noqa: E402
import gen29 as G                # noqa: E402
import vicmem as V               # noqa: E402
import sim6502 as S              # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
# w, h, first line, the column of X 0
GEOMETRY = {"normal": (384, 272, 16, 8), "debug": (504, 312, 0, 112)}
DEBUG0 = 112                    # the debug column of X 0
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

    def stores(self, t, u, regs):
        """the stores to regs in clocks t <= clk < u"""
        return [(clk, a, v) for clk, a, v in self.later if t <= clk < u and a in regs]


# --------------------------------------------------------------------------- the model

RULES = {"counters": True, "regs_cycle": 15, "border_from": 1,
         "ycmp": (55, 56), "dma_off": 16, "mc_load": 58, "busy": True,
         "fetch_late": True, "x_from": 8, "colour_from": 1, "x_line": None}
MOVED = {"a sprite starts again while its DMA is still on": {"busy": False},
         "Y is compared in cycle 54, not 55 and 56": {"ycmp": (54,)},
         "Y is compared in cycle 55 only": {"ycmp": (55,)},
         "the pointer is read at the line's start, not in the sprite's cycles":
         {"fetch_late": False},
         "X is taken once, at the line's start": {"x_line": 1}}

FETCH = {n: (0, 58 + 2 * n) if n < 3 else (1, 2 * n - 5) for n in range(8)}  # line +, cycle


def column_values(base, stores, t_line, frm, columns=504):
    """a register's value at each debug column of a line"""
    out = np.full(columns, base, np.int32)
    for clk, _a, v in stores:
        c = clk - t_line                    # the store's cycle
        out[8 * c + frm:] = v
    return out


class Sprites:
    def __init__(self, rl):
        self.rl = rl
        self.dma = [False] * 8
        self.display = [False] * 8
        self.mcbase = [0] * 8
        self.mc = [0] * 8
        self.row = [None] * 8               # the bytes fetched for the next line
        self.shown = [None] * 8             # the bytes the line draws
        self.start = [None] * 8             # the line its DMA started

    def fetch(self, mem, n):
        if not self.dma[n]:
            self.row[n] = None
            return
        vm = (int(mem[0xD018]) >> 4) * 0x400
        ptr = int(mem[vm + 0x3F8 + n])
        a = 64 * ptr + self.mc[n]
        self.row[n] = (bytes(mem[a:a + 3]), self.display[n], self.start[n])
        self.mc[n] += 3


def paint(name, rules=None, trace=None):
    """the photograph of the frame, painted: colour numbers, H x W. trace, a
    dict, gets the sprites' DMA starts (sprite, line) and the X each line of
    a sprite was drawn at (sprite, line, X, the start's line)"""
    rl = dict(RULES, **(rules or {}))
    w, h, line0, xoff = GEOMETRY[C.JOBS[name][2]]
    m = Machine(name)
    start = photo_frame(name) * FRAME
    out = np.zeros((h, w), np.uint8)
    sp = Sprites(rl)
    vcbase, rc, display, buf = 0, 0, False, None
    xregs = set(range(0xD000, 0xD011))
    cregs = set(range(0xD027, 0xD02F))
    for gl in range(252 - LINES, LINES):    # from line 252 of the frame before
        t_line = start + gl * CYC
        line = gl % LINES
        base = m.advance(t_line + 1)[0xD000:0xD02F].astype(np.int32).copy()
        # sprites 3-7: the fetch of the line before, in cycles 1-10
        if rl["fetch_late"]:
            for n in range(3, 8):
                m.advance(t_line + FETCH[n][1])
                sp.fetch(m.mem, n)
        sp.shown = list(sp.row)
        sp.row = [None] * 8
        mem = m.advance(t_line + 14)
        ys = int(mem[0xD011] & 7)
        den = bool(int(mem[0xD011]) & 0x10)
        inframe = gl >= 0
        bad = inframe and 48 <= line <= 247 and (line & 7) == ys and den
        vc = vcbase
        if bad:
            display, rc = True, 0
        mem = m.advance(t_line + rl["regs_cycle"])
        if bad:
            vm = (int(mem[0xD018]) >> 4) * 0x400
            buf = (vm, mem[vm + vc: vm + vc + 40].copy(),
                   mem[0xD800 + vc: 0xD800 + vc + 40].copy())
        mem = m.advance(t_line + rl["dma_off"])
        for n in range(8):
            if sp.dma[n]:
                sp.mcbase[n] += 3
                if sp.mcbase[n] >= 63:
                    sp.dma[n] = sp.display[n] = False
        y = line - line0
        if inframe and 0 <= y < h:
            row = paint_line(m, mem, rl, base, xregs, cregs, t_line, line, display, rc,
                             buf, sp, trace)
            out[y] = row[DEBUG0 - xoff: DEBUG0 - xoff + w]
        if inframe:
            if display:
                vc += 40
            if rc == 7:
                vcbase = vc
                display = bad
            if display:
                rc = (rc + 1) & 7
        # the sprites' Y, in cycles 55 and 56
        for c in rl["ycmp"]:
            mem = m.advance(t_line + c)
            for n in range(8):
                if (int(mem[0xD015]) >> n & 1 and int(mem[0xD001 + 2 * n]) == line & 255
                        and (not sp.dma[n] or not rl["busy"])):
                    sp.dma[n], sp.mcbase[n] = True, 0
                    sp.start[n] = gl
                    if trace is not None and gl >= 0:
                        trace.setdefault("starts", []).append((n, line))
        mem = m.advance(t_line + rl["mc_load"])
        for n in range(8):
            sp.mc[n] = sp.mcbase[n]
            if sp.dma[n] and int(mem[0xD001 + 2 * n]) == line & 255:
                sp.display[n] = True
        if rl["fetch_late"]:
            for n in range(3):
                m.advance(t_line + FETCH[n][1])
                sp.fetch(m.mem, n)
        else:
            for n in range(8):
                sp.fetch(m.mem, n)
    return out


def paint_line(m, mem, rl, base, xregs, cregs, t_line, line, display, rc, buf, sp,
               trace=None):
    """a whole line in debug columns 0-503"""
    X = (np.arange(504) - DEBUG0) % 504               # the chip's X of each column
    d020 = m.stores(t_line + 1, t_line + 64, {0xD020})
    border = column_values(int(base[0x20]) & 15, d020, t_line, rl["border_from"])
    rsel = int(mem[0xD011]) & 8
    top, bottom = (51, 250) if rsel else (55, 246)
    row = border.astype(np.uint8)
    if not top <= line <= bottom:
        return row
    x = int(mem[0xD016] & 7)
    mcm = bool(int(mem[0xD016]) & 0x10)
    csel = int(mem[0xD016]) & 8
    ecm_bmm = int(mem[0xD011]) & 0x60
    left, right = (24, 343) if csel else (31, 334)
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
        byte = np.full(504, mem[0x3FFF], np.uint8)
        colour = np.zeros(504, np.uint8)
        ok = np.ones(504, bool)
    hires_bit = (byte >> (7 - bit)) & 1
    pair = (byte >> (6 - 2 * (bit // 2))) & 3
    multi = mcm & (colour >= 8)
    shared = np.array([bg, int(mem[0xD022]) & 15, int(mem[0xD023]) & 15, 0], np.uint8)
    mc_px = np.where(pair == 3, colour & 7, shared[pair])
    fg = colour & 7 if mcm else colour
    hi_px = np.where(hires_bit == 1, fg, bg)
    px = np.where(ok, np.where(multi, mc_px, hi_px), bg).astype(np.uint8)
    if ecm_bmm == 0x60:
        px[:] = 0
    # the sprites, sprite 0 in front
    for n in reversed(range(8)):
        if sp.shown[n] is None or not sp.shown[n][1]:
            continue
        data, _disp, began = sp.shown[n]
        xs = m.stores(t_line + 1, t_line + 64, {0xD000 + 2 * n, 0xD010})
        if rl["x_line"]:
            xs = []
        lo = column_values(int(base[2 * n]), [s for s in xs if s[1] != 0xD010], t_line,
                           rl["x_from"])
        hi = column_values(int(base[0x10]), [s for s in xs if s[1] == 0xD010], t_line,
                           rl["x_from"])
        sx = lo + 256 * (hi >> n & 1)
        starts = np.nonzero(sx == X)[0]
        if not len(starts):
            continue
        s0 = starts[0]
        if trace is not None:
            trace.setdefault("rows", []).append((n, line, int(X[s0]), began % LINES))
        cs = m.stores(t_line + 1, t_line + 64, {0xD027 + n})
        col = column_values(int(base[0x27 + n]) & 15, cs, t_line, rl["colour_from"]) & 15
        bits = np.unpackbits(np.frombuffer(data, np.uint8))
        for b in np.nonzero(bits)[0]:
            d = s0 + b
            if d < 504:
                px[d] = col[d]
    row[inside] = px[inside]
    return row


# --------------------------------------------------------------------------- the main program

ROUTINES = (("move", "moved"), ("isort", "isorted"), ("rsort", "rsorted"),
            ("check", "checked"), ("chooseup", "chosen"), ("choosedn", "chosendn"),
            ("build", "built"))
ZP = {"tick": 0x20, "ready": 0x21, "cur": 0x22, "nacc": 0x2B, "bad": 0x2F, "turn": 0x30}


def main_sim(prog, iterations):
    """the main program in sim6502, one pass for each swap of the lists. The
    setup runs first; then, each time the main program waits for tick, the
    frame's interrupt is done by hand: the swap (ready 0, cur the other list,
    tick 1). No bad lines and no sprites: $D011 and $D015 are 0 in the
    simulation, so the cycles are the processor's own. Returns, for each
    pass, the cycles of each routine (from its first instruction to its RTS,
    not counted), of the whole pass, and the memory the pass leaves"""
    lab = C.labels(prog)
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    m.pc, m.t = lab["start"], 0
    while m.pc != lab["main"]:
        m.step()
    m.vic[0x11] = m.vic[0x15] = 0
    m._bad_cache = {}
    enter = {lab[a]: a for a, _b in ROUTINES if a in lab}
    leave = {lab[b]: a for a, b in ROUTINES if b in lab}
    passes = []
    for _ in range(iterations):
        t_in, cyc, t0 = {}, {}, m.t
        while not (m.pc == lab["main"] and m.ram[ZP["tick"]] == 0 and m.ram[ZP["ready"]] == 1):
            if m.pc in enter:
                t_in[enter[m.pc]] = m.t
            if m.pc in leave:
                r = leave[m.pc]
                cyc[r] = m.t - t_in[r]
            m.step()
        passes.append({"cycles": cyc, "pass": m.t - t0, "ram": bytes(m.ram[:0x4000]),
                       "span": t_in["build"] + cyc["build"] - t_in["move"]})
        m.ram[ZP["ready"]] = 0
        m.ram[ZP["cur"]] ^= 1
        m.ram[ZP["tick"]] = 1
    return passes


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


def wrong(name, rules=None):
    return int((paint(name, rules) != shot(name)).sum())


# --------------------------------------------------------------------------- the measures

EXIT = 7 + 22           # the interrupt's own seven cycles, and PLA TAY PLA TAX PLA RTI
SIM_PASSES = 257        # the first pass, then 256: every object back where it was


def ram_of(name):
    return open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]


def records_of(name):
    """the list the photograph's frame shows: the one the interrupt at line
    251 swapped in, if the main program had it ready, else the same as the
    frame before. Records of 8 bytes: line, 2 x sprite, Y, X, $D010, sprite,
    colour, shape"""
    lab = C.labels(prog_of(name))
    ram = ram_of(name)
    cur = ram[ZP["cur"]] ^ (1 if ram[ZP["ready"]] else 0)
    base = ram[lab["listhi"] + cur] << 8
    return [tuple(ram[base + 8 * j: base + 8 * j + 8])
            for j in range(ram[G.ZP["ends"] + cur] // 8)]


def execs_of(prog):
    """every exec stop of every photograph of a program, {clock: label}: the
    runs are the same up to their stops, so their logs join"""
    names = dict((a, t) for t, a in C.steps(prog))
    out = {}
    for name in (n for n in C.JOBS if prog_of(n) == prog):
        for k, a, _ln, _c, _v, clk in stops(name):
            if k == "exec" and a in names:
                assert out.get(clk, names[a]) == names[a], (prog, clk)
                out[clk] = names[a]
    return dict(sorted(out.items()))


def window(name):
    """the clocks from the interrupt at line 251 before the photograph to
    the one at its end"""
    t0 = Machine(name).t0
    return t0, t0 + FRAME


def spans(name, entry, leave, inside=("one",)):
    """the handlers that begin at label entry in the photograph's window:
    (clock, clock of leave, the inside labels passed)"""
    ex = execs_of(prog_of(name))
    t0, t1 = window(name)
    clocks = list(ex)
    out = []
    for i, clk in enumerate(clocks):
        if ex[clk] == entry and t0 <= clk < t1:
            j = i + 1
            while ex[clocks[j]] != leave:
                j += 1
            out.append((clk, clocks[j], sum(ex[c] in inside for c in clocks[i:j])))
    return out


def line_cycle(clk):
    return (clk % FRAME) // CYC, (clk % FRAME) % CYC


def y_stores(name):
    """each sprite's Y stores in the photograph's window, in order: {s: [clock]}"""
    t0, t1 = window(name)
    out = {s: [] for s in range(8)}
    for k, a, _ln, _c, _v, clk in stops(name):
        if k == "store" and 0xD001 <= a <= 0xD00F and a & 1 and t0 <= clk < t1:
            out[(a - 0xD001) // 2].append(clk)
    return out


def objects_shown(name):
    """for each record: sprite, Y, X, its Y store's line and cycle; after: lines
    from the last line the sprite's object before drew (its Y + 21) to the
    store; before: lines from the store to its Y; shown: did its DMA start"""
    recs = records_of(name)
    tr = {}
    paint(name, trace=tr)
    starts = set(tr["starts"])
    ys = y_stores(name)
    seen = {s: 0 for s in range(8)}
    prev = {}
    out = []
    for r in recs:
        s, y = r[5], r[2]
        x = r[3] + 256 * (r[4] >> s & 1)
        clk = ys[s][seen[s]]
        seen[s] += 1
        ln, cy = line_cycle(clk)
        if r[0] == 0:                                # the frame's interrupt: line 251
            after = before = None
        else:
            after, before = ln - (prev[s] + 21), y - ln
        out.append({"sprite": s, "y": y, "x": x, "line": ln, "cycle": cy, "after": after,
                    "before": before, "shown": (s, y) in starts})
        prev[s] = y
    return out, tr


def cut_rows(name):
    """the rows a sprite drew at an X other than its own object's: the
    object's sprite given to the next before the beam had finished it"""
    recs, tr = objects_shown(name)
    own = {(r["sprite"], r["y"]): r["x"] for r in recs}
    cut = {}
    for n, line, x, began in tr["rows"]:
        if (n, began) in own and x != own[(n, began)]:
            cut.setdefault((n, began), []).append(line - began)
    return {f"{n},{y}": rows for (n, y), rows in sorted(cut.items())}


def interrupts(name):
    """the frame's interrupts: line 251's and the objects'"""
    first = spans(name, "irq", "idle")
    mux = spans(name, "mux", "mout")
    return {"irq": [line_cycle(a) + (b - a + EXIT,) for a, b, _k in first],
            "mux": [line_cycle(a) + (b - a + EXIT, k) for a, b, k in mux],
            "count": len(mux), "objects": sum(k for _a, _b, k in mux),
            "cycles": sum(b - a + EXIT for a, b, _k in first + mux)}


def sorting(prog):
    """the main program's routines in the simulator, pass by pass"""
    ps = main_sim(prog, SIM_PASSES)
    n = G.PROGRAMS[prog]["n"]
    rest = ps[1:]
    out = {"n": n, "first": dict(ps[0]["cycles"], span=ps[0]["span"]),
           "median": {}, "max": {}, "min": {}}
    for r in sorted({r for p in rest for r in p["cycles"]}) + ["span"]:
        vals = sorted(p["cycles"][r] if r != "span" else p["span"] for p in rest
                      if r == "span" or r in p["cycles"])
        out["median"][r], out["max"][r], out["min"][r] = (vals[len(vals) // 2], vals[-1],
                                                          vals[0])
    drops = [n - p["ram"][ZP["nacc"]] for p in rest]
    out["drops"] = {"passes": sum(d > 0 for d in drops), "max": max(drops),
                    "objects": sum(drops), "of": len(drops)}
    if G.PROGRAMS[prog]["sorts"] == 2:
        out["bad"] = sum(p["ram"][ZP["bad"]] for p in ps)
    return out, ps


def agree(prog, ps):
    """each photograph whose main program had finished: the simulator's pass
    with the same phases, and the arrays and lists the same as the RAM"""
    lab = C.labels(prog)
    n = G.PROGRAMS[prog]["n"]
    arrays = [(a, n) for a in ("py", "px", "objy", "objxl", "objxh", "order", "acc",
                               "rorder") if a in lab]
    arrays += [("list0", 256), ("list1", 256)]
    out = {}
    for name in (k for k in C.JOBS if prog_of(k) == prog):
        ram = ram_of(name)
        hit = [i for i, p in enumerate(ps)
               if all(p["ram"][lab[a]:lab[a] + k] == ram[lab[a]:lab[a] + k]
                      for a, k in arrays[:2])]
        rec = {"count": ram[2], "ready": ram[ZP["ready"]], "pass": hit}
        if ram[ZP["ready"]]:
            assert len(hit) == 1, (name, hit)
            p = ps[hit[0]]["ram"]
            rec["same"] = all(p[lab[a]:lab[a] + k] == ram[lab[a]:lab[a] + k]
                              for a, k in arrays)
            rec["same"] &= all(p[z] == ram[z] for z in (ZP["cur"], ZP["nacc"], ZP["bad"],
                                                        0x32, 0x33, 0x34, 0x35))
        out[name] = rec
    return out


def budget(prog, ps, agreed):
    """the passes the logs hold whole: the main program's cycles in the
    simulator, the same pass on the machine (move to build's end), the
    interrupts in it and the rest, the VIC-II's"""
    ex = execs_of(prog)
    clocks = list(ex)
    lab = C.labels(prog)
    out = []
    for name, a in agreed.items():
        if not a.get("same"):
            continue
        t0 = Machine(name).t0
        built = [c for c in clocks if ex[c] == "built" and c < t0]
        if not built:
            continue
        b = built[-1]
        moves = [c for c in clocks if ex[c] == "move" and c < b]
        if not moves or any(ex[c] == "built" for c in clocks if moves[-1] < c < b):
            continue
        m_ = moves[-1]
        hs = []
        for entry, leave in (("irq", "idle"), ("mux", "mout")):
            for i, c in enumerate(clocks):
                if ex[c] == entry and m_ < c < b:
                    j = i + 1
                    while ex[clocks[j]] != leave:
                        j += 1
                    hs.append(clocks[j] - c + EXIT)
        own = ps[a["pass"][0]]["span"]
        out.append({"photo": name, "from": line_cycle(m_), "to": line_cycle(b),
                    "own": own, "machine": b - m_, "interrupts": sum(hs),
                    "count": len(hs), "vic": b - m_ - own - sum(hs)})
    return out


def reuse(name):
    """each sprite's copies in the frame, and sprite 3's late stores"""
    tr = {}
    paint(name, trace=tr)
    lab = C.labels("reuse")
    t0, t1 = window(name)
    starts = sorted(tr["starts"])
    copies = {s: [ln for n, ln in starts if n == s and ln < 300] for s in range(4)}
    late = []
    for k, a, ln, c, v, clk in stops(name):
        if k == "store" and a == 0xD007 and t0 + 2 * CYC < clk < t1:
            late.append({"y": v, "line": ln, "cycle": c, "shown": v in copies[3]})
    return {"wait": 11 - (ram_of(name)[2] & 7), "copies": {str(s): copies[s] for s in copies},
            "planned": {str(s): G.reuse_copies(s) for s in range(4)},
            "late": late, "border": [(n, ln) for n, ln in starts if ln >= 300]}


def crowd():
    """the band's objects: in which frames each one has a sprite"""
    lab = C.labels("crowd")
    out = {"frames": [], "player": []}
    seen = {}
    for name in (k for k in C.JOBS if prog_of(k) == "crowd"):
        ram = ram_of(name)
        recs, tr = objects_shown(name)
        ids = []
        for r in recs:
            hit = [i for i in range(G.PROGRAMS["crowd"]["n"])
                   if ram[lab["objy"] + i] == r["y"]
                   and ram[lab["objxl"] + i] + 256 * ram[lab["objxh"] + i] == r["x"]]
            assert len(hit) == 1, (name, r, hit)
            ids.append(hit[0])
        for i in ids:
            seen.setdefault(i, []).append(name)
        out["frames"].append({"photo": name, "turn": ram[ZP["turn"]],
                              "objects": sorted(ids), "shown": sum(r["shown"] for r in recs)})
        out["player"].append(sum(1 for n, *_ in tr["rows"] if n == 7))
    band = range(G.CROWD_BAND)
    out["band"] = {str(i): len(seen.get(i, [])) for i in band}
    out["others"] = {str(i): len(seen.get(i, [])) for i in range(G.CROWD_BAND,
                                                                  G.PROGRAMS["crowd"]["n"])}
    return out


def zones(name):
    tr = {}
    paint(name, trace=tr)
    hs = [spans(name, f"z{k}", f"z{k}x", ()) for k in (1, 2, 3)]
    return {"handlers": [line_cycle(a) + (b - a + EXIT,) for h in hs for a, b, _k in h],
            "irq": [line_cycle(a) + (b - a + EXIT,) for a, b, _k in spans(name, "irq", "out",
                                                                          ())],
            "starts": len([1 for n, ln in tr["starts"] if ln < 300])}


def game(name):
    """the copy with the objects' interrupts inside it, and the panel's cut"""
    ex = execs_of("game")
    t0, t1 = window(name)
    clocks = [c for c in ex if t0 <= c < t1]
    copy = [c for c in clocks if ex[c] == "copy"]
    copied = [c for c in clocks if ex[c] == "copied"]
    mux = spans(name, "mux", "mout")
    inside = [m_ for m_ in mux if copy and copied and copy[0] < m_[0] < copied[0]]
    cut = spans(name, "cut", "show", ())
    stores = [(hex(a), ln, c, v) for k, a, ln, c, v, clk in stops(name)
              if k == "store" and a in (0xD011, 0xD016) and cut and cut[0][0] <= clk
              <= cut[0][1] + 4]
    recs, _tr = objects_shown(name)
    return {"copy": [line_cycle(c) for c in copy[:1] + copied[:1]],
            "copy_cycles": copied[0] - copy[0] if copy and copied else None,
            "mux": len(mux), "mux_in_copy": len(inside),
            "mux_lines": [line_cycle(a)[0] for a, _b, _k in mux],
            "last_mux_end": line_cycle(max(b for _a, b, _k in mux)) if mux else None,
            "cut": [line_cycle(a) + (b - a,) for a, b, _k in cut], "cut_stores": stores,
            "objects": len(recs), "shown": sum(r["shown"] for r in recs),
            "lowest": max(r["y"] for r in recs) + 21}


def results():
    res = {"versions": versions()}
    res["photos"] = {n: wrong(n) for n in C.JOBS}
    moved = {k: {n: wrong(n, v) for n in C.JOBS} for k, v in MOVED.items()}
    res["moved"] = {k: sum(v.values()) for k, v in moved.items()}
    res["moved_in"] = {k: [n for n, x in v.items() if x] for k, v in moved.items()}
    hasty = [n for n in C.JOBS if prog_of(n) == "hasty"]
    ok = [k for k in range(-8, 41) if sum(wrong(n, {"x_from": k}) for n in hasty) == 0]
    res["x_from_range"] = [ok[0], ok[-1]]
    assert ok == list(range(ok[0], ok[-1] + 1)) and ok[0] <= RULES["x_from"] <= ok[-1]
    res["reuse"] = {n: reuse(n) for n in C.JOBS if prog_of(n) == "reuse"}
    res["sorting"], res["agree"], res["budget"] = {}, {}, {}
    for prog in ("mux16", "mux24", "mux32", "lean32", "single24", "crowd", "hasty"):
        res["sorting"][prog], ps = sorting(prog)
        res["agree"][prog] = agree(prog, ps)
        res["budget"][prog] = budget(prog, ps, res["agree"][prog])
    res["objects"] = {n: objects_shown(n)[0] for n in C.JOBS
                      if prog_of(n) in ("mux16", "mux24", "mux32", "lean32", "single24",
                                        "hasty", "crowd", "game")}
    res["interrupts"] = {n: interrupts(n) for n in C.JOBS
                         if prog_of(n) in ("mux16", "mux24", "mux32", "lean32", "single24",
                                           "crowd", "hasty")}
    res["cut"] = {n: cut_rows(n) for n in C.JOBS
                  if prog_of(n) in ("hasty", "mux24", "mux16", "mux32", "lean32", "single24",
                                    "crowd", "game")}
    res["crowd"] = crowd()
    res["zones"] = {n: zones(n) for n in C.JOBS if prog_of(n) == "zones"}
    res["game"] = {n: game(n) for n in C.JOBS if prog_of(n) == "game"}
    # photographs side by side: pixels that differ
    pairs = [(f"{p}{k}", f"{p}{k + 1}") for p in ("mux32", "lean32") for k in (128, 129, 130)]
    pairs += [("mux24128", "hasty128"), ("mux24129", "hasty129")]
    res["differ"] = {f"{a} {b}": int((shot(a) != shot(b)).sum()) for a, b in pairs}
    return res


def main():
    res = results()
    with open(os.path.join(HERE, "meas29.json"), "w") as f:
        json.dump(res, f, indent=1)
    bad = sum(res["photos"].values())
    print(f"{len(res['photos'])} photographs; pixels painted wrong: {bad}")
    assert bad == 0
    for k, v in res["moved"].items():
        print(f"  {k}: {v} wrong")
        assert v > 0
    for prog, a in res["agree"].items():
        for name, r in a.items():
            assert r.get("same", True), (name, r)


if __name__ == "__main__":
    if sys.argv[1:]:
        for nm in sys.argv[1:]:
            print(nm, wrong(nm))
    else:
        main()
