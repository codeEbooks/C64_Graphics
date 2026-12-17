#!/usr/bin/env python3
"""meas22.py -- the measurements of chapter 22, "A stable raster: jitter,
the double interrupt, and the timer".

    python3 meas22.py            (after cap22.py)

Every program draws one dash a raster event: the background black from one
store to $D021 to the next. The monitor printed the clock of every handler's
first instruction, of `irq2`, `slide` (with A: the timer's reading, the
cycles late) and `fixed`, and of every store to $D021 and $DC0E. Those
clocks are the measurement.

model22.py, sim6502 with the raster interrupt and CIA 1's timer A, runs
every program from `start`, from the state the monitor printed there, to
the end of the photograph's frame. It must print the same stops at the same
clocks, every one, and paint the same photograph, every pixel. Then the
model with one of its three rules moved, to show that it would not.

Writes meas22.json. The part "versions" changes from computer to computer,
the rest must not.
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch04"))
sys.path.insert(0, HERE)
import cap22 as C                # noqa: E402
import gen22 as G                # noqa: E402
import model22 as MD             # noqa: E402
import sim6502 as S              # noqa: E402
import meas as M                 # noqa: E402
import vicmem as V               # noqa: E402
import meas04 as M04             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STD = {"pal": S.PAL, "ntsc": S.NTSC, "ntscold": S.NTSC_OLD}
# the debug photograph: width, height, the window's first column and row, and
# the line of row 0 (chapter 3; the 6567R56A's measured here, the same rows)
DEBUG = {"pal": (504, 312, 136, 51, 0), "ntsc": (520, 263, 136, 31, 20),
         "ntscold": (512, 262, 136, 31, 20)}
REGS = re.compile(r"- A:([0-9A-F]{2}) X:([0-9A-F]{2}) Y:([0-9A-F]{2}) SP:([0-9a-f]{2}) "
                  r"([.A-Z-]{8})")
WATCHED = (0xD021, 0xDC0E)
SPRITE_COLOUR = 12               # gen22: grey, block 13 solid


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True,
                          text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def standard(job):
    return C.JOBS[job][2]


def std(job):
    return STD[standard(job)]


def frame_len(job):
    return std(job)["lines"] * std(job)["cycles"]


def labels(job):
    return C.labels(C.JOBS[job][0])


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
    """A, X, Y, SP and I as the monitor printed them at `start`"""
    start = labels(job)["start"]
    text = log(job)
    i = text.index(f".C:{start:04x}")
    a, x, y, sp, fl = REGS.search(text, i).groups()
    return int(a, 16), int(x, 16), int(y, 16), int(sp, 16), int(fl[5] == "I")


def frame_of(job):
    """the frame a photograph shows, counted from 0: the last one VICE drew"""
    return C.JOBS[job][1] - 1


def model(job, until=None, **kw):
    lab = labels(job)
    h = hits(job)
    a, x, y, sp, i = start_regs(job)
    m = MD.Machine22(os.path.join(HERE, C.JOBS[job][0] + ".prg"), std(job), **kw)
    m.watch = {lab[b] for b in C.BREAKS if b in lab} | {lab["hold"]}
    m.start(lab["start"], h[0][2], a, x, y, sp, i)
    first_line = DEBUG[standard(job)][4]
    end = until or ((frame_of(job) + 1) * frame_len(job) + first_line * std(job)["cycles"])
    m.until(end)
    return m


def compare(job, m):
    """the monitor's stops and the model's, one by one: how many differ"""
    h = hits(job)
    lab = labels(job)
    slide = lab.get("slide")             # A matters only there: the timer's reading
    keep = set(lab[b] for b in C.BREAKS if b in lab)
    mine = [(k, a, c, v if a == slide else None) for k, a, c, v in m.log
            if (k == "exec" and a in keep) or (k == "store" and a in WATCHED)]
    theirs = [(k, a, c, v if a == slide else None) for k, a, c, v in h]
    mine = [x for x in mine if x[2] <= theirs[-1][2]]
    n = max(len(mine), len(theirs))
    bad = sum(1 for j in range(n)
              if j >= len(mine) or j >= len(theirs) or mine[j] != theirs[j])
    return len(theirs), bad


# --------------------------------------------------------------------------- the photographs

def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def paint(job, stores):
    """the debug photograph from the stores to $D021: (clock, value). The
    border is light grey, the background starts white, the screen is empty; a store in
    cycle c shows from pixel 8c + 1 (chapter 4). Sprites: grey, solid, at
    gen22's place, in front of the background"""
    w, h, x0, y0, line0 = DEBUG[standard(job)]
    cyc = std(job)["cycles"]
    out = np.full((h, w), G.BORDER_COLOUR, np.uint8)
    rows = np.arange(h)[:, None]
    cols = np.arange(w)[None, :]
    pix = (frame_of(job) * std(job)["lines"] + rows + line0) * 8 * cyc + cols
    at = np.array([8 * clk + 1 for clk, _v in stores])
    val = np.array([v & 15 for _c, v in stores], np.uint8)
    k = np.searchsorted(at, pix, side="right") - 1
    colour = np.where(k >= 0, val[np.maximum(k, 0)], 1)
    inside = np.zeros((h, w), bool)
    inside[y0:y0 + 200, x0:x0 + 320] = True
    out[inside] = colour[inside]
    if G.PROGRAMS[C.JOBS[job][0]][3]:
        top = G.SPRITE_Y + 1 - M.WINDOW_LINE + y0
        left = G.SPRITE_X - M.WINDOW_X + x0
        out[top:top + 21, left:left + 24] = SPRITE_COLOUR
    return out


def photo_check(job, m):
    stores = [(c, v) for k, a, c, v in m.log if k == "store" and a == 0xD021]
    return V.wrong(paint(job, stores), shot(job))


# --------------------------------------------------------------------------- what the stops say

def where(job, clock):
    """(line, cycle): the monitor's line, and its cycle counted from 0"""
    p = clock % frame_len(job)
    return p // std(job)["cycles"], p % std(job)["cycles"]


def events(job):
    """one record per raster event: the line of the handler's first
    instruction and its first cycle counted from 1, irq2's, the timer's
    reading, fixed's first cycle, and the dash: its line after the event's
    and the cycle of its store, counted from 1 (the monitor's own count)"""
    lab = labels(job)
    out, cur = [], None
    for k, a, clk, acc in hits(job):
        line, cyc = where(job, clk)
        if k == "exec" and a == lab["irq"]:
            cur = {"line": line, "irq": cyc + 1}
        elif cur is None:
            continue
        elif k == "exec" and a == lab.get("irq2"):
            cur["irq2"] = cyc + 1
            cur["irq2_line"] = line - cur["line"]
        elif k == "exec" and a == lab.get("slide"):
            cur["late"] = acc
        elif k == "exec" and a == lab.get("fixed"):
            cur["fixed"] = cyc + 1
        elif k == "store" and a == 0xD021 and "dash" not in cur:
            cur["dash"] = (line - cur["line"], cyc)
            out.append(cur)
            cur = None
    return out


def counter(values):
    return {str(k): v for k, v in sorted(Counter(values).items())}


def per_line(evs, key):
    """{event line: sorted list of the places seen there}"""
    out = {}
    for e in evs:
        out.setdefault(e["line"], set()).add(e[key] if not isinstance(e[key], tuple)
                                             else tuple(e[key]))
    return {str(k): sorted(v) for k, v in sorted(out.items())}


def turns(job, m):
    """the main program's turns in the photograph's frame, and its cycles"""
    hold = labels(job)["hold"]
    f = frame_of(job) * frame_len(job)
    n = sum(1 for k, a, c, _v in m.log if k == "exec" and a == hold
            and f <= c < f + frame_len(job))
    return n


def costs(job, m):
    """the cycles of every event, from the first cycle of the processor's
    own sequence to the end of RTI, in the photograph's frame"""
    f = frame_of(job) * frame_len(job)
    out, begun = [], None
    for k, a, c, _v in m.log:
        if k == "sequence" and begun is None and f <= c < f + frame_len(job):
            begun = c
        elif k == "rti" and begun is not None:
            out.append(c - begun)
            begun = None
    return out


def job_record(job):
    m = model(job)
    assert m.lost is None, (job, m.lost)
    stops, bad = compare(job, m)
    assert bad == 0, (job, bad)
    wrong = photo_check(job, m)
    assert wrong == 0, (job, wrong)
    evs = events(job)
    rec = {"stops": stops, "model_differs": bad, "photo_wrong": wrong,
           "events_seen": len(evs), "frames": len(evs) // max(1, len(set(e["line"] for e in evs))),
           "event_lines": sorted(set(e["line"] for e in evs)),
           "irq": counter(e["irq"] for e in evs),
           "dash": counter(f"{e['dash'][0]}:{e['dash'][1]}" for e in evs),
           "dash_cycles": counter(e["dash"][1] for e in evs),
           "turns": turns(job, m), "cycles_main": turns(job, m) * G.MAIN_CYCLES,
           "cost": counter(costs(job, m)), "cost_frame": sum(costs(job, m))}
    if any("irq2" in e for e in evs):
        rec["irq2"] = counter(e["irq2"] for e in evs)
    if any("late" in e for e in evs):
        rec["late"] = counter(e["late"] for e in evs)
        rec["fixed"] = counter(e["fixed"] for e in evs)
    st = [where(job, c) for k, a, c, _v in hits(job) if k == "store" and a == 0xDC0E]
    if st:
        rec["timer_store"] = st
    rec["per_line_dash"] = per_line(evs, "dash")
    rec["per_line_irq"] = per_line(evs, "irq")
    return rec, m


# --------------------------------------------------------------------------- the rules moved

def alternatives():
    """the model with one rule moved by a cycle: the stops it gets wrong"""
    out = {}
    for name, job, kw in (("raster interrupt a cycle later", "ragged", {"irq_at": 1}),
                          ("raster interrupt a cycle earlier", "ragged", {"irq_at": -1}),
                          ("timer read a cycle sooner", "timer", {"timer_start": 2}),
                          ("timer read a cycle later", "timer", {"timer_start": 4}),
                          ("waiting cycles do not count", "sprites", {"poll_waits": False})):
        m = model(job, until=hits(job)[-1][2] + 1, **kw)
        out[name] = {"job": job, "differ": compare(job, m)[1], "lost": m.lost is not None}
        assert out[name]["differ"] > 0, name
    return out


# --------------------------------------------------------------------------- the arithmetic

def lateness():
    """the main loop's instructions, and how late each makes the handler
    when the interrupt just misses its look: one cycle less than the
    instruction that follows (6502 rule: the look is in the cycle before the
    last)"""
    loop = [("INC count", 5), ("LDX count", 3), ("INC $C000,X", 7), ("LDA (ptr),Y", 5),
            ("JMP hold", 3)]
    out = []
    for i, (ins, n) in enumerate(loop):
        nxt = loop[(i + 1) % len(loop)]
        out.append({"missed": ins, "then": nxt[0], "cycles": nxt[1], "late": nxt[1] - 1})
    return {"loop": out, "earliest": G.FIRST_AT + 1, "latest": G.FIRST_AT + 1 + 6,
            "places": 7}


def slide_table(m=G.SLIDE):
    """the slide: late by k cycles, the branch lands on byte k; the cycles
    from there to `fixed`, worked out by decoding the bytes"""
    seq = [0xA9] * m + [0xA5, 0xEA]
    rows = []
    for k in range(m + 2):
        i, cycles, ins = k, 0, []
        while i < len(seq):
            if seq[i] == 0xA9 and i + 1 < len(seq):
                ins.append(f"LDA #${seq[i + 1]:02X}"); cycles += 2; i += 2
            elif seq[i] == 0xA5:
                ins.append("LDA $EA"); cycles += 3; i += 2
            else:
                ins.append("NOP"); cycles += 2; i += 1
        rows.append({"late": k, "cycles": cycles, "total": 3 + cycles,
                     "first": ins[0], "count": len(ins)})
        assert k + 3 + cycles == 3 + m + 3, k            # the same end for every k
    return rows


def ntsc_table():
    out = {}
    for std_ in ("pal", "ntsc", "ntscold"):
        s = G.STD[std_]
        out[std_] = {"chip": G.CHIP[std_], "cycles": s.cyc, "lines": s.lines,
                     "nops": (s.cyc - 9 - 31) // 2 + 3, "wait": s.cyc - 19,
                     "latch": s.cyc - 1}
    return out


def main():
    out = {"versions": versions(), "jobs": {}}
    models = {}
    for job in C.JOBS:
        out["jobs"][job], models[job] = job_record(job)
        print(job, {k: v for k, v in out["jobs"][job].items()
                    if k not in ("per_line_dash", "per_line_irq", "event_lines")})
    out["keep_same_as_timer"] = V.wrong(shot("keep"), shot("timer"))
    assert out["keep_same_as_timer"] == 0
    out["alternatives"] = alternatives()
    out["lateness"] = lateness()
    out["slide"] = slide_table()
    out["slide_sprites"] = len(slide_table(G.SLIDE_SPRITES))
    out["ntsc"] = ntsc_table()
    out["constants"] = {"irq_at": MD.IRQ_AT, "timer_start": MD.TIMER_START,
                        "fixed_at": G.fixed_at() + 1, "fixed_at_sprites": G.fixed_at(G.SLIDE_SPRITES) + 1,
                        "dash": G.DASH, "bad_stolen": G.BAD_STOLEN, "main_cycles": G.MAIN_CYCLES}
    json.dump(out, open(os.path.join(HERE, "meas22.json"), "w"), indent=1)
    print(json.dumps(out["alternatives"]))


if __name__ == "__main__":
    main()
