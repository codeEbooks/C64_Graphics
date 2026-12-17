#!/usr/bin/env python3
"""meas24.py -- the measurements of chapter 24, "Opening the borders: top,
bottom, and sides".

    python3 meas24.py            (after cap24.py)

Two models, and VICE against both.

The processor: chapter 22's model22.py (sim6502 with the raster interrupt
and timer A) runs every program from `start`, from the registers the
monitor printed there, to the end of the photograph's frame. It must print
the same stops in the same cycles as the monitor: every handler, every
frame, every store to $D011, $D016, $3FFF and $39FF.

The border: border() below is Christian Bauer's two flip-flops, with the
compare lines and cycles of his article, driven by the stores the monitor
printed. With the background, the ghost byte and the sprites it paints the
photograph; it must be VICE's, every pixel. Then the border with one of its
rules moved, to show that it would not be.

Writes meas24.json. The part "versions" changes from computer to computer,
the rest must not.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch04"))
sys.path.insert(0, os.path.join(HERE, "..", "ch22"))
sys.path.insert(0, HERE)
import cap24 as C                # noqa: E402
import gen24 as G                # noqa: E402
import model24 as MD             # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402
import meas04 as M04             # noqa: E402
import meas22 as M22             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STD = {"pal": S.PAL, "ntsc": S.NTSC, "ntscold": S.NTSC_OLD}
DEBUG = M22.DEBUG                # width, height, window column and row, line of row 0
NORMAL = {"pal": (104, 16), "ntsc": (104, 8)}   # a normal photograph in the debug one
WATCHED = (0xD011, 0xD016, 0x3FFF, 0x39FF)

# Bauer's border: the compare lines (RSEL 1, RSEL 0) and the compare cycles
# (CSEL 1, CSEL 0), counted from 1 as chapter 21 counts
TOP = {1: 51, 0: 55}
BOTTOM = {1: 251, 0: 247}
LEFT = {1: 17, 0: 18}
RIGHT = {1: 57, 0: 56}
SEES = 1          # a check in cycle c sees the stores up to cycle c - SEES
SPRITE_COL = 112  # a sprite's left pixel: column X + 112 of a debug photograph
X_LAST = 0x1F7    # PAL: the last X the line reaches (chapter 14)
# Bauer: a sprite's row is shown from cycle 58 of the line whose low bits are
# its Y. The line is then at X $164: a sprite from there to the end of the
# line's X (the photograph's last column, X $187) is passed in that same line,
# one line earlier than the rest. xedge.asm pins it: 354 late, 356 early
X_DISPLAY = 0x164
X_ROW_END = 0x188  # the X of a debug photograph's column 0


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True,
                          text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def prog(job):
    return C.JOBS[job][0]


def standard(job):
    return C.JOBS[job][2]


def std(job):
    return STD[standard(job)]


def frame_len(job):
    return std(job)["lines"] * std(job)["cycles"]


def labels(job):
    return C.labels(prog(job))


def log(job):
    return open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()


def hits(job):
    """every stop from `start` on: (kind, address, clock, A)"""
    s = std(job)
    out = []
    for kind, a, line, cycle, pc, acc, clk in M04.HIT.findall(log(job)):
        clk = int(clk)
        assert clk % frame_len(job) == int(line) * s["cycles"] + int(cycle)
        out.append((kind, int(a, 16), clk, int(acc, 16)))
    start = labels(job)["start"]
    first = [n for n, h in enumerate(out) if h[0] == "exec" and h[1] == start]
    assert len(first) == 1, job
    return out[first[0]:]


def start_regs(job):
    old = M22.SHOTS
    M22.SHOTS = SHOTS
    try:
        text = log(job)
        start = labels(job)["start"]
        i = text.index(f".C:{start:04x}")
        a, x, y, sp, fl = M22.REGS.search(text, i).groups()
        return int(a, 16), int(x, 16), int(y, 16), int(sp, 16), int(fl[5] == "I")
    finally:
        M22.SHOTS = old


def frame_of(job):
    return C.JOBS[job][1] - 1


def photo_end(job):
    """the end of the photograph's frame. An NTSC debug photograph starts at
    line 20: its last rows are lines 0-19 of the same frame, drawn first"""
    return (frame_of(job) + 1) * frame_len(job)


# --------------------------------------------------------------------------- the processor

def model(job):
    lab = labels(job)
    h = hits(job)
    a, x, y, sp, i = start_regs(job)
    m = MD.Machine24(os.path.join(HERE, prog(job) + ".prg"), std(job))
    m.watch = {lab[b] for b in C.BREAKS if b in lab}
    m.start(lab["start"], h[0][2], a, x, y, sp, i)
    m.until(photo_end(job))
    return m


def compare(job, m):
    """the monitor's stops and the model's, one by one: how many differ"""
    lab = labels(job)
    keep = set(lab[b] for b in C.BREAKS if b in lab)
    mine = [(k, a, c) for k, a, c, _v in m.log
            if (k == "exec" and a in keep) or (k == "store" and a in WATCHED)]
    theirs = [(k, a, c) for k, a, c, _v in hits(job)]
    mine = [x for x in mine if x[2] <= theirs[-1][2]]
    # two stops in one clock: an instruction's store in its last cycle and
    # the next instruction's first; the monitor prints the exec first
    order = {"exec": 0, "store": 1}
    mine.sort(key=lambda x: (x[2], order[x[0]]))
    theirs.sort(key=lambda x: (x[2], order[x[0]]))
    n = max(len(mine), len(theirs))
    bad = sum(1 for j in range(n)
              if j >= len(mine) or j >= len(theirs) or mine[j] != theirs[j])
    return len(theirs), bad


# --------------------------------------------------------------------------- the border

def stores(job):
    """the monitor's stores from `start` on: (clock, address)"""
    return [(c, a) for k, a, c, _v in hits(job) if k == "store" and a in WATCHED]


def store_values(job, m):
    """the stores with their values, from the model (the monitor prints A,
    not the value written), checked against the monitor's clocks"""
    mine = [(c, a, v) for k, a, c, v in m.log if k == "store" and a in WATCHED]
    theirs = stores(job)
    mine = [x for x in mine if x[0] <= theirs[-1][0]]
    assert [x[:2] for x in mine] == theirs, job
    return mine


def border(job, st, rules=None):
    """Bauer's two flip-flops, cycle by cycle, from the program's start to
    the photograph's end. st: (clock, address, value). Returns, for every line
    of the photograph: (border, ghost, display), border a list of one bit a
    pixel"""
    r = dict(TOP=TOP, BOTTOM=BOTTOM, LEFT=LEFT, RIGHT=RIGHT, SEES=SEES)
    r.update(rules or {})
    s = std(job)
    cyc, lines = s["cycles"], s["lines"]
    w, h, x0, y0, line0 = DEBUG[standard(job)]
    first_line = frame_of(job) * lines                  # the photograph's frame, line 0
    d011, d016 = 0x1B, 0xC8
    ram = {0x3FFF: 0, 0x39FF: 0}
    k = 0
    begin = st[0][0] // frame_len(job) * lines          # the start's frame, line 0
    main, vert, setv = 1, 1, 1
    den30 = False
    out = []
    for n in range(begin, first_line + lines):
        line = n % lines
        row = []
        ghost = None
        for c in range(1, cyc + 1):
            t = n * cyc + c
            while k < len(st) and st[k][0] <= t - r["SEES"]:
                _c, a, v = st[k]
                if a == 0xD011:
                    d011 = v
                elif a == 0xD016:
                    d016 = v
                else:
                    ram[a] = v
                k += 1
            rsel, csel, den = d011 >> 3 & 1, d016 >> 3 & 1, d011 >> 4 & 1
            before = main
            if c == r["LEFT"][csel]:
                if line == r["BOTTOM"][rsel]:
                    setv = 1
                vert = setv
                if not vert:
                    main = 0
            if c == r["RIGHT"][csel]:
                main = 1
            if n >= first_line:
                row += [before] * 7 + [before if csel else main]
            if c == 16:
                ghost = ram[0x39FF if d011 & 0x40 else 0x3FFF]
            if c == r["LEFT"][1] + 1 and vert:
                ghost = 0           # the vertical flip-flop set: graphics off
            if line == 0x30 and den:
                den30 = True
            if line == 0:
                den30 = False
            if line == r["TOP"][rsel] and den:
                vert = setv = 0
            if line == r["BOTTOM"][rsel]:
                setv = 1
            if c == 1:
                vert = setv
        if n >= first_line:
            out.append((row, ghost, den30 and 51 <= line <= 250))
    return [out[(i + line0) % lines] for i in range(h)]


def sprite_rows(job):
    """{absolute line: [(column of the left pixel)]} for the photograph's
    lines: DMA from the line whose low eight bits are Y, the next 21 lines"""
    table = G.sprites_of(prog(job))
    s = std(job)
    lines = s["lines"]
    out = {}
    for f in (frame_of(job) - 1, frame_of(job), frame_of(job) + 1):
        for x, y in table:
            if x > X_LAST:
                continue
            early = X_DISPLAY <= x < X_ROW_END
            for start in range(y, lines, 256):
                for r_ in range(0, 21) if early else range(1, 22):
                    out.setdefault(f * lines + start + r_, []).append(
                        (x + SPRITE_COL) % (8 * s["cycles"]))
    return out


def paint(job, st, rules=None, normal=None):
    """the debug photograph: border light grey, background white, the ghost
    byte's ones black in the window's columns where nothing else is shown,
    the sprites grey under the border"""
    s = std(job)
    w, h, x0, y0, line0 = DEBUG[standard(job)]
    lines = s["lines"]
    first_line = frame_of(job) * lines
    rows = border(job, st, rules)
    spr = sprite_rows(job)
    out = np.full((h, w), 1, np.uint8)
    for i, (brd, ghost, display) in enumerate(rows):
        row = out[i]
        if not display and ghost:
            bits = [(ghost >> (7 - b)) & 1 for b in range(8)] * 40
            row[x0:x0 + 320] = np.where(np.array(bits, bool), 0, 1)
        for left in spr.get(first_line + (i + line0) % lines, []):
            for p in range(24):
                if left + p < w:
                    row[left + p] = G.SPRITE_COLOUR
        b = np.array(brd[:w], bool)
        row[b] = G.BORDER_COLOUR
    if C.JOBS[job][3] == "normal":
        dx, dy = NORMAL[standard(job)]
        wn, hn = shot(job).shape[1], shot(job).shape[0]
        out = out[dy:dy + hn, dx:dx + wn]
    return out


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def quick(jobs):
    import time
    for job in jobs:
        t = time.time()
        m = model(job)
        n, bad = compare(job, m)
        st = store_values(job, m)
        p = paint(job, st)
        wrong = V.wrong(p, shot(job))
        print(f"{job:14} stops {n:6} wrong {bad:4}  pixels wrong {wrong:6}  "
              f"lost {m.lost}  {time.time() - t:.1f}s")


# --------------------------------------------------------------------------- what the photographs say

def runs(flags):
    """[(first, last)] of the indices where flags is true"""
    out, start = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = i
        if not f and start is not None:
            out.append((start, i - 1))
            start = None
    return out


def lines_of(job, rows):
    """photograph rows -> raster lines"""
    line0, lines = DEBUG[standard(job)][4], std(job)["lines"]
    return [(r + line0) % lines for r in rows]


def sprite_pixels(job, a):
    """how many pixels of each sprite the photograph shows, where its own
    rows and columns are: grey there"""
    out = []
    table = G.sprites_of(prog(job))
    lines = std(job)["lines"]
    for n, (x, y) in enumerate(table):
        if x > X_LAST:
            out.append(0)
            continue
        early = X_DISPLAY <= x < X_ROW_END
        rows = set()
        for start in range(y, lines, 256):
            for r_ in (range(0, 21) if early else range(1, 22)):
                rows.add((start + r_) % lines)
        left = (x + SPRITE_COL) % (8 * std(job)["cycles"])
        dx, dy = NORMAL[standard(job)] if C.JOBS[job][3] == "normal" else (0, 0)
        line0 = DEBUG[standard(job)][4]
        cnt = 0
        for r in rows:
            rr = (r - line0) % lines - dy
            if not 0 <= rr < a.shape[0]:
                continue
            lo = max(left - dx, 0)
            seg = a[rr, lo:max(left - dx + 24, 0)]
            cnt += int((seg == G.SPRITE_COLOUR).sum())
        out.append(cnt)
    return out


def open_area(a):
    return int((a != G.BORDER_COLOUR).sum())


def band_edges(job, a):
    """sidecycle: for each band, a line in its middle: the first border
    column right of the window, and whether that line is open edge to edge"""
    out = []
    for i, c in enumerate(G.BANDS):
        line = G.BAND_FIRST + i * G.BAND_LINES + G.BAND_LINES // 2
        row = lines_of(job, range(a.shape[0])).index(line)
        r = a[row]
        right = next((x for x in range(DEBUG[standard(job)][2], r.size)
                      if r[x] == G.BORDER_COLOUR), None)
        out.append({"cycle": c, "line": line, "right": right,
                    "x": None if right is None else right - SPRITE_COL,
                    "open": right is None})
    return out


def store_cycles(job, addr, frame=None):
    """(line, cycle from 1) of every store to addr in the photograph's frame"""
    f = frame_of(job) if frame is None else frame
    fl = frame_len(job)
    cyc = std(job)["cycles"]
    out = []
    for k, a, c, _v in hits(job):
        if k == "store" and a == addr and c // fl == f:
            p = c % fl
            out.append((p // cyc, p % cyc))
    return out


def side_rows(job, a, col=None):
    """the rows whose right border is open (column 460: X 348)"""
    col = col or 460
    return [i for i in range(a.shape[0]) if a[i, col] != G.BORDER_COLOUR]


ALTERNATIVES = {
    "right one cycle later": {"RIGHT": {1: 58, 0: 57}},
    "right one cycle earlier": {"RIGHT": {1: 56, 0: 55}},
    "left one cycle later": {"LEFT": {1: 18, 0: 19}},
    "left one cycle earlier": {"LEFT": {1: 16, 0: 17}},
    "a check sees its own cycle's store": {"SEES": 0},
    "a check sees a store a cycle late": {"SEES": 2},
    "bottom one line later": {"BOTTOM": {1: 252, 0: 248}},
    "bottom one line earlier": {"BOTTOM": {1: 250, 0: 246}},
    "top one line later": {"TOP": {1: 52, 0: 56}},
}


def alternatives(stv):
    out = {}
    for name, rules in ALTERNATIVES.items():
        total, photos = 0, 0
        for job, st in stv.items():
            w = V.wrong(paint(job, st, rules), shot(job))
            total += w
            photos += w > 0
        out[name] = {"pixels": total, "photos": photos}
    return out


def sprite_alternatives(stv):
    """the sprite rules moved: X_DISPLAY two pixels either way"""
    global X_DISPLAY
    out = {}
    keep = X_DISPLAY
    for name, v in (("display from X $162", 0x162), ("display from X $166", 0x166)):
        X_DISPLAY = v
        total, photos = 0, 0
        for job, st in stv.items():
            if not G.sprites_of(prog(job)):
                continue
            w = V.wrong(paint(job, st), shot(job))
            total += w
            photos += w > 0
        out[name] = {"pixels": total, "photos": photos}
    X_DISPLAY = keep
    return out


def kernel_facts(job):
    """the generator's kernel: lines, bytes of code, and the pads"""
    G.source(prog(job))
    k = G.KERNELS[prog(job)]
    return {"lines": sum(1 for c in k.code if c.startswith("; line")),
            "instructions": sum(1 for c in k.code if not c.startswith(";"))}


def sidetext_starts(job="sidetext"):
    """on each bad line of the window, the cycle in which the STA that writes
    $D016 in cycle 56 starts, from the model with every instruction watched"""
    lab = labels(job)
    h = hits(job)
    a, x, y, sp, i = start_regs(job)
    m = MD.Machine24(os.path.join(HERE, prog(job) + ".prg"), std(job))
    m.watch = set(range(lab["irq"], lab["nmi"]))
    m.start(lab["start"], h[0][2], a, x, y, sp, i)
    m.until(photo_end(job))
    f = frame_of(job) * frame_len(job)
    out = {}
    last_exec = None
    for k, ad, c, _v in m.log:
        if k == "exec" and c >= f:
            last_exec = c
        if k == "store" and ad == 0xD016 and c >= f and last_exec is not None:
            line, cyc = divmod(c - f, 63)
            if cyc == G.SIDE_CYCLE and 0x30 <= line <= 0xF7 and line & 7 == 3:
                sl, sc = divmod(last_exec - f, 63)
                out[line] = (sl, sc + 1)
    return out


def sidesta_rows(job="sidesta"):
    """the window's lines in sidesta.prg, as the photograph shows them: where
    the window has no pixel at all, and where it ends at X 335 (column 447)"""
    a = shot(job)
    win = a != G.BORDER_COLOUR
    lines = range(TOP[1], BOTTOM[1])
    none = [r for r in lines if not win[r].any()]
    x335 = [r for r in lines if win[r].any() and not win[r, 447] and win[r, 446]]
    return {"none": none, "x335": runs([r in set(x335) for r in range(a.shape[0])])}


def results():
    res = {"versions": versions(), "jobs": {}}
    stv = {}
    for job in C.JOBS:
        m = model(job)
        n, bad = compare(job, m)
        st = store_values(job, m)
        stv[job] = st
        a = shot(job)
        res["jobs"][job] = {"stops": n, "stops_wrong": bad,
                            "pixels_wrong": V.wrong(paint(job, st), a),
                            "open_area": open_area(a), "size": list(a.shape[::-1]),
                            "sprites": sprite_pixels(job, a) if G.sprites_of(prog(job)) else []}
    res["alternatives"] = alternatives(stv)
    res["sprite_alternatives"] = sprite_alternatives(stv)
    # top and bottom
    for job in ("closed", "topbottom", "early", "late"):
        a = shot(job)
        col = DEBUG["pal"][2] + 160                    # the window's middle column
        rows = [r for r in range(a.shape[0]) if a[r, col] != G.BORDER_COLOUR]
        res["jobs"][job]["open_lines"] = runs([a[r, col] != G.BORDER_COLOUR
                                               for r in range(a.shape[0])])
        res["jobs"][job]["rows24"] = store_cycles(job, 0xD011)
    res["late_same_as_closed"] = V.wrong(shot("late"), shot("closed")) == 0
    # the ghost byte
    g, ge = shot("ghost"), shot("ghostecm")
    res["ghost"] = {"ecm_same": V.wrong(g, ge) == 0, "table": G.ghost_table(),
                    "first": G.GHOST_FIRST, "top": G.TOP_GHOST,
                    "stores": len(store_cycles("ghost", 0x3FFF)),
                    "store_cycles": sorted(set(c for _l, c in store_cycles("ghost", 0x3FFF)))}
    # the side border, cycle by cycle
    for job in ("sidecycle", "sidecycle65", "sidecycle64"):
        res["jobs"][job]["bands"] = band_edges(job, shot(job))
    # the left border of a line opens after the right border of the line before
    for job in ("sidecycle", "sides"):
        a = shot(job)
        for key, col in (("left_open", 50), ("right_open", 480)):   # X -62, X 368
            res["jobs"][job][key] = runs([a[r, col] != G.BORDER_COLOUR
                                          for r in range(a.shape[0])])
    # sprites change the counts
    inc = [c for _l, c in store_cycles("sides", 0xD016)]
    dec_ = store_cycles("sides", 0xD016)
    res["sides"] = {"csel0": sorted(set(c for (l, c) in dec_[0::2])),
                    "csel1": {str(k): v for k, v in sorted(
                        __import__("collections").Counter(inc[1::2]).items())}}
    res["sidesta"] = {"open": runs([r in set(side_rows("sidesta", shot("sidesta")))
                                    for r in range(312)]),
                      "csel0": [list(x) for x in store_cycles("sidesta", 0xD016)[0::2]],
                      "csel1": [list(x) for x in store_cycles("sidesta", 0xD016)[1::2]],
                      "rows": sidesta_rows()}
    res["sides"]["open"] = runs([r in set(side_rows("sides", shot("sides")))
                                 for r in range(312)])
    res["sidetext"] = {"starts": sorted(set(v[1] for v in sidetext_starts().values())),
                       "bad_lines": len(sidetext_starts()),
                       "open": runs([r in set(side_rows("sidetext", shot("sidetext")))
                                     for r in range(312)])}
    # the whole frame
    fr = [c for k, a, c, _v in hits("open") if k == "exec" and a == labels("open")["frame"]]
    res["open"] = {"frame_steps": sorted(set(b - a for a, b in zip(fr, fr[1:]))),
                   "frames": len(fr), "kernel": kernel_facts("open"),
                   "frame_at": list(divmod(fr[-1] % frame_len("open"), 63)),
                   "frame_bytes": labels("open")["nmi"] - labels("open")["frame"],
                   "border_left": int((shot("open") == G.BORDER_COLOUR).sum()),
                   "normal_border_left": int((shot("opennormal") == G.BORDER_COLOUR).sum())}
    for job in ("open65", "open64"):
        res[job] = {"border_left": int((shot(job) == G.BORDER_COLOUR).sum())}
    # xedge: the line each sprite starts on
    a = shot("xedge")
    rows = []
    for x, y in G.XEDGE[1:]:
        col = x + SPRITE_COL
        rows.append({"x": x, "y": y, "first": int(next(r for r in range(y - 2, y + 3)
                                                        if a[r, col] == G.SPRITE_COLOUR))})
    res["xedge"] = rows
    res["constants"] = {"top": TOP, "bottom": BOTTOM, "left": LEFT, "right": RIGHT,
                        "x_display": X_DISPLAY, "sprite_col": SPRITE_COL,
                        "normal": NORMAL}
    return res


def main():
    res = results()
    with open(os.path.join(HERE, "meas24.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    bad = [j for j, r in res["jobs"].items() if r["stops_wrong"] or r["pixels_wrong"]]
    print(len(res["jobs"]), "photographs,", sum(r["stops"] for r in res["jobs"].values()),
          "stops; wrong:", bad or "none")


if __name__ == "__main__":
    if sys.argv[1:]:
        quick(sys.argv[1:])
    else:
        main()
