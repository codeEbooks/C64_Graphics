#!/usr/bin/env python3
"""meas33.py -- chapter 33's photographs, built again and measured.

    python3 meas33.py           (after cap33.py)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached n (the RAM the VIC-II sees,
$0000-$3FFF; the Color RAM; the VIC-II's registers) and from every store the
monitor printed after it, each with its clock, and paints the photograph's
frame line by line. A line is painted by chapter 28's paint_line (the window,
XSCROLL, the glyphs, $3FFF when idle); which row it shows, and which glyph
line, comes from Christian Bauer's counters, now cycle by cycle:

  * the bad line condition holds in a cycle of a line from 48 to 247 when
    the line's three low bits equal YSCROLL in that cycle. The monitor
    prints a store with the clock after its write cycle: a store printed
    with clock t is seen from clock t (a store in cycle 63 of a line is
    printed as cycle 0 of the next, and is in time for it);
  * in any cycle in which it holds, the chip goes to display state;
  * in cycle 14 VC = VCBASE; if the condition holds in cycle 14, RC = 0 and
    the line fetches 40 codes and 40 colours from VC: a bad line;
  * a line in display state shows glyph line RC of the codes it holds, and
    VC goes up by 40; an idle line shows the byte at $3FFF;
  * in cycle 58, if RC = 7, VCBASE = VC and the chip goes idle unless the
    condition holds; in display state RC goes up by one;
  * in line 0, VCBASE = 0.

A condition that comes or goes between cycles 15 and 57 is a case the
chapter does not need: the model stops there rather than guess.

Then it compares the painting with the photograph, pixel by pixel, and
measures what the chapter prints. Results in meas33.json.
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
for d in ("tools", "ch28"):
    sys.path.insert(0, os.path.join(ROOT, d))
sys.path.insert(0, HERE)
import cap33 as C                # noqa: E402
import gen33 as G                # noqa: E402
import meas28 as M28             # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
GEOMETRY = {"normal": (384, 272, 16, 8)}
STOP = M28.STOP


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
        lab = C.labels(prog_of(name))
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

RULES = dict(M28.RULES, any_cycle=True, seen_after=0)
MOVED = {"the display state comes only from a bad line, in cycle 14": {"any_cycle": False},
         "a store to $D011 is seen a cycle after the monitor's clock": {"seen_after": 1}}


class Ctrl:
    """$D011 at any clock of the frame: the value before the first store
    after the save, then each store's"""

    def __init__(self, m, seen_after):
        st = [(clk, v) for clk, a, v in m.later if a == 0xD011]
        self.clks = [c + seen_after for c, _v in st]
        self.vals = [v for _c, v in st]
        self.first = int(m.first[0xD011])

    def at(self, t):
        i = bisect.bisect_right(self.clks, t)
        return self.vals[i - 1] if i else self.first


def conditions(ctrl, t_line, line, den):
    """the bad line condition in each of the line's 63 cycles"""
    if not (48 <= line <= 247 and den):
        return [False] * CYC
    return [(ctrl.at(t_line + c) & 7) == (line & 7) for c in range(CYC)]


def paint(name, rules=None, trace=None):
    """the photograph of the frame, painted: colour numbers, H x W. trace, a
    list, gets (line, display, rc, vc, bad) for every line"""
    rl = dict(RULES, **(rules or {}))
    w, h, line0, xoff = GEOMETRY[C.JOBS[name][2]]
    m = Machine(name)
    ctrl = Ctrl(m, rl["seen_after"])
    start = photo_frame(name) * FRAME
    X = np.arange(w) - xoff
    debug = X + 112
    out = np.zeros((h, w), np.uint8)
    d020 = [(clk, v) for clk, a, v in m.later if a == 0xD020]
    vcbase, rc, display, buf = 0, 7, False, None
    den = False
    for line in range(LINES):
        t_line = start + line * CYC
        if line == 0:
            vcbase = 0
        if line == 48:
            den = any(ctrl.at(t_line + c) & 0x10 for c in range(CYC))
        cond = conditions(ctrl, t_line, line, den)
        mid = cond[15:58]
        assert all(x == cond[14] for x in mid), (name, line, "a condition inside the line")
        if rl["any_cycle"]:
            display = display or any(cond[:15])
        else:
            display = display or cond[14]
        vc = vcbase
        mem = m.advance(t_line + rl["regs_cycle"])
        bad = cond[14]
        if bad:
            rc = 0
            vm = (int(mem[0xD018]) >> 4) * 0x400
            buf = (vm, mem[vm + vc: vm + vc + 40].copy(),
                   mem[0xD800 + vc: 0xD800 + vc + 40].copy())
        if trace is not None:
            trace.append((line, display, rc, vc, bad))
        y = line - line0
        if 0 <= y < h:
            out[y] = M28.paint_line(mem, rl, X, debug, d020, t_line, line, display, rc, buf)
        if display:
            vc = (vc + 40) & 0x3FF
        if rc == 7:
            vcbase = vc
            display = cond[58]
        if display:
            rc = (rc + 1) & 7
        if rl["any_cycle"] and any(cond[58:]):
            display = True
    return out


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


def wrong(name, rules=None):
    return int((paint(name, rules) != shot(name)).sum())


# --------------------------------------------------------------------------- measures

def execs(name):
    """{label: [clock, ...]} of the routines the photograph timed"""
    lab = C.labels(prog_of(name))
    by = {a: t for t, a in C.steps(prog_of(name))}
    out = {}
    for k, a, ln, c, v, clk in stops(name):
        if k == "exec" and a in by:
            out.setdefault(by[a], []).append(clk)
    del lab
    return out


def span(name, begin, end):
    """the cycles from the first `begin` after the save to the first `end`
    after it"""
    m = Machine(name)
    ex = execs(name)
    b = [t for t in ex.get(begin, []) if t > m.t0][0]
    e = [t for t in ex.get(end, []) if t > b][0]
    return e - b, b


def book(ln, c):
    """the monitor's (line, cycle from 0) of a store as the book counts it:
    the cycle of the write, from 1 to 63. The monitor's clock is the one
    after the write: its cycle 0 is the line before's 63"""
    return (ln, c) if c else (ln - 1, CYC)


def d011_stores(name):
    """(line, cycle from 1, value) of the photograph's frame"""
    start = photo_frame(name) * FRAME
    return [(*book(ln, c), v) for k, a, ln, c, v, clk in stops(name)
            if k == "store" and a == 0xD011 and start <= clk < start + FRAME]


def fld_landing(name):
    """where each line's $D011 store lands: {line meant: (line, cycle from 1)}
    and whether the values are gen33's plan"""
    prog = prog_of(name)
    if prog == "bounce":
        want = G.bounce_plan(G.bounce_n(count_of(name)))
    else:
        want = G.plan(G.fld_starts())
    st = [s for s in d011_stores(name) if s[0] < 251]
    assert len(st) == len(want), (name, len(st), len(want))
    lines = sorted(want)
    out = {}
    for ln, (sl, sc, v) in zip(lines, st):
        assert v == want[ln], (name, ln, v, want[ln])
        out[ln] = (sl, sc)
    return out


def rows_shown(name):
    """(first line, VC) of each row the painted frame shows: a bad line"""
    tr = []
    paint(name, trace=tr)
    return [(ln, vc) for ln, disp, rc, vc, bad in tr if bad]


def gap_lines(name):
    """the lines between rows: 51-250, eight or more after the last bad line.
    (line, display, rc, vc) of each: in fld.asm all idle"""
    tr = []
    paint(name, trace=tr)
    out, last = [], None
    for ln, disp, rc, vc, bad in tr:
        if bad:
            last = ln
        if 51 <= ln <= 250 and last is not None and ln - last >= 8:
            out.append((ln, disp, rc, vc))
    return out


def tt_landing(name):
    """techtech: each line's $D018 and $D016 stores, (line, cycle from 1,
    value), against the wave"""
    start = photo_frame(name) * FRAME
    st = {0xD018: [], 0xD016: []}
    for k, a, ln, c, v, clk in stops(name):
        if k == "store" and a in st and start <= clk < start + FRAME:
            st[a].append((*book(ln, c), v))
    offs = G.tt_offsets(count_of(name))
    regs = [G.tt_regs(s) for s in offs] + [(G.memptr(G.CHARSETS[0]), G.CTRL2)]
    assert [s[2] for s in st[0xD018]] == [r[0] for r in regs], name
    assert [s[2] for s in st[0xD016]] == [r[1] for r in regs], name
    assert [s[0] for s in st[0xD018]] == list(range(G.TT_FIRST, G.TT_FIRST + G.TT_LINES + 1))
    assert [s[0] for s in st[0xD016]] == [s[0] for s in st[0xD018]]
    return ({s[1] for s in st[0xD018]}, {s[1] for s in st[0xD016]}, offs)


def dycp_agrees(name):
    """the strips in the RAM, as row 10 begins, are gen33's heights"""
    m = Machine(name)
    mem = m.advance(photo_frame(name) * FRAME + (G.TOP + 8 * G.DY_ROW) * CYC)
    hs = G.dy_heights(count_of(name))
    for c, y in enumerate(hs):
        a = G.dy_strip(c)
        want = [0] * 40
        want[y:y + 8] = G.letter_bytes(G.DY_TEXT[c])
        assert list(mem[a:a + 40]) == want, (name, c)
    return hs


def plasma_agrees(name):
    """each row of the plasma in the RAM, as the row begins, is gen33's"""
    m = Machine(name)
    codes = G.plasma_codes(count_of(name))
    for y in range(G.PL_ROWS):
        mem = m.advance(photo_frame(name) * FRAME + (G.TOP + 8 * (G.PL_ROW + y)) * CYC)
        a = G.SCREEN + 40 * (G.PL_ROW + y)
        assert list(mem[a:a + 40]) == codes[y], (name, y)
    return codes


def pixels_differ(a, b):
    return int((shot(a) != shot(b)).sum())


def logo_top(name):
    """the first line of the logo's row 0 in the painted frame"""
    return [ln for ln, vc in rows_shown(name) if vc == 0][0]


def costs():
    out = {}
    out["fld"] = {"irq": span("fld128", "fldirq", "fldout")[0]}
    for n in (128, 136, 144, 160):
        nm = f"bounce{n}"
        out[nm] = {"irq": span(nm, "fldirq", "fldout")[0], "prep": span(nm, "prep", "prepped")[0]}
    for nm in ("edge128", "late128"):
        out[nm] = {"irq": span(nm, "kirq", "kout")[0]}
    for n in (128, 129):
        out[f"techtech{n}"] = {"irq": span(f"techtech{n}", "kirq", "kout")[0],
                               "tech": span(f"techtech{n}", "tech", "teched")[0]}
        out[f"dycp{n}"] = {"dycp": span(f"dycp{n}", "dycp", "dycped")[0]}
        out[f"plasma{n}"] = {"plasma": span(f"plasma{n}", "plasma", "plasmaed")[0]}
    return out


def ends(name, begin, end):
    """the lines, from 0, in which `begin` and `end` run in the photograph's
    frame or the one before"""
    d, b = span(name, begin, end)
    return (b % FRAME) // CYC, ((b + d) % FRAME) // CYC


ROUTINES = {"fldirq": "fldout", "kirq": "kout", "prep": "prepped", "tech": "teched",
            "dycp": "dycped", "plasma": "plasmaed"}


def memory():
    """bytes: each program's code (setup to nmi), each routine's, and the
    characters it needs"""
    out = {}
    for prog in G.PROGRAMS:
        lab = C.labels(prog)
        d = {"code": lab["nmi"] - lab["setup"]}
        for a, b in ROUTINES.items():
            if a in lab:
                d[a] = lab[b] - lab[a] + 1
        d["charsets"] = sum(len(b) for b in G.charset_bytes(prog).values())
        out[prog] = d
    return out


def results():
    r = {"versions": versions(), "frame": FRAME}
    r["wrong"] = {n: wrong(n) for n in C.JOBS}
    r["moved"] = {k: {n: wrong(n, v) for n in ("fld128", "edge128", "late128")}
                  for k, v in MOVED.items()}
    r["fld_vs_edge"] = pixels_differ("fld128", "edge128")
    r["fld_vs_late"] = pixels_differ("fld128", "late128")
    land = {n: fld_landing(n) for n in ("fld128", "edge128", "late128", "bounce128",
                                         "bounce136", "bounce144", "bounce160")}
    r["landing"] = {}
    for n, d in land.items():
        same = [ln for ln, (sl, sc) in d.items() if sl == ln]
        nxt = [ln for ln, (sl, sc) in d.items() if sl == ln + 1]
        r["landing"][n] = {"lines": len(d), "first": min(d), "last": max(d),
                           "in_line": len(same), "next_line": len(nxt),
                           "cycles": sorted({sc for sl, sc in d.values()}),
                           "min": min(sc for sl, sc in d.values()),
                           "max": max(sc for sl, sc in d.values())}
    r["rows"] = {n: rows_shown(n) for n in ("fld128", "late128")}
    r["gaps"] = {}
    for n in ("fld128", "late128"):
        g = gap_lines(n)
        r["gaps"][n] = {"lines": len(g), "display": sum(1 for x in g if x[1]),
                        "rc7": sum(1 for x in g if x[1] and x[2] == 7)}
    r["bounce"] = {}
    for n in (128, 136, 144, 160):
        nm = f"bounce{n}"
        rows = rows_shown(nm)
        r["bounce"][nm] = {"n": G.bounce_n(n), "logo": logo_top(nm),
                           "text": [ln for ln, vc in rows if vc >= 160][:3]}
    r["techtech"] = {}
    for n in (128, 129):
        c18, c16, offs = tt_landing(f"techtech{n}")
        r["techtech"][f"techtech{n}"] = {"d018": sorted(c18), "d016": sorted(c16),
                                         "offsets": offs}
    r["dycp"] = {f"dycp{n}": dycp_agrees(f"dycp{n}") for n in (128, 129)}
    r["plasma"] = {f"plasma{n}": len(plasma_agrees(f"plasma{n}")) for n in (128, 129)}
    r["costs"] = costs()
    r["lines"] = {"bounce128": ends("bounce128", "fldirq", "fldout"),
                  "fld128": ends("fld128", "fldirq", "fldout"),
                  "dycp128": ends("dycp128", "dycp", "dycped"),
                  "plasma128": ends("plasma128", "plasma", "plasmaed"),
                  "techtech128": ends("techtech128", "kirq", "kout")}
    r["memory"] = memory()
    return r


def check(names=None):
    bad = {}
    for n in names or C.JOBS:
        k = wrong(n)
        if k:
            bad[n] = k
    return bad


def main():
    r = results()
    with open(os.path.join(HERE, "meas33.json"), "w") as f:
        json.dump(r, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: r[k] for k in ("wrong", "moved", "fld_vs_edge", "fld_vs_late",
                                         "costs")}, indent=1))


if __name__ == "__main__":
    main()
