#!/usr/bin/env python3
"""meas04.py -- every number of chapter 4, read from its photographs and
from what VICE's monitor printed when it watched.

    python3 meas04.py           (after gen04.py, ACME, petcat and cap04.py)

Writes meas04.json. The part "versions" changes from computer to computer,
and checkup.py leaves it out when it compares.

Two sources, each checked against the other:

  * the photographs: a pixel is a colour number of the palette, and in a
    photograph with debug borders (504 x 312) row r is raster line r and a
    write in cycle c of a line shows from column 8c + 1 (chapter 23);
  * the logs of the watch jobs: at every stop VICE prints the line, the
    cycle and its clock, the cycles since power-on. A write stops the C64
    when its cycle is over: the clock is then the write's cycle, counted
    from 1 at line 0 of frame 0. A breakpoint on an address stops it before
    the instruction there begins: the clock is the cycles already done.

And the model: tools/sim6502.py runs bar.prg from where the monitor found it
starting, and has to land every write of bar.prg in the cycle VICE did.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import meas as M                # noqa: E402
import grey                     # noqa: E402
import sim6502 as S             # noqa: E402
import vicecap as V             # noqa: E402
import gen04 as G               # noqa: E402
import cap04 as C               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
FRAME = M.FRAME_PAL
DW, DH, DX0, DY0 = M.GEOMETRY["pal", "debug"]          # 504 x 312, window at (136, 51)
WIN_X1, WIN_Y1 = DX0 + M.WINDOW_W, DY0 + M.WINDOW_H    # 456, 251
POKE_PC = 0xB82A               # the STA of BASIC's POKE (in the BASIC ROM)
IRQ = 0xEA31                   # the KERNAL's interrupt routine


def shot(name):
    return os.path.join(SHOTS, name + ".png")


def idx(name):
    i, w, h = grey.indices(shot(name))
    return np.array(i, dtype=np.int8).reshape(h, w)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    vice = subprocess.run([V.vice(), "-version"], capture_output=True, text=True)
    import PIL
    return [["acme --version", acme.splitlines()[0].strip()],
            ["x64sc -version", (vice.stdout + vice.stderr).strip().splitlines()[0]],
            ["python3 --version", "Python " + sys.version.split()[0]],
            ["numpy, Pillow", f"{np.__version__}, {PIL.__version__}"]]


# --------------------------------------------------------------------------
# the monitor's stops

HIT = re.compile(r"#\d+ \(Stop on\s+(store|exec) ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+"
                 r"(\d+)/\$[0-9a-f]+\s*\n(?:Monitor: )?\.C:([0-9a-f]{4})\s.*?- A:([0-9A-F]{2})"
                 r".*?(\d+)\s*$", re.M)


def hits(name):
    """every stop of a watch job: (kind, address, line, cycle, pc, a, clock)"""
    log = open(os.path.join(SHOTS, f"watch_{name}.log"), encoding="latin-1").read()
    out = [(k, int(a, 16), int(l), int(c), int(pc, 16), int(acc, 16), int(clk))
           for k, a, l, c, pc, acc, clk in HIT.findall(log)]
    for k, a, line, cycle, pc, acc, clk in out:       # the clock and the place agree
        assert clk == (clk // FRAME) * FRAME + line * 63 + cycle, (name, line, cycle, clk)
    return out


def stores(h, lo=0x0810, hi=0x0900, pc=None):
    """the writes made by the program itself (or by one instruction, pc)"""
    return [x for x in h if x[0] == "store" and
            (x[4] == pc if pc is not None else lo <= x[4] < hi)]


def execs(h, addr):
    return [x for x in h if x[0] == "exec" and x[1] == addr]


# --------------------------------------------------------------------------
# what a debug photograph should show, from a list of writes

def paint(writes, frame, rows, colour0):
    """the colour of every pixel of `rows` of a debug photograph of `frame`:
    the border's outside the window, the background's inside (where there is
    no text). writes: (clock, register, value); a write's clock is its cycle,
    so it shows from pixel 8 * clock + 1 of the frame's 504 x 312"""
    pos = {r: [] for r in (0xD020, 0xD021)}
    for clk, reg, v in writes:
        pos[reg].append((8 * (clk - frame * FRAME) + 1, v))
    out = np.zeros((len(rows), DW), dtype=np.int8)
    for i, line in enumerate(rows):
        for x in range(DW):
            inside = DX0 <= x < WIN_X1 and DY0 <= line < WIN_Y1
            reg = 0xD021 if inside else 0xD020
            p = line * DW + x
            v = colour0[reg]
            for q, val in pos[reg]:
                if q <= p:
                    v = val
                else:
                    break
            out[i, x] = v
    return out


def border_mask(rows):
    m = np.ones((len(rows), DW), dtype=bool)
    for i, line in enumerate(rows):
        if DY0 <= line < WIN_Y1:
            m[i, DX0:WIN_X1] = False
    return m


# --------------------------------------------------------------------------
# 4.1 typed at READY

def typed():
    out = {"lines": G.TYPED, "frames": C.TYPED_FRAMES, "kernal": {}}
    x0, y0 = M.WINDOW_X0, M.WINDOW_Y0
    for rev in (1, 2, 3):
        a = idx(f"typed_rev{rev}")
        cell = a[y0:y0 + 8, x0:x0 + 8]
        bg = int(a[y0 + 100, x0 + 300])                 # an empty cell
        ink = sorted(set(int(v) for v in cell.flat) - {bg})
        out["kernal"][rev] = {"ink": ink[0] if ink else bg, "background": bg,
                              "visible": bool(ink), "ink_pixels": int((cell != bg).sum())}
    out["cleared"] = {}
    for rev in (1, 2, 3):
        a = idx(f"clear_rev{rev}")
        cell = a[y0:y0 + 8, x0:x0 + 8]
        bg = int(a[y0 + 100, x0 + 300])
        ink = sorted(set(int(v) for v in cell.flat) - {bg})
        out["cleared"][rev] = ink[0] if ink else bg
    log = open(os.path.join(SHOTS, "typed.log"), encoding="latin-1").read()
    out["vice_kernal"] = int(re.search(r"Kernal rev #(\d+)", log).group(1))
    out["same_as_rev3"] = bool((idx("typed") == idx("typed_rev3")).all())
    a = idx("typed")
    out["border"], out["background"] = int(a[2, 2]), int(a[y0 + 100, x0 + 300])
    return out


# --------------------------------------------------------------------------
# 4.2 the same in machine code

def petcat_bytes(text):
    with tempfile.TemporaryDirectory() as td:
        src, out = os.path.join(td, "s.bas"), os.path.join(td, "s.prg")
        open(src, "w").write(text)
        subprocess.run(["petcat", "-w2", "-o", out, "--", src], check=True, capture_output=True)
        return list(open(out, "rb").read())


def hello():
    prg = list(open(os.path.join(HERE, "hello.prg"), "rb").read())
    stub = prg[:2 + 0x0810 - 0x0801]
    line_end = 2 + (0x080B - 0x0801)                   # the stub's own bytes, without the padding
    same = petcat_bytes("2026 sys2064\n")
    out = {"prg": prg, "load": prg[0] | prg[1] << 8, "stub_len": line_end + 2,
           "petcat_stub": same, "stub_is_petcat": same == prg[:line_end + 2],
           "code": prg[2 + 0x0810 - 0x0801:], "padding": len(stub) - (line_end + 2),
           "same_photo": bool((idx("hello") == idx("hello_bas")).all()),
           "bas_prg_len": len(open(os.path.join(HERE, "hello_bas.prg"), "rb").read())}
    mc = stores(hits("hello"))
    bas = stores(hits("hello_bas"), pc=POKE_PC)
    for name, w in (("mc", mc), ("bas", bas)):
        assert [x[1] for x in w] == [a for a, *_ in G.HELLO], name
        out[name] = [[x[1], x[2], x[3], x[6]] for x in w]
        out[name + "_gaps"] = [b[6] - a[6] for a, b in zip(w, w[1:])]
    out["bas_first_to_last"] = bas[-1][6] - bas[0][6]
    out["mc_first_to_last"] = mc[-1][6] - mc[0][6]
    a = idx("hello")
    out["border"], out["background"] = int(a[2, 2]), int(a[M.WINDOW_Y0 + 100, M.WINDOW_X0 + 300])
    out["a_ink"] = sorted(set(int(v) for v in a[35:43, 32:40].flat) - {out["background"]})
    return out


# --------------------------------------------------------------------------
# what a POKE costs: pokes.bas

def bad_lines(c1, c2):
    """the bad lines (chapter 2) whose stolen cycles, 12-54, lie wholly between
    two clocks: lines $30-$F7 with the low three bits of YSCROLL, 3"""
    n = 0
    for t in range(c1 - c1 % 63, c2, 63):
        line = (t % FRAME) // 63
        if 0x30 <= line <= 0xF7 and line & 7 == 3 and c1 < t + 12 and t + 54 < c2:
            n += 1
    return n


def pokes():
    h = hits("pokes_bas")
    w = stores(h, pc=POKE_PC)
    irq = [x[6] for x in execs(h, IRQ)]
    gaps = {"black": [], "white": [], "with_irq": []}
    rows = []
    for a, b in zip(w, w[1:]):
        g = b[6] - a[6]
        n_irq = sum(1 for t in irq if a[6] < t < b[6])
        n_bad = bad_lines(a[6], b[6])
        rows.append([a[5], g, n_irq, n_bad])
        if n_irq:
            gaps["with_irq"].append(g)
        else:
            gaps["black" if a[5] == 0 else "white"].append(g)
    out = {"writes": len(w), "interrupts": len(irq)}
    for k in ("black", "white"):
        v = gaps[k]
        less = Counter(r[1] - 43 * r[3] for r in rows if not r[2] and (r[0] == 0) == (k == "black"))
        out[k] = {"n": len(v), "min": min(v), "max": max(v), "mean": round(sum(v) / len(v), 1),
                  "less_bad": sorted(less), "less_bad_mode": less.most_common(1)[0][0]}
    v = gaps["with_irq"]
    out["with_irq"] = {"n": len(v), "min": min(v), "max": max(v)}
    out["all_min"], out["all_max"] = min(r[1] for r in rows), max(r[1] for r in rows)
    out["per_frame"] = round(FRAME / (sum(r[1] for r in rows) / len(rows)), 2)
    # the photograph against the monitor: every border pixel of the frame
    # photographed must have the colour of the last write before it
    a = idx("pokes_bas")
    rows_all = list(range(DH))
    mask = border_mask(rows_all)
    found = None
    for f in range(C.FRAMES - 2, C.FRAMES + 1):
        before = [x for x in w if x[6] < f * FRAME]
        c0 = before[-1][5] if before else 14
        wr = [(x[6], 0xD020, x[5]) for x in w if f * FRAME <= x[6] < (f + 1) * FRAME]
        p = paint(wr, f, rows_all, {0xD020: c0, 0xD021: 6})
        wrong = int((p[mask] != a[mask]).sum())
        if wrong == 0:
            found = {"frame": f, "border_pixels": int(mask.sum()), "wrong": 0,
                     "writes_in_frame": len(wr)}
    assert found, "no frame of the log paints the photograph of pokes_bas"
    out["photo"] = found
    stripes = [(r, x) for r in rows_all for x in range(1, DW) if mask[r, x] and mask[r, x - 1]
               and a[r, x] != a[r, x - 1]]
    out["photo"]["changes_seen"] = len(stripes)
    return out


# --------------------------------------------------------------------------
# 4.3 a first sprite

def sprite():
    a = idx("sprite")
    col0 = G.SPRITE_X - M.WINDOW_X + M.WINDOW_X0
    row0 = G.SPRITE_Y + 1 - M.WINDOW_LINE + M.WINDOW_Y0          # the top row is on line Y + 1
    want = np.array([[c == "#" for c in r] for r in G.SHAPE])
    got = a[row0:row0 + 21, col0:col0 + 24] == G.SPRITE_COLOUR
    around = a[row0 - 4:row0 + 25, col0 - 8:col0 + 32] == G.SPRITE_COLOUR
    ys, xs = np.where(a == G.SPRITE_COLOUR)
    out = {"same_photo": bool((a == idx("sprite_bas")).all()),
           "col": int(col0), "row": int(row0), "wrong": int((want != got).sum()),
           "white_outside": int(around.sum() - got.sum()), "white_pixels": int(got.sum()),
           "chip_xy": list(M.chip_xy(col0, row0)), "x": G.SPRITE_X, "y": G.SPRITE_Y,
           "shape": G.shape_bytes()}
    for name, prog in (("mc", "sprite"), ("bas", "sprite_bas")):
        w = stores(hits(prog), lo=0x0810, hi=0x0900) if name == "mc" else \
            stores(hits(prog), pc=POKE_PC)
        first = w[0][6]
        shape_last = [x for x in w if x[1] in (0x0340, 0x037E)][-1][6]
        on = [x for x in w if x[1] == 0xD015][0][6]
        out[name] = {"shape": shape_last - first, "to_on": on - first,
                     "first": [w[0][1], w[0][2], w[0][3]], "on": [0xD015] + list(
                         [x for x in w if x[1] == 0xD015][0][2:4])}
    out["ratio"] = round(out["bas"]["to_on"] / out["mc"]["to_on"])
    out["bas_frames"] = round(out["bas"]["to_on"] / FRAME, 1)
    out["bas_seconds"] = round(out["bas"]["to_on"] / M.CLOCK_PAL, 2)
    return out


# --------------------------------------------------------------------------
# 4.4 and 4.5 the bar

def bar_ends(a, first_line=0, lines=M.LINES_PAL):
    """the white pixels: (line, column) of the first and of the last, in the
    order the beam draws them"""
    ys, xs = np.where(a == G.BAR_COLOUR)
    order = [((y + first_line) % lines, x) for y, x in zip(ys, xs)]
    return [list(map(int, min(order))), list(map(int, max(order)))]


def bands(a, first_line=0, lines=M.LINES_PAL, w=None):
    """the lines with white in them, grouped: [first, last] of each bar"""
    rows = sorted({(int(y) + first_line) % lines for y in np.where((a == G.BAR_COLOUR).any(axis=1))[0]})
    out = []
    for r in rows:
        if out and r == out[-1][1] + 1:
            out[-1][1] = r
        else:
            out.append([r, r])
    return out


def where(clock):
    """a clock -> (line, cycle): the cycle counted from 1"""
    return ((clock - 1) % FRAME) // 63, (clock - 1) % 63 + 1


def model_bar(prog, t0, until):
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    m.den30 = (t0 % FRAME) // 63 > 0x30     # started below line $30: the screen was on there
    m.run(0x0810, t0, until)
    return [(t + 1, a, v) for t, a, v in m.writes if a in (0xD020, 0xD021)]


def bar():
    h = hits("bar")
    start = execs(h, 0x0810)
    assert len(start) == 1
    st = start[0]
    w = stores(h)
    vice = [(x[6], x[1], x[5]) for x in w]
    model = model_bar("bar", st[6], vice[-1][0] + 1)
    out = {"start": [st[2], st[3], st[6]], "writes": len(vice),
           "frames": len([x for x in w if x[1] == 0xD020 and x[5] == G.BAR_COLOUR]),
           "model_equal": model[:len(vice)] == vice}
    on = Counter((x[2], x[3]) for x in w if x[1] == 0xD020 and x[5] == G.BAR_COLOUR)
    off = Counter((x[2], x[3]) for x in w if x[1] == 0xD020 and x[5] != G.BAR_COLOUR)
    bg_on = Counter((x[2], x[3]) for x in w if x[1] == 0xD021 and x[5] == G.BAR_COLOUR)
    bg_off = Counter((x[2], x[3]) for x in w if x[1] == 0xD021 and x[5] != G.BAR_COLOUR)
    assert len(on) == len(off) == len(bg_on) == len(bg_off) == 1
    out["on"], out["off"] = list(on)[0], list(off)[0]
    out["bg_on"], out["bg_off"] = list(bg_on)[0], list(bg_off)[0]
    # the photographs: frames 200-219 the same; the model paints rows 140-180
    ref = idx("bar_debug")
    out["series_same"] = sum(bool((idx(f"bar_f{f}") == ref).all()) for f in C.SERIES)
    # stopping the C64 at every write changes nothing: the watch's own photograph
    out["watch_photo_same"] = bool((idx("watch_bar") == idx(f"bar_f{C.WATCH_FRAMES['bar']}")).all())
    out["series"] = len(C.SERIES)
    rows = list(range(140, 181))
    f = C.FRAMES - 1
    wr = [x for x in model if f * FRAME <= x[0] < (f + 1) * FRAME]
    p = paint(wr, f, rows, {0xD020: G.BORDER_AT_START, 0xD021: G.BACKGROUND_AT_START})
    out["photo_rows"] = [rows[0], rows[-1]]
    out["photo_wrong"] = int((p != ref[rows[0]:rows[-1] + 1]).sum())
    out["ends"] = bar_ends(ref)
    out["ends_normal"] = bar_ends(idx("bar"), M.FIRST_LINE_PAL)
    out["same_normal_debug_lines"] = bands(idx("bar"), M.FIRST_LINE_PAL) == bands(ref)
    out["lines"] = bands(ref)
    # where the bar can settle: the model started in each of the 63 cycles of line 260
    settle = {}
    for k in range(63):
        t0 = 260 * 63 + k
        mw = model_bar("bar", t0, t0 + 4 * FRAME)
        last = [x for x in mw if x[0] >= t0 + 3 * FRAME]
        key = tuple(where(x[0]) for x in last if x[1] == 0xD020)
        settle.setdefault(key, []).append(k)
    places = sorted(settle)
    out["places"] = [[list(p[0]), list(p[1]), len(settle[p])] for p in places]
    # the five starts left to chance: each photograph is one of the places
    seeds = {}
    for s in C.SEEDS:
        a = idx(f"bar_seed{s}")
        match = None
        for k, p in enumerate(places):
            t0 = 260 * 63 + settle[p][0]
            mw = model_bar("bar", t0, t0 + 4 * FRAME)
            f = 3 + t0 // FRAME
            wr = [x for x in mw if f * FRAME <= x[0] < (f + 1) * FRAME]
            pp = paint(wr, f, rows, {0xD020: G.BORDER_AT_START, 0xD021: G.BACKGROUND_AT_START})
            if (pp == a[rows[0]:rows[-1] + 1]).all():
                match = list(p[0])
        assert match, f"seed {s}: no place of the model paints it"
        seeds[s] = match
    out["seeds"] = seeds
    return out


def bar_irq():
    h = hits("bar_irq")
    w = stores(h)
    irq = execs(h, IRQ)
    ons = [x for x in w if x[1] == 0xD020 and x[5] == G.BAR_COLOUR]
    offs = [x for x in w if x[1] == 0xD020 and x[5] != G.BAR_COLOUR]
    out = {"frames": len(ons), "interrupts": len(irq), "watched_frames": C.WATCH_FRAMES["bar_irq"]}
    out["interrupts_during"] = sum(1 for x in irq if ons[0][6] < x[6] < ons[-1][6])
    gaps = [b[6] - a[6] for a, b in zip(irq, irq[1:])]
    out["irq_gap"] = {"min": min(gaps), "max": max(gaps), "mode": Counter(gaps).most_common(1)[0][0],
                      "mean": round(sum(gaps) / len(gaps), 1)}
    out["on"] = sorted([list(k) + [n] for k, n in Counter((x[2], x[3]) for x in ons).items()])
    out["off"] = sorted([list(k) + [n] for k, n in Counter((x[2], x[3]) for x in offs).items()])
    out["on_lines"] = sorted({x[2] for x in ons})
    # a frame whose bar starts somewhere else than the frame before: was there an
    # interrupt between the two starts?
    moved = after_irq = 0
    for a, b in zip(ons, ons[1:]):
        if (a[2], a[3]) != (b[2], b[3]):
            moved += 1
            after_irq += any(a[6] < t[6] < b[6] for t in irq)
    still_irq = sum(1 for a, b in zip(ons, ons[1:]) if (a[2], a[3]) == (b[2], b[3])
                    and any(a[6] < t[6] < b[6] for t in irq))
    out["moved"], out["moved_after_irq"], out["still_after_irq"] = moved, after_irq, still_irq
    late = [x for x in ons if x[3] > 19]
    out["late"] = [[x[2], x[3]] for x in late]
    # the photographs of frames 200-219, against the monitor's log of the same run
    photos = [bar_ends(idx(f"bar_irq_f{f}")) for f in C.SERIES]
    out["photo_starts"] = [p[0] for p in photos]
    by_frame = {x[6] // FRAME: x for x in ons}
    out["photo_frame_is_previous"] = True
    for f, p in zip(C.SERIES, photos):
        x = by_frame[f - 1]
        model = paint([(y[6], y[1], y[5]) for y in w if (f - 1) * FRAME <= y[6] < f * FRAME],
                      f - 1, list(range(140, 181)),
                      {0xD020: [y for y in w if y[1] == 0xD020 and y[6] < (f - 1) * FRAME][-1][5],
                       0xD021: [y for y in w if y[1] == 0xD021 and y[6] < (f - 1) * FRAME][-1][5]})
        if not (model == idx(f"bar_irq_f{f}")[140:181]).all():
            out["photo_frame_is_previous"] = False
    out["series_places"] = len({tuple(p[0]) for p in photos})
    # frames with no bar at all, and frames the bar flooded: an interrupt that
    # swallowed the whole of line 150, or of line 170 in the frame before
    on = {x[6] // FRAME for x in ons}
    off = {x[6] // FRAME for x in offs}
    frames = range(min(on) + 1, max(on))
    gone = [f for f in frames if f not in on and f not in off]
    flood = [f for f in frames if f not in on and f in off]
    irq_in = lambda f: [[x[2], x[3]] for x in irq if x[6] // FRAME == f]
    out["flicker"] = {"frames": len(frames), "gone": len(gone), "flood": len(flood),
                      "gone_irq_lines": sorted({l for f in gone for l, c in irq_in(f)}),
                      "flood_irq_lines": sorted({l for f in flood for l, c in irq_in(f - 1)}),
                      "first_gone": gone[0], "first_flood": flood[0]}
    out["flicker"]["every"] = round(len(frames) / (len(gone) + len(flood)), 1)
    out["flicker"]["seconds"] = round(len(frames) / (len(gone) + len(flood)) * FRAME / M.CLOCK_PAL, 2)
    # the two photographs of cap04.py: frames C.GONE - 1 and C.FLOOD - 1, counted from 0
    assert C.GONE - 1 == gone[0] and C.FLOOD - 1 == flood[0]
    out["flicker"]["gone_photo"] = bands(idx("bar_irq_gone"), M.FIRST_LINE_PAL)
    out["flicker"]["flood_photo"] = bands(idx("bar_irq_flood"), M.FIRST_LINE_PAL)
    return out


def twice():
    out = {}
    for name, first, lines in (("bar_twice_debug", 0, M.LINES_PAL),
                               ("bar_twice", M.FIRST_LINE_PAL, M.LINES_PAL),
                               ("bar_top_debug", 0, M.LINES_PAL),
                               ("bar_top", M.FIRST_LINE_PAL, M.LINES_PAL),
                               ("bar_twice_ntsc_debug", M.DEBUG_FIRST_LINE_NTSC, M.LINES_NTSC)):
        out[name] = bands(idx(name), first, lines)
    out["pal_twin_offset"] = out["bar_twice_debug"][1][0] - out["bar_twice_debug"][0][0]
    return out


def main():
    out = {"versions": versions(), "frames": C.FRAMES, "typed": typed(), "hello": hello(),
           "pokes": pokes(), "sprite": sprite(), "bar": bar(), "bar_irq": bar_irq(),
           "twice": twice()}
    # what the chapter says
    t, hl, pk, sp, b, bi, tw = (out[k] for k in ("typed", "hello", "pokes", "sprite", "bar",
                                                  "bar_irq", "twice"))
    assert t["vice_kernal"] == 3 and t["same_as_rev3"]
    assert t["kernal"][1]["ink"] == 1 and not t["kernal"][1]["visible"]
    assert t["kernal"][2]["ink"] == 6 and t["kernal"][3]["ink"] == 14
    assert t["cleared"] == {1: 1, 2: 0, 3: 2}
    assert hl["same_photo"] and hl["stub_is_petcat"] and hl["mc_gaps"] == [6, 6, 6]
    assert hl["a_ink"] == [0]
    assert pk["photo"]["wrong"] == 0
    assert sp["same_photo"] and sp["wrong"] == 0 and sp["white_outside"] == 0
    assert sp["chip_xy"] == [G.SPRITE_X, G.SPRITE_Y + 1]
    assert b["model_equal"] and b["series_same"] == b["series"] and b["photo_wrong"] == 0
    assert len(b["places"]) == 9 and b["same_normal_debug_lines"] and b["watch_photo_same"]
    assert bi["moved"] == bi["moved_after_irq"] and bi["photo_frame_is_previous"]
    assert bi["irq_gap"]["max"] < FRAME
    assert bi["flicker"]["gone_photo"] == [] and bi["flicker"]["flood_photo"][0][0] == M.FIRST_LINE_PAL
    assert tw["bar_twice_debug"] == [[G.TWICE_TOP, G.TWICE_BOTTOM],
                                     [G.TWICE_TOP + 256, G.TWICE_BOTTOM + 256]]
    assert tw["bar_top_debug"] == [[G.TWICE_TOP, G.TWICE_BOTTOM]] and len(tw["bar_top"]) == 1
    assert len(tw["bar_twice"]) == 2
    assert tw["bar_twice_ntsc_debug"] == [[G.TWICE_TOP, G.TWICE_BOTTOM]]
    with open(os.path.join(HERE, "meas04.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions",)}, indent=None)[:4000])


if __name__ == "__main__":
    main()
