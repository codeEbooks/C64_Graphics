#!/usr/bin/env python3
"""meas16.py -- the measurements of chapter 16, "Movement and animation:
frames, fixed point, and tables".

    python3 meas16.py            (after cap16.py)

Writes meas16.json. The part "versions" changes from computer to computer,
the rest must not. The model of every photograph: the RAM, Color RAM and the
registers VICE's monitor saved at `done`, before the first step; then, in
Python, the steps the monitor saw the program start before the photographed
frame, made with the same integer arithmetic as the program; then
tools/vicmem.py draws the photograph. torn.prg makes a step while the beam
is drawing the block: the model draws the lines above the step with the
block where it was, and the lines below with the block where it is.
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
import gen16 as G                # noqa: E402
import cap16 as C                # noqa: E402
import meas as M                 # noqa: E402
import vicmem as V               # noqa: E402
import meas11 as M11             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = M11.STOP
FRAME = {"pal": 312 * 63, "ntsc": 263 * 65, "ntscold": 262 * 64}
CYC = {"pal": 63, "ntsc": 65, "ntscold": 64}
LINES = {"pal": 312, "ntsc": 263, "ntscold": 262}
GEOM = {"pal": "pal", "ntsc": "ntsc", "ntscold": "ntsc"}      # the same photograph's frame


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def clocks(job):
    """{label: [clock, ...]} for the labels the job traced"""
    prog = C.JOBS[job][0]
    lab = C.labels(prog)
    names = {}
    for t in C.TRACE:
        names.setdefault(lab[t], []).append(t)
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = {t: [] for t in C.TRACE}
    for a, _l, _c, _ra, _rx, _ry, _sp, clock in STOP.findall(log):
        for name in names.get(int(a, 16), []):
            seen = out[name]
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
    return bytearray(ram), [b & 15 for b in col[2:]], bytearray(vic[2:]), cia[2:]


def model_of(ram, col, vic, cia, std="pal"):
    v = V.view(bytes(ram), V.bank_of(cia[0]))
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    return V.photo(win, vic[0x20] & 15, V.sprites_of(v, vic), fg, GEOM[std])


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def frame_of(job):
    """the frame a photograph shows, counted from 0: the last one VICE drew"""
    return C.JOBS[job][2] - 1


def steps_before(job, k, line=M.WINDOW_LINE):
    """how many steps started before `line` of the photographed frame"""
    std = C.JOBS[job][1]
    top = frame_of(job) * FRAME[std] + line * CYC[std]
    return sum(1 for t in k["step"] if t < top)


def per_frame(k, std="pal"):
    """{frame: steps started in it}"""
    out = {}
    for t in k["step"]:
        f = t // FRAME[std]
        out[f] = out.get(f, 0) + 1
    return out


def cost(k):
    """cycles from `step` to `stepped`, every frame: (fewest, most)"""
    d = [b - a for a, b in zip(k["step"], k["stepped"])]
    assert len(k["step"]) - len(k["stepped"]) in (0, 1) and all(x > 0 for x in d)
    return min(d), max(d)


def set_x(vic, n, x):
    vic[2 * n] = x & 255
    vic[0x10] = (vic[0x10] & ~(1 << n) & 255) | ((x >> 8 & 1) << n)


def checked(job, ram, col, vic, cia):
    std = C.JOBS[job][1]
    a = shot(job)
    wrong = V.wrong(model_of(ram, col, vic, cia, std), a)
    assert wrong == 0, (job, wrong)
    return a


# --- 16.1 ---------------------------------------------------------------------------
def mover(job):
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    vic[0] = (G.ONCE_X + n) & 255
    checked(job, ram, col, vic, cia)
    pf = per_frame(k)
    counts = sorted(set(pf.values()))
    first = min(pf)
    lines = sorted({where(t)[1] for t in k["step"]})
    cyc = sorted({where(t)[2] for t in k["step"]})
    return {"frame": frame_of(job), "steps": n, "x": vic[0], "first_frame": first,
            "frames_seen": len(pf), "steps_a_frame": counts, "lines": lines,
            "cycles": [cyc[0], cyc[-1]], "cost": cost(k)}


# --- 16.2 ---------------------------------------------------------------------------
def fixed_step(p, step):
    """X in 1/256 of a pixel, 24 bits, + step; from X 344 on, back to 0 with
    the fraction kept: what speeds.asm, stroll.asm and pace.asm do"""
    p += step
    lo, hi = p >> 8 & 255, p >> 16
    if hi and lo >= G.WRAP & 255:
        p &= 255
    return p


def speeds():
    job = "speeds"
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    xs = []
    for s, step in enumerate(G.SPEED_STEP):
        p = G.SPEED_X << 8
        for _i in range(n):
            p = fixed_step(p, step)
        set_x(vic, s, p >> 8)
        xs.append(p / 256)
    checked(job, ram, col, vic, cia)
    # the first sixteen frames of the 3/8 ball: on which ones it moved
    p, moves = G.SPEED_X << 8, []
    for _i in range(16):
        q = fixed_step(p, G.SPEED_STEP[2])
        moves.append((q >> 8) - (p >> 8))
        p = q
    return {"frame": frame_of(job), "steps": n, "x": xs, "pixels": [int(x) for x in xs],
            "moves_3_8": moves, "cost": cost(k)}


class Ball:
    """gravity.asm's ball, step by step, in the program's own bytes"""

    def __init__(self):
        self.x = G.GX0 << 8                       # 1/256 of a pixel
        self.y = G.GY0 << 8
        self.vy = G.GVY0 & 0xFFFF

    def step(self):
        bounced = False
        if not (self.x >> 16 and (self.x >> 8 & 255) >= G.GRIGHT & 255):
            self.x += G.GVX
        self.vy = (self.vy + G.GRAV) & 0xFFFF
        self.y = (self.y + self.vy) & 0xFFFF
        if self.y >> 8 >= G.FLOOR and self.vy < 0x8000:
            self.y = G.FLOOR << 8
            t = self.vy - (self.vy >> 3)
            self.vy = (-t) & 0xFFFF
            bounced = True
        return bounced

    def pixel(self):
        return self.x >> 8, self.y >> 8


def plot(ram, x, y):
    a = G11_BITMAP + 320 * (y >> 3) + (y & 7) + (x & ~7)
    ram[a] |= 0x80 >> (x & 7)


G11_BITMAP = 0x2000


def gravity():
    job = "gravity"
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    b = Ball()
    assert ram[G11_BITMAP + 320 * (G.GY0 >> 3) + (G.GY0 & 7) + (G.GX0 & ~7)] & (0x80 >> (G.GX0 & 7))
    path, bounces, apex = [b.pixel()], [], []
    for i in range(n):
        if b.step():
            bounces.append(i + 1)
        path.append(b.pixel())
        plot(ram, *b.pixel())
    x, y = b.pixel()
    set_x(vic, 0, x + G.SPRITE_DX)
    vic[1] = y + G.SPRITE_DY
    checked(job, ram, col, vic, cia)
    # the highest point of each flight, and the gaps between the dots
    starts = [0] + bounces
    for s, e in zip(starts, starts[1:] + [len(path) - 1]):
        top = min(range(s, e + 1), key=lambda i: path[i][1])
        apex.append({"step": top, "y": path[top][1], "height": G.FLOOR - path[top][1]})
    return {"frame": frame_of(job), "steps": n, "ball": [x, y], "bounces": bounces,
            "flights": apex, "dots": len(set(path)), "cost": cost(k)}


# --- 16.3 ---------------------------------------------------------------------------
def wave():
    job = "wave"
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    sine = G.sine_table()
    assert bytes(ram[C.labels("wave")["sine"]:][:256]) == bytes(sine)
    phase = (G.WAVE_STEP * n) & 255
    ys = [sine[(phase + G.WAVE_GAP * s) & 255] for s in range(8)]
    for s, y in enumerate(ys):
        vic[2 * s + 1] = y
    checked(job, ram, col, vic, cia)
    return {"frame": frame_of(job), "steps": n, "phase": phase, "y": ys,
            "range": [min(sine), max(sine)], "cost": cost(k)}


def orbit():
    job = "orbit"
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    pts = G.path_chip()
    phase = n & 255
    for s in range(8):
        x, y = pts[(phase + G.WAVE_GAP * s) & 255]
        set_x(vic, s, x)
        vic[2 * s + 1] = y
    checked(job, ram, col, vic, cia)
    dots = len(set(G.path_points()))
    xs = [x for x, _y in pts]
    return {"frame": frame_of(job), "steps": n, "phase": phase, "dots": dots,
            "x_range": [min(xs), max(xs)], "ninth_bit_points": sum(1 for x in xs if x > 255),
            "cost": cost(k)}


# --- 16.4 ---------------------------------------------------------------------------
class Animator:
    """animate, from gen16.ANIMATE, for the sprites in `who`"""

    def __init__(self, seqs, seq, tim, first, who, pointers):
        self.seqs, self.seq, self.tim = seqs, list(seq), list(tim)
        self.first, self.who, self.ptr = first, who, list(pointers)

    def step(self):
        for x in range(7, -1, -1):
            if not self.who[x]:
                continue
            self.tim[x] = (self.tim[x] - 1) & 255
            if self.tim[x]:
                continue
            y = self.seq[x] + 2
            if self.seqs[y] == 0:
                y = self.first[x]
            self.seq[x] = y
            self.ptr[x] = self.seqs[y]
            self.tim[x] = self.seqs[y + 1]


def animator_of(prog, ram):
    lab = C.labels(prog)
    n = 2 * len(G.walk_seq()) + 1 + (2 * len(G.WAVE_SEQ) + 1 if prog == "stroll" else 0)
    seqs = list(ram[lab["seqs"]:lab["seqs"] + n])
    return Animator(seqs, ram[0x38:0x40], ram[0x40:0x48], list(ram[lab["first"]:lab["first"] + 8]),
                    list(ram[lab["who"]:lab["who"] + 8]), ram[G.POINTERS:G.POINTERS + 8]), seqs


def strip():
    job = "strip"
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    an, seqs = animator_of("strip", ram)
    for _i in range(n):
        an.step()
    ram[G.POINTERS:G.POINTERS + 8] = bytes(an.ptr)
    checked(job, ram, col, vic, cia)
    return {"frame": frame_of(job), "steps": n, "blocks": an.ptr,
            "shapes": [p - G.WALK for p in an.ptr], "cost": cost(k)}


def stroll():
    job = "stroll"
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    an, seqs = animator_of("stroll", ram)
    p = G.STROLL_X0 << 8
    step = G.walk_step()
    for _i in range(n):
        p = fixed_step(p, step)
        an.step()
    ram[G.POINTERS:G.POINTERS + 8] = bytes(an.ptr)
    set_x(vic, 0, p >> 8)
    checked(job, ram, col, vic, cia)
    return {"frame": frame_of(job), "steps": n, "x": p / 256, "blocks": an.ptr[:2],
            "step": step, "stride": round(G.stride(), 2), "cost": cost(k)}


# --- 16.5 ---------------------------------------------------------------------------
def dec5(v):
    s = f"{v:5d}"
    return bytes(0x20 if ch == " " else ord(ch) for ch in s)


def joy(job):
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    held = C.JOBS[job][3]
    port = 0x1F & ~sum(1 << ["up", "down", "left", "right", "fire"].index(h) for h in held)
    x, y, colour = G.JOY_X, G.JOY_Y, vic[0x27]
    for _i in range(n):
        if not port & 1:
            y = max(y - G.JOY_STEP, G.JOY_TOP)
        if not port & 2:
            y = min(y + G.JOY_STEP, G.JOY_BOTTOM)
        if not port & 4:
            x = max(x - G.JOY_STEP, G.JOY_LEFT)
        if not port & 8:
            x = min(x + G.JOY_STEP, G.JOY_RIGHT)
        colour = G.JOY_INK if port & 16 else G.JOY_FIRE_INK
    if n:
        for b, c in enumerate(G.BIT_COLS):
            ram[0x400 + 40 * 4 + c] = 0x30 + (port >> b & 1)
        ram[0x400 + 40 * 6 + 4:0x400 + 40 * 6 + 9] = dec5(x)
        ram[0x400 + 40 * 7 + 4:0x400 + 40 * 7 + 9] = dec5(y)
    set_x(vic, 0, x)
    vic[1] = y
    vic[0x27] = colour
    checked(job, ram, col, vic, cia)
    return {"frame": frame_of(job), "steps": n, "held": list(held), "port": f"{port:05b}",
            "x": x, "y": y, "ninth_bit": x >> 8, "colour": colour, "cost": cost(k)}


# --- 16.6 ---------------------------------------------------------------------------
def pace(job):
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    n = steps_before(job, k)
    chip = ram[0x18]
    steps = G.pace_steps()
    xs = []
    for s, step in enumerate((256, steps[chip])):
        p = G.PACE_X << 8
        for _i in range(n):
            p = fixed_step(p, step)
        set_x(vic, s, p >> 8)
        xs.append(p / 256)
    checked(job, ram, col, vic, cia)
    name, lines, cyc, clock = G.CHIPS[chip]
    fps = G.frames_a_second(lines, cyc, clock)
    return {"frame": frame_of(job), "steps": n, "chip": chip, "lines": 256 + ram[0x19] + 1,
            "step": steps[chip], "fps": round(fps, 3), "x": xs,
            "seconds": round(n / fps, 4), "pixels_a_second": [round(256 / 256 * fps, 2),
                                                               round(steps[chip] / 256 * fps, 2)],
            "cost": cost(k)}


# --- Where it breaks ----------------------------------------------------------------
def block_x(n):
    x = G.TORN_X
    for _i in range(n):
        x += G.TORN_STEP
        if x >= G.WRAP:
            x = 0
    return x


def block(job):
    k = clocks(job)
    ram, col, vic, cia = memory(job)
    a = shot(job)
    before = steps_before(job, k)
    bottom = G.TORN_Y + 1 + 42                                # the line after the block
    after = steps_before(job, k, line=bottom)
    f = frame_of(job)
    during = [t for t in k["step"] if f * FRAME["pal"] + M.WINDOW_LINE * 63 <= t
              < f * FRAME["pal"] + bottom * 63]
    v0, v1 = bytearray(vic), bytearray(vic)
    set_x(v0, 0, block_x(before))
    set_x(v1, 0, block_x(after))
    p0 = model_of(ram, col, v0, cia)
    p1 = model_of(ram, col, v1, cia)
    out = {"frame": f, "steps": before, "x_above": block_x(before), "x_below": block_x(after),
           "cost": cost(k)}
    if during:
        # the store to $d000 comes in the step's line: from which line is the
        # new X drawn? the photograph says; the model must then agree
        fr, line, cyc = where(during[0])
        split = None
        for row in range(a.shape[0]):
            if not (a[row] == p0[row]).all() and (a[row] == p1[row]).all():
                split = row
                break
        model = p0.copy()
        model[split:] = p1[split:]
        assert V.wrong(model, a) == 0
        first_line = M.FIRST_LINE_PAL + split
        top = G.TORN_Y + 1
        out.update({"step_line": line, "step_cycle": cyc, "new_x_from_line": first_line,
                    "rows_old": first_line - top, "rows_new": top + 42 - first_line,
                    "shift": block_x(after) - block_x(before)})
    else:
        assert before == after and V.wrong(p0, a) == 0
        fr, line, cyc = where(k["step"][-1])
        out.update({"step_line": line, "step_cycle": cyc})
    return out


def main():
    m = {"versions": versions(), "once": mover("once"), "again": mover("again"),
         "speeds": speeds(), "gravity": gravity(), "wave": wave(), "orbit": orbit(),
         "strip": strip(), "stroll": stroll(),
         "joy_right": joy("joy_right"), "joy_corner": joy("joy_corner"),
         "pace_pal": pace("pace_pal"), "pace_ntsc": pace("pace_ntsc"),
         "pace_ntscold": pace("pace_ntscold"),
         "torn": block("torn"), "whole": block("whole")}
    with open(os.path.join(HERE, "meas16.json"), "w") as f:
        json.dump(m, f, indent=1)
    print(json.dumps({k: v for k, v in m.items() if k != "versions"}, indent=None)[:4000])


if __name__ == "__main__":
    main()
