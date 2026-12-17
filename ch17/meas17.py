#!/usr/bin/env python3
"""meas17.py -- the measurements of chapter 17, "Collisions: two registers,
and what games do instead".

    python3 meas17.py            (after cap17.py)

Writes meas17.json. The part "versions" changes from computer to computer,
the rest must not. Every photograph is drawn by tools/vicmem.py from the
RAM, Color RAM and registers the monitor saved at `done`; the irq programs
go on after `done`, and their border is painted from the stores to $D020
the monitor saw, with chapter 4's rule: a store in cycle c shows from pixel
8c + 1 of the whole frame. The collisions are worked out from the ball's
pixels (gen17.shared), never read off the photograph: what the programs
printed must agree with them.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch04"))
sys.path.insert(0, os.path.join(HERE, "..", "ch11"))
sys.path.insert(0, HERE)
import gen17 as G                # noqa: E402
import cap17 as C                # noqa: E402
import meas as M                 # noqa: E402
import vicmem as V               # noqa: E402
import meas11 as M11             # noqa: E402
import meas04 as M04             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = M11.STOP
FRAME, CYC = M.FRAME_PAL, M.CYCLES_PER_LINE_PAL
DW, _DH, DX0, _DY0 = M.GEOMETRY["pal", "debug"]
W, H, X0, Y0 = M.GEOMETRY["pal", "normal"]
# a pixel of the normal photograph -> the whole frame of the debug one
DX = DX0 - X0                    # 104 columns
LINE0 = M.FIRST_LINE_PAL         # row 0 is line 16


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def labels_at(job):
    lab = C.labels(job)
    inv = {}
    for k, v in lab.items():
        inv.setdefault(v, []).append(k)
    return lab, inv


def clocks(job):
    """{label: [clock, ...]} for every traced label"""
    _lab, inv = labels_at(job)
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = {}
    for a, _l, _c, _ra, _rx, _ry, _sp, clock in STOP.findall(log):
        for name in inv.get(int(a, 16), []):
            seen = out.setdefault(name, [])
            if not seen or seen[-1] != int(clock):
                seen.append(int(clock))
    return out


def where(clock):
    """a clock -> (frame, line, cycle from 1)"""
    f, p = divmod(clock, FRAME)
    return f, p // CYC, p % CYC + 1


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytearray(ram), [b & 15 for b in col[2:]], bytearray(vic[2:]), cia[2:]


def parts(job):
    ram, col, vic, cia = memory(job)
    v = V.view(bytes(ram), V.bank_of(cia[0]))
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    return ram, col, vic, v, win, fg


def model(job):
    _ram, _col, vic, v, win, fg = parts(job)
    return V.photo(win, vic[0x20] & 15, V.sprites_of(v, vic), fg)


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def frame_of(job):
    return C.JOBS[job][0] - 1


def checked(job, m=None):
    a = shot(job)
    m = model(job) if m is None else m
    wrong = V.wrong(m, a)
    assert wrong == 0, (job, wrong)
    return a


def zp(ram, name):
    """a byte of the zero page, by its name in gen17.ZP"""
    for line in G.ZP.splitlines():
        if line.startswith(name + " "):
            return ram[int(line.split("=")[1].split(";")[0].strip().lstrip("$"), 16)]
    raise KeyError(name)


def addr(job, label):
    return C.labels(job)[label]


def cost(k, a="step", b="stepped"):
    d = [y - x for x, y in zip(k[a], k[b])]
    assert d and all(x > 0 for x in d)
    return min(d), max(d)


def pixel_cycle(x):
    """the cycle of its line in which the beam draws the pixel at sprite X:
    chapter 4's rule, pixel 8c + 1 of the whole frame, X 24 at pixel 136"""
    return (x + DX0 - M.WINDOW_X - 1) // 8


def shared_times(a, b):
    """every pixel two balls share, as (line, cycle)"""
    return sorted({(ln, pixel_cycle(x)) for ln, x in G.shared(a, b)})


# --- 17.1 --------------------------------------------------------------------------------
def when():
    k = clocks("when")
    ram, *_r = parts("when")
    checked("when")
    f, e = G.when_lines()
    first = list(ram[addr("when", "atline"):addr("when", "atline") + G.WHEN_N])
    second = list(ram[addr("when", "at252"):addr("when", "at252") + G.WHEN_N])
    times = shared_times(G.WHEN_A, G.WHEN_B)
    reads = [where(t) for t in k["read"]]
    reads2 = [where(t) for t in k["read2"]]
    assert len(reads) == len(reads2) == G.WHEN_N
    value = G.sscoll([G.WHEN_A, G.WHEN_B])
    model1, model2 = [], []
    for n, ((_f1, l1, c1), (_f2, l2, c2)) in enumerate(zip(reads, reads2)):
        assert l1 == G.WHEN_FIRST + n and l2 == 252
        # the register is read in the fourth cycle of LDA absolute
        t1, t2 = (l1, c1 + 3), (l2, c2 + 3)
        model1.append(value if any(t < t1 for t in times) else 0)
        model2.append(value if any(t1 <= t < t2 for t in times) else 0)
    assert first == model1 and second == model2, (first, model1, second, model2)
    on1 = next(n for n, v in enumerate(first) if v)
    off2 = next(n for n, v in enumerate(second) if not v)
    return {"lines": [f, e], "first_on": G.WHEN_FIRST + on1, "second_off": G.WHEN_FIRST + off2,
            "value": value, "read_cycles": sorted({c for _f, _l, c in reads}),
            "shared": len(G.shared(G.WHEN_A, G.WHEN_B)),
            "bad_reads": [l for _f, l, c in reads if c > 20],
            "first": "".join(f"{v & 15:x}" for v in first),
            "second": "".join(f"{v & 15:x}" for v in second)}


def whom(job):
    ram, *_r = parts(job)
    checked(job)
    places = G.WHOM[job]
    pairs = [[m, n] for m in range(4) for n in range(m + 1, 4)
             if G.shared(places[m], places[n])]
    hits = zp(ram, "hits")
    assert hits == G.sscoll(places) == 0x0F
    return {"hits": hits, "pairs": pairs}


# --- 17.2 --------------------------------------------------------------------------------
def floor():
    ram, _col, vic, v, win, fg = parts("floor")
    checked("floor")
    sprites = V.sprites_of(v, vic)
    out = {"frames": zp(ram, "k"), "balls": []}
    top = M.WINDOW_LINE + 8 * G.FLOOR_ROW
    for n, x in enumerate(G.FLOOR_X):
        # the fall in Python: the frame drawn with Y, then $D01F read
        y, frames = G.FLOOR_Y0, 0
        while True:
            s = list(sprites[n])
            s[1], s[2] = x, y
            if V.collisions([tuple(s)], fg):
                break
            y += G.FALL
            frames += 1
        grass = 0
        if n == 1:
            yy = G.FLOOR_Y0
            while yy < y:
                grass += yy + 1 + max(r for r, _c in G.ball_pixels()) >= M.WINDOW_LINE + 8 * G.FLOOR_ROW
                yy += G.FALL
        got = ram[0x1a + n]
        assert got == y and vic[2 * n + 1] == y, (n, got, y)
        bottom = y + 1 + max(r for r, _c in G.ball_pixels())
        out["balls"].append({"y": y, "bottom_line": bottom, "into": bottom - top + 1,
                             "frames": frames, "frames_in_grass": int(grass)})
    assert out["frames"] == max(b["frames"] for b in out["balls"]) + 1
    out["floor_line"] = top
    out["grass_lines"] = [top, top + 2]
    return out


# --- 17.3 --------------------------------------------------------------------------------
def stores(job):
    """the program's own stores to $D020: (clock, value)"""
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = []
    for kind, a, line, cycle, pc, acc, clk in M04.HIT.findall(log):
        if kind == "store" and 0x0810 <= int(pc, 16) < 0x3000:
            clk = int(clk)
            assert clk % FRAME == int(line) * CYC + int(cycle)
            out.append((clk, int(acc, 16) & 15))
    return out


def painted(job, base):
    """the photograph's border, painted from the stores of its frame"""
    f = frame_of(job)
    w = [(8 * (clk - f * FRAME) + 1, val) for clk, val in stores(job)
         if f * FRAME <= clk < (f + 1) * FRAME]
    out = base.copy()
    inside = np.zeros((H, W), bool)
    inside[Y0:Y0 + 200, X0:X0 + 320] = True
    colour = G.GREY
    q = 0
    for row in range(H):
        for col in range(W):
            p = (row + LINE0) * DW + col + DX
            while q < len(w) and w[q][0] <= p:
                colour = w[q][1]
                q += 1
            if not inside[row, col]:
                out[row, col] = colour
    return out, w


def irq(job):
    k = clocks(job)
    ram, *_r = parts(job)
    base = model(job)
    m, w = painted(job, base)
    checked(job, m)
    count = zp(ram, "count") + 256 * ram[0x22]
    entries = [where(t) for t in k.get("irq", [])]
    by_frame = {}
    for fr, ln, cy in entries:
        by_frame.setdefault(fr, []).append((ln, cy))
    times = shared_times(G.IRQ_A, G.IRQ_B)
    f_line = times[0][0]
    first_px = min(c for ln, c in times if ln == f_line)
    out = {"count": count, "irqs": len(entries), "frames": len(by_frame),
           "per_frame": sorted({len(v) for v in by_frame.values()}),
           "shared_lines": [times[0][0], times[-1][0]], "first_pixel_cycle": first_px,
           "stores_in_frame": len(w)}
    if entries:
        fr0 = min(by_frame)
        out["first"] = by_frame[fr0]
        last = by_frame[max(f for f in by_frame if f < frame_of(job) + 1)]
        out["lines"] = sorted({ln for ln, _c in last})
        out["entry_cycles"] = sorted({c for v in by_frame.values() for _l, c in v[:1]})
        out["latency"] = [(ln - f_line) * CYC + c - first_px for ln, c in by_frame[fr0][:1]]
    return out


# --- 17.4 --------------------------------------------------------------------------------
def boxes():
    k = clocks("boxes")
    ram, *_r = parts("boxes")
    checked("boxes")
    chip, big, small = G.box_answers()
    got_chip = zp(ram, "chip")
    assert got_chip == G.sscoll(G.box_places())
    assert [zp(ram, "big") >> n & 1 for n in range(4)] == big
    assert [zp(ram, "small") >> n & 1 for n in range(4)] == small
    c_big = cost(k, "box", "half")
    c_small = cost(k, "half", "boxed")
    return {"chip": chip, "big": big, "small": small, "d01e": got_chip,
            "cost_big": c_big, "cost_small": c_small, "pairs": [p[0] for p in G.BOX_PAIRS]}


# --- 17.5 --------------------------------------------------------------------------------
def tiles():
    k = clocks("tiles")
    ram, col, *_r = parts("tiles")
    checked("tiles")
    path, stood, turned = G.tiles_walk(G.TILE_FRAMES)
    x, y, d = path[-1]
    assert (zp(ram, "bx"), zp(ram, "by"), zp(ram, "dir")) == (x, y, d & 255)
    colours = {}
    for (r, c) in G.level():
        colours[r, c] = col[40 * r + c]
    want = {cell: G.TILE_INK for cell in G.level()}
    for cell in stood:
        want[cell] = G.YELLOW
    for cell in turned:
        want[cell] = G.RED
    assert colours == want
    falls, start = [], None
    prev = G.tile_y(G.TILE_ROW0)
    for n, (_x, yy, _d) in enumerate(path):
        if yy != prev and start is None:
            start = (n, prev)
        if yy == prev and start is not None:
            falls.append({"frame": start[0], "from": start[1], "to": prev,
                          "frames": n - start[0]})
            start = None
        prev = yy
    return {"x": x, "y": y, "way": d, "stood": len(set(stood)), "turned": turned,
            "falls": falls, "cost": cost(k), "frames": G.TILE_FRAMES}


# --- Where it breaks ---------------------------------------------------------------------
def collide(job):
    k = clocks(job)
    ram, _col, vic, *_r = parts(job)
    checked(job)
    out = {"first": zp(ram, "hits"), "colours": [vic[0x27] & 15, vic[0x28] & 15],
           "cost": cost(k)}
    if job == "twice":
        out["second"] = zp(ram, "second")
    return out


def main():
    m = {"versions": versions(), "when": when(), "whom1": whom("whom1"),
         "whom2": whom("whom2"), "floor": floor(),
         "irq_once": irq("irq_once"), "irq_lines": irq("irq_lines"), "irq": irq("irq"),
         "boxes": boxes(), "tiles": tiles(), "twice": collide("twice"),
         "kept": collide("kept")}
    with open(os.path.join(HERE, "meas17.json"), "w") as f:
        json.dump(m, f, indent=1)
    print(json.dumps({k: v for k, v in m.items() if k != "versions"}, indent=None)[:4000])


if __name__ == "__main__":
    main()
