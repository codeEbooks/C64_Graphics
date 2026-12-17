#!/usr/bin/env python3
"""meas21.py -- the numbers of chapter 21, read from its photographs and set
beside two models that do not come from VICE.

    python3 meas21.py        (after cap21.py)

  * cost.prg prints the cycles of nineteen instructions; they are read off
    the photograph cell by cell, against the glyphs of the character ROM,
    and set beside the 6510's table (Appendix E).
  * every meter draws 319 bars; each bar is read back pixel by pixel, and
    model21.py, Bauer's rules, must predict every one of them from a single
    start. The model does not know where the first reading fell: it tries
    every cycle of the first eight lines and keeps the starts that predict
    all 319. Then the same model with one of Bauer's numbers moved by a
    cycle, to show that it would not.
  * crooked.prg and level.prg: tools/sim6502.py runs them cycle by cycle
    from `go`, for two frames, and paints the second frame from the stores
    to the border and the background; the photograph must agree in every
    pixel.

Writes meas21.json. The part "versions" changes from computer to computer,
the rest must not.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicmem as V              # noqa: E402
import meas as M                # noqa: E402
import sim6502 as S             # noqa: E402
import gen21 as G               # noqa: E402
import model21 as MD            # noqa: E402
import cap21 as C               # noqa: E402

FRAME = {"pal": 312 * 63, "ntsc": 263 * 65}
PAINT_K = 1                     # a colour store acts from pixel 8c + 1 (chapter 4)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def shot(name):
    return V.shot(os.path.join(HERE, "shots", name + ".png"))


def labels(prog):
    """the program's labels, from ACME's list of symbols"""
    d = tempfile.mkdtemp(prefix="meas21-")
    lbl = os.path.join(d, prog + ".lbl")
    subprocess.run(["acme", "-f", "cbm", "-o", os.path.join(d, "x.prg"), "-l", lbl,
                    prog + ".asm"], cwd=HERE, check=True)
    out = {}
    for line in open(lbl):
        m = re.match(r"\s*(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


# --- 21.1: cost.prg ----------------------------------------------------------------------
def cell_bits(a, std, row, col):
    """a text cell of the photograph as 8 bytes: 1 where the ink (black) is"""
    w, h, x0, y0 = M.GEOMETRY[std, "normal"]
    cell = a[y0 + 8 * row:y0 + 8 * row + 8, x0 + 8 * col:x0 + 8 * col + 8]
    return bytes(int(sum(128 >> x for x in range(8) if cell[y, x] == 0)) for y in range(8))


def read_number(a, row, col, width):
    """digits and spaces, matched exactly against the character ROM's glyphs"""
    rom = V.rom("chargen")
    glyphs = {bytes(rom[8 * c:8 * c + 8]): ch for c, ch in
              [(0x20, " ")] + [(0x30 + d, str(d)) for d in range(10)]}
    s = "".join(glyphs[cell_bits(a, "pal", row, col + k)] for k in range(width))
    return int(s)


def cost():
    a = shot("cost")
    out = []
    for i, (label, _setup, _code, table) in enumerate(G.COST):
        n = read_number(a, G.COST_ROW0 + i, G.COST_COL, 5)
        assert n == table, (label, n, table)
        out.append({"instruction": label, "measured": n, "table": table})
    return out


# --- 21.3-21.5: the meters ----------------------------------------------------------------
def bars(name):
    """the 319 bars, each as its length in pixels, read from the photograph"""
    std = G.METERS[name][0]
    a = shot(name)
    w, h, x0, y0 = M.GEOMETRY[std, "normal"]
    out = []
    for i in range(G.SAMPLES - 1):
        col, y = divmod(i, G.PER_COLUMN)
        xs = G.LEFT_X if col == 0 else G.RIGHT_X
        ink = a[y0 + G.ROW0 + y, x0 + xs:x0 + xs + G.RIGHT_X - G.LEFT_X - 8] == 0
        k = int(ink.sum())
        assert ink[:k].all(), f"{name}: bar {i} is not one run of pixels"
        out.append(k)
    return out


def pattern(name):
    std, kind = G.METERS[name][0], G.METERS[name][4]
    return G.plain_pattern(std) if kind == "plain" else G.BRK_PATTERN


def ba_of(name, **kw):
    std, mask, ys, den = G.METERS[name][:4]
    lead = kw.pop("lead", MD.LEAD)
    return MD.ba_low(MD.bus_needed(std, mask, G.SPRITE_Y, ys, den, **kw), lead)


def bad_line_of(name, start, taken):
    """for each block that a bad line stopped: the bad line, and the cycles"""
    std, mask, ys, den = G.METERS[name][:4]
    cyc = G.CYC[std]
    _d, reads = MD.run(ba_of(name), pattern(name), start, G.SAMPLES)
    out = []
    for i, k in enumerate(taken):
        if k >= 40:
            lines = {((p % FRAME[std]) // cyc) for p in range(reads[i], reads[i + 1])
                     if (p % FRAME[std]) // cyc in range(0x30, 0xF8)
                     and ((p % FRAME[std]) // cyc) & 7 == ys
                     and 15 <= (p % FRAME[std]) % cyc + 1 <= 54}
            assert len(lines) == 1, (name, i, lines)
            out.append((lines.pop(), k, i))
    return out


ALTERNATIVES = (("Bauer's numbers", {}),
                ("BA low 2 cycles ahead", {"lead": 2}),
                ("BA low 4 cycles ahead", {"lead": 4}),
                ("bad line from cycle 14", {"bad_from": 14}),
                ("bad line from cycle 16", {"bad_from": 16}),
                ("bad line to cycle 53", {"bad_to": 53}),
                ("bad line to cycle 55", {"bad_to": 55}),
                ("sprite 0 at cycle 57", {"s0": 57}),
                ("sprite 0 at cycle 59", {"s0": 59}))


def meters():
    taken = {n: bars(n) for n in G.METERS}
    fits = {}
    for n in G.METERS:
        cyc = G.CYC[G.METERS[n][0]]
        d = [k + cyc for k in taken[n]]
        fits[n] = MD.fit(d, ba_of(n), pattern(n), range(0, 8 * cyc))
        assert fits[n], f"{n}: no start predicts the photograph"
    # the PAL meters run the same code up to the first reading: one start for all
    plain = [n for n in G.METERS if G.METERS[n][0] == "pal" and G.METERS[n][4] == "plain"]
    common = set.intersection(*(set(fits[n]) for n in plain))
    assert len(common) == 1, common
    start = common.pop()
    starts = {n: start for n in plain}
    for n in G.METERS:
        if n not in starts:
            assert len(fits[n]) == 1, (n, fits[n])
            starts[n] = fits[n][0]
    # the same model with other numbers, from the same starts
    alternatives = {}
    tested = [n for n in plain if n != "off"]
    for label, kw in ALTERNATIVES:
        alternatives[label] = [n for n in tested
                               if MD.run(ba_of(n, **dict(kw)), pattern(n), starts[n],
                                         G.SAMPLES)[0] == [k + 63 for k in taken[n]]]
    assert alternatives["Bauer's numbers"] == tested
    assert all(len(v) < len(tested) for k, v in alternatives.items() if k != "Bauer's numbers")
    # NTSC: which first sprite cycle fits ntsc8, from the start ntsc pins?
    # (the two run the same code up to the first reading)
    d8 = [k + 65 for k in taken["ntsc8"]]
    ntsc_fits = [s0 for s0 in range(50, 65)
                 if starts["ntsc"] in MD.fit(d8, ba_of("ntsc8", s0=s0), pattern("ntsc8"),
                                             range(0, 8 * 65))]
    assert MD.STANDARDS["ntsc"]["s0"] in ntsc_fits, ntsc_fits
    assert ntsc_fits == list(range(ntsc_fits[0], ntsc_fits[-1] + 1)), ntsc_fits
    out = {"start": start, "starts": starts, "tested": len(tested),
           "alternatives": alternatives, "ntsc_s0": ntsc_fits, "meters": {}}
    for n in G.METERS:
        std, mask, ys, den, kind, pre, title = G.METERS[n]
        k = taken[n]
        bad = bad_line_of(n, starts[n], k) if den else []
        sprite_only = [x for x in k if 0 < x < 40]
        out["meters"][n] = {
            "standard": std, "sprites": f"{mask:08b}", "yscroll": ys, "screen": den,
            "taken": sum(k), "values": sorted(Counter(k).items()),
            "bad": [[ln, v] for ln, v, _i in bad],
            "bad_values": sorted(Counter(v for _l, v, _i in bad).items()),
            "sprite_line": Counter(sprite_only).most_common(1)[0][0] if sprite_only else 0,
            "fits": fits[n] if len(fits[n]) <= 8 else "any",
            # the cycles the block's writes won back: the model again, every
            # cycle of the block a read
            "writes_won": sum(MD.run(ba_of(n), pattern(n).replace("W", "R"), starts[n],
                                     G.SAMPLES)[0]) - sum(d + G.CYC[std] for d in k)}
    return out


def stop(std, mask, line, den=False, ys=3):
    """the cycles BA is low for one line's reading, as cycle numbers of the
    line (1 on), in order: a sprite's run on past the line's last cycle"""
    cyc = MD.STANDARDS[std]["cycles"]
    ba = MD.ba_low(MD.bus_needed(std, mask, G.SPRITE_Y, ys, den))
    q0 = line * cyc + (10 if den else 40)
    qs = [q for q in range(q0, q0 + cyc) if ba[q]]
    assert qs == list(range(qs[0], qs[-1] + 1)), (std, mask, line)     # one run
    return [q % cyc + 1 for q in qs]


def line_map():
    """where in a line the chip takes the bus, from the model the meters pin"""
    out = {"bad": stop("pal", 0, 51, den=True),
           "alone": [stop("pal", 1 << n, G.SPRITE_Y) for n in range(8)]}
    for name in [n for n in G.METERS if G.METERS[n][1]]:
        std, mask = G.METERS[name][:2]
        cyc = MD.STANDARDS[std]["cycles"]
        ba = MD.ba_low(MD.bus_needed(std, mask, G.SPRITE_Y, 3, False))
        per_line, rest = divmod(sum(ba), MD.ROWS)
        assert rest == 0
        q0 = G.SPRITE_Y * cyc + 40
        out[name] = {"per_line": per_line,
                     "cycles": [q % cyc + 1 for q in range(q0, q0 + cyc) if ba[q]]}
    assert out["bad"] == list(range(MD.BAD_FROM - MD.LEAD, MD.BAD_TO + 1))
    # what a line leaves a processor that reads in every cycle: lines in the
    # middle of the sprites' 21, with YSCROLL 3 (107 is a bad line, 106 is not)
    free = {}
    for label, mask, line in (("no bad line, no sprite", 0, 106), ("a bad line", 0, 107),
                              ("eight sprites", 0xFF, 106),
                              ("a bad line, eight sprites", 0xFF, 107)):
        ba = MD.ba_low(MD.bus_needed("pal", mask, G.SPRITE_Y, 3, True))
        free[label] = [c + 1 for c in range(63) if not ba[line * 63 + c]]
    assert (106 & 7, 107 & 7) == (2, 3) and G.SPRITE_Y < 106 < 107 < G.SPRITE_Y + MD.ROWS - 1
    out["free"] = free
    return out


def budgets():
    """the cycles a frame leaves a processor that reads in every cycle: the
    frame, less every cycle BA is low (the model the meters agree with)"""
    rows = []
    for label, std, mask, den in (("pal, the screen off", "pal", 0, False),
                                  ("pal, the screen on", "pal", 0, True),
                                  ("pal, the screen on, one sprite", "pal", 0x01, True),
                                  ("pal, the screen on, eight sprites", "pal", 0xFF, True),
                                  ("ntsc, the screen on", "ntsc", 0, True),
                                  ("ntsc, the screen on, eight sprites", "ntsc", 0xFF, True)):
        ba = MD.ba_low(MD.bus_needed(std, mask, G.SPRITE_Y, 3, den))
        rows.append({"what": label, "frame": FRAME[std], "taken": int(sum(ba)),
                     "free": FRAME[std] - int(sum(ba))})
    return rows


# --- Where it breaks: crooked.prg and level.prg --------------------------------------------
def paint(m, den, k, frame=1):
    w, h, wx0, wy0 = M.DEBUG_PAL
    p = np.arange(h)[:, None] * w + np.arange(w)[None, :]
    out = {}
    for reg in (0xD020, 0xD021):
        ws = [(t, v) for t, a, v in m.writes if a == reg]
        pos = np.array([8 * (t - frame * FRAME["pal"] + 1) for t, v in ws])
        val = np.array([v & 15 for t, v in ws])
        out[reg] = val[np.searchsorted(pos + k, p, side="right") - 1]
    img = out[0xD020].copy()
    if den:
        img[wy0:wy0 + 200, wx0:wx0 + 320] = out[0xD021][wy0:wy0 + 200, wx0:wx0 + 320]
    return img


def run_bands(name, den, t0):
    m = S.Machine(os.path.join(HERE, name + ".prg"))
    m.vic[0x11] = 0x1B if den else 0x0B
    m.writes += [(-1, 0xD020, G.REST), (-1, 0xD021, G.REST)]
    return m.run(labels(name)["go"], t0, 2 * FRAME["pal"])


def bands():
    out = {}
    for name, den in (("crooked", True), ("level", False)):
        a = shot(name)
        fit = [t0 for t0 in range(63) if (paint(run_bands(name, den, t0), den, PAINT_K) == a).all()]
        assert fit, name
        wrong_k = {k: int((paint(run_bands(name, den, fit[0]), den, k) != a).sum())
                   for k in (PAINT_K - 1, PAINT_K + 1)}
        assert all(v > 0 for v in wrong_k.values())
        m = run_bands(name, den, fit[0])
        stores = [(t - FRAME["pal"]) for t, a_, v in m.writes
                  if a_ == 0xD020 and FRAME["pal"] <= t < 2 * FRAME["pal"]]
        places = [[t // 63, t % 63 + 1] for t in stores[:G.BANDS]]
        late = [places[b][0] * 63 + places[b][1] - (places[0][0] * 63 + places[0][1])
                - b * G.BAND_CYCLES for b in range(G.BANDS)]
        out[name] = {"starts_that_fit": len(fit), "wrong_if_k_moves": wrong_k,
                     "stores": places, "late": late,
                     "steps": [late[b] - late[b - 1] for b in range(1, G.BANDS)]}
    return out


def main():
    out = {"versions": versions(), "photos": len(C.JOBS), "cost": cost(), "meters": meters(),
           "line_map": line_map(), "budgets": budgets(), "bands": bands()}
    json.dump(out, open(os.path.join(HERE, "meas21.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions",)}, indent=None)[:5000])


if __name__ == "__main__":
    main()
