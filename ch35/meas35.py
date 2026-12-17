#!/usr/bin/env python3
"""meas35.py -- chapter 35's photographs, built again and measured.

    python3 meas35.py           (after cap35.py)

The model does not ask VICE what the screen looks like. It starts from what
the monitor saved when the frame count reached n (the RAM, $0000-$BFFF, in
which the VIC-II's banks 0, 1 and 2 lie; the Color RAM; the VIC-II's
registers; the bank, from the copy the program keeps of $DD00) in the frame's
interrupt, line 251 of the frame before the photograph, and from every store
the monitor printed after it, each with its clock, and runs the VIC-II line by
line from there:

  * the bank is $DD00's two low bits, inverted; in banks 0 and 2 the chip
    reads the character ROM at $1000-$1FFF of the bank, everywhere else RAM;
  * Bauer's counters, as chapter 33 runs them, for lines that are bad lines
    the usual way (YSCROLL is never written here while the window is drawn);
  * the mode ($D011's BMM, $D016's MCM), $D018 and the backgrounds as they
    are in cycle 15 of the line; a store to any of them in cycles 16-56 of a
    line of the window stops the model, which does not know those lines;
  * the eight sprites with chapter 29's rules (Bauer's): DMA on in cycles 55
    and 56, the pointer read in the sprite's own two cycles from the screen
    that $D018 names then, three bytes a line; hires, not expanded, in front
    of the window and behind the border.

Then it compares the painting with the photograph, pixel by pixel, and moves
one rule to show that it is needed. Then it measures what the chapter
prints. Results in meas35.json.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch28", "ch29", "ch22"):
    sys.path.insert(0, os.path.join(ROOT, d))
sys.path.insert(0, HERE)
import cap35 as C                # noqa: E402
import gen35 as G                # noqa: E402
import grey                      # noqa: E402
import mcconv as MC              # noqa: E402
import meas as MM                # noqa: E402
import meas28 as M28             # noqa: E402
import meas29 as M29             # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CYC, LINES = 63, 312
FRAME = CYC * LINES
GEOMETRY = M29.GEOMETRY
DEBUG0 = M29.DEBUG0
STOP = M28.STOP
FETCH = M29.FETCH
ROM = np.frombuffer(V.rom("chargen"), np.uint8)
MODE_REGS = {0xD011, 0xD016, 0xD018, 0xD021, 0xD022, 0xD023, 0xD024, 0xDD00}
RULES = {"regs_cycle": 15, "ycmp": (55, 56), "dma_off": 16, "mc_load": 58,
         "pointer": "own"}
MOVED = {"the sprites' pointers read with the screen's bytes, in the bad line":
         ("rows", {"pointer": "bad line"})}


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    return {"acme": acme.splitlines()[0], "numpy": np.__version__}


# --------------------------------------------------------------------------- the logs

def stops(name):
    """(kind, address, line, cycle, value, clock)"""
    log = open(os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()
    out = []
    for k, a, ln, c, ins, ra, rx, ry, clk in STOP.findall(log):
        v = {"STA": ra, "STX": rx, "STY": ry}.get(ins, ra)
        out.append((k, int(a, 16), int(ln), int(c), int(v, 16), int(clk)))
        if k == "store":
            assert ins in ("STA", "STX", "STY"), (name, ins)
        assert int(clk) % FRAME == int(ln) * CYC + int(c), (name, ln, c, clk)
    return out


def photo_frame(name):
    return int(open(os.path.join(SHOTS, name + ".frame")).read())


def prog_of(name):
    return C.JOBS[name][0]


class Machine:
    """the memory the monitor saved, and the stores after it, replayed in
    order: advance(t) applies every store before clock t"""

    def __init__(self, name):
        lab = C.labels(prog_of(name))
        self.stops = stops(name)
        dumps = [s for s in self.stops if s[0] == "exec" and s[1] == lab["dump0"]]
        self.t0 = dumps[-1][5]
        assert self.t0 // FRAME == photo_frame(name) - 1, name
        ram = open(os.path.join(SHOTS, name + "_ram.bin"), "rb").read()[2:]
        io = open(os.path.join(SHOTS, name + "_io.bin"), "rb").read()[2:]
        assert len(ram) == 0xC000 and len(io) == 0xC00
        self.mem = np.zeros(0x10000, np.uint8)
        self.mem[:0xC000] = np.frombuffer(ram, np.uint8)
        self.mem[0xD000:0xD02F] = np.frombuffer(io[:0x2F], np.uint8)
        self.mem[0xD011] &= 0x7F
        self.mem[0xD800:0xDC00] = np.frombuffer(io[0x800:0xC00], np.uint8) & 15
        self.mem[0xDD00] = self.mem[G.ZP["vbank"]]
        self.first = self.mem.copy()
        self.later = [(clk, a, v) for k, a, ln, c, v, clk in self.stops
                      if k == "store" and clk > self.t0]
        self.i = 0

    def advance(self, t):
        while self.i < len(self.later) and self.later[self.i][0] < t:
            _clk, a, v = self.later[self.i]
            self.mem[a] = v & 15 if 0xD800 <= a < 0xDC00 or 0xD020 <= a <= 0xD02E else v
            self.i += 1
        return self.mem

    def stores(self, t, u, regs):
        return [(clk, a, v) for clk, a, v in self.later if t <= clk < u and a in regs]


def bank(mem):
    return 3 - (int(mem[0xDD00]) & 3)


def vic(mem, addr):
    """what the chip reads at addr (0-$3FFF of its bank): an array of addresses"""
    b = bank(mem)
    addr = np.asarray(addr) & 0x3FFF
    out = mem[0x4000 * b + addr]
    if b in (0, 2):
        rom = (addr >= 0x1000) & (addr < 0x2000)
        out = np.where(rom, ROM[(addr - 0x1000) & 0xFFF], out)
    return out


class Sprites(M29.Sprites):
    def fetch(self, mem, n, ptrs=None):
        if not self.dma[n]:
            self.row[n] = None
            return
        if ptrs is None:
            vm = (int(mem[0xD018]) >> 4) * 0x400
            ptr = int(vic(mem, vm + 0x3F8 + n))
        else:
            ptr = int(ptrs[n])
        a = 64 * ptr + self.mc[n]
        self.row[n] = (bytes(vic(mem, np.arange(a, a + 3)).astype(np.uint8)),
                       self.display[n], self.start[n])
        self.mc[n] += 3


def paint(name, rules=None, trace=None):
    """the photograph of the frame, painted: colour numbers, H x W"""
    rl = dict(RULES, **(rules or {}))
    w, h, line0, xoff = GEOMETRY[C.JOBS[name][2]]
    m = Machine(name)
    start = photo_frame(name) * FRAME
    out = np.zeros((h, w), np.uint8)
    sp = Sprites(dict(M29.RULES))
    vcbase, rc, display, buf = 0, 0, False, None
    ptrs = None                            # rule moved: the pointers of the last bad line
    last = {a: int(m.first[a]) for a in MODE_REGS}
    for clk, a, v in [s for s in m.later if s[1] in MODE_REGS]:
        ln, c = divmod(clk % FRAME, CYC)
        # $D018's screen alone may change in a line that is not a bad line: no
        # character is read then, and the sprites' pointers are read in their cycles
        only_screen = a == 0xD018 and not (v ^ last[a]) & 0x0E and \
            (ln - 51) % 8 != (int(m.first[0xD011]) - 3) % 8
        assert only_screen or not (51 <= ln <= 250 and 16 <= c <= 56), (name, hex(a), ln, c)
        last[a] = v
    m.mem[0xD015] = m.mem[0xD015]
    for reg in (0xD017, 0xD01B, 0xD01C, 0xD01D):
        assert not m.mem[reg] and not m.stores(0, 1 << 62, {reg}), (name, hex(reg))
    for gl in range(252 - LINES, LINES):
        t_line = start + gl * CYC
        line = gl % LINES
        base = m.advance(t_line + 1)[0xD000:0xD02F].astype(np.int32).copy()
        for n in range(3, 8):
            m.advance(t_line + FETCH[n][1])
            sp.fetch(m.mem, n, ptrs)
        sp.shown = list(sp.row)
        sp.row = [None] * 8
        mem = m.advance(t_line + 14)
        ys = int(mem[0xD011] & 7)
        den = bool(int(mem[0xD011]) & 0x10)
        inframe = gl >= 0
        bad = inframe and 48 <= line <= 247 and (line & 7) == ys and den
        vc = vcbase
        if bad:
            display, rc = True, 0
        mem = m.advance(t_line + rl["regs_cycle"])
        if bad:
            vm = (int(mem[0xD018]) >> 4) * 0x400
            buf = (vic(mem, vm + (vc + np.arange(40)) % 1024).copy(),
                   mem[0xD800 + (vc + np.arange(40)) % 1024].copy())
            if rl["pointer"] == "bad line":
                ptrs = vic(mem, vm + 0x3F8 + np.arange(8)).copy()
        mem = m.advance(t_line + rl["dma_off"])
        for n in range(8):
            if sp.dma[n]:
                sp.mcbase[n] += 3
                if sp.mcbase[n] >= 63:
                    sp.dma[n] = sp.display[n] = False
        y = line - line0
        if inframe and 0 <= y < h:
            row = paint_line(m, mem, base, t_line, line, display, rc, vc, buf, sp, trace)
            out[y] = row[DEBUG0 - xoff: DEBUG0 - xoff + w]
        if inframe:
            if display:
                vc += 40
            if rc == 7:
                vcbase = vc
                display = bad
            if display:
                rc = (rc + 1) & 7
        for c in rl["ycmp"]:
            mem = m.advance(t_line + c)
            for n in range(8):
                if (int(mem[0xD015]) >> n & 1 and int(mem[0xD001 + 2 * n]) == line & 255
                        and not sp.dma[n]):
                    sp.dma[n], sp.mcbase[n] = True, 0
                    sp.start[n] = gl
                    if trace is not None and gl >= 0:
                        trace.setdefault("starts", []).append((n, line))
        mem = m.advance(t_line + rl["mc_load"])
        for n in range(8):
            sp.mc[n] = sp.mcbase[n]
            if sp.dma[n] and int(mem[0xD001 + 2 * n]) == line & 255:
                sp.display[n] = True
        for n in range(3):
            m.advance(t_line + FETCH[n][1])
            sp.fetch(m.mem, n, ptrs)
    return out


def paint_line(m, mem, base, t_line, line, display, rc, vc, buf, sp, trace=None):
    """a whole line in debug columns 0-503"""
    X = (np.arange(504) - DEBUG0) % 504
    d020 = m.stores(t_line + 1, t_line + 64, {0xD020})
    row = M29.column_values(int(base[0x20]) & 15, d020, t_line, 1).astype(np.uint8)
    rsel = int(mem[0xD011]) & 8
    top, bottom = (51, 250) if rsel else (55, 246)
    if not top <= line <= bottom:
        return row
    x = int(mem[0xD016] & 7)
    ecm, bmm = bool(int(mem[0xD011]) & 0x40), bool(int(mem[0xD011]) & 0x20)
    mcm = bool(int(mem[0xD016]) & 0x10)
    assert not ecm
    csel = int(mem[0xD016]) & 8
    left, right = (24, 343) if csel else (31, 334)
    inside = (X >= left) & (X <= right)
    bg = int(mem[0xD021]) & 15
    p_ = X - 24 - x
    ok = (p_ >= 0) & (p_ < 320)
    c = np.where(ok, p_ // 8, 0)
    bit = np.where(ok, p_ % 8, 0)
    if display:
        codes, cols = buf
        codes, cols = codes.astype(int)[c], cols.astype(int)[c] & 15
        if bmm:
            bb = (int(mem[0xD018]) & 0x08) * 0x400
            byte = vic(mem, bb + 8 * ((vc + c) % 1024) + rc).astype(int)
        else:
            cb = (int(mem[0xD018]) & 0x0E) * 0x400
            byte = vic(mem, cb + 8 * codes + rc).astype(int)
    else:
        byte = np.full(504, int(vic(mem, 0x3FFF)))
        codes = cols = np.zeros(504, int)
        ok = np.ones(504, bool)
    hb = (byte >> (7 - bit)) & 1
    pair = (byte >> (6 - 2 * (bit // 2))) & 3
    if bmm and mcm:
        px = np.select([pair == 0, pair == 1, pair == 2], [bg, codes >> 4, codes & 15], cols)
    elif bmm:
        px = np.where(hb == 1, codes >> 4, codes & 15)
    elif mcm:
        shared = np.array([bg, int(mem[0xD022]) & 15, int(mem[0xD023]) & 15, 0])
        px = np.where(cols >= 8, np.where(pair == 3, cols & 7, shared[pair]),
                      np.where(hb == 1, cols & 7, bg))
    else:
        px = np.where(hb == 1, cols, bg)
    if not display:
        px = np.where(hb == 1, 0, bg)
    px = np.where(ok, px, bg).astype(np.uint8)
    for n in reversed(range(8)):
        if sp.shown[n] is None or not sp.shown[n][1]:
            continue
        data, _disp, began = sp.shown[n]
        xs = m.stores(t_line + 1, t_line + 64, {0xD000 + 2 * n, 0xD010})
        lo = M29.column_values(int(base[2 * n]), [s for s in xs if s[1] != 0xD010], t_line, 8)
        hi = M29.column_values(int(base[0x10]), [s for s in xs if s[1] == 0xD010], t_line, 8)
        sx = lo + 256 * (hi >> n & 1)
        starts = np.nonzero(sx == X)[0]
        if not len(starts):
            continue
        s0 = starts[0]
        if trace is not None:
            trace.setdefault("rows", []).append((n, line, int(X[s0]), began % LINES))
        cs = m.stores(t_line + 1, t_line + 64, {0xD027 + n})
        col = M29.column_values(int(base[0x27 + n]) & 15, cs, t_line, 1) & 15
        bits = np.unpackbits(np.frombuffer(data, np.uint8))
        for b in np.nonzero(bits)[0]:
            d = s0 + b
            if d < 504:
                px[d] = col[d]
    row[inside] = px[inside]
    return row


def shot(name):
    return V.shot(os.path.join(SHOTS, name + ".png"))


def wrong(name, rules=None):
    return int((paint(name, rules) != shot(name)).sum())


# --------------------------------------------------------------------------- the measures

WX, WY = MM.WINDOW_X0, MM.WINDOW_Y0
GREY = np.array(MM.GREY)


def window(a):
    return a[WY:WY + 200, WX:WX + 320]


def line_y(line):
    """the row of a photograph for a raster line"""
    return line - GEOMETRY["normal"][2]


def execs(name, label):
    lab = C.labels(prog_of(name))
    return [(ln, c) for k, a, ln, c, _v, _t in stops(name) if k == "exec" and a == lab[label]]


def store_at(name, addr, after=None):
    """(line, cycle) of each store to addr in the photograph's frame, as the
    book counts cycles: the monitor's clock is the cycle after the write"""
    f = photo_frame(name)
    out = []
    for k, a, ln, c, v, t in stops(name):
        if k == "store" and a == addr and t // FRAME in (f - 1, f):
            out.append((ln, c, v, t // FRAME - f))
    return out


def sprites_measures(name):
    """the swaps, the moves of Y, and the pixels one pixel wide"""
    sw = [(ln, c, v) for ln, c, v, f in store_at(name, 0xD018) if f == 0]
    ymoves = [(ln, c, v) for ln, c, v, f in store_at(name, 0xD001) if f == 0]
    return {"swaps": sw, "y": ymoves}


def one_wide(a):
    """pixels whose left and right neighbours are both of another colour"""
    w = window(a)
    return int(((w[:, 1:-1] != w[:, :-2]) & (w[:, 1:-1] != w[:, 2:])).sum())


def overlay_measures():
    a = shot("overlay")
    planet = MC.decode(open(os.path.join(HERE, "planet.koa"), "rb").read()).repeat(2, axis=1)
    w = window(a)
    rows = range(G.OVER_Y + 1 - 51, G.OVER_Y + 1 - 51 + G.ROW_H)
    five = 0
    for r in range(25):
        for c in range(40):
            cell = w[8 * r:8 * r + 8, 8 * c:8 * c + 8]
            if len(set(cell.ravel().tolist())) == 5:
                five += 1
    pw = np.where(w != planet)
    return {"one_wide": one_wide(a),
            "one_wide_planet": int(((planet[:, 1:-1] != planet[:, :-2])
                                    & (planet[:, 1:-1] != planet[:, 2:])).sum()),
            "cells_five": five,
            "sprite_pixels": int(len(pw[0])),
            "sprite_lines": [int(pw[0].min()) + 51, int(pw[0].max()) + 51],
            "rows": [rows.start + 51, rows.stop - 1 + 51]}


def rows_measures():
    out = {}
    for name in ("rows", "early"):
        sm = sprites_measures(name)
        out[name] = {"swaps": [[ln, c] for ln, c, _v in sm["swaps"]
                               if 51 <= ln <= 250],
                     "moves": sorted({ln for ln, c, _v in sm["y"] if 51 <= ln <= 250})}
    a, b = shot("rows"), shot("early")
    d = np.nonzero(a != b)
    out["early_lines"] = sorted({int(y) + GEOMETRY["normal"][2] for y in d[0]})
    out["early_pixels"] = int(len(d[0]))
    # the window for a swap, by the model's rules (a store is seen from the
    # cycle after it): from sprite 7's pointer read, in cycle 9 of the row's last
    # line, which must still see the old screen, to the cycle before sprite 0's,
    # in cycle 58 of the same line, which must see the new
    out["window"] = [FETCH[7][1], FETCH[0][1] - 1]
    out["reads"] = {n: FETCH[n][1] for n in range(8)}
    out["ys"] = G.YS
    return out


def bands(name):
    """interlace and flicker: for each band, the colour and the grey of the
    three blocks in the photograph"""
    a = window(shot(name))
    out = []
    for k in range(len(G.PAIRS)):
        y = G.BAND_TOP + G.BAND_H * k + 2
        row = []
        for blk in range(3):
            x = 2 * (G.BLOCKS[blk] + 4)
            v = int(a[y, x])
            assert (a[y:y + G.BAND_H - 8, x:x + 40] == v).all()
            row.append(v)
        out.append(row)
    return out


def interlace_measures():
    out = {}
    for prog, pairs in (("interlace", G.PAIRS), ("flicker", G.FLICKER)):
        f0, f1 = bands(f"{prog}128"), bands(f"{prog}129")
        ga = grey_photo(f"{prog}128")
        gb = grey_photo(f"{prog}129")
        out[prog] = {"pairs": pairs, "frames": [f0, f1],
                     "grey_same": bool((ga == gb).all()),
                     "grey_pixels": int((ga != gb).sum()),
                     "colour_pixels": int((shot(f"{prog}128") != shot(f"{prog}129")).sum()),
                     "flicker": [abs(int(GREY[a]) - int(GREY[b])) for a, b in pairs]}
    return out


def grey_photo(name):
    return GREY[shot(name)]


def dither_measures():
    g = window(grey_photo("dither"))
    w = window(shot("dither"))
    a = g[:, 2 * G.PANEL_A[0]:2 * G.PANEL_A[1]]
    levels = sorted({int(v) for v in a.ravel()})
    b = g[:, 2 * G.PANEL_B[0]:2 * G.PANEL_B[1]]
    steps = []
    for s in range(G.STEPS):
        y0, y1 = -(-200 * s // G.STEPS), -(-200 * (s + 1) // G.STEPS)
        steps.append(round(float(b[y0:y1].mean()), 2))
    pairs = []
    for k, (p, q) in enumerate(G.PAIRS):
        y0 = G.PAIR_TOP + G.PAIR_H * k
        x0, x1 = 2 * G.PANEL_C[0], 2 * (G.PANEL_C[0] + (G.PANEL_C[1] - G.PANEL_C[0])
                                       // G.PAIR_STEPS * G.PAIR_STEPS)
        cg = g[y0:y0 + G.PAIR_H - 4, x0:x1]
        cc = w[y0:y0 + G.PAIR_H - 4, x0:x1]
        pairs.append({"pair": [p, q], "greys": sorted({int(v) for v in cg.ravel()}),
                      "colours": sorted({int(v) for v in cc.ravel()})})
    return {"levels": levels, "steps": steps,
            "increasing": all(x < y for x, y in zip(steps, steps[1:])),
            "pairs": pairs}


def mixed_measures():
    lab = C.labels("mixed")
    out = {}
    for what, label in (("hires", "hires"), ("text", "text")):
        e = execs("mixed", label)
        out[what] = {"entry": [list(x) for x in e]}
    st = []
    for addr in (0xD011, 0xD016, 0xD018, 0xD021):
        for ln, c, v, f in store_at("mixed", addr):
            if f == 0 and 51 <= ln <= 250:
                st.append([ln, c, f"${addr:04X}", v])
    out["stores"] = sorted(st)
    out["lines"] = G.MIXED_LINES
    a = shot("mixed")
    out["first_hires"] = G.TOP + 8 * G.HIRES_ROWS[0]
    out["first_text"] = G.TOP + 8 * G.TEXT_ROWS[0]
    out["window"] = [57, 11]            # cycles 57-63 of the line, 1-11 of the next
    return out


def cost():
    m21 = json.load(open(os.path.join(ROOT, "ch21", "meas21.json")))
    eight = m21["meters"]["meters"]["spr8"]
    assert eight["sprites"] == "11111111"
    return {"sprite_line": eight["sprite_line"], "rows_lines": G.ROWS * G.ROW_H,
            "rows_cycles": eight["sprite_line"] * G.ROWS * G.ROW_H,
            "overlay_cycles": eight["sprite_line"] * G.ROW_H, "frame": FRAME}


def main():
    res = {"versions": versions(), "wrong": {}, "moved": {}}
    for name in C.JOBS:
        res["wrong"][name] = wrong(name)
    for what, (name, r) in MOVED.items():
        res["moved"][what] = {"photo": name, "wrong": wrong(name, r)}
        assert res["moved"][what]["wrong"] > 0, what
    res["overlay"] = overlay_measures()
    res["rows"] = rows_measures()
    res["interlace"] = interlace_measures()
    res["dither"] = dither_measures()
    res["mixed"] = mixed_measures()
    res["cost"] = cost()
    with open(os.path.join(HERE, "meas35.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res[k] for k in ("wrong", "moved")}, indent=1))
    assert not any(res["wrong"].values())


if __name__ == "__main__":
    main()
