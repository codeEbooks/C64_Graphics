#!/usr/bin/env python3
"""meas09.py -- the measurements of chapter 9, "Custom characters".

    python3 meas09.py            (after cap09.py)

Writes meas09.json. The part "versions" changes from computer to computer,
the rest must not. The same two models as chapter 8:

  * tools/vicmem.py draws, from the RAM and the Color RAM that VICE's
    monitor saved, the photograph each program should give; every
    photograph is compared with it pixel by pixel. For the programs that
    run for ever, the RAM saved before the first frame is carried forward,
    frame by frame, by a model of what the program changes, written here;
  * tools/sim6502.py runs the book's own routines cycle by cycle, with the
    VIC-II's bad lines, and must reach every measured label at the clock
    the monitor printed.

The bands in the border of the debug photographs are drawn from the clocks,
with chapter 23's rule: a write in cycle t shows from pixel 8 (t + 1) + 1
of the frame.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch08"))
import gen09 as G                # noqa: E402
import cap09 as C                # noqa: E402
import glyphs as GL              # noqa: E402
import meas as M                 # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = re.compile(r"Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+\s*\n"
                  r"(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?-\s+A:([0-9A-F]{2}) X:([0-9A-F]{2}) "
                  r"Y:([0-9A-F]{2}) SP:([0-9a-f]{2}).*?(\d+)\s*$", re.M)
K = 1                                       # chapter 23: pixel 8 (t + 1) + K
WRITE_AT = {"before": -1, "back": 5}        # sta BORDER just before a label; lda/sta after back
ROM = None


def rom():
    global ROM
    if ROM is None:
        ROM = V.rom("chargen")
    return ROM


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def stops(job):
    """[(address, clock, a, x, y, sp)] of every stop of the monitor, in order"""
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    return [(int(a, 16), int(clock), int(ra, 16), int(rx, 16), int(ry, 16), int(sp, 16))
            for a, _l, _c, ra, rx, ry, sp, clock in STOP.findall(log)]


def clocks(job):
    """{label: [clock, ...]} for the labels the job traced; the KERNAL's
    interrupt handler as "irq" """
    prog, *_r, trace = C.JOBS[job]
    lab = C.labels(prog)
    names = {}
    for t in trace:                                 # two labels can share an address
        names.setdefault(lab[t], []).append(t)
    names[C.IRQ] = ["irq"]
    out = {}
    for a, clock, *_regs in stops(job):
        for name in names.get(a, []):
            seen = out.setdefault(name, [])
            if not seen or seen[-1] != clock:       # one stop for each breakpoint there
                seen.append(clock)
    return out


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    assert len(col) == 1026 and col[:2] == b"\x00\xd8"
    return bytearray(ram), [b & 15 for b in col[2:]]


def model_photo(ram, col, d018, background, border):
    return V.photo(V.text(V.view(bytes(ram), 0), d018, col, background), border)


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def simulate(prog, start, labels, until, regs=None, ram=None):
    """sim6502 from `start` (the monitor's clock) at the label `regs`
    gives, or at $0810, until the time `until`: {label: [time, ...]}"""
    lab = C.labels(prog)
    where = {}
    for k in labels:
        where.setdefault(lab[k], []).append(k)
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    m.ram[1] = 0x37                                   # $01 after power-on
    for a, v in (ram or {}).items():
        m.ram[a] = v
    m.pc, m.t = 0x810, start
    for k, v in (regs or {}).items():
        setattr(m, k, v)
    out = {}
    while m.t < until:
        for name in where.get(m.pc, []):
            out.setdefault(name, []).append(m.t)
        m.step()
    return out, m


def stolen(m, a, b):
    return sum(v for k, v in m.waited.items() if a // m.cyc <= k < b // m.cyc + 1)


def spans(k, a, b):
    """the cycles from each `a` to the `b` after it"""
    out = []
    for t in k.get(a, []):
        later = [u for u in k.get(b, []) if u > t]
        if later:
            out.append(later[0] - t)
    return out


def check_sim(prog, k, labels, upto):
    """sim6502 from `start` must reach every label at the monitor's clocks,
    up to the clock `upto`"""
    sim, m = simulate(prog, k["start"][0], labels, upto + 1)
    for name in labels:
        got = [t for t in sim.get(name, []) if t <= upto]
        want = [t for t in k.get(name, []) if t <= upto]
        assert got == want, (prog, name, got[:4], want[:4])
    return sim, m


# --- 9.1 eight bytes a glyph --------------------------------------------------------------
def glyph():
    ram, col = memory("glyph")
    lab = C.labels("glyph")
    buf = bytes(ram[lab["buf"]:lab["buf"] + 8 * len(G.SHOWN)])
    out = {"glyphs": []}
    for n, (code, what) in enumerate(G.SHOWN):
        b = buf[8 * n:8 * n + 8]
        assert b == rom()[8 * code:8 * code + 8], code
        out["glyphs"].append({"code": code, "what": what, "address": 0xD000 + 8 * code,
                              "bytes": [int(x) for x in b],
                              "rows": [f"{x:08b}" for x in b]})
    a, ra = rom()[8:16], rom()[8 * 0x81:8 * 0x81 + 8]
    out["reverse_is_inverse"] = all(x ^ 0xFF == y for x, y in zip(a, ra))
    out["wrong"] = V.wrong(model_photo(ram, col, 0x15, G.PAPER, G.BORDER_GREY), shot("glyph"))
    assert out["wrong"] == 0
    return out


def copy():
    ram, col = memory("copy")
    k = clocks("copy")
    labels = ["copy1", "copy1_end", "copy2", "copy2_end"]
    sim, m = check_sim("copy", k, labels, k["copy2_end"][0])
    out = {"same_3000": bytes(ram[G.SET:G.SET + 0x800]) == rom()[:0x800],
           "same_3800": bytes(ram[G.FAST:G.FAST + 0x800]) == rom()[:0x800]}
    assert out["same_3000"] and out["same_3800"]
    for n in ("copy1", "copy2"):
        t0, t1 = k[n][0], k[n + "_end"][0]
        out[n] = {"cycles": t1 - t0, "stolen": stolen(m, t0, t1), "frames": (t1 - t0) / M.FRAME_PAL,
                  "lines": (t1 - t0) / M.CYCLES_PER_LINE_PAL}
    lab = C.labels("copy")                          # copyrom, copyfast, page: in this order
    out["copy1"]["bytes"] = lab["copyfast"] - lab["copyrom"]
    out["copy2"]["bytes"] = lab["page"] - lab["copyfast"]
    out["simulated"] = True
    out["wrong"] = V.wrong(model_photo(ram, col, G.MEMPTR_SET, G.PAPER, G.BORDER_GREY),
                           shot("copy"))
    assert out["wrong"] == 0
    ch8 = os.path.join(HERE, "..", "ch08", "shots", "codes.png")
    out["same_as_ch08_codes"] = sha(ch8) == sha(os.path.join(SHOTS, "copy.png"))
    a8, a9 = V.shot(ch8), shot("copy")
    out["pixels_differ_from_ch08"] = V.wrong(a8, a9)
    return out


# --- 9.2 and 9.3 our glyphs ------------------------------------------------------------------
BAD_INPUTS = [
    ("a row of seven", "glyph $40 brick\n#######\n" + "########\n" * 7),
    ("a stray character", "glyph $40 brick\n" + "########\n" * 3 + "###o####\n" + "########\n" * 4),
    ("a glyph of seven rows", "glyph $40 brick\n" + "########\n" * 7 + "glyph $41 grass\n"
     + "########\n" * 8),
    ("a gap in the codes", "glyph $40 brick\n" + "########\n" * 8 + "glyph $42 earth\n"
     + "########\n" * 8),
    ("a row before any glyph", "########\nglyph $40 brick\n" + "########\n" * 8),
    ("a code too large", "glyph $140 brick\n" + "########\n" * 8),
]


def errors():
    out = []
    for what, src in BAD_INPUTS:
        try:
            GL.parse_text(src, "tiles.txt")
            msg = None
        except GL.GlyphError as e:
            msg = str(e)
        assert msg, what
        out.append({"mistake": what, "message": msg})
    with tempfile.TemporaryDirectory() as td:
        from PIL import Image
        p = os.path.join(td, "tiles.png")
        Image.new("RGB", (70, 16), (255, 255, 255)).save(p)
        for what, img in (("a picture 70 pixels wide", None), ("a picture of three colours", 3)):
            if img:
                im = Image.new("RGB", (64, 16), (255, 255, 255))
                im.putpixel((0, 0), (0, 0, 0))
                im.putpixel((1, 0), (128, 128, 128))
                im.save(p)
            try:
                GL.parse_png(p, 0x40)
                msg = None
            except GL.GlyphError as e:
                msg = str(e).replace(td + os.sep, "")
            assert msg, what
            out.append({"mistake": what, "message": msg})
    return out


def round_trip():
    """text -> bytes -> text -> bytes; text -> picture -> bytes; the tool on
    the command line, as the book prints it"""
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for name in ("digits", "tiles"):
            src = os.path.join(HERE, name + ".txt")
            first, g = GL.parse_text(open(src).read(), name)
            data = GL.to_bytes(g)
            assert data == open(os.path.join(HERE, name + ".bin"), "rb").read()
            again = GL.to_bytes(GL.parse_text(GL.to_text(g), "again")[1])
            png = os.path.join(td, name + ".png")
            GL.to_png(g, png)
            from_png = GL.to_bytes(GL.parse_png(png, first)[1])
            binf = os.path.join(td, name + ".bin")
            r = subprocess.run([sys.executable, os.path.join(HERE, "..", "tools", "glyphs.py"),
                                src, "-o", binf], capture_output=True, text=True)
            out[name] = {"first": first, "glyphs": len(g), "bytes": len(data),
                         "text_again": again == data, "png_again": from_png == data,
                         "command": r.returncode == 0 and open(binf, "rb").read() == data}
            assert all(out[name][x] for x in ("text_again", "png_again", "command")), out[name]
    return out


def partial():
    ram, col = memory("partial")
    k = clocks("partial")
    sim, m = check_sim("partial", k, ["ours", "ours_end"], k["ours_end"][0])
    want = bytearray(rom()[:0x800])
    for first, glyphs in ((G.DIGITS_FIRST, G.DIGITS), (G.TILES_FIRST, G.TILES_GLYPHS)):
        data = GL.to_bytes(glyphs)
        want[8 * first:8 * first + len(data)] = data
    assert bytes(ram[G.SET:G.SET + 0x800]) == bytes(want)
    ours = {G.DIGITS_FIRST + i for i in range(len(G.DIGITS))} | \
        {G.TILES_FIRST + i for i in range(len(G.TILES_GLYPHS))}
    out = {"set_right": True, "ours": len(ours), "rom_kept": 256 - len(ours),
           "cycles": k["ours_end"][0] - k["ours"][0],
           "bytes": 8 * len(ours)}
    out["wrong"] = V.wrong(model_photo(ram, col, G.MEMPTR_SET, G.PAPER, G.BORDER_GREY),
                           shot("partial"))
    assert out["wrong"] == 0
    # every glyph of ours, in the photograph, against the tool's own picture
    photo = V.window_of(shot("partial"))
    bad = 0
    with tempfile.TemporaryDirectory() as td:
        for first, glyphs in ((G.DIGITS_FIRST, G.DIGITS), (G.TILES_FIRST, G.TILES_GLYPHS)):
            p = os.path.join(td, "g.png")
            GL.to_png(glyphs, p)
            pic = np.array(__import__("PIL.Image").Image.open(p).convert("L"))
            for i, (code, _l, _rows) in enumerate(glyphs):
                r, c = G8_GRID(code)
                cell = photo[8 * r:8 * r + 8, 8 * c:8 * c + 8] == G.INK
                gx, gy = i, 0                       # one row: glyph i at x = 8 i
                tool = pic[8 * gy:8 * gy + 8, 8 * gx:8 * gx + 8] == 0
                bad += int((cell != tool).sum())
    out["tool_against_photo_wrong"] = bad
    assert bad == 0
    return out


def ours():
    """our glyphs drawn large: every cell of bits against the glyph's row"""
    ram, col = memory("ours")
    text_rows = {g[0]: g[2] for g in G.TILES_GLYPHS}
    bad = 0
    for k, (code, _n) in enumerate(G.OURS_SHOWN):
        c0, r0 = G.OURS_COL[k % 4], G.OURS_ROW[k // 4]
        for r in range(8):
            cells = ram[0x400 + 40 * (r0 + 1 + r) + c0:0x400 + 40 * (r0 + 1 + r) + c0 + 8]
            bits = "".join("1" if c == 0xA0 else "0" for c in cells)
            bad += int(int(bits, 2) != text_rows[code][r])
    out = {"glyphs": len(G.OURS_SHOWN), "rows_wrong": bad,
           "wrong": V.wrong(model_photo(ram, col, 0x15, G.PAPER, G.BORDER_GREY), shot("ours"))}
    assert bad == 0 and out["wrong"] == 0
    return out


def G8_GRID(code):
    """the cell of a code in chapter 8's grid: (row, column)"""
    import gen08
    return gen08.GRID_ROW + code // 16, gen08.GRID_COL + 2 * (code % 16)


def char_bases():
    """where a set can go in bank 0, and what the VIC-II finds there"""
    what = {0x0000: "zero page, stack, the screen at $0400", 0x0800: "the BASIC program",
            0x1000: "the ROM's set 1 (an image, chapter 6)",
            0x1800: "the ROM's set 2 (an image, chapter 6)",
            0x2000: "free RAM", 0x2800: "free RAM", 0x3000: "free RAM", 0x3800: "free RAM"}
    out = []
    for cb in range(8):
        d018 = 0x10 | cb << 1
        base = V.char_base(d018)
        out.append({"d018": d018, "base": base, "what": what[base]})
    return out


# --- 9.4 tiles ------------------------------------------------------------------------------
def rooms():
    out = {}
    screens = {}
    for prog in ("room", "hall"):
        ram, col = memory(prog)
        k = clocks(prog)
        sim, m = check_sim(prog, k, ["draw", "draw_end"], k["draw_end"][0])
        t0, t1 = k["draw"][0], k["draw_end"][0]
        lab = C.labels(prog)
        out[prog] = {"cycles": t1 - t0, "frames": (t1 - t0) / M.FRAME_PAL,
                     "stolen": stolen(m, t0, t1),
                     "wrong": V.wrong(model_photo(ram, col, G.MEMPTR_SET, G.ROOM_PAPER,
                                                  G.ROOM_BORDER), shot(prog))}
        assert out[prog]["wrong"] == 0
        screens[prog] = (bytes(ram[0x400:0x400 + 1000]), bytes(col[:1000]))
        out[prog]["draw_bytes"] = lab["draw_end"] - lab["draw"]
        if prog == "room":                          # copyrom, put, tile, page
            out["tile_bytes"] = lab["page"] - lab["tile"]
        else:                                       # copyrom, put, block, tile, page
            out["block_bytes"] = lab["tile"] - lab["block"]
    out["same_screen"] = screens["room"] == screens["hall"]
    out["same_photo"] = sha(os.path.join(SHOTS, "room.png")) == sha(os.path.join(SHOTS, "hall.png"))
    assert out["same_screen"] and out["same_photo"]
    # what the room is made of
    codes, cols = screens["room"]
    cells = list(codes[:960])
    nt, nb = len(G.TILES), len(G.BLOCKS)
    used = sorted(set(cells))
    out["tiles"] = nt
    out["blocks"] = nb
    out["glyphs_used"] = len(used)
    ours = set(range(G.DIGITS_FIRST, G.DIGITS_FIRST + len(G.DIGITS))) | \
        set(range(G.TILES_FIRST, G.TILES_FIRST + len(G.TILES_GLYPHS)))
    out["glyphs_ours"] = len(set(used) & ours)
    names = {g[0]: g[1].split(":")[0] for g in G.TILES_GLYPHS}
    out["glyph_cells"] = [{"code": c, "name": names.get(c, "space"), "cells": cells.count(c),
                           "tiles": [t[0] for t in G.TILES if c in t[1]]}
                          for c in used]
    out["memory"] = {
        "cells": {"map": 960 * 2, "tables": 0},
        "tiles": {"map": 240, "tables": 8 * nt},
        "blocks_of_tiles": {"map": 60, "tables": 4 * nb + 8 * nt},
        "blocks_of_cells": {"map": 60, "tables": 32 * nb},
    }
    for v in out["memory"].values():
        v["total"] = v["map"] + v["tables"]
    return out


# --- 9.5 animation ------------------------------------------------------------------------------
def anim_state(ram, n):
    """the RAM after n frames of animate, from the RAM before the first"""
    r = bytearray(ram)
    a = lambda code: G.SET + 8 * code              # noqa: E731
    for count in range(1, n + 1):
        c = count & 0xFF
        if c & 3 == 0:
            for i in range(8):
                b = r[a(G.SURF) + i]
                r[a(G.SURF) + i] = (b >> 1) | (b & 1) << 7
        if c & 1 == 0:
            for i in range(8):
                b = r[a(G.BELT) + i]
                r[a(G.BELT) + i] = ((b << 1) | (b >> 7)) & 0xFF
        f = bytes(r[a(G.FALL):a(G.FALL) + 8])
        r[a(G.FALL):a(G.FALL) + 8] = f[7:] + f[:7]
        if c & 3 == 2:
            src = a(G.FIRE_FRAMES[0]) + ((c & 0x0C) << 1)
            r[a(G.FIRE):a(G.FIRE) + 8] = r[src:src + 8]
        r[G.COUNT] = c
    return r


def band_model(events, frame, base):
    """the debug photograph's border, 504 x 312: `events` are (clock of the
    write, colour); the colour before the first is `base`"""
    w, h, _x0, _y0 = M.DEBUG_PAL
    lo = frame * M.FRAME_PAL
    p = np.arange(w * h)
    model = np.full(w * h, base, np.uint8)
    for t, colour in sorted(events):
        if lo - M.FRAME_PAL <= t < lo + M.FRAME_PAL:
            model[p >= 8 * (t - lo + 1) + K] = colour
    return model.reshape(h, w)


def border_mask(geometry):
    w, h, x0, y0 = geometry
    m = np.ones((h, w), bool)
    m[y0:y0 + 200, x0:x0 + 320] = False
    return m


def normal_from_debug(debug):
    """the normal view is part of the debug view"""
    W, H, X0, Y0 = M.GEOMETRY["pal", "normal"]
    _w, _h, x0, y0 = M.DEBUG_PAL
    return debug[y0 - Y0:y0 - Y0 + H, x0 - X0:x0 - X0 + W]


def loop_photo(job, state_fn, ram0, col, d018, paper, base, events_fn, frames):
    """a photograph of a program that runs for ever: the window from the RAM
    after the frames before it, the border from the clocks"""
    k = clocks(job)
    frame = frames - 1                              # -limitcycles N: frame N - 1
    lo = frame * M.FRAME_PAL
    first = k.get("go", k.get("go_a"))
    n = sum(1 for t in first if t < lo + M.WINDOW_LINE * M.CYCLES_PER_LINE_PAL)
    ram = state_fn(ram0, n)
    window = V.text(V.view(bytes(ram), 0), d018, col, paper)
    debug = band_model(events_fn(k), frame, base)
    _w, _h, x0, y0 = M.DEBUG_PAL
    debug[y0:y0 + 200, x0:x0 + 320] = window
    borders = C.JOBS[job][1]
    model = debug if borders == "debug" else normal_from_debug(debug)
    photo = shot(job)
    return {"frame": frame, "steps": n, "wrong": V.wrong(model, photo),
            "border_pixels": int(border_mask(M.DEBUG_PAL if borders == "debug"
                                             else M.GEOMETRY["pal", "normal"]).sum())}, ram


def anim_events(k):
    return ([(t + WRITE_AT["before"], G.BAND) for t in k["go"]]
            + [(t + WRITE_AT["back"], G.ROOM_BORDER) for t in k["back"]])


def anim():
    ram, col = memory("anim")
    k = clocks("anim")
    parts = ["water", "belt", "fall", "fire"]
    first_frames = sorted(k["back"])[3]
    sim, m = check_sim("anim", k, ["go", "back"] + parts + [p + "_end" for p in parts],
                       first_frames)
    out = {"simulated_frames": 4}
    for p in parts:
        s = spans(k, p, p + "_end")
        out[p] = {"min": min(s), "max": max(s), "runs": len(s)}
    s = spans(k, "go", "back")
    out["step"] = {"min": min(s), "max": max(s), "runs": len(s),
                   "lines_max": max(s) / M.CYCLES_PER_LINE_PAL}
    codes = list(ram[0x400:0x400 + 960])
    out["cells"] = {p: codes.count(c) for p, c in (("water", G.SURF), ("belt", G.BELT),
                                                     ("fall", G.FALL), ("fire", G.FIRE))}
    out["cells_moving"] = sum(out["cells"].values())
    photos = {}
    for job in ("anim", "anim_later", "anim_debug"):
        rec, _r = loop_photo(job, anim_state, ram, col, G.MEMPTR_SET, G.ROOM_PAPER,
                             G.ROOM_BORDER, anim_events, C.JOBS[job][2])
        photos[job] = rec
        assert rec["wrong"] == 0, (job, rec)
    out["photos"] = photos
    return out


# --- 9.6 moving objects --------------------------------------------------------------------------
def ball():
    return bytes(GL.to_bytes([g for g in G.TILES_GLYPHS if g[0] == G.BALL]))


def mover_state(ram, n):
    r = bytearray(ram)
    b = ball()
    span = G.LAST - G.FIRST + 1
    k = n - 1
    px, step = k % 8, k // 8
    cell = G.FIRST + step % span
    for name, row in (("a", G.ROW_A), ("b", G.ROW_B)):
        base = 0x400 + 40 * row
        for c in range(G.FIRST, G.LAST + 2):
            r[base + c] = 0x20
        r[base + cell], r[base + cell + 1] = G.CODES[name], G.CODES[name] + 1
        g = G.SET + 8 * G.CODES[name]
        for i in range(8):
            r[g + i] = b[i] >> px
            r[g + 8 + i] = (b[i] << (8 - px)) & 0xFF
    rows = G.BOTTOM_C - G.TOP_C + 1
    top = G.TOP_C + step % rows if False else G.TOP_C + (k // 8) % rows
    for rr in range(G.TOP_C, G.BOTTOM_C + 2):
        r[0x400 + 40 * rr + G.COL_C] = 0x20
    r[0x400 + 40 * top + G.COL_C] = G.CODES["c"]
    r[0x400 + 40 * (top + 1) + G.COL_C] = G.CODES["c"] + 1
    g = G.SET + 8 * G.CODES["c"]
    r[g:g + 16] = bytes(16)
    r[g + px:g + px + 8] = b
    r[G.ZP["a"][0]], r[G.ZP["a"][1]] = cell, px
    return r


def mover_events(k):
    return ([(t - 1, G.BANDS["a"]) for t in k["go_a"]] + [(t - 1, G.BANDS["b"]) for t in k["go_b"]]
            + [(t - 1, G.BANDS["c"]) for t in k["go_c"]]
            + [(t + WRITE_AT["back"], G.MOVER_BORDER) for t in k["back"]])


def mover():
    ram, col = memory("mover")
    k = clocks("mover")
    lab = C.labels("mover")
    upto = sorted(k["back"])[3]
    sim, m = check_sim("mover", k, ["pre", "pre_end", "go_a", "go_b", "go_c", "back"], upto)
    out = {"simulated_frames": 4, "pre": k["pre_end"][0] - k["pre"][0],
           "table_bytes": 128}
    # the table the program made, against the shifts done here
    b = ball()
    table = bytes(ram[G.TABLE:G.TABLE + 128])
    want = b"".join(bytes([x >> s for x in b]) + bytes([(x << (8 - s)) & 0xFF for x in b])
                    for s in range(8))
    assert table == want
    for name, a, z in (("a", "go_a", "go_b"), ("b", "go_b", "go_c"), ("c", "go_c", "back")):
        s = spans(k, a, z)
        out[name] = {"min": min(s), "max": max(s), "runs": len(s)}
    # each of a's costs with the shift it made
    out["a_by_shift"] = {}
    for t0, t1 in zip(k["go_a"], k["go_b"]):
        n = sum(1 for t in k["go_a"] if t <= t0)
        px = (n - 1) % 8
        out["a_by_shift"].setdefault(px, set()).add(t1 - t0)
    out["a_by_shift"] = {str(p): sorted(v) for p, v in sorted(out["a_by_shift"].items())}
    out["code_bytes"] = {"a": lab["move_b"] - lab["move_a"] + (lab["copyrom"] - lab["shift"]),
                         "b": lab["move_c"] - lab["move_b"], "c": lab["shift"] - lab["move_c"]}
    photos = {}
    for job in ("mover", "mover_later", "mover_debug"):
        rec, r = loop_photo(job, mover_state, ram, col, G.MEMPTR_SET, G.PAPER, G.MOVER_BORDER,
                            mover_events, C.JOBS[job][2])
        rec["a_cell"], rec["a_pixel"] = r[G.ZP["a"][0]], r[G.ZP["a"][1]]
        k_ = rec["steps"] - 1
        rec["c_row"] = G.TOP_C + (k_ // 8) % (G.BOTTOM_C - G.TOP_C + 1)
        rec["c_pixel"] = k_ % 8
        photos[job] = rec
        assert rec["wrong"] == 0, (job, rec)
    out["photos"] = photos
    return out


# --- Where it breaks ------------------------------------------------------------------------------
def irq_end(m, t):
    """the time the interrupt sequence, begun at t, reaches $FF48: two
    reads, three writes (the return address and the flags), two reads (the
    vector); a read waits while BA is low"""
    for c in "RRWWWRR":
        if c == "R":
            while m.ba_low(t):
                t += 1
        t += 1
    return t


def broken():
    k = clocks("broken")
    st = stops("broken")
    lab = C.labels("broken")
    copy_at = k["copy"][0]
    irqs = [s for s in st if s[0] == C.IRQ and s[1] > copy_at]
    before = [s[1] for s in st if s[0] == C.IRQ and s[1] < copy_at]
    normal = [b - a for a, b in zip(before, before[1:])]
    first = irqs[0]
    gaps = [b[1] - a[1] for a, b in zip(irqs, irqs[1:])]
    # the copy, cycle by cycle, from `copy`, to the instruction after which
    # the interrupt sequence ends at the first stop at $FF48
    m = S.Machine(os.path.join(HERE, "broken.prg"))
    m.ram[1] = 0x37
    m.ram[0xFD], m.ram[0xFE] = G.SET & 0xFF, G.SET >> 8
    m.pc, m.t, m.i = lab["copy"], copy_at, 0
    found = None
    while m.t < first[1]:
        if irq_end(m, m.t) == first[1]:
            found = (m.t, m.pc, m.a, m.x, m.y)
            break
        m.step()
    assert found, "the interrupt sequence does not end at the monitor's clock"
    t_irq, pc, a, x, y = found
    copied = (8 - x) * 256 + y
    regs = {"a": first[2], "x": first[3], "y": first[4]}
    assert (a, x, y) == (regs["a"], regs["x"], regs["y"]), (found, regs)
    ram = V.ram(os.path.join(SHOTS, "broken.bin"))
    got = bytes(ram[G.SET:G.SET + 0x800])
    assert got == rom()[:copied] + bytes(0x800 - copied)
    # the photograph: the window from the RAM at the last interrupt
    from_rom = sum(1 for c in range(256) if any(rom()[8 * c:8 * c + 8]))
    shown = sum(1 for c in range(256) if any(got[8 * c:8 * c + 8]))
    out = {"copy": copy_at, "first_irq": first[1], "cycles_to_irq": first[1] - copy_at,
           "irq_started_after": t_irq, "pc_interrupted": pc,
           "bytes_copied": copied, "glyphs_whole": copied // 8, "glyphs_drawn": shown,
           "glyphs_with_ink": from_rom,
           "stops_at_ff48": len(irqs), "handler_min": min(gaps), "handler_max": max(gaps),
           "normal_min": min(normal), "normal_max": max(normal), "normal_runs": len(before),
           "a_x_y": [regs["a"], regs["x"], regs["y"]],
           "same_registers_every_time": all((s[2], s[3], s[4]) == (a, x, y) for s in irqs),
           "done_reached": "done" in k,
           "photos_same": sha(os.path.join(SHOTS, "broken.png"))
           == sha(os.path.join(SHOTS, "broken_minute.png")),
           "minute_frames": C.MINUTE - C.BROKEN}
    lo = (C.BROKEN - 1) * M.FRAME_PAL
    out["irqs_in_last_frame"] = sum(1 for s in irqs if lo <= s[1] < lo + M.FRAME_PAL)
    col = [0] * 1000
    model = V.photo(V.text(V.view(ram, 0), G.MEMPTR_SET, col, G.PAPER), G.BORDER_GREY)
    out["wrong"] = V.wrong(model, shot("broken"))
    assert out["wrong"] == 0 and out["photos_same"] and not out["done_reached"]
    assert out["same_registers_every_time"]
    return out


def main():
    out = {"versions": versions(), "glyph": glyph(), "copy": copy(), "errors": errors(),
           "round_trip": round_trip(), "partial": partial(), "ours": ours(), "char_bases": char_bases(),
           "rooms": rooms(), "anim": anim(), "mover": mover(), "broken": broken()}
    with open(os.path.join(HERE, "meas09.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions", "errors")},
                     indent=None)[:3000])


if __name__ == "__main__":
    main()
