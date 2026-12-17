#!/usr/bin/env python3
"""meas10.py -- the measurements of chapter 10, "Multicolour and extended
background: two more character modes, and three that show nothing".

    python3 meas10.py            (after cap10.py)

Writes meas10.json. The part "versions" changes from computer to computer,
the rest must not. The two models of chapters 8 and 9:

  * tools/vicmem.py draws, from the RAM, the Color RAM and the registers
    that VICE's monitor saved, the photograph each program should give, in
    any of the eight combinations of ECM, BMM and MCM, with the sprites in
    front of the foreground or behind it; it also says which sprites touch
    the foreground, which is what $D01F holds;
  * tools/sim6502.py runs the programs cycle by cycle, with the VIC-II's bad
    lines, and must reach every measured label at the clock the monitor
    printed.

And tools/glyphs.py: its picture of each multicolour glyph must be the
glyph as VICE shows it, pixel for pixel.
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
import gen10 as G                # noqa: E402
import cap10 as C                # noqa: E402
import glyphs as GL              # noqa: E402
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
    for t in trace:                                 # two labels can share an address
        names.setdefault(lab[t], []).append(t)
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = {}
    for a, _l, _c, _ra, _rx, _ry, _sp, clock in STOP.findall(log):
        for name in names.get(int(a, 16), []):
            seen = out.setdefault(name, [])
            if not seen or seen[-1] != int(clock):  # one stop for each breakpoint there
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
    assert len(col) == 1026 and col[:2] == b"\x00\xd8"
    assert len(vic) == 66 and vic[:2] == b"\x00\xd0"
    return bytes(ram), [b & 15 for b in col[2:]], vic[2:]


def sprites_of(v, vic):
    """the enabled sprites, as vicmem.photo wants them, from the registers"""
    out = []
    for n in range(8):
        if vic[0x15] & 1 << n:
            bits, _block = V.sprite(v, vic[0x18], n)
            x = vic[2 * n] + 256 * (vic[0x10] >> n & 1)
            out.append((bits, x, vic[2 * n + 1], vic[0x27 + n] & 15, bool(vic[0x1D] >> n & 1),
                        bool(vic[0x17] >> n & 1), bool(vic[0x1B] >> n & 1)))
    return out


def model(job, window=None):
    """the photograph the RAM, Color RAM and registers say, and the
    foreground; with DEN at 0 the border covers everything, sprites too"""
    ram, col, vic = memory(job)
    v = V.view(ram, 0)
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    if window is not None:
        win, fg = window(win, fg)
    spr = sprites_of(v, vic)
    if not vic[0x11] & G.DEN:
        w, h, _x, _y = M.GEOMETRY["pal", "normal"]
        return np.full((h, w), vic[0x20] & 15, np.uint8), np.zeros_like(fg), spr
    return V.photo(win, vic[0x20] & 15, spr, fg), fg, spr


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def simulate(prog, start, labels, until):
    """sim6502 from $0810 at the clock of `start`, until `until`:
    {label: [time, ...]}"""
    lab = C.labels(prog)
    at = {}
    for k in labels:
        at.setdefault(lab[k], []).append(k)
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    m.ram[1] = 0x37                                   # $01 after power-on
    m.pc, m.t = 0x810, start
    out = {}
    while m.t < until:
        for name in at.get(m.pc, []):
            out.setdefault(name, []).append(m.t)
        m.step()
    return out, m


def check_sim(prog, k, labels, upto):
    sim, m = simulate(prog, k["start"][0], labels, upto + 1)
    for name in labels:
        got = [t for t in sim.get(name, []) if t <= upto]
        want = [t for t in k.get(name, []) if t <= upto]
        assert got == want, (prog, name, got[:4], want[:4])
    return sim, m


def stolen(m, a, b):
    return sum(v for k, v in m.waited.items() if a // m.cyc <= k < b // m.cyc + 1)


def cell_pixels(a, row, col, y=0):
    """the 8 pixels of row y of a cell of the window, as colour numbers"""
    win = V.window_of(a)
    return [int(p) for p in win[8 * row + y, 8 * col:8 * col + 8]]


# --- 10.1 and 10.2 -------------------------------------------------------------------------
def cells():
    ram, col, vic = memory("cells")
    photo, _fg, _s = model("cells")
    a = shot("cells")
    out = {"wrong": V.wrong(photo, a), "shared": [vic[0x21] & 15, vic[0x22] & 15, vic[0x23] & 15],
           "ctrl2": vic[0x16], "blocks": []}
    assert out["wrong"] == 0
    for k in range(16):
        row, column = G.block_at(k)
        px = cell_pixels(a, row, column)
        same = all(cell_pixels(a, row + r, column + c, y) == px
                   for r in range(G.BLOCK_H) for c in range(G.BLOCK_W) for y in range(8))
        out["blocks"].append({"colour_ram": k, "multicolour": k >= 8, "pixels": px,
                              "every_row_the_same": same})
        assert same
    shared = out["shared"]
    for b in out["blocks"]:                         # what the chapter says, checked on the photo
        k = b["colour_ram"]
        if k < 8:
            assert b["pixels"] == [k if (G.STRIPES >> (7 - x)) & 1 else shared[0] for x in range(8)]
        else:
            assert b["pixels"] == [shared[0]] * 2 + [shared[1]] * 2 + [shared[2]] * 2 + [k - 8] * 2
    out["lines"] = []
    for row, colour, s in G.CELLS_LINES:
        cols = sorted({int(p) for p in V.window_of(a)[8 * row:8 * row + 8, :8 * len(s)].reshape(-1)})
        out["lines"].append({"row": row, "colour_ram": colour, "text": s, "colours_seen": cols})
    return out


# --- 10.3 ------------------------------------------------------------------------------
def mc_glyph_pictures():
    """tools/glyphs.py's own picture of every glyph of mctiles.txt, as
    colour numbers: {code: 8 x 8}, for each of the eight colours of its own"""
    with tempfile.TemporaryDirectory() as td:
        out = {}
        for c in range(8):
            gl = [(code, label, rows, c) for code, label, rows, _c in G.MC_GLYPHS]
            p = os.path.join(td, f"g{c}.png")
            GL.mc_to_png(G.SHARED, gl, p)
            img = V.shot(p)
            for i, (code, *_r) in enumerate(gl):
                out[code, c] = img[:, 8 * i:8 * i + 8]
    return out


def round_trips():
    out = {}
    text = open(os.path.join(HERE, "mctiles.txt")).read()
    shared, first, glyphs = GL.parse_mc_text(text, "mctiles.txt")
    data = GL.to_bytes(glyphs)
    s2, f2, g2 = GL.parse_mc_text(GL.mc_to_text(shared, glyphs), "again")
    out["text_again"] = (s2, f2, [g[2:] for g in g2]) == (shared, first, [g[2:] for g in glyphs])
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "mctiles.png")
        GL.mc_to_png(shared, glyphs, p)
        _s, _f, g3 = GL.parse_mc_png(p, first, shared)
        out["png_again"] = [g[2:] for g in g3] == [g[2:] for g in glyphs]
        b = os.path.join(td, "mctiles.bin")
        subprocess.run([sys.executable, os.path.join(HERE, "..", "tools", "glyphs.py"),
                        os.path.join(HERE, "mctiles.txt"), "-o", b], check=True)
        out["command"] = open(b, "rb").read() == open(os.path.join(HERE, "mctiles.bin"), "rb").read()
        out["png_size"] = list(GL.Image.open(p).size)
    out.update({"glyphs": len(glyphs), "bytes": len(data), "first": first, "shared": shared,
                "colours": {f"{g[0]:02x}": g[3] for g in glyphs}})
    assert out["text_again"] and out["png_again"] and out["command"]
    return out


BRICK = """shared 0 9 12
glyph $40 brick colour 2
##b#
##b#
aaba
bbbb
b###
b###
baaa
bbbb
"""


def mc_errors():
    """each mistake, and what glyphs.py says of it"""
    cases = [("a row of eight, as in hires", BRICK.replace("##b#\n##b#", "##b#\n####b###", 1)),
             ("a stray character", BRICK.replace("aaba", "aaca")),
             ("a glyph with no colour", BRICK.replace(" colour 2", "")),
             ("a colour of 8 or more", BRICK.replace("colour 2", "colour 10"))]
    out = []
    for what, t in cases:
        try:
            GL.parse_mc_text(t, "mctiles.txt")
            msg = None
        except GL.GlyphError as e:
            msg = str(e)
        out.append({"mistake": what, "message": msg})
    shared, first, glyphs = GL.parse_mc_text(BRICK, "brick")
    rgb = GL._palette()
    with tempfile.TemporaryDirectory() as td:
        base = os.path.join(td, "base.png")
        GL.mc_to_png(shared, glyphs, base)

        def bad(what, change):
            img = GL.Image.open(base).convert("RGB")
            change(img.load())
            p = os.path.join(td, "tiles.png")
            img.save(p)
            try:
                GL.parse_mc_png(p, first, shared)
                msg = None
            except GL.GlyphError as e:
                msg = str(e).replace(p, "tiles.png")
            out.append({"mistake": what, "message": msg})

        def half(px):
            px[1, 0] = rgb[12]                       # one half of a red pair, grey

        def two(px):
            for x in (0, 1):
                px[x, 4 + 1] = rgb[5]                # a pair of the brick, green

        def fourteen(px):
            for y in range(8):
                for x in range(8):
                    if px[x, y] == rgb[2]:
                        px[x, y] = rgb[14]

        def foreign(px):
            px[2, 0] = px[3, 0] = (255, 128, 0)

        bad("half a pair in another colour", half)
        bad("two colours of its own", two)
        bad("its own colour 14", fourteen)
        bad("a colour the C64 does not have", foreign)
    assert all(e["message"] for e in out)
    return out


def mcroom():
    out = {}
    pics = mc_glyph_pictures()
    for prog in ("mcroom", "broken"):
        ram, col, vic = memory(prog)
        photo, _fg, _s = model(prog)
        a = shot(prog)
        k = clocks(prog)
        sim, m = check_sim(prog, k, ["draw", "draw_end"], k["draw_end"][0])
        t0, t1 = k["draw"][0], k["draw_end"][0]
        r = {"wrong": V.wrong(photo, a), "cycles": t1 - t0, "frames": (t1 - t0) / M.FRAME_PAL,
             "stolen": stolen(m, t0, t1)}
        assert r["wrong"] == 0
        codes = ram[0x400:0x400 + 1000]
        r["multicolour_cells"] = sum(1 for c in col[:1000] if c & 8)
        status = list(range(960, 1000))
        r["status_multicolour"] = sum(1 for i in status if col[i] & 8)
        r["status_letters"] = sum(1 for i in status if codes[i] != 0x20)
        out[prog] = r
    # tools/glyphs.py's picture of each glyph against VICE's photograph, cell by cell
    ram, col, vic = memory("mcroom")
    win = V.window_of(shot("mcroom"))
    compared = wrong = 0
    used = set()
    for i in range(960):
        code = ram[0x400 + i]
        if (code, col[i] & 7) not in pics:
            continue
        r, c = divmod(i, 40)
        cut = win[8 * r:8 * r + 8, 8 * c:8 * c + 8]
        wrong += int((cut != pics[code, col[i] & 7]).sum())
        compared += 1
        used.add(code)
    out["cells_compared"] = compared
    out["glyphs_compared"] = len(used)
    out["glyph_pixels_wrong"] = wrong
    assert wrong == 0
    lab = C.labels("mcroom")
    out["draw_bytes"] = lab["draw_end"] - lab["draw"]
    out["glyph_bytes"] = 8 * len(G.MC_GLYPHS)
    import gen09 as G9
    out["tiles"] = len(G9.TILES)
    out["tile_table_bytes"] = 8 * len(G9.TILES)
    ch9 = json.load(open(os.path.join(HERE, "..", "ch09", "meas09.json")))
    out["ch09_room_cycles"] = ch9["rooms"]["room"]["cycles"]
    out["same_screen_codes_as_ch09"] = (
        bytes(ram[0x400:0x400 + 960]) ==
        V.ram(os.path.join(HERE, "..", "ch09", "shots", "room.bin"))[0x400:0x400 + 960])
    return out


# --- 10.3: behind the picture --------------------------------------------------------
CLASSES = ["00", "01", "10", "11", "hires 0", "hires 1"]
BACKGROUND = {"00", "01", "hires 0"}             # what a sprite behind the picture shows over


def pixel_classes(ram, col, vic):
    """for every pixel of the window, what draws it: a pair of a multicolour
    cell (0-3) or a bit of a hires cell (4-5), from the RAM the monitor saved"""
    screen = (vic[0x18] >> 4) * 0x400
    font = (vic[0x18] & 0x0E) * 0x400
    out = np.zeros((200, 320), np.int8)
    for i in range(1000):
        r, c = divmod(i, 40)
        code = ram[screen + i]
        for y in range(8):
            byte = ram[font + 8 * code + y]
            if col[i] & 8:
                row = [byte >> (6 - 2 * (x // 2)) & 3 for x in range(8)]
            else:
                row = [4 + (byte >> (7 - x) & 1) for x in range(8)]
            out[8 * r + y, 8 * c:8 * c + 8] = row
    return out


def behind():
    ram, col, vic = memory("behind")
    assert (vic[0x18] & 0x0E) * 0x400 == 0x3000      # the program's set, in RAM
    photo, fg, spr = model("behind")
    a = shot("behind")
    hits = ram[C.labels("behind")["hits"]]
    out = {"wrong": V.wrong(photo, a), "hits": hits, "hits_model": V.collisions(spr, fg),
           "sprites": []}
    assert out["wrong"] == 0 and hits == out["hits_model"], out
    classes = pixel_classes(ram, col, vic)
    w, h, x0, y0 = M.GEOMETRY["pal", "normal"]
    for n, s in enumerate(spr):
        first, _c = V._sprite_layer([s], w, h, x0, y0)
        on = first[y0:y0 + 200, x0:x0 + 320] >= 0
        assert on.sum() == (first >= 0).sum()        # every sprite inside the window
        over = {k: int((on & (classes == i)).sum()) for i, k in enumerate(CLASSES)}
        shown = int(((first >= 0) & (a == s[3])).sum())
        r = {"x": s[1], "y": s[2], "of": int(on.sum()), "over": over, "shown": shown,
             "hit": bool(hits >> n & 1)}
        assert shown == sum(over[k] for k in BACKGROUND), (n, r)
        assert r["hit"] == any(over[k] for k in CLASSES if k not in BACKGROUND), (n, r)
        out["sprites"].append(r)
    # the pairs of the room's own glyphs: how many of each glyph's 64 pixels a sprite passes
    pairs = {}
    for code, label, data, colour in G.MC_GLYPHS:
        counts = [0, 0, 0, 0]
        for byte in data:
            for k in range(4):
                counts[byte >> (6 - 2 * k) & 3] += 2
        pairs[label] = {"code": code, "colour": colour, "background": counts[0] + counts[1],
                        "pairs": counts}
    out["glyphs"] = pairs
    return out


# --- 10.4 ----------------------------------------------------------------------------
# --- the two bits on BASIC's screen ---------------------------------------------------
SCR = "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[£]^_ !\"#$%&'()*+,-./0123456789:;<=>?"


def kernal():
    out = {}
    for job in G.KERNAL_MODES:
        ram, col, vic = memory(job)
        photo, _fg, _s = model(job)
        r = {"wrong": V.wrong(photo, shot(job)), "colours": list(vic[0x21:0x25]),
             "ctrl1": vic[0x11] & 0x7F, "ctrl2": vic[0x16], "lines": []}
        assert r["wrong"] == 0, (job, r["wrong"])
        r["colours"] = [c & 15 for c in r["colours"]]
        for k, (_b, words, _a) in enumerate(G.KERNAL_LINES):
            codes = ram[0x400 + 40 * k:0x400 + 40 * k + len(words)]
            ink = col[40 * k:40 * k + len(words)]
            line = {"ink": sorted({c for c in ink}),
                    "multicolour": sum(1 for c in ink if c & 8),
                    "backgrounds": [sum(1 for c in codes if c >> 6 == b) for b in range(4)],
                    "seen_in_ecm": "".join(SCR[c & 63] for c in codes)}
            r["lines"].append(line)
        out[job] = r
    return out


def menu():
    ram, col, vic = memory("menu")
    photo, _fg, _s = model("menu")
    k = clocks("menu")
    sim, m = check_sim("menu", k, ["move", "move_end"], k["move_end"][0])
    t0, t1 = k["move"][0], k["move_end"][0]
    out = {"wrong": V.wrong(photo, shot("menu")), "cycles": t1 - t0, "stolen": stolen(m, t0, t1),
           "colours": [c & 15 for c in vic[0x21:0x25]], "ctrl1": vic[0x11] & 0x7F}
    assert out["wrong"] == 0
    row = lambda r: ram[0x400 + 40 * r + 8:0x400 + 40 * r + 32]     # noqa: E731
    out["bar_codes"] = sorted({c >> 6 for c in row(G.BAR_TO)})
    out["old_bar_codes"] = sorted({c >> 6 for c in row(G.BAR_FROM)})
    assert out["bar_codes"] == [3] and out["old_bar_codes"] == [0]
    out["codes_rewritten"] = 2 * 24
    lab = C.labels("menu")
    out["hilite_bytes"] = lab["unhilite"] - lab["hilite"]
    # the glyph a code shows in ECM: code AND $3F; four codes, one glyph
    out["key"] = [{"label": s, "background": n, "codes": [c | n << 6 for c in G.scr(s)]}
                  for n, (s, _c) in enumerate(G.KEY)]
    rom = V.rom("chargen")
    set2 = rom[0x800:0x1000]
    out["set2_codes_1_26_lower"] = all(set2[8 * c:8 * c + 8] != rom[8 * c:8 * c + 8]
                                       for c in range(1, 27))
    out["set2_capitals"] = [65, 90]
    return out


# --- 10.6 ---------------------------------------------------------------------------------
def invalid():
    out = {}
    for job in C.INV:
        ram, col, vic = memory(job)
        photo, fg, spr = model(job)
        a = shot(job)
        k = clocks(job)
        sim, m = check_sim(job, k, ["work", "work_end"], k["work_end"][0])
        t0, t1 = k["work"][0], k["work_end"][0]
        lab = C.labels(job)
        hits = ram[lab["hits"]]
        model_hits = 0 if not vic[0x11] & G.DEN else V.collisions(spr, fg)
        win = V.window_of(a)
        r = {"wrong": V.wrong(photo, a), "ctrl1": vic[0x11] & 0x7F, "ctrl2": vic[0x16] & 0x1F,
             "hits": hits, "hits_model": model_hits, "cycles": t1 - t0,
             "stolen": stolen(m, t0, t1), "window_colours": sorted({int(p) for p in win.reshape(-1)}),
             "sprite_pixels": {}}
        assert r["wrong"] == 0 and hits == model_hits, (job, r["wrong"], hits, model_hits)
        w, h, x0, y0 = M.GEOMETRY["pal", "normal"]
        for n, s in enumerate(spr):
            first, _c = V._sprite_layer([s], w, h, x0, y0)
            r["sprite_pixels"][n] = {"of": int((first >= 0).sum()),
                                     "shown": int(((first >= 0) & (a == s[3])).sum())}
        out[job] = r
    own = {r["cycles"] - r["stolen"] for r in out.values()}
    assert len(own) == 1                            # the loop's own cycles, the same in all five
    out["work_own"] = own.pop()
    return out


def hide():
    ram, col, vic = memory("hide")
    k = clocks("hide")
    first_row, last_row = G.HIDE_FROM, G.HIDE_TO

    def band(win, fg):
        win, fg = win.copy(), fg.copy()
        win[8 * first_row:8 * last_row + 8] = 0
        fg[8 * first_row:8 * last_row + 8] = False
        return win, fg

    photo, _fg, _s = model("hide", band)
    a = shot("hide")
    out = {"wrong": V.wrong(photo, a)}
    assert out["wrong"] == 0
    writes = {"blank": [where(t - 1) for t in k["blank"]], "show": [where(t - 1) for t in k["show"]]}
    for n, ws in writes.items():
        out[n] = {"lines": sorted({w[1] for w in ws}), "cycles": sorted({w[2] for w in ws}),
                  "frames": len(ws)}
    assert out["blank"]["lines"] == [G.HIDE_OFF] and out["show"]["lines"] == [G.HIDE_ON]
    # sim6502 agrees on the first frames of the loop
    sim, m = check_sim("hide", k, ["blank", "show"], k["show"][3])
    # the debug view: the normal one is a part of it, and the border never changes
    d = shot("hide_debug")
    dw, dh, dx0, dy0 = M.DEBUG_PAL
    w, h, x0, y0 = M.GEOMETRY["pal", "normal"]
    part = d[dy0 - y0:dy0 - y0 + h, dx0 - x0:dx0 - x0 + w]
    out["debug_contains_normal"] = bool((part == a).all())
    mask = np.ones(d.shape, bool)
    mask[dy0:dy0 + 200, dx0:dx0 + 320] = False
    vis = d[mask]
    out["debug_border_colours"] = sorted({int(p) for p in vis})
    out["sprite_in_band"] = int((V.window_of(a)[8 * first_row:8 * last_row + 8] == G.HIDE_SPRITE[2]).sum())
    return out


def main():
    out = {"versions": versions(), "cells": cells(), "round_trip": round_trips(),
           "errors": mc_errors(), "mcroom": mcroom(), "behind": behind(), "menu": menu(), "kernal": kernal(), "invalid": invalid(),
           "hide": hide()}
    json.dump(out, open(os.path.join(HERE, "meas10.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions", "errors")},
                     indent=None)[:3000])


if __name__ == "__main__":
    main()
