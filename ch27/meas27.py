#!/usr/bin/env python3
"""meas27.py -- chapter 27's photographs, built again and measured.

    python3 meas27.py           (after cap27.py)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached K (the RAM the VIC-II sees,
$0000-$3FFF, with both screens, the set and the balloon; the Color RAM; the
VIC-II's registers) and from every store the monitor printed after it, each
with its cycle, and paints the photograph's frame with the rules of this
chapter and the ones before it:

  * a row of text is fetched in its bad line, line 48 + YSCROLL + 8r, cycle
    15: its codes from the screen that $D018 names at that moment, its
    colours from the Color RAM at that moment; the glyphs from the set that
    $D018 names, a byte a line;
  * the window is lines 51-250 and, with 38 columns, X 31-334; XSCROLL x
    starts column c at X 24 + 8c + x;
  * in multicolour ($D016 bit 4) a cell whose Color RAM has bit 3 set shows
    its glyph in pairs of bits, two pixels each: 00 $D021, 01 $D022,
    10 $D023, 11 the Color RAM's colour AND 7 (chapter 10);
  * a sprite's top row is on the line after its Y; it covers the window,
    sprite 0 in front; the border covers it (chapter 14);
  * a store to $D020 in cycle c of a line colours that line's border from
    debug column 8c + 1 on (chapter 25).

Then it compares the painting with the photograph, pixel by pixel, and
measures what the chapter prints. Each step of the calendar is also run
again in sim6502 (chapter 21), from the cycle of its first instruction: its
cycles must be the monitor's. Results in meas27.json.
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
import cap27 as C                # noqa: E402
import gen27 as G                # noqa: E402
import vicmem as V               # noqa: E402
import sim6502 as S              # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
FETCH_CYCLE = 15                 # the bad line's first c-access
GEOMETRY = {"normal": (384, 272, 16, 8), "debug": (504, 312, 0, 112)}   # w, h, first line, X0 offset
STOP = re.compile(r"\(Stop on\s+(store|exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                  r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s+(?:[0-9A-F]{2} )+"
                  r"\s*([A-Z]{3})[^\n]*?- A:([0-9A-F]{2}) X:([0-9A-F]{2}) Y:([0-9A-F]{2})"
                  r"[^\n]*?(\d+)\s*$", re.M)
PHASES = [("atob1", "atob1x"), ("atob2", "atob2x"), ("btoa1", "btoa1x"), ("btoa2", "btoa2x"),
          ("newcol", None), ("coltop", "coltopx"), ("colbot", "colbotx")]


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


class Machine:
    """the memory the monitor saved, and the stores after it, replayed in
    order: advance(t) applies every store before clock t"""

    def __init__(self, name):
        self.name = name
        lab = C.labels(prog_of(name))
        self.stops = stops(name)
        dumps = [s for s in self.stops if s[0] == "exec" and s[1] == lab["dump0"]]
        self.t0 = dumps[-1][5]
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

RULES = {"delay": 0, "sprite_line": 1, "left38": 31, "border_over_sprites": True,
         "mc_mask": 7, "border_from": 1}
MOVED = {"XSCROLL delays the row by x + 1 pixels": {"delay": 1},
         "a sprite's top row is on the line of its Y": {"sprite_line": 0},
         "the 38-column window starts at X 30, not 31": {"left38": 30},
         "the sprites are in front of the border": {"border_over_sprites": False},
         "pair 11 takes all four bits of the Color RAM": {"mc_mask": 15},
         "a store to $D020 shows from column 8c, not 8c + 1": {"border_from": 0}}


def paint(name, rules=None):
    """the photograph of the frame, painted: colour numbers, H x W"""
    rl = dict(RULES, **(rules or {}))
    w, h, line0, xoff = GEOMETRY[C.JOBS[name][3]]
    m = Machine(name)
    start = photo_frame(name) * FRAME
    X = np.arange(w) - xoff                     # the chip's X of each column
    debug = X + 112                             # its debug column
    out = np.zeros((h, w), np.uint8)
    d020 = [(clk, v) for clk, a, v in m.later if a == 0xD020]
    rows = {}
    for y in range(h):
        line = y + line0
        t_line = start + line * CYC
        mem = m.advance(t_line + 1)
        border = np.full(w, int(mem[0xD020]) & 15, np.uint8)
        for clk, v in d020:
            if t_line < clk <= t_line + CYC:
                border[debug >= 8 * (clk - t_line) + rl["border_from"]] = v & 15
        mem = m.advance(t_line + FETCH_CYCLE)
        ys, rsel = int(mem[0xD011] & 7), int(mem[0xD011] & 8)
        assert rsel and int(mem[0xD011]) & 0x10
        r_bad = (line - 48 - ys) / 8
        if r_bad == int(r_bad) and 0 <= r_bad < 25:
            r = int(r_bad)
            vm = (int(mem[0xD018]) >> 4) * 0x400
            rows[r] = (line, mem[vm + 40 * r: vm + 40 * r + 40].copy(),
                       mem[0xD800 + 40 * r: 0xD800 + 40 * r + 40].copy(), vm)
        x = int(mem[0xD016] & 7)
        mcm = bool(int(mem[0xD016]) & 0x10)
        csel = int(mem[0xD016]) & 8
        left, right = (24, 343) if csel else (rl["left38"], 334)
        row = border.copy()
        if 51 <= line <= 250:
            inside = (X >= left) & (X <= right)
            bg = int(mem[0xD021]) & 15
            px = np.full(w, bg, np.uint8)
            r = (line - 48 - ys) // 8
            if r in rows:
                b, codes, cols, vm = rows[r]
                cb = (int(mem[0xD018]) & 0x0E) * 0x400
                p_ = X - 24 - x - rl["delay"]
                ok = (p_ >= 0) & (p_ < 320)
                c = np.where(ok, p_ // 8, 0)
                glyph = mem[cb + 8 * codes.astype(int) + (line - b)]      # a byte a cell
                byte = glyph[c]
                colour = cols[c]
                hires_bit = (byte >> (7 - np.where(ok, p_ % 8, 0))) & 1
                pair = (byte >> (6 - 2 * (np.where(ok, p_ % 8, 0) // 2))) & 3
                multi = mcm & (colour >= 8)
                shared = np.array([bg, int(mem[0xD022]) & 15, int(mem[0xD023]) & 15, 0], np.uint8)
                mc_px = np.where(pair == 3, colour & rl["mc_mask"], shared[pair])
                fg = colour & 7 if mcm else colour
                hi_px = np.where(hires_bit == 1, fg, bg)
                px = np.where(ok, np.where(multi, mc_px, hi_px), bg).astype(np.uint8)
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
                data = mem[64 * ptr + 3 * sr: 64 * ptr + 3 * sr + 3]
                bits = np.unpackbits(data)
                for b in np.nonzero(bits)[0]:
                    col = np.nonzero(X == sx + b)[0]
                    if len(col):
                        px[col] = int(mem[0xD027 + n]) & 15
                        if not rl["border_over_sprites"]:
                            row[col] = int(mem[0xD027 + n]) & 15
            row[inside] = px[inside]
        out[y] = row
    return out


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


# --------------------------------------------------------------------------- measures

def window(name):
    """the 38-column window of a normal photograph, lines 51-250, X 31-334"""
    return shot(name)[51 - 16:251 - 16, 31 + 8:335 + 8]


def shift(a, b, rows=slice(None)):
    """the shifts s (pixels) for which b is a moved s pixels left"""
    a, b = a[rows], b[rows]
    n = a.shape[1]
    return [s for s in range(-12, 13)
            if (a[:, max(0, s):n + min(0, s)] == b[:, max(0, -s):n + min(0, -s)]).all()]


def calendar(name):
    """what each frame's handler did, from the starts of the steps the
    monitor stopped on: (frame from the photograph's, step)"""
    lab = C.labels(prog_of(name))
    by = {v: k for k, v in lab.items()}
    p = photo_frame(name)
    out = []
    for k, a, ln, c, v, clk in stops(name):
        if k == "exec" and by.get(a) in ("atob1", "atob2", "btoa1", "btoa2", "newcol", "coltop",
                                          "colbot", "swap"):
            out.append((clk // FRAME - p, by[a], ln))
    return out


def first_cycle(line, cycle):
    """an exec stop's line and cycle are those before the instruction's
    first cycle (chapter 22): the first cycle itself, numbered from 1"""
    return (line, cycle + 1) if cycle < CYC else ((line + 1) % LINES, 1)


def phases(name):
    """every step of the calendar the monitor saw: its start (line, cycle of
    its first instruction), its cycles to the end of its RTS, and the same
    run again in sim6502"""
    prog = prog_of(name)
    lab = C.labels(prog)
    st = stops(name)
    ex = [(a, clk, ln, c) for k, a, ln, c, v, clk in st if k == "exec"]
    m0 = Machine(name)
    out = []
    for begin, end in PHASES:
        if begin not in lab:
            continue
        ends = [lab[e] for e in ((end,) if end else ("tobx", "toax"))]
        for a, clk, ln, c in ex:
            if a != lab[begin]:
                continue
            fin = next((e for e in ex if e[0] in ends and e[1] > clk), None)
            if fin is None:                                 # past the run's last cycle
                continue
            cycles = fin[1] - clk + 6                       # + the RTS
            f_line, f_cycle = first_cycle(ln, c)
            zp = m0.first.copy()                            # the zero page then: the screen
            d018 = [v for t, a_, v in m0.later if a_ == 0xD018 and t < clk]   # in front...
            if d018:
                zp[G.FRONT] = int(d018[-1] == G.MEMPTR_B)
            zp[G.MAPCOL] = (int(zp[G.MAPCOL]) + sum(1 for e in ex if e[0] == lab["newcol"] and
                                                    m0.t0 < e[1] < clk)) % G.CELLS
            model = sim_phase(prog, lab[begin], ends, f_line, f_cycle, zp)
            out.append({"step": begin, "frame": clk // FRAME - photo_frame(name),
                        "from": [f_line, f_cycle], "cycles": cycles, "model": model,
                        "to_line": (clk + cycles - 1) % FRAME // CYC,
                        "stores": sum(1 for clk_, a_, v_ in m0.later
                                      if clk <= clk_ <= fin[1])})
    return out


def sim_phase(prog, pc, ends, line, cycle, mem):
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    for a in range(0x02, 0x100):
        m.ram[a] = int(mem[a])
    for r in range(0x2F):
        m.vic[r] = int(mem[0xD000 + r])
    m.vic[0x11] = 0x1B
    m.den30 = True
    m.t = t0 = line * CYC + cycle - 1
    m.pc = pc
    while m.pc not in ends:
        m.step()
    m.step()                                         # the RTS
    return m.t - t0


def colour_race(name):
    """the Color RAM's copies in the photograph's frame and the one after:
    for each row, the cycles from the beam's fetch of the row in the frame
    that shows the old colours to the row's first store (behind the beam),
    and from its last store to the fetch in the frame that shows the new
    ones (ahead of it)"""
    m = Machine(name)
    p = photo_frame(name)
    out = []
    for r in range(G.ROWS):
        addrs = set(range(0xD800 + 40 * r, 0xD800 + 40 * r + 40))
        st = [clk for clk, a, v in m.later if a in addrs]
        if not st:
            continue
        st = [clk for clk in st if clk < st[0] + FRAME // 2]      # its first copy
        first, last = min(st), max(st)
        f = first // FRAME
        fetch_old = f * FRAME + (51 + 8 * r) * CYC + FETCH_CYCLE
        if fetch_old > first:
            fetch_old -= FRAME
        fetch_new = fetch_old + FRAME
        out.append({"row": r, "frame": f - p, "first": [first % FRAME // CYC, first % CYC],
                    "behind": first - fetch_old, "ahead": fetch_new - last,
                    "stores": len(st)})
    return out


def motion(names, rows=slice(None), mask=False):
    w = [window(n) for n in names]
    if mask:                                    # the shapes only: what is not the sky
        w = [x != G.PAPER for x in w]
    return [shift(w[e], w[e + 1], rows) for e in range(len(w) - 1)]


def balloon_offset(name, n=1):
    """balloon n's left X in the photograph against its tower's left X: the
    first pixel that is not the sky, in the tower's top row, near the balloon"""
    a = shot(name)
    colour = G.BALLOON_COLOURS[n]
    top = G.BALLOON_Y + 1 - 16                         # the balloon's lines
    ys, xs = np.nonzero(a[top:top + 21] == colour)
    sx = int(xs.min()) - 8
    tower_row = a[51 + 16 * 4 - 16 + 1]                # line 116: the bricks of its top row
    bricks = np.nonzero(tower_row != G.PAPER)[0] - 8
    near = bricks[(bricks > sx - 16) & (bricks < sx + 32)]
    return {"balloon_x": sx, "tower_x": int(near.min()), "offset": sx - int(near.min())}


def shown(name):
    """what the photograph's frame shows, from the model's memory at each
    row's fetch: the map's column m at the screen's column 0 (the codes of
    rows 0-23 against 40 columns of the map, from every m), XSCROLL, the
    camera the map is seen from, 8m + 7 - XSCROLL, and the one the
    balloons are placed for, world's X + 31 - X; and the cells that are
    not a space whose colour is not their tile's"""
    m = Machine(name)
    start = photo_frame(name) * FRAME
    codes, colours = [], []
    for r in range(G.ROWS):
        mem = m.advance(start + (51 + 8 * r) * CYC + FETCH_CYCLE)
        vm = (int(mem[0xD018]) >> 4) * 0x400
        codes.append([int(v) for v in mem[vm + 40 * r: vm + 40 * r + 40]])
        colours.append([int(v) for v in mem[0xD800 + 40 * r: 0xD800 + 40 * r + 40]])
    front = int(int(mem[0xD018]) == G.MEMPTR_B)
    s = int(mem[0xD016]) & 7
    fits = [m_ for m_ in range(G.CELLS)
            if all(G.cell(m_ + c, r)[0] == codes[r][c] for r in range(G.ROWS) for c in range(40))]
    xs = [int(mem[0xD000 + 2 * n]) + 256 * (int(mem[0xD010]) >> n & 1) for n in range(3)]
    out = {"front": front, "xscroll": s, "m": fits, "x": xs}
    if len(fits) == 1:
        mm = fits[0]
        out["camera"] = 8 * mm + 7 - s
        right = ((lambda c, r: G.cell(mm + c, r)[1]) if G.PROGRAMS[prog_of(name)]["colour"]
                 else (lambda c, r: 8 + G.ROW_COLOURS[r]))     # fixed.asm: the row's colour
        out["wrong_colours"] = sum(1 for r in range(G.ROWS) for c in range(40)
                                   if codes[r][c] != G.SP and (colours[r][c] & 15) != right(c, r))
    out["balloon_camera"] = [G.BALLOON_X[n] + G.EDGE - xs[n] for n in range(3) if xs[n] < G.PARK]
    if C.JOBS[name][3] == "normal":             # each balloon's pixels in the window
        a = shot(name)
        top = G.BALLOON_Y + 1 - 16
        out["balloon_pixels"] = []
        for n in range(3):
            lo, hi = max(xs[n], 31), min(xs[n] + 23, 334)
            box = a[top:top + 21, lo + 8:hi + 9] if hi >= lo else a[:0, :0]
            out["balloon_pixels"].append(int((box == G.BALLOON_COLOURS[n]).sum()))
    return out


def handlers(name):
    """for each frame of the run after the save, the cycles of its two
    handlers, from the first instruction to the end of the RTI (the
    interrupt's own seven cycles before it not counted)"""
    lab = C.labels(prog_of(name))
    ex = [(a, clk) for k, a, ln, c, v, clk in stops(name) if k == "exec"]
    p = photo_frame(name)
    out = {}
    for begin, end in (("irq", "out"), ("irqtop", "outtop")):
        if begin not in lab:
            continue
        for a, clk in ex:
            if a == lab[begin]:
                fin = next((e for e in ex if e[0] == lab[end] and e[1] > clk), None)
                if fin:
                    f = clk // FRAME - p
                    out.setdefault(f, {})[begin] = fin[1] - clk + 22
    return [{"frame": f, **v} for f, v in sorted(out.items())]


def frame_cycles(prog="world"):
    """the cycles a frame leaves the processor while the screen and the
    three balloons are on: sim6502 runs the main program's JMP for a frame"""
    lab = C.labels(prog)
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    m.vic[0x11], m.vic[0x15] = 0x1B, 7
    for n in range(3):
        m.vic[2 * n + 1] = G.BALLOON_Y
    m.den30 = True
    m.pc, m.t = lab["hold"], 0
    while m.t < FRAME:
        m.step()
    return FRAME - sum(m.waited.values())


def own(prog, start, ends, regs=None):
    """a routine's own cycles in sim6502, the screen off, to the end of its RTS"""
    lab = C.labels(prog)
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    m.vic[0x11] = 0x0B
    for k, v in (regs or {}).items():
        m.ram[k] = v
    m.pc, m.t = lab[start], 0
    ends = [lab[e] for e in ends]
    while m.pc not in ends:
        m.step()
    m.step()
    return m.t


def own_cycles():
    """the new column's own cycles, at the left and at the right cells of
    its tiles, into SCREEN_B"""
    return {"newcol_left": own("world", "newcol", ["tobx"], {G.MAPCOL: 40, G.FRONT: 0}),
            "newcol_right": own("world", "newcol", ["tobx"], {G.MAPCOL: 41, G.FRONT: 0})}


def swap_stores():
    """the stores of the swap in world0's frame: $D016 and $D018, line and cycle"""
    out = []
    p = photo_frame("world0")
    for k, a, ln, c, v, clk in stops("world0"):
        if k == "store" and a in (0xD016, 0xD018) and clk // FRAME == p:
            out.append([f"${a:04X}", ln, c, v])
    return out


def code_bytes():
    out = {}
    for prog in ("world", "loop"):
        lab = C.labels(prog)
        out[prog] = {b: lab[e] + 1 - lab[b] for b, e in PHASES if e}
    return out


def front_stores():
    """stores to the screen that is shown, while it is shown: none"""
    n = 0
    for e in range(9):
        name = f"world{e}"
        m = Machine(name)
        p = photo_frame(name)
        start = p * FRAME
        mem = m.advance(start + 51 * CYC)
        vm = (int(mem[0xD018]) >> 4) * 0x400
        n += sum(1 for clk, a, v in m.later if start + 48 * CYC <= clk < start + 251 * CYC
                 and vm <= a < vm + 1000)
    return n


def fixed_colour_stores():
    return sum(1 for e in range(2) for clk, a, v in Machine(f"fixed{e}").later
               if 0xD800 <= a < 0xDC00)


def budget_bars(name):
    """the lines of the photograph whose left border (debug column 60) is
    not the border's colour: (first line, last line, colour)"""
    a = shot(name)[:, 60]
    out, prev = [], None
    for y, c in enumerate(a):
        if c != G.BORDER_COLOUR and (prev is None or prev[2] != c or prev[1] != y - 1):
            prev = [y, y, int(c)]
            out.append(prev)
        elif c != G.BORDER_COLOUR:
            prev[1] = y
    return out


def results():
    res = {"versions": versions(), "photos": {}}
    for name in C.JOBS:
        res["photos"][name] = int((shot(name) != paint(name)).sum())
    moved = {k: {n: int((shot(n) != paint(n, v)).sum()) for n in C.JOBS}
             for k, v in MOVED.items()}
    res["moved"] = {k: sum(v.values()) for k, v in moved.items()}
    res["moved_in"] = {k: [n for n, x in v.items() if x] for k, v in moved.items()}
    res["motion"] = motion([f"world{e}" for e in range(9)])
    res["motion_fixed"] = motion([f"fixed{e}" for e in range(2)])
    res["early_map"] = motion([f"early{e}" for e in range(3)], slice(160 - 51, 200), True)
    res["early_world"] = [motion([f"early{e}", f"world{e - 1}"], slice(160 - 51, 200), True)[0]
                          for e in (1, 2)]
    res["balloon"] = {n: balloon_offset(n) for n in
                      [f"world{e}" for e in range(9)] + [f"early{e}" for e in range(3)]}
    res["shown"] = {n: shown(n) for n in C.JOBS}
    res["calendar"] = {n: calendar(n) for n in ("world8", "early2")}
    res["phases"] = {n: phases(n) for n in ("budget9", "loop11")}
    res["bars"] = {n: budget_bars(n) for n in C.JOBS if C.JOBS[n][0] in ("budget", "loop")}
    res["race"] = {n: colour_race(n) for n in ("world8", "loop11")}
    res["code_bytes"] = code_bytes()
    res["handlers"] = {n: handlers(n) for n in ("world8", "loop11")}
    res["own"] = own_cycles()
    res["swap_stores"] = swap_stores()
    res["frame_cycles"] = frame_cycles()
    res["front_stores"] = front_stores()
    res["fixed_colour_stores"] = fixed_colour_stores()
    return res


def main():
    res = results()
    with open(os.path.join(HERE, "meas27.json"), "w") as f:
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
    for n, ph in res["phases"].items():
        for p in ph:
            assert p["model"] == p["cycles"], (n, p)


if __name__ == "__main__":
    main()
