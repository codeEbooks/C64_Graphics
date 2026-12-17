#!/usr/bin/env python3
"""meas36.py -- chapter 36's photographs, built again and measured.

    python3 meas36.py           (after cap36.py)

As in chapter 33, the model does not ask VICE what the screen looks like.
It starts from what the monitor saved when the frame count reached n (the
RAM the VIC-II sees, $0000-$3FFF; the Color RAM; the VIC-II's registers)
and from every store the monitor printed after it, each with its clock, and
paints the photograph's frame. Chapter 33 painted a line at a time and
stopped where the bad line condition changed inside a line; this chapter's
tricks live there, so the model now runs every cycle, in the order of
Christian Bauer's description:

  * in each cycle, first the read of the first half (a g-access in cycles
    16-55: in display state the code and colour of the 40 it holds, at VMLI,
    then VMLI and VC + 1; idle, the byte at $3FFF), then the second half;
  * the bad line condition is tested in the second half of every cycle of
    lines 48-247: the line's three low bits equal to YSCROLL. A store the
    monitor prints in cycle c of a line is seen from cycle c + 1. Where it
    holds, the chip goes to display state;
  * cycle 14: VC = VCBASE, VMLI = 0, and RC = 0 if the condition holds;
  * BA goes low in the first cycle of 12-54 in which the condition holds;
    in each cycle of 15-54 in which it holds the chip reads a code and a
    colour at VC into place VMLI, but in the first three cycles after BA
    fell the processor still has the bus: the chip reads $FF, and the colour
    is the low four bits of the byte the processor is about to read
    (VICE: the byte at its program counter);
  * cycle 58: if RC = 7, VCBASE = VC and the chip goes idle; then, in
    display state or if the condition holds, RC + 1 and display state.

Sprites (stretch.asm) come from chapter 37's model, tools/vicline.py: the
row each sprite shows on each line, with every store to $D017 the monitor
printed. Then it compares the painting with the photograph, pixel by pixel,
and measures what the chapter prints. Results in meas36.json.
"""
import bisect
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
import cap36 as C                # noqa: E402
import gen36 as G                # noqa: E402
import vicline as VL             # noqa: E402
import vicmem as VM              # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
# geometry: (width, height, the photograph's first line, the column of X 0)
GEOMETRY = {"normal": (384, 272, 16, 8), "debug": (504, 312, 0, 112)}
STOP = re.compile(r"\(Stop on\s+(store|exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                  r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s+(?:[0-9A-F]{2} )+"
                  r"\s*([A-Z]{3})[^\n]*?- A:([0-9A-F]{2}) X:([0-9A-F]{2}) Y:([0-9A-F]{2})"
                  r"[^\n]*?(\d+)\s*$", re.M)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    return {"acme": acme.splitlines()[0], "numpy": np.__version__}


# --------------------------------------------------------------------------- the logs

def log_of(name):
    return open(os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()


def stops(name):
    """(kind, address, line, cycle, value, clock)"""
    out = []
    for k, a, ln, c, ins, ra, rx, ry, clk in STOP.findall(log_of(name)):
        v = {"STA": ra, "STX": rx, "STY": ry}.get(ins, ra)
        out.append((k, int(a, 16), int(ln), int(c), int(v, 16), int(clk)))
        assert int(clk) % FRAME == int(ln) * CYC + int(c), (name, ln, c, clk)
    return out


def photo_frame(name):
    return int(open(os.path.join(SHOTS, name + ".frame")).read())


def prg(prog):
    """the program's bytes, by address"""
    b = open(os.path.join(HERE, prog + ".prg"), "rb").read()
    org = b[0] | b[1] << 8
    return org, b[2:]


def byte_at(prog, a):
    org, b = prg(prog)
    return b[a - org]


class Machine:
    """the memory the monitor saved, and the stores after it, replayed in
    order: advance(t) applies every store before clock t"""

    def __init__(self, name):
        prog = C.JOBS[name][0]
        lab = C.labels(prog)
        self.stops = stops(name)
        dumps = [s for s in self.stops if s[0] == "exec" and s[1] == lab["dump0"]]
        self.t0 = dumps[-1][5]
        assert self.t0 // FRAME == photo_frame(name) - 1, name
        ram = open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]
        io = open(os.path.join(SHOTS, name + "_io.bin"), "rb").read()[2:]
        assert len(ram) == 0x4000 and len(io) == 0xC00
        self.mem = np.zeros(0x10000, np.uint8)
        self.mem[:0x4000] = np.frombuffer(ram, np.uint8)
        self.mem[0xD000:0xD02F] = np.frombuffer(io[:0x2F], np.uint8)
        self.mem[0xD011] &= 0x7F
        self.mem[0xD800:0xDC00] = np.frombuffer(io[0x800:0xC00], np.uint8) & 15
        self.first = self.mem.copy()
        # from line 251 of the frame before: the photograph's frame and the
        # one before it are painted
        self.later = [(clk, a, v) for k, a, ln, c, v, clk in self.stops
                      if k == "store" and clk > self.t0 - FRAME]
        self.i = 0

    def advance(self, t):
        while self.i < len(self.later) and self.later[self.i][0] < t:
            _clk, a, v = self.later[self.i]
            self.mem[a] = v & 15 if 0xD800 <= a < 0xDC00 or 0xD020 <= a <= 0xD02E else v
            self.i += 1
        return self.mem


class Reg:
    """a register at any clock of the frame: the value before the first store
    after the save, then each store's, seen `after` clocks after its own"""

    def __init__(self, m, a, after):
        st = [(clk, v) for clk, aa, v in m.later if aa == a]
        self.clks = [c + after for c, _v in st]
        self.vals = [v for _c, v in st]
        self.first = int(m.first[a])

    def at(self, t):
        i = bisect.bisect_right(self.clks, t)
        return self.vals[i - 1] if i else self.first


# --------------------------------------------------------------------------- the model

RULES = {"seen_after": 1, "ff_reads": 3, "idle_g_first": True, "bus_colour": True}
MOVED = {"a store is seen in the cycle the monitor prints": {"seen_after": 0},
         "the chip reads every code in time: no $FF": {"ff_reads": 0},
         "the g-access of a cycle already sees that cycle's condition":
             {"idle_g_first": False},
         "the three $FF cells take the colour of the Color RAM": {"bus_colour": False}}


def sprite_rows(name, m, start):
    """{line: {sprite: row}} from chapter 37's model, with the stores to
    $D017, $D015 and the sprites' places the monitor printed"""
    regs = {a - 0xD000: int(m.first[a]) for a in range(0xD000, 0xD02F)}
    stores = []
    for clk, a, v in m.later:
        if 0xD000 <= a <= 0xD02E:
            rel = clk - start
            ln, c = divmod(rel, CYC)
            stores.append((ln, c, a - 0xD000, v))
    chip = VL.Chip("6569")
    s = VL.State(regs)
    s.den30 = True
    out = {}
    for line in range(LINES):
        sub = [x for x in stores if x[0] == line]
        s, _cy, _ln = VL.run(chip, line, line, sub, s)
        out[line + 1] = {n: s.mc[n] // 3 for n in s.shown}
    return out


def paint(name, rules=None, trace=None, cells_out=None):
    """the photograph of the frame, painted: colour numbers, H x W. trace, a
    list, gets (line, display, rc, vcbase at the line's end, first cycle of
    the condition, fetched codes) for every line"""
    rl = dict(RULES, **(rules or {}))
    prog, _n, geometry = C.JOBS[name]
    w, h, line0, xoff = GEOMETRY[geometry]
    m = Machine(name)
    photo = photo_frame(name) * FRAME
    ctrl = Reg(m, 0xD011, rl["seen_after"])
    X = np.arange(w) - xoff
    out = np.zeros((h, w), np.uint8)
    lab = C.labels(prog)
    bus = byte_at(prog, lab["vsped"]) & 15 if "vsped" in lab else 0
    rows = sprite_rows(name, Machine(name), photo) if prog == "stretch" else {}
    vcbase, vc, rc, vmli = 0, 0, 7, 0
    display = False
    codes = [0] * 40
    cols = [0] * 40
    den = False
    for fl in range(2 * LINES):     # the frame before, then the photograph's
        line = fl % LINES
        t_line = photo - FRAME + fl * CYC
        if line == 0:
            vcbase = 0
        mem = m.advance(t_line + 15)
        vm = (int(mem[0xD018]) >> 4) * 0x400
        cb = (int(mem[0xD018]) & 0x0E) * 0x400
        if line == 48:
            den = any(ctrl.at(t_line + c) & 0x10 for c in range(CYC))
        cells = [None] * 40          # (code, colour, rc) or None: idle
        ba_from = None
        first = None
        fetched = []
        for c in range(1, CYC + 1):
            cond = 48 <= line <= 247 and den and (ctrl.at(t_line + c) & 7) == (line & 7)
            if not rl["idle_g_first"] and cond:
                display = True
            if 16 <= c <= 55:
                if display:
                    cells[c - 16] = (codes[vmli % 40], cols[vmli % 40], rc)
                    vmli += 1
                    vc = (vc + 1) & 0x3FF
            if cond:
                display = True
                if first is None:
                    first = c
            if c == 14:
                vc, vmli = vcbase, 0
                if cond:
                    rc = 0
            if c == 58:
                if rc == 7:
                    vcbase = vc
                    display = False
                if display or cond:
                    rc = (rc + 1) & 7
                    display = True
            if cond and 12 <= c <= 54 and ba_from is None:
                ba_from = c
            if cond and 15 <= c <= 54:
                if c - ba_from < rl["ff_reads"]:
                    codes[vmli % 40] = 0xFF
                    cols[vmli % 40] = bus if rl["bus_colour"] else int(mem[0xD800 + vc]) & 15
                    fetched.append("ff")
                else:
                    codes[vmli % 40] = int(mem[vm + vc])
                    cols[vmli % 40] = int(mem[0xD800 + vc]) & 15
                    fetched.append(vc)
        if fl < LINES:
            continue
        if trace is not None:
            trace.append((line, display, rc, vcbase, first, fetched))
        if cells_out is not None:
            cells_out[line] = [c[0] if c else None for c in cells]
        y = line - line0
        if 0 <= y < h:
            out[y] = paint_line(mem, X, line, cells, cb, rows.get(line, {}))
    return out


def paint_line(mem, X, line, cells, cb, rows):
    w = len(X)
    border = np.full(w, int(mem[0xD020]) & 15, np.uint8)
    rsel = int(mem[0xD011]) & 8
    top, bottom = (51, 250) if rsel else (55, 246)
    if not top <= line <= bottom:
        return border
    x = int(mem[0xD016] & 7)
    csel = int(mem[0xD016]) & 8
    left, right = (24, 343) if csel else (31, 334)
    inside = (X >= left) & (X <= right)
    bg = int(mem[0xD021]) & 15
    idle = int(mem[0x3FFF])
    px = np.full(w, bg, np.uint8)
    off = -int(X[0])                 # the index of X 0
    for col in range(40):
        x0 = 24 + 8 * col + x
        cell = cells[col]
        if cell is None:
            byte, colour = idle, 0
        else:
            code, colour, rc = cell
            byte = int(mem[cb + 8 * code + rc])
        for b in range(8):
            i = x0 + b + off
            if byte >> (7 - b) & 1 and 0 <= i < w:
                px[i] = colour
    # sprites in front, sprite 0 the frontmost
    for n in sorted(rows, reverse=True):
        r = rows[n]
        if r >= 21:
            continue
        sx = int(mem[0xD000 + 2 * n]) + 256 * (int(mem[0xD010]) >> n & 1)
        ptr = int(mem[(int(mem[0xD018]) >> 4) * 0x400 + 0x3F8 + n])
        bits = np.unpackbits(mem[64 * ptr + 3 * r: 64 * ptr + 3 * r + 3])
        for b in np.nonzero(bits)[0]:
            i = sx + int(b) + off
            if 0 <= i < w:
                px[i] = int(mem[0xD027 + n]) & 15
    row = border.copy()
    row[inside] = px[inside]
    return row


def shot(name):
    return VM.shot(os.path.join(SHOTS, name + ".png"))


def wrong(name, rules=None):
    return int((paint(name, rules) != shot(name)).sum())


# --------------------------------------------------------------------------- measures

def d011_in(name, line):
    """(cycle, value) of every store to $D011 the monitor printed in `line`
    of the photograph's frame"""
    m = Machine(name)
    start = photo_frame(name) * FRAME
    return [((clk - start) % CYC, v) for clk, a, v in m.later
            if a == 0xD011 and (clk - start) // CYC == line]


def vsp_measures(name):
    n = C.JOBS[name][1]
    d, x = G.vsp_split(n)
    st = d011_in(name, G.VSP_LINE)
    tr = []
    paint(name, trace=tr)
    t55 = tr[G.VSP_LINE]
    shift = row_shift(name, tr)
    shown = set()
    for _ln, _d, _r, _v, _f, fetched in tr:
        shown |= {v for v in fetched if isinstance(v, int) and v < 1000}
    return {"pos": n, "d": d, "xscroll": x, "store": st, "first_cycle": t55[4],
            "hidden": sorted(set(range(1000)) - shown),
            "vcbase_after": t55[3], "ff": t55[5].count("ff"),
            "fetched": len(t55[5]), "rows_shifted": shift}


def row_shift(name, tr):
    """for rows 1-24: the first code each shows, against the code the row
    starts with on the plain screen: VC of the row's bad line, less 40r"""
    out = set()
    for line, disp, rc, vcb, first, fetched in tr:
        if fetched and fetched[0] != "ff" and line > G.VSP_LINE:
            r = (line - G.VSP_LINE) // 8
            out.add(40 * r - fetched[0])
    return sorted(out)


def sweep():
    """vspsweep.log: the store's cycle and d in every frame"""
    log = log_of("vspsweep")
    st = [(int(c), int(a, 16)) for c, a in
          re.findall(r"Stop on store d011\)\s+55/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+\s*\n"
                     r"(?:Monitor: )?\.C:[0-9a-f]{4}\s+(?:[0-9A-F]{2} )+\s*STX[^\n]*?"
                     r"X:([0-9A-F]{2})", log)]
    aims = [int(a, 16) for a in re.findall(
        r"Stop on\s+exec [0-9a-f]{4}\)[^\n]*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s+(?:[0-9A-F]{2} )+"
        r"\s*RTS[^\n]*?- A:([0-9A-F]{2})", log)]
    lab = C.labels("vsp")
    slide = lab["slide"]
    pairs = []
    # the aim written after frame k is used by the store of frame k + 1
    for k in range(min(len(aims) - 1, len(st) - 1)):
        entry = (slide & 0xFF00) | aims[k]
        d = slide + G.SLIDE_N - entry
        pairs.append((d, st[k + 1][0]))
    by_d = {}
    for d, c in pairs:
        by_d.setdefault(d, set()).add(c)
    return {"frames": len(st), "values": len(by_d),
            "rule": all(cs == {G.FIRST_CYCLE + d} for d, cs in by_d.items()),
            "d_range": [min(by_d), max(by_d)],
            "cycles": sorted({c for cs in by_d.values() for c in cs})}


def crunch_measures(name):
    n = C.JOBS[name][1]
    k = G.crunch_k(n)
    tr = []
    paint(name, trace=tr)
    crunched = [ln for ln, disp, rc, vcb, first, fetched in tr
                if G.CRUNCH_LINE <= ln < G.CRUNCH_LINE + 30 and first is not None
                and first < 12 and not fetched]
    bad = [(ln, fetched[0]) for ln, disp, rc, vcb, first, fetched in tr
           if fetched and ln >= G.CRUNCH_LINE]
    st = [c for c, v in d011_in(name, G.CRUNCH_LINE)]
    return {"k": k, "crunched_lines": len(crunched),
            "first_bad_line": bad[0][0] if bad else None,
            "first_row": bad[0][1] // 40 if bad else None,
            "rows_shown": len(bad), "store_cycles": st,
            "vc_past_1000": any(isinstance(v, int) and v >= 1000
                                for _l, _d, _r, _v, _f, f in tr for v in f)}


def stretch_measures(name):
    n = C.JOBS[name][1]
    m = Machine(name)
    start = photo_frame(name) * FRAME
    rows = sprite_rows(name, m, start)
    out = {}
    for s in range(8):
        seq = [rows[ln][s] for ln in sorted(rows) if s in rows[ln]]
        hs = [seq.count(r) for r in range(21)]
        out[s] = {"lines": len(seq), "heights": hs,
                  "as_planned": hs == G.heights(s, n)}
    cyc = [((clk - start) % CYC) for clk, a, v in m.later if a == 0xD017
           and G.SPR_Y <= (clk - start) // CYC <= G.ST_LAST]
    return {"sprites": out, "d017_cycles": [min(cyc), max(cyc)],
            "lines": [min(v["lines"] for v in out.values()),
                      max(v["lines"] for v in out.values())]}


# --------------------------------------------------------------------------- the VSP crash

def last_init(log):
    """the safe channels VICE chose before the program's first interrupt"""
    first = log.index("(Stop on  exec")
    found = re.findall(r"safe channels are: (\d*)\.", log[:first])
    return found[-1]


def ram64(name):
    p = os.path.join(SHOTS, name + "_ram.bin")
    if not os.path.exists(p):
        return None
    b = open(p, "rb").read()[2:]
    assert len(b) == 0x10000
    return np.frombuffer(b, np.uint8)


def runs(name):
    """the handler's normal runs: stops in line 54, a frame apart, from the
    first; the count of them until the first that is not"""
    clk = [int(c) for c in re.findall(r"Stop on\s+exec [0-9a-f]{4}\)\s+54/\$[0-9a-f]+,"
                                      r"\s+\d+/\$[0-9a-f]+\s*\n[^\n]*?(\d+)\s*$",
                                      log_of(name), re.M)]
    k = 1
    while k < len(clk) and abs(clk[k] - clk[k - 1] - FRAME) <= 7:   # the IRQ's jitter
        k += 1
    return k, len(clk)


def pages_uniform(mem):
    """the pages whose 32 fragile bytes all hold the same value"""
    out = set()
    for p in range(256):
        v = mem[p * 256 + 7: p * 256 + 256: 8]
        if (v == v[0]).all():
            out.add(p)
    return out


def bug_measures():
    out = {}
    for s in C.SEEDS:
        r = {}
        for prog in ("vspsafe", "vspbug"):
            on, off = f"{prog}_s{s}", f"{prog}_s{s}_off"
            log = log_of(on)
            r["safe_channels"] = last_init(log)
            ok, hits = runs(on)
            ok_off, _h = runs(off)
            a, b = ram64(on), ram64(off)
            jam = re.findall(r"JAM at \$([0-9A-F]{4})", log)
            vsp = [int(c) for c in re.findall(r"VSP Bug: Line: 7/55\s+Cycle: (\d+)", log)]
            e = {"frames_run": ok, "frames_off": ok_off, "stops": hits,
                 "survived": a is not None and ok == ok_off,
                 "jam": jam[0] if jam else None,
                 "vsp_cycles": [min(vsp), max(vsp)] if vsp else None}
            if a is not None and b is not None:
                diff = np.nonzero(a != b)[0]
                uni = pages_uniform(b)
                e["changed"] = int(len(diff))
                e["all_fragile"] = bool(all(G.fragile(int(x)) for x in diff))
                e["pages"] = sorted({int(x) >> 8 for x in diff})
                e["by_page"] = {str(p): int(sum(1 for x in diff if int(x) >> 8 == p))
                                for p in e["pages"]}
                e["in_uniform_pages"] = int(sum(1 for x in diff if int(x) >> 8 in uni))
                plain = [x for x in diff if G.TEST_PLAIN <= x < G.TEST_PLAIN + 0x1000]
                safe = [x for x in diff if G.TEST_SAFE <= x < G.TEST_SAFE + 0x1000]
                e["plain"] = len(plain)
                e["plain_pages"] = len({int(x) >> 8 for x in plain})
                e["safe"] = len(safe)
                e["count"] = int(a[2])
            r[prog] = e
        r["channel7_safe"] = "7" in r["safe_channels"]
        out[s] = r
    return out


# --------------------------------------------------------------------------- results

def results():
    r = {"versions": versions(), "frame": FRAME}
    r["wrong"] = {n: wrong(n) for n in C.JOBS}
    r["moved"] = {k: {n: wrong(n, v) for n in ("vsp48", "vsp133")}
                  for k, v in MOVED.items()}
    r["vsp"] = {n: vsp_measures(n) for n in ("vsp48", "vsp133", "vsp200")}
    r["sweep"] = sweep()
    r["crunch"] = {n: crunch_measures(n) for n in ("crunch140", "crunch196", "crunch200")}
    r["stretch"] = {n: stretch_measures(n) for n in ("stretch128", "stretch136")}
    r["bug"] = bug_measures()
    r["flags"] = flags()
    return r


def flags():
    """the late bad lines VICE's log flagged in each run of the normal
    programs (it prints the first 100), and the frames the run had"""
    out = {}
    for n in C.JOBS:
        log = log_of(n)
        out[n] = {"flagged": len(re.findall(r"VSP Bug: Line:", log)),
                  "frames": C.JOBS[n][1]}
    return out


def check(names=None):
    bad = {}
    for n in names or C.JOBS:
        k = wrong(n)
        if k:
            bad[n] = k
    return bad


def main():
    r = results()
    with open(os.path.join(HERE, "meas36.json"), "w") as f:
        json.dump(r, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: r[k] for k in ("wrong", "moved", "sweep")}, indent=1))


if __name__ == "__main__":
    main()
