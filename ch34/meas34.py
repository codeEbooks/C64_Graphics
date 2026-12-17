#!/usr/bin/env python3
"""meas34.py -- chapter 34's photographs, built again and measured.

    python3 meas34.py           (after cap34.py)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached n (the RAM, $0000-$7FFF,
which holds the VIC-II's bank 1; the Color RAM; the VIC-II's registers) and
from every store the monitor printed after it, each with its clock, and
paints the photograph's frame line by line, as the bitmap modes show it,
with Christian Bauer's counters cycle by cycle. The monitor prints a store
with the clock after its write cycle, and the chip sees it from that clock;
Bauer counts cycles from 1, so his cycle n is the monitor's clock n - 1:

  * the bad line condition holds in a clock of a line from 48 to 247 when
    the line's three low bits equal YSCROLL in that clock; in a clock in
    which it holds, the chip goes to display state;
  * in Bauer's cycle 14 (clock 13) VC = VCBASE, and if the condition holds,
    RC = 0;
  * the chip reads character p (0-39) of the screen and of Color RAM in
    Bauer's cycle 15 + p, if the condition holds then. It may take the bus
    three cycles after it asks for it: from cycle 12 if the condition held
    by then, else from the cycle it began to hold. A character read before
    those three cycles are over is $FF, and its Color RAM nybble is the low
    nybble of the byte the processor reads in that cycle: the opcode after
    the store, the same in every line of these kernels. A character not
    read at all keeps what the chip read last time;
  * a line in display state shows bitmap byte VC + p, line RC, with the
    colours the chip holds for character p; VC goes up by 40;
  * in Bauer's cycle 58 (clock 57), if RC = 7, VCBASE = VC and the chip goes
    idle unless the condition holds; in display state RC goes up by one;
  * in line 0, VCBASE = 0.

Then it compares the painting with the photograph, pixel by pixel, and
measures what the chapter prints. Results in meas34.json.
"""
import bisect
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch22", "ch28"):
    sys.path.insert(0, os.path.join(ROOT, d))
sys.path.insert(0, HERE)
import cap34 as C                # noqa: E402
import fliconv as F              # noqa: E402
import gen22 as G22              # noqa: E402
import gen34 as G                # noqa: E402
import mcconv as MC              # noqa: E402
import meas28 as M28             # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
GEOMETRY = {"normal": (384, 272, 16, 8)}
STOP = M28.STOP
WINDOW = (35, 32)               # the window's first row and column in a photograph
BAD_STOLEN = G22.BAD_STOLEN     # line 51, a bad line in the usual way: cycles 12-54


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    return {"acme": acme.splitlines()[0], "numpy": np.__version__}


# --------------------------------------------------------------------------- the logs

def stops(name, path=None):
    """(kind, address, line, cycle, value, clock): a store's value from the
    register its instruction stores"""
    log = open(path or os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()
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
        lab = C.labels(prog_of(name))
        self.stops = stops(name)
        dumps = [s for s in self.stops if s[0] == "exec" and s[1] == lab["dump0"]]
        self.t0 = dumps[-1][5]
        assert self.t0 // FRAME == photo_frame(name) - 1, name
        ram = open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]
        io = open(os.path.join(SHOTS, name + "_io.bin"), "rb").read()[2:]
        assert len(ram) == 0x8000 and len(io) == 0xC00
        self.mem = np.zeros(0x10000, np.uint8)
        self.mem[:0x8000] = np.frombuffer(ram, np.uint8)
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

RULES = dict(rc_clock=13, line58=57, delay=3, bus=None, old=True)
MOVED = {
    "RC = 0 when the condition holds in cycle 15, not 14": ("fli", {"rc_clock": 14}),
    "the chip takes the bus at once: no characters of $FF": ("lines", {"delay": 0}),
    "the three take their Color RAM nybble from Color RAM": ("lines", {"bus": "ram"}),
    "a character not read shows $FF, not the last one read": ("lines16", {"old": False}),
}


class Ctrl:
    """$D011 at any clock of the frame: the value before the first store
    after the save, then each store's"""

    def __init__(self, m):
        st = [(clk, v) for clk, a, v in m.later if a == 0xD011]
        self.clks = [c for c, _v in st]
        self.vals = [v for _c, v in st]
        self.first = int(m.first[0xD011])

    def at(self, t):
        i = bisect.bisect_right(self.clks, t)
        return self.vals[i - 1] if i else self.first


def conditions(ctrl, t_line, line, den):
    """the bad line condition in each of the line's 63 clocks"""
    if not (48 <= line <= 247 and den):
        return [False] * CYC
    return [(ctrl.at(t_line + c) & 7) == (line & 7) for c in range(CYC)]


def kernel_bus(m, prog):
    """the low nybble of the byte after every STA $D011 of the kernel: the
    opcode the processor reads while the chip waits for the bus"""
    lab = C.labels(prog)
    code = bytes(m.first[lab["kirq"]:lab["kout"] + 1])
    after = {code[i + 3] for i in range(len(code) - 3) if code[i:i + 3] == b"\x8d\x11\xd0"}
    assert len(after) == 1, after
    return after.pop() & 15


def bitmap_pixels(mem, X, vbuf, cbuf, byte, mc):
    """one line of the window: the colour of each X"""
    p_ = X - 24
    ok = (p_ >= 0) & (p_ < 320)
    c = np.where(ok, p_ // 8, 0)
    bit = np.where(ok, p_ % 8, 0)
    b = byte[c]
    hi, lo, col = vbuf[c] >> 4, vbuf[c] & 15, cbuf[c]
    if mc:
        pair = (b >> (6 - 2 * (bit // 2))) & 3
        bg = int(mem[0xD021]) & 15
        px = np.select([pair == 0, pair == 1, pair == 2], [bg, hi, lo], col)
    else:
        px = np.where((b >> (7 - bit)) & 1, hi, lo)
    return px.astype(np.uint8)


def paint(name, rules=None, trace=None):
    """the photograph of the frame, painted: colour numbers, H x W. trace, a
    list, gets for every line (line, display, rc, vc, the kind of each
    character read: 'real', 'ff' or 'old', or None if it read none)"""
    rl = dict(RULES, **(rules or {}))
    w, h, line0, xoff = GEOMETRY[C.JOBS[name][2]]
    prog = prog_of(name)
    m = Machine(name)
    ctrl = Ctrl(m)
    bus = kernel_bus(m, prog) if G.has_kernel(prog) else 0
    start = photo_frame(name) * FRAME
    X = np.arange(w) - xoff
    out = np.zeros((h, w), np.uint8)
    border = int(m.first[0xD020]) & 15
    assert not [1 for _c, a, _v in m.later if a == 0xD020]
    vcbase, rc, display, den = 0, 7, False, False
    vbuf = np.zeros(40, np.int64)
    cbuf = np.zeros(40, np.int64)
    for line in range(LINES):
        t_line = start + line * CYC
        if line == 0:
            vcbase = 0
        if line == 48:
            den = any(ctrl.at(t_line + c) & 0x10 for c in range(CYC))
        cond = conditions(ctrl, t_line, line, den)
        mem = m.advance(t_line + 14)
        assert not (51 <= line <= 250 and [1 for clk, a, _v in m.later if a == 0xD018 and
                                           t_line + 14 <= clk <= t_line + 57]), (name, line)
        display = display or any(cond[:58])
        vc = vcbase
        if cond[rl["rc_clock"]]:
            rc = 0
        kinds = None
        if any(cond[14:54]):
            kinds = []
            began = min(k for k in range(CYC) if cond[k])
            ba = max(11, began)                 # Bauer's cycle 12, or later
            vm = G.BANK + (int(mem[0xD018]) >> 4) * 0x400
            for p in range(40):
                k = 14 + p
                if not cond[k]:
                    kinds.append("old")
                    if not rl["old"]:
                        vbuf[p], cbuf[p] = 0xFF, bus
                elif k - ba < rl["delay"]:
                    kinds.append("ff")
                    a = (vc + p) & 0x3FF
                    vbuf[p] = 0xFF
                    cbuf[p] = int(mem[0xD800 + a]) & 15 if rl["bus"] == "ram" else bus
                else:
                    kinds.append("real")
                    a = (vc + p) & 0x3FF
                    vbuf[p] = int(mem[vm + a])
                    cbuf[p] = int(mem[0xD800 + a]) & 15
        if trace is not None:
            trace.append((line, display, rc, vc, kinds))
        y = line - line0
        if 0 <= y < h:
            row = np.full(w, border, np.uint8)
            if 51 <= line <= 250:
                assert display, (name, line)
                base = G.BANK + (int(mem[0xD018]) & 8) * 0x400
                byte = np.array([mem[base + 8 * ((vc + p) & 0x3FF) + rc] for p in range(40)],
                                np.int64)
                mc = bool(int(mem[0xD016]) & 0x10)
                assert int(mem[0xD016]) & 0x0F == 0x08, name     # 40 columns, XSCROLL 0
                inside = (X >= 24) & (X <= 343)
                row[inside] = bitmap_pixels(mem, X, vbuf, cbuf, byte, mc)[inside]
            out[y] = row
        if display:
            vc = (vc + 40) & 0x3FF
        if rc == 7:
            vcbase = vc
            display = cond[rl["line58"]]
        if display:
            rc = (rc + 1) & 7
        if any(cond[rl["line58"]:]):
            display = True
    return out


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


def wrong(name, rules=None):
    return int((paint(name, rules) != shot(name)).sum())


def window(a):
    y0, x0 = WINDOW
    return a[y0:y0 + 200, x0:x0 + 320]


# --------------------------------------------------------------------------- measures

def book(ln, c):
    """the monitor's (line, cycle from 0) of a store as the book counts it:
    the cycle of the write, from 1 to 63"""
    return (ln, c) if c else (ln - 1, CYC)


def landing(name):
    """the photograph's frame: every kernel store against gen34's plan"""
    prog = prog_of(name)
    start = photo_frame(name) * FRAME
    got = [(*book(ln, c), {0xD011: "d011", 0xD018: "d018"}[a])
           for k, a, ln, c, v, clk in stops(name)
           if k == "store" and a in (0xD011, 0xD018) and start <= clk < start + FRAME
           and FIRST_LINE <= ln <= G.LAST]
    return got, G.KERNELS[prog].writes


FIRST_LINE = G.FIRST


def bug_kinds(name):
    """{line: (old, ff)}: the characters a line did not read and the ones it
    read as $FF, for the kernel's lines"""
    tr = []
    paint(name, trace=tr)
    out = {}
    for line, _d, rc, vc, kinds in tr:
        if kinds is not None:
            out[line] = (kinds.count("old"), kinds.count("ff"), rc, vc)
    return out


def execs(name):
    """{label: [clock, ...]}"""
    by = {a: t for t, a in C.steps(prog_of(name))}
    out = {}
    for k, a, ln, c, v, clk in stops(name):
        if k == "exec" and a in by:
            out.setdefault(by[a], []).append(clk)
    return out


def span(name, begin, end):
    m = Machine(name)
    ex = execs(name)
    b = [t for t in ex.get(begin, []) if t > m.t0][0]
    e = [t for t in ex.get(end, []) if t > b][0]
    return e - b, b


def trace_unstable():
    """for each frame of the trace: (the cycle the kernel's interrupt starts
    in, the cycle line 52's $D011 store lands in, the cycles of lines
    53-247's)"""
    lab = C.labels("unstable")
    st = stops("unstable", os.path.join(SHOTS, "trace_unstable.log"))
    frames = {}
    for k, a, ln, c, v, clk in st:
        f = clk // FRAME
        if k == "exec" and a == lab["kirq"]:
            assert ln == G.KLINE
            frames.setdefault(f, {"entry": None, "stores": []})["entry"] = c
        if k == "store" and a == 0xD011 and f in frames:
            frames[f]["stores"].append(book(ln, c))
    out = []
    for f in sorted(frames):
        s = [x for x in frames[f]["stores"] if G.FIRST <= x[0] <= G.LAST]
        if len(s) != G.LAST - G.FIRST + 1:
            continue                    # the last frame, cut off by the run's end
        assert [x[0] for x in s] == list(range(G.FIRST, G.LAST + 1))
        out.append((frames[f]["entry"], s[0][1], sorted({x[1] for x in s[1:]})))
    return out


def conversion_stats():
    conv = G.conversions()
    out = {}
    k = conv["koala"][0]
    out["koala"] = {"background": k["background"], "over": len(k["over"]),
                    "changed": k["changed"], "pixels": 32000,
                    "distance": round(k["distance_final"], 2), "bytes": MC.SIZE,
                    "colours": {str(n): v for n, v in sorted(k["cells"].items())}}
    kb = MC.convert(Image.fromarray(G.planet_rgb()), background=0)
    out["koala_black"] = {"background": 0, "over": len(kb["over"]), "changed": kb["changed"],
                          "distance": round(kb["distance_final"], 2)}
    for n in ("fli", "flibug", "afli"):
        r = conv[n][0]
        out[n] = {"background": r["background"], "over": r["over"],
                  "changed": r["changed"], "covered": r["covered"], "pixels": r["pixels"],
                  "limit": r["changed"] - r["covered"],
                  "distance": round(r["distance_final"], 2), "bytes": F.SIZE,
                  "colours": {str(c): v for c, v in sorted(r["colours"].items())}}
    return out, conv


WORST = (6, 10)                 # rows and columns of the block koala_worst looks for


def koala_worst(conv):
    """the block of WORST cells where the Koala conversion changed the most
    pixels: its first row and column, and the pixels"""
    ch = conv["koala"][0]["final"] != conv["koala"][0]["nearest"]
    best = None
    for r in range(25 - WORST[0] + 1):
        for c in range(40 - WORST[1] + 1):
            n = int(ch[8 * r:8 * r + 8 * WORST[0], 4 * c:4 * c + 4 * WORST[1]].sum())
            if best is None or n > best[0]:
                best = (n, r, c)
    n, r, c = best
    f = conv["fli"][0]
    chf = f["final"] != f["nearest"]
    return {"rows": [r, r + WORST[0] - 1], "columns": [c, c + WORST[1] - 1], "changed": n,
            "fli_changed": int(chf[8 * r:8 * r + 8 * WORST[0], 4 * c:4 * c + 4 * WORST[1]].sum()),
            "total": int(ch.sum())}


def hires_worst(conv):
    """the block of WORST cells where the hires conversion changed the most
    pixels, and what the multicolour FLI changed there"""
    ch = conv["afli"][0]["final"] != conv["afli"][0]["nearest"]
    best = None
    for r in range(25 - WORST[0] + 1):
        for c in range(40 - WORST[1] + 1):
            n = int(ch[8 * r:8 * r + 8 * WORST[0], 8 * c:8 * c + 8 * WORST[1]].sum())
            if best is None or n > best[0]:
                best = (n, r, c)
    n, r, c = best
    f = conv["fli"][0]
    chf = f["final"] != f["nearest"]
    return {"rows": [r, r + WORST[0] - 1], "columns": [c, c + WORST[1] - 1], "changed": n,
            "fli_changed": int(chf[8 * r:8 * r + 8 * WORST[0], 4 * c:4 * c + 4 * WORST[1]].sum()),
            "total": int(ch.sum())}


COUNTED = (51, 60)              # the lines whose counters the chapter prints


def counters(name):
    """(line, RC, VC, characters read as $FF) of lines COUNTED, from the model"""
    tr = []
    paint(name, trace=tr)
    return [[ln, rc, vc, kinds.count("ff") if kinds else 0]
            for ln, _d, rc, vc, kinds in tr if COUNTED[0] <= ln <= COUNTED[1]]


def photo_vs_conversion(conv):
    """the window of each photograph of the planet against its converter's
    picture: pixels that differ, and where"""
    out = {}
    for n in ("koala", "fli", "flibug", "afli"):
        fin = conv[n][0]["final"]
        want = np.repeat(fin, 2, axis=1) if fin.shape[1] == 160 else fin
        got = window(shot(n))
        diff = got != want
        ys, xs = np.nonzero(diff)
        out[n] = {"wrong": int(diff.sum()),
                  "columns": [int(xs.min()) // 8, int(xs.max()) // 8] if len(xs) else None,
                  "lines": [int(ys.min()), int(ys.max())] if len(ys) else None}
    return out


def unstable_vs_lines():
    """each photograph of unstable.asm against lines.asm's: the pixels that
    differ, the lines of the picture they are in, and the characters"""
    ref = window(shot("lines"))
    out = {}
    for n in (128, 129, 130, 131):
        got = window(shot(f"unstable{n}"))
        ys, xs = np.nonzero(got != ref)
        out[n] = {"wrong": int(len(ys)), "lines": sorted({int(y) for y in ys}),
                  "characters": sorted({int(x) // 8 for x in xs})}
    return out


def kernel_store_cycles(name):
    got, plan = landing(name)
    assert got == plan, (name, [(a, b) for a, b in zip(got, plan) if a != b][:4])
    return sorted({c for ln, c, what in got if what == "d011"}), \
        sorted({c for ln, c, what in got if what == "d018"})


def main():
    G.sources()                         # G.KERNELS: each kernel's planned stores
    res = {"versions": versions(), "wrong": {}, "moved": {}, "kernel": {}, "bugs": {}}
    for name in C.JOBS:
        res["wrong"][name] = wrong(name)
    for rule, (name, r) in MOVED.items():
        res["moved"][rule] = {"photo": name, "wrong": wrong(name, r)}
    for name in C.JOBS:
        prog = prog_of(name)
        if G.has_kernel(prog) and not name.startswith("unstable"):
            d011, d018 = kernel_store_cycles(name)
            res["kernel"][name] = {"d011": d011, "d018": d018}
    for name in ("lines", "lines13", "lines15", "lines16", "fli", "early", "afli",
                 "unstable128", "unstable129"):
        bk = bug_kinds(name)
        kinds = {}
        for line, (old, ff, rc, vc) in bk.items():
            kinds.setdefault(f"{old} {ff}", []).append(line)
        res["bugs"][name] = {k: [min(v), max(v), len(v)] for k, v in kinds.items()}
        res["bugs"][name]["rc_reset"] = sum(1 for ln, (o, f, rc, vc) in bk.items()
                                            if rc == 0 and ln > 51 and (ln - 51) % 8)
        res["bugs"][name]["vc_last"] = bk[G.LAST][3]
    m = Machine("lines")
    res["bus"] = kernel_bus(m, "lines")
    stats, conv = conversion_stats()
    res["conversions"] = stats
    res["photo_vs_conversion"] = photo_vs_conversion(conv)
    res["koala_worst"] = koala_worst(conv)
    res["hires_worst"] = hires_worst(conv)
    res["counters"] = {n: counters(n) for n in ("fli", "early")}
    res["unstable"] = unstable_vs_lines()
    tr = trace_unstable()
    pairs = {}
    for entry, first, rest in tr:
        assert rest == [G.CYCLE], rest
        pairs[f"{entry} {first}"] = pairs.get(f"{entry} {first}", 0) + 1
    res["trace"] = {"frames": len(tr), "pairs": pairs}
    k, kstart = span("fli", "kirq", "kout")
    b, _ = span("fli", "birq", "bout")
    lines = G.LAST - G.FIRST + 1
    stolen = BAD_STOLEN + lines * (54 - G.CYCLE)
    res["price"] = {"kernel": k, "kernel_start": list(divmod(kstart % FRAME, CYC)),
                    "kernel_end": list(divmod((kstart + k) % FRAME, CYC)),
                    "frame_irq": b, "frame": FRAME,
                    "kernel_pct": round(100 * k / FRAME, 1),
                    "free": FRAME - k - b, "free_pct": round(100 * (FRAME - k - b) / FRAME, 1),
                    "lines": lines, "stolen": stolen, "stolen_line": 54 - G.CYCLE,
                    "own": k - stolen}
    with open(os.path.join(HERE, "meas34.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res[k] for k in ("wrong", "moved", "bus", "trace", "price")},
                     indent=1))


if __name__ == "__main__":
    main()
