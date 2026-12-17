#!/usr/bin/env python3
"""meas14.py -- the measurements of chapter 14, "Sprite fundamentals: shape,
pointer, position, colour".

    python3 meas14.py            (after cap14.py)

Writes meas14.json. The part "versions" changes from computer to computer,
the rest must not. The models, each against VICE:

  * tools/vicmem.py draws, from the RAM, the registers and the bank that
    VICE's monitor saved, the photograph each program should give, sprites
    and all, PAL or NTSC; for the programs that go on moving after `done`
    the model takes the RAM saved at `done` and makes, in Python, the steps
    the monitor saw the program make before the photographed frame;
  * tools/sim6502.py runs parked.prg cycle by cycle, PAL, and must leave in
    memory the counts VICE left, and reach every traced label at the clock
    the monitor printed; run again without bad lines, the cycles it stood
    still while each count ran are what the sprites took.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch11"))
sys.path.insert(0, HERE)
import gen14 as G                # noqa: E402
import cap14 as C                # noqa: E402
import meas as M                 # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402
import meas11 as M11             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = M11.STOP
FRAME = {"pal": M.FRAME_PAL, "ntsc": M.FRAME_NTSC}
CYC = {"pal": 63, "ntsc": 65}


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def clocks(job):
    """{label: [clock, ...]} for the labels the job traced"""
    prog, _std, _f, _s, trace = C.JOBS[job]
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


def where(clock, std="pal"):
    """a clock -> (frame, line, cycle from 1)"""
    f, p = divmod(clock, FRAME[std])
    return f, p // CYC[std], p % CYC[std] + 1


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytearray(ram), [b & 15 for b in col[2:]], vic[2:], cia[2:]


def model_of(ram, col, vic, cia, std="pal", sprites=None):
    """the photograph vicmem draws from the memory and the registers"""
    v = V.view(bytes(ram), V.bank_of(cia[0]))
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    spr = V.sprites_of(v, vic) if sprites is None else sprites
    return V.photo(win, vic[0x20] & 15, spr, fg, std)


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def photographed_frame(job):
    """the frame a photograph shows, counted from 0: the last one VICE drew"""
    return C.JOBS[job][2] - 1


def shapes_in(ram):
    """the shapes as the programs hold them: the files, at $3000 and $3200"""
    sh = G.shapes()
    for b, data in sh.items():
        assert bytes(ram[64 * b:64 * b + 63]) == data, b
    return sh


def bits_of(data):
    return np.array([[bool(data[3 * y + x // 8] & (0x80 >> (x % 8))) for x in range(24)]
                     for y in range(21)])


LEVEL = None


def levels():
    """chapter 7's luminance levels of the 6569: 0-8, from ch07/meas07.json"""
    global LEVEL
    if LEVEL is None:
        m = json.load(open(os.path.join(HERE, "..", "ch07", "meas07.json")))
        grey = [c["vice_6569"] for c in m["luma"]]
        order = sorted(set(grey))
        LEVEL = [order.index(g) for g in grey]
    return LEVEL


# --- 14.1: the viewer ---------------------------------------------------------------------
def viewer():
    a = shot("viewer")
    ram, col, vic, cia = memory("viewer")
    assert V.wrong(model_of(ram, col, vic, cia), a) == 0
    sh = shapes_in(ram)
    data = sh[G.BALLOON]
    want = bits_of(data)
    x0, y0 = M.WINDOW_X0, M.WINDOW_Y0
    grid = np.zeros((21, 24), bool)
    for r in range(21):
        for c in range(24):
            cell = a[y0 + 8 * (G.GRID_ROW + r):y0 + 8 * (G.GRID_ROW + r) + 8,
                     x0 + 8 * (G.GRID_COL + c):x0 + 8 * (G.GRID_COL + c) + 8]
            grid[r, c] = bool((cell == 0).all())       # a reversed space: all ink
    sx, sy = x0 + G.VIEW_X - M.WINDOW_X, y0 + G.VIEW_Y + 1 - M.WINDOW_LINE
    sprite = a[sy:sy + 21, sx:sx + 24] == 0
    assert (grid == want).all() and (sprite == want).all()
    scr = bytes(ram[0x400:0x400 + 1000])
    hexes = []
    for r in range(21):
        at = 40 * (G.GRID_ROW + r) + G.HEX_COL
        txt = scr[at:at + 8]
        hexes.append(txt)
        expect = " ".join(f"{b:02x}" for b in data[3 * r:3 * r + 3])
        assert txt == bytes(ord(ch) - 96 if ch.isalpha() else ord(ch) for ch in expect), r
    return {"wrong": 0, "bits_agree": int((grid == want).sum()), "ones": int(want.sum()),
            "zeros": int((~want).sum()), "rows": 21, "bytes": len(data),
            "block": G.BALLOON, "address": 64 * G.BALLOON,
            "first_row": [int(b) for b in data[:3]], "row_8": [int(b) for b in data[24:27]],
            "sprite_xy": [G.VIEW_X, G.VIEW_Y]}


# --- 14.2, 14.3: eight pointers --------------------------------------------------------------
def digits3(v):
    return [0x30 + v // 100, 0x30 + v // 10 % 10, 0x30 + v % 10]


def blocks():
    out = {"photos": {}}
    ram0 = None
    for k, f in enumerate(C.BLOCKS_AT, start=1):
        job = f"blocks{k}"
        a = shot(job)
        ram, col, vic, cia = memory(job)
        if ram0 is None:
            ram0 = bytes(ram)
            shapes_in(ram)
            assert [ram[G.POINTERS + n] for n in range(8)] == [G.WHEEL + n for n in range(8)]
        k_ = clocks(job)
        frame = photographed_frame(job)
        top = frame * FRAME["pal"] + G.BLOCK_Y * 63
        steps = sum(1 for t in k_["step"] if t < top)
        pointers = [G.WHEEL + (n + steps) % 8 for n in range(8)]
        for n in range(8):
            ram[G.POINTERS + n] = pointers[n]
            at = 0x400 + 40 * G.BLOCK_ROW + G.BLOCK_COLS[n]
            ram[at:at + 3] = bytes(digits3(pointers[n]))
        assert V.wrong(model_of(ram, col, vic, cia), a) == 0, job
        gaps = {k2 - k1 for k1, k2 in zip(k_["step"], k_["step"][1:])}
        out["photos"][job] = {"frame": frame, "steps": steps, "pointers": pointers}
        out["step_gap"] = sorted(gaps)
        out["step_at"] = list(where(k_["step"][0]))
        out["stepped_at"] = list(where(k_["stepped"][0]))
    # the registers read back, saved at `done`
    _r, _c, vic, _cia = memory("blocks1")
    lv = levels()
    out["read_back"] = {"spena": vic[0x15], "msigx": vic[0x10],
                        "colours": [vic[0x27 + n] for n in range(8)],
                        "x": [vic[2 * n] for n in range(8)], "y": [vic[2 * n + 1] for n in range(8)]}
    assert out["read_back"]["colours"] == [0xF0 | c for c in G.BLOCK_COLOURS]
    out["levels"] = [lv[c] - lv[0] for c in G.BLOCK_COLOURS]
    out["level_of"] = lv
    return out


# --- 14.4: the window ----------------------------------------------------------------------
def overlap(a0, a1, b0, b1):
    return max(0, min(a1, b1) - max(a0, b0) + 1)


def visible(x, y):
    """pixels of a solid sprite at (X, Y) inside the window: columns X..X+23
    against 24..343, lines Y+1..Y+21 against 51..250"""
    return overlap(x, x + 23, 24, 343) * overlap(y + 1, y + 21, 51, 250)


def window():
    out = {}
    for job, std in (("window", "pal"), ("window_ntsc", "ntsc")):
        a = shot(job)
        ram, col, vic, cia = memory(job)
        assert V.wrong(model_of(ram, col, vic, cia, std), a) == 0, job
        _w, _h, x0, y0 = M.GEOMETRY[std, "normal"]
        win = a[y0:y0 + 200, x0:x0 + 320]
        counts = [int((win == c).sum()) for c in G.WINDOW_COLOURS]
        assert counts == [visible(x, y) for x, y in G.WINDOW], (job, counts)
        border = np.ones_like(a, bool)
        border[y0:y0 + 200, x0:x0 + 320] = False
        assert (a[border] == 12).all()           # nothing of a sprite in the border
        out[std] = {"shown": counts}
    out["places"] = [list(p) for p in G.WINDOW]
    # the zones, from the rule the photographs agree with
    xs = [x for x in range(504) if visible(x, 100)]
    xs_full = [x for x in range(504) if visible(x, 100) == 24 * 21]
    ys = [y for y in range(256) if visible(100, y)]
    ys_full = [y for y in range(256) if visible(100, y) == 24 * 21]
    out["x_partly"] = [xs[0], xs[-1]]
    out["x_whole"] = [xs_full[0], xs_full[-1]]
    out["y_partly"] = [ys[0], ys[-1]]
    out["y_whole"] = [ys_full[0], ys_full[-1]]
    return out


# --- 14.3, 14.4: parked sprites --------------------------------------------------------------
def counts_of(job):
    ram, _c, _v, _cia = memory(job)
    at = C.labels("parked")["counts"]
    return [ram[at + 2 * i] | ram[at + 2 * i + 1] << 8 for i in range(len(G.PARKED))]


def run_parked(badlines=True, start=None):
    lab = C.labels("parked")
    m = S.Machine(os.path.join(HERE, "parked.prg"))
    if not badlines:
        m.bad_line = lambda line, t: False
    m.ram[1] = 0x37
    m.pc, m.t = 0x810, start
    hits = {"phase": [], "count": [], "cloop": [], "done": []}
    want = {lab[k]: k for k in hits}
    while m.pc != lab["done"]:
        name = want.get(m.pc)
        if name:
            hits[name].append(m.t)
        m.step()
    hits["done"].append(m.t)
    return m, hits, lab


def parked():
    out = {}
    pal, ntsc = counts_of("parked"), counts_of("parked_ntsc")
    k = clocks("parked")
    m, hits, lab = run_parked(start=k["start"][0])
    at = lab["counts"]
    sim = [m.ram[at + 2 * i] | m.ram[at + 2 * i + 1] << 8 for i in range(len(G.PARKED))]
    assert sim == pal, (sim, pal)
    for name in ("phase", "count"):
        assert hits[name] == k[name], (name, hits[name][:3], k[name][:3])
    # without bad lines: what the sprites alone took while each count ran
    m2, hits2, _l = run_parked(badlines=False, start=k["start"][0])
    took = []
    for i in range(len(G.PARKED)):
        t0 = hits2["count"][i]
        t1 = hits2["phase"][i + 1] if i + 1 < len(G.PARKED) else hits2["done"][0]
        first = [t for t in hits2["cloop"] if t0 < t < t1][0]
        last = [t for t in hits2["cloop"] if t0 < t < t1][-1]
        took.append(sum(v for line, v in m2.waited.items()
                        if first // 63 <= line <= last // 63))
    out["heights"] = ["off" if y is None else y for y in G.PARKED]
    out["pal"] = pal
    out["ntsc"] = ntsc
    out["pal_less"] = [pal[0] - c for c in pal]
    out["ntsc_less"] = [ntsc[0] - c for c in ntsc]
    out["took"] = took
    out["sim_agrees"] = True
    out["count_at"] = [list(where(t)) for t in k["count"]]
    return out


# --- 14.5: sixteen objects -----------------------------------------------------------------
def sixteen():
    a = shot("sixteen")
    ram, col, vic, cia = memory("sixteen")
    sh = shapes_in(ram)
    lab = C.labels("sixteen")
    cola = list(ram[lab["cola"]:lab["cola"] + 8])
    colb = list(ram[lab["colb"]:lab["colb"] + 8])
    assert cola == G.COLOURS_A and colb == G.COLOURS_B
    spr = [(bits_of(sh[G.BALLOON]), x, G.ROW_A, cola[n], 0, 0, 0)
           for n, x in enumerate(G.SIXTEEN_X)]
    spr += [(bits_of(sh[G.WHEEL + n]), x, G.ROW_B, colb[n], 0, 0, 0)
            for n, x in enumerate(G.SIXTEEN_X)]
    # sixteen entries: the order is the priority, and no two of them meet
    assert V.wrong(model_of(ram, col, vic, cia, sprites=spr), a) == 0
    k = clocks("sixteen")
    rowb = [where(t) for t in k["rowb"]]
    ends = [where(t) for t in k["rowb_end"]]
    rowa = [where(t) for t in k["rowa"]]
    assert {r[1] for r in rowb} <= {G.SWITCH_LINE}
    return {"wrong": 0, "rowb_line": sorted({r[1] for r in rowb}),
            "rowb_cycles": sorted({r[2] for r in rowb}),
            "end_lines": sorted({e[1] for e in ends}),
            "end_cycles": sorted({e[2] for e in ends}),
            "rowa_lines": sorted({r[1] for r in rowa}),
            "frames": len(rowb), "last_line_a": G.ROW_A + 21, "first_line_b": G.ROW_B + 1}


# --- 14.6: bank 3 ---------------------------------------------------------------------------
def where_():
    a = shot("where")
    ram, col, vic, cia = memory("where")
    assert V.bank_of(cia[0]) == 3
    assert V.wrong(model_of(ram, col, vic, cia), a) == 0
    sh = G.shapes()
    for addr, _l, _w in G.WHERE[:4]:
        assert bytes(ram[addr:addr + 63]) == sh[G.BALLOON], hex(addr)
    last = bytes(ram[0xC3C0:0xC400])
    return {"wrong": 0, "pointers": list(ram[0xC3F8:0xC3FD]),
            "screen_block": [int(b) for b in last], "font_copied":
            bytes(ram[G.VFONT:G.VFONT + 2048]) == V.rom("chargen")[:2048]}


# --- 14.4 and Where it breaks -------------------------------------------------------------
def dec16(v):
    s = f"{v:5d}"
    return [0x20 if ch == " " else ord(ch) for ch in s]


def mover(prog):
    out = {}
    for k, f in enumerate(C.MOVE_AT, start=1):
        job = f"{prog}{k}"
        a = shot(job)
        ram, col, vic, cia = memory(job)
        k_ = clocks(job)
        frame = photographed_frame(job)
        top = frame * FRAME["pal"] + G.MOVE_Y * 63
        steps = sum(1 for t in k_["step"] if t < top)
        x = G.MOVE_START
        for _s in range(steps):
            x += G.MOVE_STEP
            if x >= G.MOVE_END:
                x = 0
        chip = x if prog == "move" else x & 255
        vic = bytearray(vic)
        vic[0] = chip & 255
        vic[0x10] = (vic[0x10] & 0xFE) | (chip >> 8)
        for row, v in ((2, x), (3, chip)):
            at = 0x400 + 40 * row + 19
            ram[at:at + 5] = bytes(dec16(v))
        assert V.wrong(model_of(ram, col, vic, cia), a) == 0, job
        shown = int((a[M.WINDOW_Y0:M.WINDOW_Y0 + 200, M.WINDOW_X0:M.WINDOW_X0 + 320]
                     == G.MOVE_COLOUR).sum())
        out[job] = {"frame": frame, "steps": steps, "x": x, "chip": chip, "shown": shown}
    return out


def main():
    m = {"versions": versions(), "viewer": viewer(), "blocks": blocks(), "window": window(),
         "parked": parked(), "sixteen": sixteen(), "where": where_(),
         "move": mover("move"), "broken": mover("broken")}
    with open(os.path.join(HERE, "meas14.json"), "w") as f:
        json.dump(m, f, indent=1)
    print(json.dumps({k: v for k, v in m.items() if k != "versions"}, indent=None)[:3000])


if __name__ == "__main__":
    main()
