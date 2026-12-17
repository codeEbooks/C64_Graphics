#!/usr/bin/env python3
"""meas11.py -- the measurements of chapter 11, "Hires bitmap: 320 x 200,
plotting, lines, and colour cells".

    python3 meas11.py            (after cap11.py)

Writes meas11.json. The part "versions" changes from computer to computer,
the rest must not. Three models, each against VICE:

  * tools/vicmem.py draws, from the RAM, the registers and the bank that
    VICE's monitor saved, the photograph each program should give;
  * gen11.py draws every line, circle, disc and box again in Python, by the
    same integer steps as the routines: the bits the programs set in the
    bitmap must be exactly those;
  * tools/sim6502.py runs the programs cycle by cycle and must reach every
    measured label at the clock the monitor printed; run again with the bad
    lines left out, it gives each routine's own cycles.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import gen11 as G                # noqa: E402
import cap11 as C                # noqa: E402
import meas as M                 # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = re.compile(r"Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+\s*\n"
                  r"(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?-\s+A:([0-9A-F]{2}) X:([0-9A-F]{2}) "
                  r"Y:([0-9A-F]{2}) SP:([0-9a-f]{2}).*?(\d+)\s*$", re.M)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def clocks(job):
    """{label: [clock, ...]} for the labels the job traced"""
    prog, *_r, trace = C.JOBS[job]
    lab = C.labels(prog)
    names = {}
    for t in trace:
        names.setdefault(lab[t], []).append(t)
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = {}
    for a, _l, _c, _ra, _rx, _ry, _sp, clock in STOP.findall(log):
        for name in names.get(int(a, 16), []):
            seen = out.setdefault(name, [])
            if not seen or seen[-1] != int(clock):
                seen.append(int(clock))
    return out


def where(t):
    """a clock -> (frame, line, cycle)"""
    f, r = divmod(t, M.FRAME_PAL)
    return f, r // M.CYCLES_PER_LINE_PAL, r % M.CYCLES_PER_LINE_PAL


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytes(ram), [b & 15 for b in col[2:]], vic[2:], cia[2:]


def model(job):
    """the photograph the RAM, the registers and the bank say"""
    ram, col, vic, cia = memory(job)
    bank = V.bank_of(cia[0])
    v = V.view(ram, bank)
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    return V.photo(win, vic[0x20] & 15), bank, v


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def bits_of(v, d018):
    """the bitmap the VIC-II shows, as a set of (x, y) at 1"""
    mem = np.frombuffer(v, np.uint8)
    bb = V.bitmap_base(d018)
    bits = np.unpackbits(mem[bb:bb + 8000]).reshape(1000, 8, 8)
    img = V._cells(bits)
    ys, xs = np.nonzero(img)
    return set(zip(xs.tolist(), ys.tolist()))


def run_sim(prog, start, end, labels=(), calls=(), badlines=True, limit=None):
    """sim6502 from $0810 at the clock `start` until the label `end`:
    ({label: [clock, ...]}, {routine: [cycles of each call, JSR and RTS in]},
    the machine). Without bad lines, the clocks are the program's own"""
    lab = C.labels(prog)
    at = {}
    for k in labels:
        at.setdefault(lab[k], []).append(k)
    entry = {lab[r]: r for r in calls}
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    if not badlines:
        m.bad_line = lambda line, t: False
    m.ram[1] = 0x37
    m.pc, m.t = 0x810, start
    out, durations, stack = {}, {r: [] for r in calls}, []
    stop = lab[end]
    limit = limit or start + 400 * M.FRAME_PAL
    while m.t < limit:
        pc = m.pc
        if stack and pc == stack[-1][2]:
            name, t0, _ret = stack.pop()
            durations[name].append(m.t - t0)
        if pc == stop:
            break
        for name in at.get(pc, []):
            out.setdefault(name, []).append(m.t)
        if m.ram[pc] == 0x20:
            target = m.ram[pc + 1] | m.ram[pc + 2] << 8
            if target in entry:
                stack.append((entry[target], m.t, pc + 3))
        m.step()
    assert m.pc == stop, (prog, end)
    out.setdefault(end, []).append(m.t)
    return out, durations, m


def check(prog, k, labels, end, calls=()):
    """the simulation against the monitor's clocks, label by label; then
    the same without bad lines: (calls with, own clocks, own calls)"""
    sim, dur, m = run_sim(prog, k["start"][0], end, labels, calls)
    for name in list(labels) + ([end] if end in k else []):
        assert sim.get(name, []) == k.get(name, []), (prog, name, sim.get(name, [])[:3],
                                                      k.get(name, [])[:3])
    own, odur, _m = run_sim(prog, k["start"][0], end, labels, calls, badlines=False)
    return dur, own, odur


def stats(v):
    return {"calls": len(v), "min": min(v), "max": max(v), "mean": round(sum(v) / len(v), 2)}


def base_checks(job):
    photo, bank, v = model(job)
    a = shot(job)
    wrong = V.wrong(photo, a)
    assert wrong == 0, (job, wrong)
    return photo, bank, v, a


# --- 11.1 ------------------------------------------------------------------------------
def byte_xy(k):
    """byte k of the bitmap -> (x, y) of its leftmost pixel"""
    cell, line = divmod(k, 8)
    row, col = divmod(cell, 40)
    return 8 * col, 8 * row + line


def order():
    _p, _b, v, a = base_checks("order")
    ram = memory("order")[0]
    bm = ram[G.BITMAP:G.BITMAP + 8000]
    n = G.ORDER_FILL
    assert bm[:n] == b"\xff" * n and not any(bm[n:])
    lit = bits_of(v, G.MEMPTR_BITMAP)
    assert lit == {(byte_xy(k)[0] + i, byte_xy(k)[1]) for k in range(n) for i in range(8)}
    full = [y for y in range(200) if all((x, y) in lit for x in range(320))]
    partial = {y: max(x for x, yy in lit if yy == y) + 1 for y in range(200)
               if any(yy == y for _x, yy in lit) and y not in full}
    examples = {k: byte_xy(k) for k in (0, 1, 7, 8, 319, 320, n - 1)}
    win = V.window_of(a)
    return {"wrong": 0, "bytes": n, "pixels": len(lit), "full_lines": [full[0], full[-1]],
            "partial_lines": partial, "examples": examples,
            "inks": sorted({int(p) for p in win.reshape(-1)})}


def rom():
    _p, _b, v, a = base_checks("rom")
    ram = memory("rom")[0]
    assert not any(ram[0x1000:0x2000])                 # the RAM there: all 0
    chargen = V.rom("chargen")
    win = V.window_of(a)
    same = 0
    for n in range(512, 1000):
        r, c = divmod(n, 40)
        cut = win[8 * r:8 * r + 8, 8 * c:8 * c + 8]
        want = np.unpackbits(np.frombuffer(chargen[8 * (n - 512):8 * (n - 512) + 8],
                                           np.uint8)).reshape(8, 8)
        same += int(((cut == 1) == (want == 1)).all())
    first = divmod(512, 40)
    return {"wrong": 0, "rom_cells": same, "of": 488, "first_rom_cell": first,
            "ram_1000_zero": True, "screen_cells": [0x400 // 8, (0x400 + 999) // 8]}


# --- 11.2 ------------------------------------------------------------------------------
def colours():
    _p, _b, v, a = base_checks("colours")
    win = V.window_of(a)
    ok, single = 0, 0
    for r in range(16):
        for c in range(16):
            row, col = G.GRID_ROW + r, G.GRID_COL + c
            cut = win[8 * row:8 * row + 8, 8 * col:8 * col + 8]
            seen = {int(p) for p in cut.reshape(-1)}
            ok += int(seen == {c, r})
            single += int(len(seen) == 1)
    return {"wrong": 0, "cells_right": ok, "of": 256, "one_colour": single}


def clash():
    _p, _b, v, a = base_checks("clash")
    lit = bits_of(v, G.MEMPTR_BITMAP)
    lines = [G.line_pixels(x0, y0, x1, y1) for x0, y0, x1, y1, _i in G.CLASH_LINES]
    assert lit == set().union(*map(set, lines))
    win = V.window_of(a)
    out = {"wrong": 0, "lines": []}
    for (x0, y0, x1, y1, ink), px in zip(G.CLASH_LINES, lines):
        seen = {}
        for x, y in px:
            seen[int(win[y, x])] = seen.get(int(win[y, x]), 0) + 1
        cells = {(y // 8, x // 8) for x, y in px}
        lost = {(y // 8, x // 8) for x, y in px if win[y, x] != ink}
        out["lines"].append({"ink": ink, "pixels": len(px), "colours": seen,
                             "cells": len(cells), "cells_lost": len(lost)})
    k = clocks("clash")
    _d, own, _od = check("clash", k, ["line0", "line1", "line2"], "lines_end")
    return out


# --- 11.3 ------------------------------------------------------------------------------
def plot():
    _p, _b, v, a = base_checks("plot")
    lit = bits_of(v, G.MEMPTR_BITMAP)
    want = {(x, G.SINE[x]) for x in range(320)} | {(x, G.AXIS_Y) for x in range(320)}
    assert lit == want
    k = clocks("plot")
    dur, own, odur = check("plot", k, ["curve"], "curve_end", ["plot"])
    t0, t1 = k["curve"][0], k["curve_end"][0]
    lab = C.labels("plot")
    return {"wrong": 0, "pixels": len(lit), "plots": len(dur["plot"]),
            "cycles": t1 - t0, "own": own["curve_end"][0] - own["curve"][0],
            "frames": round((t1 - t0) / M.FRAME_PAL, 3),
            "plot": stats(dur["plot"]), "plot_own": stats(odur["plot"]),
            "plot_bytes": lab["ylo"] - lab["plot"],
            "start": where(t0), "end": where(t1)}


def broken():
    _p, _b, v, a = base_checks("broken")
    lit = bits_of(v, G.MEMPTR_BITMAP)
    def lands(x, y):
        k = 40 * y + x // 8                         # the byte broken.asm writes
        bx, by = byte_xy(k)
        return bx + x % 8, by
    pts = [(x, G.SINE[x]) for x in range(320)] + [(x, G.AXIS_Y) for x in range(320)]
    assert lit == {lands(x, y) for x, y in pts}
    right = {(x, G.SINE[x]) for x in range(320)} | {(x, G.AXIS_Y) for x in range(320)}
    axis = {lands(x, G.AXIS_Y) for x in range(320)}
    axis_cells = sorted({(y // 8, x // 8) for x, y in axis})
    return {"wrong": 0, "pixels": len(lit), "in_place": len(lit & right),
            "axis_cells": [axis_cells[0], axis_cells[-1], len(axis_cells)],
            "example": {"x": 160, "y": 50, "lands": lands(160, 50)}}


# --- 11.4 ------------------------------------------------------------------------------
def lines():
    _p, _b, v, a = base_checks("lines")
    lit = bits_of(v, G.MEMPTR_BITMAP)
    cx, cy = G.CENTRE
    each = [G.line_pixels(cx, cy, x, y) for x, y in G.FAN]
    assert lit == set().union(*map(set, each))
    k = clocks("lines")
    names = [f"fan{i}" for i in range(len(G.FAN))]
    dur, own, odur = check("lines", k, names, "fan_end", ["line"])
    rows = []
    for i, (x, y) in enumerate(G.FAN):
        rows.append({"to": [x, y], "pixels": len(each[i]), "cycles": dur["line"][i],
                     "own": odur["line"][i],
                     "per_pixel": round(odur["line"][i] / len(each[i]), 2)})
    t0, t1 = k["fan0"][0], k["fan_end"][0]
    pix = sum(len(e) for e in each)
    own_line = sum(odur["line"])
    return {"wrong": 0, "lines": rows, "pixels": pix, "cycles": t1 - t0,
            "frames": round((t1 - t0) / M.FRAME_PAL, 3),
            "own_per_pixel": round(own_line / pix, 2),
            "lines_per_frame": round(len(G.FAN) * M.FRAME_PAL / (t1 - t0), 2)}


# --- 11.5 ------------------------------------------------------------------------------
def shapes():
    _p, _b, v, a = base_checks("shapes")
    lit = bits_of(v, G.MEMPTR_BITMAP)
    x0, y0, x1, y1 = G.FBOX
    parts = {"box": G.box_pixels(*G.BOX),
             "fbox": {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)},
             "circ": G.circle_pixels(*G.CIRC), "disk": G.disc_pixels(*G.DISC)}
    assert lit == set().union(*parts.values())
    k = clocks("shapes")
    order = ["box", "fbox", "circ", "disk", "shapes_end"]
    _d, own, odur = check("shapes", k, order[:-1], "shapes_end", ["span", "plot"])
    out = {"wrong": 0, "shapes": {}}
    for a_, b_ in zip(order, order[1:]):
        c = k[b_][0] - k[a_][0]
        o = own[b_][0] - own[a_][0]
        out["shapes"][a_] = {"pixels": len(parts[a_]), "cycles": c, "own": o,
                             "per_pixel": round(o / len(parts[a_]), 2)}
    out["span"] = stats(odur["span"])
    out["midpoint_steps"] = {"circ": len(G.midpoint(G.CIRC[2])),
                             "disk": len(G.midpoint(G.DISC[2]))}
    out["fbox_lines"] = y1 - y0 + 1
    return out


# --- 11.6 ------------------------------------------------------------------------------
def clear():
    base_checks("clear")
    ram = memory("clear")[0]
    assert not any(ram[G.BITMAP:G.BITMAP + 8192])
    k = clocks("clear")
    _d, own, _od = check("clear", k, ["c1", "c1_end", "c2"], "c2_end")
    lab = C.labels("clear")
    return {"clear1": k["c1_end"][0] - k["c1"][0], "clear": k["c2_end"][0] - k["c2"][0],
            "clear1_own": own["c1_end"][0] - own["c1"][0],
            "clear_own": own["c2_end"][0] - own["c2"][0],
            "clear1_bytes": 0x0801 + os.path.getsize(os.path.join(HERE, "clear.prg")) - 2
            - lab["clear1"],
            "clear_bytes": lab["clear1"] - lab["clear"], "bytes": 8192}


def swap():
    photo, bank, v, a = base_checks("swap")
    ram, col, vic, cia = memory("swap")
    k = clocks("swap")
    n = G.STAR_PICTURES
    assert len(k["picture"]) == n and len(k["drawn"]) == n and len(k["swap"]) == n
    pics = []
    for i in range(n):
        t0, t1, t2 = k["picture"][i], k["drawn"][i], k["swap"][i]
        f, line, cyc = where(t2)
        pics.append({"draw": t1 - t0, "wait": t2 - t1, "swap_line": line, "swap_cycle": cyc,
                     "frames": round((t2 - t0) / M.FRAME_PAL, 3)})
        assert line >= G.SWAP_LINE and t1 < t2
    shown = bits_of(v, vic[0x18])
    want = set()
    for x0, y0, x1, y1 in G.star_lines(n - 1):
        want |= set(G.line_pixels(x0, y0, x1, y1))
    assert shown == want
    other = V.view(ram, 1 - bank)
    hidden = bits_of(other, vic[0x18])
    prev = set()
    for x0, y0, x1, y1 in G.star_lines(n - 2):
        prev |= set(G.line_pixels(x0, y0, x1, y1))
    assert hidden == prev
    _d, _own, _od = check("swap", k, ["picture", "drawn", "swap"], "done")
    swaps = [k["swap"][i + 1] - k["swap"][i] for i in range(n - 1)]
    return {"wrong": 0, "bank": bank, "pictures": pics,
            "frames_between_swaps": sorted({round(s / M.FRAME_PAL, 3) for s in swaps}),
            "swap_lines": sorted({p["swap_line"] for p in pics}),
            "shown_pixels": len(shown), "hidden_pixels": len(hidden)}


# --- 11.7 ------------------------------------------------------------------------------
def text():
    _p, _b, v, a = base_checks("text")
    ram = memory("text")[0]
    chargen = V.rom("chargen")
    cells, right = 0, 0
    for row, col, s in G.TEXT_LINES:
        for i, ch in enumerate(s):
            code = G8_scr(ch)
            addr = G.BITMAP + 320 * row + 8 * (col + i)
            right += int(ram[addr:addr + 8] == chargen[8 * code:8 * code + 8])
            cells += 1
    assert right == cells
    k = clocks("text")
    names = [f"tline{i}" for i in range(len(G.TEXT_LINES))]
    dur, own, odur = check("text", k, names, "text_end", ["btext"])
    per = [round(odur["btext"][i] / len(s), 2) for i, (_r, _c, s) in enumerate(G.TEXT_LINES)]
    return {"wrong": 0, "cells": cells, "lines": [
        {"chars": len(s), "cycles": dur["btext"][i], "own": odur["btext"][i]}
        for i, (_r, _c, s) in enumerate(G.TEXT_LINES)], "own_per_char": per}


def G8_scr(ch):
    """a character as the screen code !scr gives it, set 1"""
    if "a" <= ch <= "z":
        return ord(ch) - ord("a") + 1
    if ch == "@":
        return 0
    return ord(ch) & 0x3F


def main():
    out = {"versions": versions(), "order": order(), "rom": rom(), "colours": colours(),
           "clash": clash(), "plot": plot(), "broken": broken(), "lines": lines(),
           "shapes": shapes(), "clear": clear(), "swap": swap(), "text": text()}
    json.dump(out, open(os.path.join(HERE, "meas11.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions",)})[:4000])


if __name__ == "__main__":
    main()
