#!/usr/bin/env python3
"""meas19.py -- the measurements of chapter 19, "The raster interrupt: one
line, one handler".

    python3 meas19.py            (after cap19.py)

Writes meas19.json. The part "versions" changes from computer to computer,
the rest must not. Every photograph is drawn by tools/vicmem.py from the
RAM, Color RAM and registers the monitor saved at `done`, and then brought
up to the frame photographed with the stores the monitor saw after it: to
$D020, the border, and to $D021, the window's background (chapter 4's rule:
a store in cycle c shows from pixel 8c + 1 of the whole frame, for both
registers). The cycles of the interrupts come from the clocks of the
monitor's stops: the first instruction of the handler, the KERNAL's way in
and out, the stores.
"""
import json
import os
import subprocess
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch04"))
sys.path.insert(0, HERE)
import gen19 as G                # noqa: E402
import cap19 as C                # noqa: E402
import meas as M                 # noqa: E402
import vicmem as V               # noqa: E402
import meas04 as M04             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC = {"pal": M.CYCLES_PER_LINE_PAL, "ntsc": M.CYCLES_PER_LINE_NTSC}
LINES = {"pal": M.LINES_PAL, "ntsc": M.LINES_NTSC}
FRAME = {s: CYC[s] * LINES[s] for s in CYC}
CLOCK = {"pal": M.CLOCK_PAL, "ntsc": M.CLOCK_NTSC}
FIRST = {("pal", "normal"): M.FIRST_LINE_PAL, ("ntsc", "normal"): M.FIRST_LINE_NTSC,
         ("pal", "debug"): M.DEBUG_FIRST_LINE_PAL, ("ntsc", "debug"): M.DEBUG_FIRST_LINE_NTSC}
SEQUENCE = 7                     # the processor's own steps into a handler (6510 table)
RTI = 6                          # and the way back out
BORDER, BACKGROUND = 0xD020, 0xD021


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def std(job):
    return C.JOBS[job][4]


def where(job, clock):
    """a clock -> (frame, line, cycle), the monitor's way: line and cycle from 0"""
    f, p = divmod(clock, FRAME[std(job)])
    return f, p // CYC[std(job)], p % CYC[std(job)]


def labels(job):
    return C.labels(C.JOBS[job][0])


def hits(job):
    """every stop after `start`: (kind, address, clock, pc, A)"""
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = []
    for kind, a, line, cycle, pc, acc, clk in M04.HIT.findall(log):
        clk = int(clk)
        assert clk % FRAME[std(job)] == int(line) * CYC[std(job)] + int(cycle)
        out.append((kind, int(a, 16), clk, int(pc, 16), int(acc, 16)))
    start = labels(job)["start"]
    first = [n for n, h in enumerate(out) if h[0] == "exec" and h[1] == start]
    assert len(first) == 1, job
    return out[first[0]:]


def execs(job, at):
    """the clocks of every stop at an address (or a label)"""
    a = labels(job)[at] if isinstance(at, str) else at
    return [clk for kind, x, clk, _pc, _acc in hits(job) if kind == "exec" and x == a]


def stores(job, lo, hi=None):
    """(clock, address, value) of the program's stores into lo..hi. The
    monitor prints A: right for STA; an INC adds 1 to what was there"""
    hi = lo if hi is None else hi
    ram = memory(job)[0]
    vic = memory(job)[2]
    last = {}
    out = []
    for kind, a, clk, pc, acc in hits(job):
        if kind != "store" or not lo <= a <= hi:
            continue
        op = ram[pc]
        assert op in (0x8D, 0x85, 0x99, 0x9D, 0xEE, 0xE6), (job, hex(pc), hex(op))
        if op in (0xEE, 0xE6):                      # INC: the old value + 1
            old = last.get(a, vic[a - 0xD000] if 0xD000 <= a < 0xD040 else ram[a])
            acc = (old + 1) & 0xFF
        last[a] = acc
        out.append((clk, a, acc))
    return out


def places(job, clocks):
    """{line: Counter of cycles}"""
    out = {}
    for clk in clocks:
        _f, line, cycle = where(job, clk)
        out.setdefault(line, Counter())[cycle] += 1
    return out


def cycles_at(job, clocks, line):
    return sorted(places(job, clocks)[line])


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytearray(ram), [b & 15 for b in col[2:]], bytearray(vic[2:]), cia[2:]


def zp16(ram, addr):
    return ram[addr] + 256 * ram[addr + 1]


def frame_of(job):
    """the frame a photograph shows, counted from 0: the last one VICE drew"""
    return C.JOBS[job][1] - 1


def vic_at(job, clock):
    """the VIC-II's registers at a clock: as saved at `done`, then every
    store the monitor saw to the sprites' positions, up to that clock"""
    vic = memory(job)[2]
    done = execs(job, "done_vic")[0]
    for clk, a, v in stores(job, 0xD000, 0xD010):
        if done < clk < clock:
            vic[a - 0xD000] = v
    return vic


def model(job):
    """the photograph from the memory at `done` and the stores after it"""
    s, borders = std(job), C.JOBS[job][5]
    ram, col, _vic, cia = memory(job)
    first_line = (frame_of(job) * LINES[s] + FIRST[s, borders]) * CYC[s]
    vic = vic_at(job, first_line)
    v = V.view(bytes(ram), V.bank_of(cia[0]))
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    w, h, x0, y0 = M.GEOMETRY[s, borders]
    if borders == "normal":
        base = V.photo(win, vic[0x20] & 15, V.sprites_of(v, vic), fg, s)
        sprite = base != V.photo(win, vic[0x20] & 15, (), fg, s)
    else:                                         # no sprites in the debug jobs
        base = np.full((h, w), vic[0x20] & 15, np.uint8)
        base[y0:y0 + 200, x0:x0 + 320] = win
        sprite = np.zeros((h, w), bool)
    inside = np.zeros((h, w), bool)
    inside[y0:y0 + 200, x0:x0 + 320] = True
    back = np.zeros((h, w), bool)
    back[y0:y0 + 200, x0:x0 + 320] = ~fg
    back &= ~sprite
    # every pixel of the photograph, as a pixel of the whole run: 8 a cycle
    dx = M.GEOMETRY[s, "debug"][2] - x0
    rows = np.arange(h)[:, None]
    cols = np.arange(w)[None, :]
    pix = (frame_of(job) * LINES[s] + rows + FIRST[s, borders]) * 8 * CYC[s] + cols + dx
    out = base.copy()
    for reg, where_ in ((BORDER, ~inside), (BACKGROUND, back)):
        st = stores(job, reg)
        if not st:
            continue
        at = np.array([8 * clk + 1 for clk, _a, _v in st])
        val = np.array([v & 15 for _c, _a, v in st], np.uint8)
        k = np.searchsorted(at, pix, side="right") - 1
        first = vic[reg - 0xD000] & 15             # as saved at done
        colour = np.where(k >= 0, val[np.maximum(k, 0)], first)
        out[where_] = colour[where_]
    return out


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def checked(job):
    a, m = shot(job), model(job)
    wrong = V.wrong(m, a)
    assert wrong == 0, (job, wrong)
    return a


def spans(job, a, b):
    """the cycles from each stop at a to the next stop at b, as a Counter"""
    xa, xb = execs(job, a), execs(job, b)
    out = Counter()
    for clk in xa:
        nxt = [c for c in xb if c > clk]
        if nxt:
            out[nxt[0] - clk] += 1
    return out


def one(counter):
    """the only value of a Counter"""
    assert len(counter) == 1, counter
    return next(iter(counter))


def screen_number(ram, row, col, n=5):
    """the digits dec16 printed at a row and a column (spaces in front)"""
    cells = ram[0x0400 + 40 * row + col:0x0400 + 40 * row + col + n]
    return int(bytes(c for c in cells).decode("ascii").strip())


def waited():
    """19.1: the bar waited for, the bar by interrupt, and the work in between"""
    out = {}
    for job in ("wait", "called"):
        ram = memory(job)[0]
        count = zp16(ram, G.ZP_ADDR["count"])
        assert screen_number(ram, *G.COUNT_AT) == count
        bar = stores(job, BORDER)[1:]                 # after the scene's own
        out[job] = {"units": count,
                    "on": cycles_at(job, [c for c, _a, v in bar if v == G.WHITE], G.BAR[0]),
                    "off": cycles_at(job, [c for c, _a, v in bar if v == G.GREY], G.BAR[1])}
    loop = execs("wait", "loop")
    assert len(loop) == G.WORK_FRAMES == out["wait"]["units"]     # a unit a frame
    # called: the work runs from the CLI after the setup's store to $D019 to
    # the end of the handler that counted the last frame (its RTI + 6)
    job = "called"
    acks = [c for c, _a, _v in stores(job, 0xD019)]
    door, back = execs(job, C.KERNAL_IN), execs(job, C.KERNAL_RTI)
    assert len(door) == len(back) == len(acks) - 1
    first = acks[0] + 2                            # the CLI after it
    runs = [(d - SEQUENCE, b + RTI) for d, b in zip(door, back)]
    last = runs[2 * G.WORK_FRAMES - 1][1]
    assert runs[2 * G.WORK_FRAMES - 1][0] > first and runs[0][0] > first
    span = last - first
    units = out[job]["units"]
    rate = units * FRAME["pal"] / span
    costs = Counter(b - a for a, b in runs)
    by_line = {}
    for a, b in runs:
        by_line.setdefault(where(job, a + SEQUENCE)[1], Counter())[b - a] += 1
    out["span"] = span
    out["frames"] = round(span / FRAME["pal"], 2)
    out["per_frame"] = round(rate)
    out["unit_cycles"] = G.UNIT_CYCLES
    out["work"] = round(rate * G.UNIT_CYCLES)
    out["share"] = round(100 * units * G.UNIT_CYCLES / span)
    out["rest"] = FRAME["pal"] - out["work"]
    out["handler"] = {str(k): sorted(v) for k, v in sorted(by_line.items())}
    out["costs"] = sorted(costs)
    out["times"] = round(rate)
    return out


def hooks():
    """19.3: the KERNAL's way and the processor's own, on the same split"""
    k, h = "kernal", "hardware"
    line = G.SPLIT
    kin, kirq = execs(k, C.KERNAL_IN), execs(k, "irq")
    out = {"kernal": {"in": cycles_at(k, kin, line),
                      "first": cycles_at(k, kirq, line),
                      "door": one(spans(k, C.KERNAL_IN, "irq")),
                      "body": one(spans(k, "irq", "out")),
                      "jump": one(spans(k, "out", C.KERNAL_OUT)),
                      "restore": one(spans(k, C.KERNAL_OUT, C.KERNAL_RTI)),
                      "store": cycles_at(k, [c for c, _a, _v in stores(k, BACKGROUND)[1:]], line)},
           "hardware": {"first": cycles_at(h, execs(h, "irq"), line),
                        "body": one(spans(h, "irq", "out")),
                        "restore": one(spans(h, "out", "back")),
                        "store": cycles_at(h, [c for c, _a, _v in stores(h, BACKGROUND)[1:]], line)}}
    K, H = out["kernal"], out["hardware"]
    K["total"] = SEQUENCE + K["door"] + K["body"] + K["jump"] + K["restore"] + RTI
    H["total"] = SEQUENCE + H["body"] + H["restore"] + RTI
    out["more"] = K["total"] - H["total"]
    out["later"] = K["first"][0] - H["first"][0]
    assert out["later"] == K["door"]
    for p in (K, H):
        p["pixels"] = [8 * c + 1 - (M.GEOMETRY["pal", "debug"][2] - M.WINDOW_X0) for c in p["store"]]
    out["frames"] = len(execs(h, "irq"))
    return out


def chain():
    """19.4: eight lines, one handler"""
    job = "chain"
    irq = places(job, execs(job, "irq"))
    st = places(job, [c for c, _a, _v in stores(job, BACKGROUND)[1:]])
    lines = [line for line, _c in G.CHAIN]
    assert sorted(irq) == sorted(lines) == sorted(st)
    firsts = {tuple(sorted(irq[line])) for line in lines}
    stored = {tuple(sorted(st[line])) for line in lines}
    assert len(firsts) == len(stored) == 1
    body = spans(job, "irq", "out")
    rest = one(spans(job, "out", "back"))
    cost = sorted(SEQUENCE + b + rest + RTI for b in body)
    xi, xo = execs(job, "irq"), execs(job, "out")
    frame = [sum(SEQUENCE + [o for o in xo if o > i][0] - i + rest + RTI for i in xi[n:n + 8])
             for n in range(0, len(xi) - 8, 8)]
    return {"lines": lines, "first": list(firsts.pop()), "store": list(stored.pop()),
            "body": sorted(body), "cost": cost, "frame": one(Counter(frame)),
            "photo_frames": sum(irq[lines[0]].values())}


def ninth():
    """19.5: lines 0 and 280; on NTSC, line 280 is not there"""
    job = "ninth"
    at = places(job, execs(job, "irq"))
    (l0, _c0), (l1, _c1) = G.NINTH
    a, b = sorted(at[l0]), sorted(at[l1])
    assert [x - 1 for x in a] == b                 # the same places, one cycle on
    n = places("ninth_ntsc", execs("ninth_ntsc", "irq"))
    st = places(job, [c for c, _a, _v in stores(job, BORDER)][1:])
    return {"line0": a, "line280": b, "later": a[0] - b[0], "store0": sorted(st[l0]),
            "store280": sorted(st[l1]),
            "frames": sum(at[l0].values()), "ntsc": {str(k): sum(v.values()) for k, v in n.items()},
            "ntsc_lines": LINES["ntsc"]}


def skeleton():
    """19.6: one interrupt, the music first, then the work"""
    out = {}
    for job in ("skeleton", "skeleton_ntsc"):
        s = std(job)
        irq, music, work, back = (execs(job, x) for x in ("irq", "music", "work", "back"))
        notes = [c for c, a, v in stores(job, 0xD404) if v == 0x21]
        gaps = Counter(round((b - a) / FRAME[s]) for a, b in zip(notes, notes[1:]))
        sid = stores(job, 0xD400, 0xD404)
        note_frames = {where(job, c)[0] for c in notes}
        plain = [c for c in work if where(job, c)[0] not in note_frames]
        sung = [c for c in work if where(job, c)[0] in note_frames]
        cost = Counter()
        for c in irq:
            nxt = [b for b in back if b > c]
            if nxt:
                cost[SEQUENCE + nxt[0] - c + RTI] += 1
        x = [v for c, a, v in stores(job, 0xD000)][1:]
        grey = [c for c, a, v in stores(job, BORDER) if v == G.GREY][1:]
        light = [c for c, a, v in stores(job, BORDER) if v == G.WORK_BAND]
        white = [c for c, a, v in stores(job, BORDER) if v == G.MUSIC_BAND]
        lasting = Counter()
        for w in work:
            lasting[[g for g in grey if g > w][0] - w] += 1
        out[s] = {"music": {str(k): sorted(v) for k, v in places(job, music).items()},
                  "first": {str(k): sorted(v) for k, v in places(job, irq).items()},
                  "work_plain": {str(k): sorted(v) for k, v in places(job, plain).items()},
                  "work_note": {str(k): sorted(v) for k, v in places(job, sung).items()},
                  "sid": {str(k): sorted(v) for k, v in
                          places(job, [c for c, a, v in sid if where(job, c)[0] in note_frames]).items()},
                  "every": one(gaps), "cost": sorted(cost), "steps": sorted(set(
                      b - a for a, b in zip(x, x[1:]) if b > a)),
                  "work_cycles": sorted(lasting),
                  "white": {str(k): sorted(v) for k, v in places(job, white).items()},
                  "light": {str(k): sorted(v) for k, v in places(job, light).items()},
                  "grey": {str(k): sorted(v) for k, v in places(job, grey).items()},
                  "hz": round(CLOCK[s] / FRAME[s], 2),
                  "notes_per_second": round(CLOCK[s] / FRAME[s] / one(gaps), 2),
                  "crossing": round((G.X_END - G.X_START + 1) / (CLOCK[s] / FRAME[s]), 2)}
    out["sharper"] = round(100 * (CLOCK["ntsc"] / CLOCK["pal"] - 1), 1)
    out["faster"] = round(100 * (out["ntsc"]["hz"] / out["pal"]["hz"] - 1))
    return out


def noack():
    """Where it breaks: the handler again and again, the main program never"""
    job = "noack"
    lab = labels(job)
    count = [c for c, a, v in stores(job, G.ZP_ADDR["count"])]
    border = [c for c, a, v in stores(job, BORDER) if c > execs(job, "done")[0]]
    first = border[0]
    gaps = Counter(b - a for a, b in zip(border, border[1:]))
    _f, line, cycle = where(job, first)
    assert all(c < first for c in count)
    return {"units": len(count), "first": [line, cycle], "after": sum(c > first for c in count),
            "gap": min(gaps), "gaps": {str(k): v for k, v in sorted(gaps.items())},
            "stores": len(border), "handler": lab["irq"]}


def main():
    for job in C.JOBS:
        checked(job)
    out = {"versions": versions(), "photos": len(C.JOBS), "sequence": SEQUENCE, "rti": RTI,
           "waited": waited(), "hooks": hooks(), "chain": chain(), "ninth": ninth(),
           "skeleton": skeleton(), "noack": noack()}
    json.dump(out, open(os.path.join(HERE, "meas19.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "versions"}, indent=None)[:3000])


if __name__ == "__main__":
    main()
