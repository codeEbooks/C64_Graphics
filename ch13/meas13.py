#!/usr/bin/env python3
"""meas13.py -- the measurements of chapter 13, "Pictures: conversion,
formats, compression, and loading".

    python3 meas13.py            (after cap13.py)

Writes meas13.json. The part "versions" changes from computer to computer,
the rest must not. The models, each against VICE:

  * tools/vicmem.py draws, from the RAM, the registers and the bank that
    VICE's monitor saved, the photograph each program should give;
  * tools/mcconv.py's decode() draws the picture of a Koala file, and
    gen13.fade_koala() the picture at each level of the fade: the
    photographs show exactly those, wide pixel by wide pixel;
  * tools/sim6502.py runs the programs that do not call the KERNAL cycle by
    cycle and must reach every measured label at the clock the monitor
    printed; run again with the bad lines left out, it gives each routine's
    own cycles. LOAD runs in the KERNAL and in the drive: its times are the
    monitor's alone.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch11"))
sys.path.insert(0, HERE)
import gen13 as G                # noqa: E402
import cap13 as C                # noqa: E402
import meas as M                 # noqa: E402
import mcconv as MC              # noqa: E402
import rle as R                  # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402
import meas11 as M11             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = M11.STOP
X0, Y0 = M.GEOMETRY["pal", "normal"][2:]
FRAME = M.FRAME_PAL
where, stats = M11.where, M11.stats


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def clocks(job):
    """{label: [clock, ...]} for the labels the job traced"""
    prog, _f, _s, trace, _d = C.JOBS[job]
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


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytes(ram), [b & 15 for b in col[2:]], vic[2:], cia[2:]


def model_of(ram, col, vic, cia):
    v = V.view(ram, V.bank_of(cia[0]))
    win, _fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    return V.photo(win, vic[0x20] & 15)


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def wide(a):
    """the photograph's window as wide pixels, 200 x 160: each one two pixels alike"""
    w = a[Y0:Y0 + 200, X0:X0 + 320]
    assert (w[:, 0::2] == w[:, 1::2]).all()
    return w[:, 0::2]


def koala_photo(koala, border=G.BORDER):
    """the photograph a Koala file gives, with the border around it"""
    win = np.repeat(MC.decode(koala), 2, axis=1)
    return V.photo(win, border)


def base(job, koala=None):
    """the photograph against vicmem, and against the Koala file if given"""
    a = shot(job)
    ram, col, vic, cia = memory(job)
    assert V.wrong(model_of(ram, col, vic, cia), a) == 0, job
    if koala is not None:
        assert V.wrong(koala_photo(koala), a) == 0, job
        assert ram[G.KOALA:G.KEND] == koala[2:], job
    return a, ram, col, vic, cia


def run_sim(prog, start, end, labels=(), calls=(), badlines=True, limit=None):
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
    limit = limit or start + 400 * FRAME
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
    """the simulation against the monitor's clocks, label by label; then the
    same without bad lines: (calls, own clocks, own calls, the machine)"""
    sim, dur, m = run_sim(prog, k["start"][0], end, labels, calls)
    for name in list(labels) + ([end] if end in k else []):
        assert sim.get(name, []) == k.get(name, []), (prog, name, sim.get(name, [])[:3],
                                                      k.get(name, [])[:3])
    own, odur, _m = run_sim(prog, k["start"][0], end, labels, calls, badlines=False)
    return dur, own, odur, m


def dark_frames(off, on):
    """the frames drawn as border only: DEN is read in line $30 of a frame. off
    and on are the clocks just after the two stores"""
    f_off, line_off, _c = where(off - 1)
    f_on, line_on, _c = where(on - 1)
    first = f_off if line_off < 0x30 else f_off + 1
    last = f_on - 1 if line_on < 0x30 else f_on
    return first, last


# --- 13.1, 13.2: the converter ---------------------------------------------------------
def converter():
    a = G.convert_sunset()
    b = G.convert_sunset(G.FIXES)
    assert a["koala"] == open(os.path.join(HERE, "sunset.koa"), "rb").read()
    assert b["koala"] == open(os.path.join(HERE, "sunset_fixed.koa"), "rb").read()
    flat = G.convert_sunset(dithered=False)
    assert flat["koala"] == open(os.path.join(HERE, "sunset_flat.koa"), "rb").read()
    rgb = G.sunset_rgb()
    colours_in = len({tuple(p) for p in rgb.reshape(-1, 3)})
    halved = MC.wide(rgb)
    odd = int((rgb[:, 0::2] != rgb[:, 1::2]).any(-1).sum())

    def blocks(res):
        """the mean distance in RGB between the input and the picture, both
        averaged over blocks of 4 x 4 wide pixels: what the eye sees from afar"""
        got = MC.PALETTE[res["final"]].reshape(50, 4, 40, 4, 3).mean((1, 3))
        want = halved.reshape(50, 4, 40, 4, 3).mean((1, 3))
        return round(float(np.sqrt(((got - want) ** 2).sum(-1)).mean()), 2)

    def summary(res):
        return {"blocks": blocks(res),"background": res["background"],
                "cells": {str(n): res["cells"][n] for n in sorted(res["cells"])},
                "over": len(res["over"]), "changed": res["changed"],
                "distance_nearest": round(res["distance_nearest"], 2),
                "distance_final": round(res["distance_final"], 2),
                "colours": sorted({int(q) for q in np.unique(res["final"])})}
    tried = {str(bg): list(map(lambda v: round(v), a["tried"][bg])) for bg in range(16)}
    over = [{"row": o["row"], "column": o["column"], "own": {str(k): v for k, v in o["own"].items()},
             "kept": o["kept"], "went": [[x, y, n] for (x, y), n in sorted(o["went"].items())],
             "pixels": o["pixels"]} for o in a["over"]]
    birds = [o for o in over if any(int(k) == 11 for k in o["own"])]
    # the crowded cells: four colours or more in all, before a background is chosen;
    # in how many of them is each colour
    crowded, holding = 0, {}
    idx = a["nearest"]
    for r in range(25):
        for c in range(40):
            cs = set(np.unique(idx[8 * r:8 * r + 8, 4 * c:4 * c + 4]).tolist())
            if len(cs) >= 4:
                crowded += 1
                for q in cs:
                    holding[q] = holding.get(q, 0) + 1
    assert [(o["row"], o["column"]) for o in birds] == [(r, c) for r, c, _a, _b in G.FIXES]
    return {"input_colours": colours_in, "pairs_unlike": odd,
            "dithered": summary(a), "fixed": summary(b), "flat": summary(flat),
            "tried": tried, "over_list": over, "fixed_pixels": b["fixed_pixels"],
            "bird_cells": len(birds), "crowded": crowded,
            "crowded_holding": {str(q): holding.get(q, 0) for q in range(16)},
            "dither_changed": int((a["nearest"] != flat["nearest"]).sum()),
            "halved_max": float(np.abs(halved - np.round(halved)).max())}


# --- 13.1, 13.3, 13.4: showing a Koala file --------------------------------------------
def picture(job, koala):
    a, ram, _col, vic, cia = base(job, koala)
    assert V.bank_of(cia[0]) == 1
    assert (vic[0x11] & 0x7F, vic[0x16] | 0xC0, vic[0x18] | 1) == \
        (G.CTRL1_ON, G.CTRL2_MC | 0xC0, G.MEMPTR_KOALA | 1)
    k = clocks(job)
    dur, own, _od, m = check(job, k, ["copy", "copy_end"], "shown")
    first, last = dark_frames(k["copy"][0], k["shown"][0])
    return {"wrong": 0, "copy": k["copy_end"][0] - k["copy"][0],
            "copy_own": own["copy_end"][0] - own["copy"][0],
            "show": k["shown"][0] - k["copy"][0],
            "off_at": list(where(k["copy"][0] - 1)), "on_at": list(where(k["shown"][0] - 1)),
            "dark_frames": [first, last], "dark": last - first + 1,
            "colours": sorted({int(q) for q in np.unique(wide(a))})}


def first_frames():
    """sunset.prg photographed at the end of the frame in which the screen went
    off, and of the next: border only, then the whole picture"""
    k = clocks("sunset")
    assert clocks("sunset_off")["copy"] == k["copy"] and clocks("sunset_on")["shown"] == k["shown"]
    f_off = where(k["copy"][0] - 1)[0]
    f_on = where(k["shown"][0] - 1)[0]
    assert C.JOBS["sunset_off"][1] == f_off + 1 and C.JOBS["sunset_on"][1] == f_on + 1
    off = shot("sunset_off")
    # border only: light blue, as BASIC left it, until the program's store
    # to $D020, and black from there on, in the order the beam draws them
    flat = off.ravel()
    assert set(np.unique(flat).tolist()) == {14, G.BORDER}
    change = int(np.argmax(flat == G.BORDER))
    assert (flat[:change] == 14).all() and (flat[change:] == G.BORDER).all()
    line = change // off.shape[1] + M.FIRST_LINE_PAL
    assert compare_shots("sunset_on", "sunset") == 0
    return {"off_frame": f_off, "on_frame": f_on, "border_line": line}


def compare_shots(a, b):
    return V.wrong(shot(a), shot(b))


# --- 13.5: compression -----------------------------------------------------------------
def compression():
    out = {}
    sets = {"sunset_fixed": G.fixed_koala(), "landscape": G.landscape_koala(),
            "flat": G.flat_koala()}
    for name, koa in sets.items():
        body = koa[2:]
        p = R.pack(body)
        assert R.unpack(p) == body
        parts = {"bitmap": body[:8000], "screen": body[8000:9000], "colour": body[9000:10000]}
        bl = R.blocks(p)
        out[name] = {"bytes": len(body), "packed": len(p), "ratio": round(len(p) / len(body), 3),
                     "parts": {k: len(R.pack(v)) - 1 for k, v in parts.items()},
                     "runs": sum(1 for kind, _n in bl if kind == "run"),
                     "run_bytes": sum(n for kind, n in bl if kind == "run"),
                     "copies": sum(1 for kind, _n in bl if kind == "copy"),
                     "copy_bytes": sum(n for kind, n in bl if kind == "copy"),
                     "blocks_disk": math.ceil((len(p) + 2) / 254),
                     "blocks_koala": math.ceil(len(koa) / 254)}
    assert open(os.path.join(HERE, "sunset_fixed.rle"), "rb").read() == \
        G.packed_file(G.fixed_koala(), G.PACKED)
    return out


def rle_prog():
    a, ram, _c, _v, _cia = base("rle", G.fixed_koala())
    assert compare_shots("rle", "fixed") == 0
    k = clocks("rle")
    dur, own, odur, m = check("rle", k, ["unpack", "unpack_end", "copy", "copy_end"], "shown",
                              ["unrle"])
    body = G.fixed_koala()[2:]
    t = k["unpack_end"][0] - k["unpack"][0]
    return {"wrong": 0, "unpack": t, "unpack_own": own["unpack_end"][0] - own["unpack"][0],
            "frames": round(t / FRAME, 2), "per_byte": round(t / len(body), 2),
            "at": list(where(k["unpack"][0])), "same_as_fixed": True}


# --- 13.6: the fade --------------------------------------------------------------------
def fade():
    koala = G.fixed_koala()
    k = clocks("fade")
    steps, stepped = k["step"], k["stepped"]
    assert len(steps) == G.STEPS and len(stepped) == G.STEPS
    levels = {}
    for lev, f in C.FADE_AT.items():
        # the frame the photograph shows is drawn in the cycles before frame f:
        # level lev must be on the screen all through it
        assert stepped[lev - 1] <= (f - 1) * FRAME and (lev == G.STEPS or f * FRAME <= steps[lev])
        kk = clocks(f"fade{lev}")
        assert kk["step"] == steps[:len(kk["step"])]
        want = koala_photo(G.fade_koala(koala, lev))
        a = shot(f"fade{lev}")
        assert V.wrong(want, a) == 0, lev
        levels[str(lev)] = {"frame": f, "colours": sorted({int(q) for q in np.unique(wide(a))})}
    a, ram, col, vic, cia = base("fade")
    assert (a == 0).all()                                    # black, border and all
    fade2 = ram[G.FADE2:G.FADE2 + 256]
    assert list(fade2) == [G.FADE[v >> 4] << 4 | G.FADE[v & 15] for v in range(256)]
    dur, own, odur, _m = check("fade", k, ["step", "stepped"], "done", ["fstep", "frame"])
    t = [b - a_ for a_, b in zip(steps, stepped)]
    o = [b - a_ for a_, b in zip(own["step"], own["stepped"])]
    gaps = [b - a_ for a_, b in zip(steps, steps[1:])]
    pal_steps = {str(c): G.fade_steps(c) for c in range(16)}
    return {"wrong": 0, "levels": levels, "step": t, "step_own": o,
            "step_frames": round(max(t) / FRAME, 2), "gaps": gaps,
            "steps_to_black": pal_steps, "start": list(where(steps[0])),
            "step_at": [list(where(s)) for s in steps],
            "end_at": [list(where(s)) for s in stepped]}


# --- 13.7: loading from the disk -------------------------------------------------------
def d64_files():
    """the directory of pictures.d64, by c1541: [(name, blocks)]"""
    out = subprocess.run(["c1541", os.path.join(HERE, "pictures.d64"), "-list"],
                         capture_output=True, text=True).stdout
    files = []
    for line in out.splitlines():
        parts = line.split('"')
        if len(parts) >= 3 and parts[0].strip().isdigit() and "prg" in parts[2]:
            files.append((parts[1], int(parts[0])))
    return files


def disk():
    land = G.landscape_koala()
    a, ram, _c, _v, _cia = base("disk", land)
    ch12 = V.shot(os.path.join(HERE, "..", "ch12", "shots", "landscape.png"))
    assert V.wrong(a, ch12) == 0
    rle = open(os.path.join(HERE, "landscape.rle"), "rb").read()
    assert ram[G.PACKED2:G.PACKED2 + len(rle) - 2] == rle[2:]
    assert compare_shots("disk_mid", "fixed") == 0
    k = clocks("disk")
    km = clocks("disk_mid")
    assert km["load2"] == k["load2"] and "load2_end" not in km
    assert k["load2"][0] < C.DISK_MID * FRAME - FRAME and C.DISK_MID * FRAME < k["load2_end"][0]
    files = d64_files()
    sizes = {"SUNSET": len(G.fixed_koala()), "LANDSCAPE": len(rle)}
    out = {"wrong": 0, "same_as_ch12": True, "files": files}
    for n, (lab, name) in enumerate((("load1", "SUNSET"), ("load2", "LANDSCAPE")), 1):
        t = k[lab + "_end"][0] - k[lab][0]
        blocks = dict(files)[name.lower()]
        out[lab] = {"cycles": t, "frames": round(t / FRAME, 1),
                    "seconds": round(t / M.CLOCK_PAL, 2), "bytes": sizes[name],
                    "blocks": blocks, "per_block": round(t / blocks),
                    "bytes_per_second": round(sizes[name] / (t / M.CLOCK_PAL))}
    t = k["unpack_end"][0] - k["unpack"][0]
    out["unpack"] = {"cycles": t, "frames": round(t / FRAME, 1),
                     "seconds": round(t / M.CLOCK_PAL, 3)}
    first, last = dark_frames(k["copy"][1], k["shown"][1])
    out["show_dark"] = last - first + 1
    kb = clocks("broken_end")
    assert compare_shots("broken_end", "fixed") == 0
    t = kb["load1_end"][0] - kb["load1"][0]
    out["load1_screen_on"] = {"cycles": t, "seconds": round(t / M.CLOCK_PAL, 2),
                              "more": t - out["load1"]["cycles"],
                              "share": round(t / out["load1"]["cycles"] - 1, 4)}
    # the landscape as a Koala file would have taken
    full = math.ceil(len(land) / 254)
    out["landscape_unpacked_blocks"] = full
    out["landscape_unpacked_estimate"] = round(full * out["load1"]["per_block"] / M.CLOCK_PAL, 2)
    return out


# --- Where it breaks ---------------------------------------------------------------------
def broken():
    """the photograph in the middle of the load: the RAM before it, with the
    file's first p bytes in place. Every p that gives the photograph to the
    pixel is found"""
    ram, col, vic, cia = memory("broken")
    a = shot("broken")
    body = G.fixed_koala()[2:]
    k = clocks("broken")
    t0 = k["load1"][0]
    shown_at = C.BROKEN_MID * FRAME
    # the rate of disk.asm's first load, the same file, to guess p
    kd = clocks("disk")
    rate = len(body) / (kd["load1_end"][0] - kd["load1"][0])
    guess = int((shown_at - FRAME - t0) * rate)
    v0 = bytearray(ram)

    def wrong_at(p):
        r = bytearray(v0)
        r[G.KOALA:G.KOALA + p] = body[:p]
        return V.wrong(model_of(bytes(r), col, vic, cia), a)
    coarse = min(range(0, 8001, 32), key=wrong_at)
    good = [p for p in range(max(0, coarse - 64), min(8001, coarse + 65)) if wrong_at(p) == 0]
    assert good and good == list(range(good[0], good[-1] + 1)), good[:5]
    before = wrong_at(0)
    w = wide(a)
    cells_row = good[0] // 320
    return {"wrong": 0, "p": [good[0], good[-1]], "guess": guess,
            "elapsed": shown_at - FRAME - t0,
            "rate_bytes_per_frame": round(rate * FRAME, 2),
            "loaded_share": round(good[0] / len(body), 3), "rows_done": cells_row,
            "differ_from_ram_before": before,
            "colour_ram": sorted(set(col[:1000])),
            "screen_bytes": len(set(ram[G.VSCREEN:G.VSCREEN + 1000])),
            "colours_shown": sorted({int(q) for q in np.unique(w)}),
            "frame": C.BROKEN_MID, "load_start": list(where(t0))}


def main():
    out = {"versions": versions(), "converter": converter(),
           "flat": picture("flat", G.flat_koala()),
           "sunset": picture("sunset", G.sunset_koala()),
           "fixed": picture("fixed", G.fixed_koala()),
           "fixed_vs_sunset": compare_shots("fixed", "sunset"),
           "first_frames": first_frames(),
           "compression": compression(), "rle": rle_prog(), "fade": fade(),
           "disk": disk(), "broken": broken()}
    json.dump(out, open(os.path.join(HERE, "meas13.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions",)})[:6000])


if __name__ == "__main__":
    main()
