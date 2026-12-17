#!/usr/bin/env python3
"""meas37.py -- chapter 37: the model of the line against VICE.

    python3 meas37.py           (after cap37.py)

Three parts.

The photographs. ghost.png is painted by tools/vicline.py from the stores the
monitor printed (to $D011 and $3FFF, each with its clock), run line by line
from line 240 of the frame before the photograph: for every line of the
photograph the model says whether its 40 reads were the display's or the
idle state's, and for the idle state the byte each read found. lightpen.png
is painted from the model's latch: for each of the 64 stores to CIA 1's port
B that made an edge, vicline.lightpen() gives $D013 and $D014, and the bars
are drawn from those. Both must be VICE's, every pixel; then one rule is
moved, to show that the photograph sees it.

The tables. lightpen.prg keeps what it read from $D013 and $D014; the RAM the
monitor saved holds the 64 values. They must be the model's, on the 6569;
the 8565's are measured as they come.

The comparison. The model is asked what chapters 19 to 35 measured, and its
answers are set next to the measurements in those chapters' JSON files.

Results in meas37.json. The part "versions" changes from computer to
computer, the rest must not.
"""
import contextlib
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
import cap37 as C                # noqa: E402
import gen37 as G                # noqa: E402
import meas as MM                # noqa: E402
import vicline as VL             # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
CHIP = VL.Chip("6569")
STOP = re.compile(r"\(Stop on\s+(store|exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                  r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:([0-9a-f]{4})\s+(?:[0-9A-F]{2} )+"
                  r"\s*([A-Z]{3})[^\n]*?- A:([0-9A-F]{2}) X:([0-9A-F]{2}) Y:([0-9A-F]{2})"
                  r"[^\n]*?(\d+)\s*$", re.M)
X0, Y0 = MM.WINDOW_X0, MM.WINDOW_Y0
LINE0 = 51 - Y0                 # the line of a normal photograph's first row


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    return {"acme": acme.splitlines()[0], "numpy": np.__version__}


def stores(name):
    """(frame, line, cycle, address, value, pc), cycle from 1, line from 0"""
    log = open(os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()
    out = []
    for k, a, ln, c, pc, ins, ra, rx, ry, clk in STOP.findall(log):
        if k != "store":
            continue
        v = {"STA": ra, "STX": rx, "STY": ry}[ins]
        clk, ln, c = int(clk), int(ln), int(c)
        assert clk % FRAME == ln * CYC + c, (name, ln, c, clk)
        if c == 0:                      # the monitor prints cycle 63 as 0 of the next
            ln, c = (ln - 1) % LINES, CYC
            clk -= CYC
        out.append((clk // FRAME, ln, c, int(a, 16), int(v, 16), int(pc, 16)))
    return out


def photo_frame(name):
    return int(open(os.path.join(SHOTS, name + ".frame")).read())


def ram(name):
    data = open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]
    assert len(data) == 0xC000
    return data


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


# --------------------------------------------------------------------------- ghost

def ghost_run(shift=0):
    """the model, from line 240 of the frame before the photograph to the
    photograph's last line. shift: every store moved this many cycles (a
    moved rule)"""
    f = photo_frame("ghost")
    st = []
    for fr, ln, c, a, v, _pc in stores("ghost"):
        reg = a if a == G.GHOST else a - 0xD000
        t = (fr * LINES + ln) * CYC + (c - 1) + shift
        st.append((t // CYC, t % CYC + 1, reg, v))
    first = (f - 1) * LINES + 240
    s = VL.State({0x11: G.CTRL_ON, 0x16: 0x08})
    s.den30, s.vert_border, s.main_border = True, False, False
    s.ram[G.GHOST] = G.PAPER
    _s, cycles, lines = VL.run(CHIP, first, f * LINES + LINES - 1,
                               [x for x in st if x[0] >= first], s)
    return f, cycles, lines


@contextlib.contextmanager
def moved(name, value):
    old = getattr(VL, name)
    setattr(VL, name, value)
    try:
        yield
    finally:
        setattr(VL, name, old)


def ghost_paint(shift=0):
    f, cycles, lines = ghost_run(shift)
    h, w = 272, 384
    out = np.full((h, w), G.BORDER_COLOUR, np.uint8)
    by = {}
    for cy in cycles:
        if cy.line // LINES == f and cy.read:
            by.setdefault(cy.line % LINES, []).append(cy.read)
    vert = {ln.line % LINES: ln for ln in lines if ln.line // LINES == f}
    for y in range(h):
        ln = LINE0 + y
        reads = by[ln]
        assert len(reads) == 40
        row = out[y, X0:X0 + 320]
        for p, r in enumerate(reads):
            if r[0] == "display":
                row[8 * p:8 * p + 8] = G.PAPER_COLOUR     # spaces: the background
            else:
                bits = [(r[2] >> (7 - b)) & 1 for b in range(8)]
                row[8 * p:8 * p + 8] = [0 if b else G.PAPER_COLOUR for b in bits]
        assert vert[ln].open, ln
    return out


def ghost():
    a = shot("ghost")
    paint = ghost_paint()
    out = {"wrong": V.wrong(a, paint)}
    # the steps: in line L of the stair, the first column with ink
    steps = {}
    for ln in G.STAIR:
        row = a[ln - LINE0, X0:X0 + 320]
        cols = [p for p in range(40) if (row[8 * p:8 * p + 8] == 0).any()]
        steps[ln] = cols[0] if cols else None
    st = [(ln, c) for _f, ln, c, adr, v, _pc in stores("ghost")
          if _f == photo_frame("ghost") and adr == G.GHOST and v == G.INK]
    assert [ln for ln, _c in st] == list(G.STAIR)
    out["stair"] = [[ln, c, steps[ln]] for ln, c in st]
    out["rule"] = sorted({steps[ln] - c for ln, c in st if c >= 16})
    out["full"] = [ln for ln, c in st if steps[ln] == 0 and c < 16]
    out["ink_columns"] = int(sum(40 - s for s in steps.values()))
    out["moved"] = {}
    with moved("G_ACCESS", range(15, 55)):
        out["moved"]["the chip reads column p in cycle 15 + p"] = V.wrong(a, ghost_paint())
    with moved("G_ACCESS", range(17, 57)):
        out["moved"]["the chip reads column p in cycle 17 + p"] = V.wrong(a, ghost_paint())
    out["moved"]["a store is seen in its own cycle"] = V.wrong(a, ghost_paint(-1))
    k = G.KERNELS.get("ghost") or (G.sources() and G.KERNELS["ghost"])
    planned = [(ln, c) for ln, c, what in k.writes]
    seen = [(ln, c) for fr, ln, c, _a, _v, _pc in stores("ghost")
            if fr == photo_frame("ghost")]
    out["kernel_writes"] = len(planned)
    out["kernel_same"] = planned == seen
    return out


# --------------------------------------------------------------------------- lightpen

def edges(name):
    """{delay: ((line, cycle) of the edge, (line, cycle) of the second)}"""
    lab = C.labels("lightpen")
    f = photo_frame(name)
    k = f - 1                   # the count reached K0 in this frame
    out = {}
    for fr, ln, c, a, v, pc in stores(name):
        if a != G.CIA1PRB or v & G.PB4:
            continue
        count = C.K0 - 1 + fr - k            # the count while the frame's edge is made
        d = count % G.DELAYS
        if count < C.K0 - G.DELAYS or count >= C.K0:
            continue
        which = {lab["edge"]: 0, lab["again"]: 1}[pc]
        out.setdefault(d, [None, None])[which] = (ln, c)
    assert sorted(out) == list(range(G.DELAYS)), name
    return out


def tables(name):
    r = ram(name)
    t = G.TABLES
    return list(r[t:t + 64]), list(r[t + 64:t + 128]), list(r[t + 128:t + 192]), r[t + 192]


def bars_paint(lpx, lpy):
    """the bitmap the program draws, from 64 values of $D013 and $D014, in a
    normal photograph"""
    bm = np.zeros((200, 320), bool)
    for y in G.BASELINES:
        x0 = G.BAR_X0
        bm[y, x0:x0 + 8 * 32] = True
    for k in range(G.DELAYS):
        ha, hb = G.bar_heights(lpx[k], lpy[k])
        x = G.BAR_X0 + G.BAR_PITCH * k
        for h, bottom in ((ha, G.BAND_X), (hb, G.BAND_Y)):
            if h:
                bm[bottom - h + 1:bottom + 1, x:x + 3] = True
    out = np.full((272, 384), G.BORDER_COLOUR, np.uint8)
    out[Y0:Y0 + 200, X0:X0 + 320] = np.where(bm, 0, G.INK_PAPER & 15)
    return out


def lightpen(name, offset):
    e = edges(name)
    tx, ty, t2, done = tables(name)
    assert done == 1, name
    model = [VL.lightpen(CHIP, *e[d][0]) for d in range(G.DELAYS)]
    px = [m[0] + offset for m in model]
    py = [m[1] for m in model]
    a = shot(name)
    out = {"edges": [list(e[d][0]) for d in range(G.DELAYS)],
           "as_planned": all(e[d][0] == G.edge_at(d) for d in range(G.DELAYS)),
           "lpx": tx, "lpy": ty,
           "lpx_model": sum(1 for d in range(G.DELAYS) if tx[d] == px[d]),
           "lpy_model": sum(1 for d in range(G.DELAYS) if ty[d] == py[d]),
           "second_same": sum(1 for d in range(G.DELAYS) if t2[d] == tx[d]),
           "second_gap": sorted({(e[d][1][0] - e[d][0][0]) * CYC + e[d][1][1] - e[d][0][1]
                                 for d in range(G.DELAYS)}),
           "wrong": V.wrong(a, bars_paint(px, py))}
    if offset == 0:
        # moved: the latch takes the X of the store's own cycle, not the next
        own = [x_of(*e[d][0]) for d in range(G.DELAYS)]
        out["moved"] = {"the latch takes the X of the store's own cycle":
                        V.wrong(a, bars_paint(own, py))}
        out["wrap"] = [d for d in range(1, G.DELAYS) if tx[d] < tx[d - 1]]
        out["line_change"] = [d for d in range(1, G.DELAYS) if ty[d] != ty[d - 1]]
        out["first"] = {"edge": list(e[0][0]), "lpx": tx[0], "lpy": ty[0]}
        out["step"] = sorted({tx[d] - tx[d - 1] for d in range(1, G.DELAYS)
                              if tx[d] > tx[d - 1]})
    return out


def x_of(line, c):
    return VL.x_at(c) // 2


# --------------------------------------------------------------------------- the comparison

def load(ch):
    return json.load(open(os.path.join(ROOT, f"ch{ch:02d}", f"meas{ch:02d}.json")))


def run_fli(w):
    """lines 52-119 of an FLI kernel whose $D011 store lands in cycle w: the
    kinds of line 60's 40 pointers, RC reset, VCBASE at line 119"""
    st = [(ln, w, 0x11, 0x18 | (ln & 7)) for ln in range(52, 120)]
    s = VL.State({0x11: 0x1B})
    _s, _c, lines = VL.run(CHIP, 40, 119, st, s)
    ln = {x.line: x for x in lines}
    k = ln[60].kinds
    return k.count("old"), k.count("ff"), ln[60].rc_reset, ln[119].vcbase


def run_fld(line, cycle):
    """a normal screen, and YSCROLL moved off line 59 by a store in (line,
    cycle): line 59's display state and RC"""
    s = VL.State({0x11: 0x1B})
    _s, _c, lines = VL.run(CHIP, 40, 60, [(line, cycle, 0x11, 0x1C)], s)
    x = [ln for ln in lines if ln.line == 59][0]
    return x.display, x.fetched, x.rc


def compare():
    m19, m21, m22, m24, m33, m34, m35 = (load(c) for c in (19, 21, 22, 24, 33, 34, 35))
    lm = m21["line_map"]
    nt = VL.Chip("6567R8")
    rows = []

    def row(key, ch, model, measured):
        rows.append({"what": key, "chapter": ch, "model": model, "measured": measured,
                     "same": model == measured})

    row("irq100", 22, CHIP.first_handler(100), m22["lateness"]["earliest"])
    row("irq0", 19, CHIP.first_handler(0), m19["ninth"]["line0"][0] + 1)
    row("bad", 21, CHIP.stolen(bad=True), sorted(lm["bad"]))
    for name, spr in (("spr1", [0]), ("spr02", [0, 2]), ("spr05", [0, 5]),
                      ("spr8", list(range(8)))):
        row(name, 21, CHIP.stolen(spr), sorted(lm[name]["cycles"]))
    row("ntsc8", 21, nt.stolen(list(range(8))), sorted(lm["ntsc8"]["cycles"]))
    free = [c for c in range(1, CYC + 1) if c not in CHIP.stolen(list(range(8)), bad=True)]
    row("free", 21, free, lm["free"]["a bad line, eight sprites"])
    row("pointers", 35, list(CHIP.pointer), [m35["rows"]["reads"][str(n)] for n in range(8)])
    row("window", 35, list(CHIP.window()), m35["rows"]["window"])
    con = m24["constants"]
    row("left", 24, [VL.LEFT[1], VL.LEFT[0]], [con["left"]["1"], con["left"]["0"]])
    row("right", 24, [VL.RIGHT[1], VL.RIGHT[0]], [con["right"]["1"], con["right"]["0"]])
    row("topbottom", 24, [VL.TOP[1], VL.TOP[0], VL.BOTTOM[1], VL.BOTTOM[0]],
        [con["top"]["1"], con["top"]["0"], con["bottom"]["1"], con["bottom"]["0"]])
    # FLD: every cycle of line 58 keeps line 59 off; cycle 1 of line 59 does not
    works = [c for c in range(1, CYC + 1) if run_fld(58, c) == (False, False, 7)]
    row("fld", 33, max(works), max(m33["landing"]["edge128"]["cycles"]))
    late = run_fld(59, 1)
    g = m33["gaps"]["late128"]
    row("late", 33, [late[0], late[1], late[2]], [g["display"] > 0, False,
                                                  7 if g["rc7"] == g["display"] else None])
    bugs = m34["bugs"]
    for w, name in ((13, "lines13"), (14, "lines"), (15, "lines15"), (16, "lines16")):
        old, ff, rc0, vcb = run_fli(w)
        kinds = [k for k in bugs[name] if " " in k and k != "0 0"]
        assert len(kinds) == 1, (name, kinds)
        mo, mf = map(int, kinds[0].split())
        row(f"fli{w}", 34, [old, ff, rc0, vcb == 0],
            [mo, mf, bugs[name]["rc_reset"] > 0, bugs[name]["vc_last"] == 0])
    # where it breaks: line 0 without its cycle of delay
    broken = CHIP.first_handler(0, line0=False)
    return rows, {"irq0_without": broken, "measured": m19["ninth"]["line0"][0] + 1,
                  "line280": m19["ninth"]["line280"][0] + 1}


def results():
    r = {"versions": versions()}
    r["ghost"] = ghost()
    r["lightpen"] = lightpen("lightpen", 0)
    pen65 = lightpen("lightpen8565", -1)
    r["lightpen8565"] = pen65
    a, b = r["lightpen"]["lpx"], pen65["lpx"]
    r["chips"] = {"differ": sorted({x - y for x, y in zip(a, b)}),
                  "same_y": r["lightpen"]["lpy"] == pen65["lpy"]}
    rows, broken = compare()
    r["compare"] = rows
    r["broken"] = broken
    r["table"] = [[c, x, p1, p2, ba] for c, x, p1, p2, ba, _ev in VL.table(CHIP)]
    return r


def main():
    r = results()
    with open(os.path.join(HERE, "meas37.json"), "w") as f:
        json.dump(r, f, indent=1, sort_keys=True)
    g, p = r["ghost"], r["lightpen"]
    print("ghost: wrong", g["wrong"], "rule", g["rule"], "moved", g["moved"],
          "kernel", g["kernel_same"])
    print("lightpen: wrong", p["wrong"], "model", p["lpx_model"], p["lpy_model"],
          "second", p["second_same"], "moved", p["moved"], "planned", p["as_planned"])
    print("8565: wrong", r["lightpen8565"]["wrong"], r["lightpen8565"]["lpx_model"],
          "chips", r["chips"])
    print("compare:", sum(x["same"] for x in r["compare"]), "of", len(r["compare"]),
          [x["what"] for x in r["compare"] if not x["same"]])
    print("broken", r["broken"])


if __name__ == "__main__":
    main()
