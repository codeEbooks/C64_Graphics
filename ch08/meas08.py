#!/usr/bin/env python3
"""meas08.py -- the measurements of chapter 8, "Standard character mode".

    python3 meas08.py            (after cap08.py)

Writes meas08.json. The part "versions" changes from computer to computer,
the rest must not. Two models:

  * tools/vicmem.py draws, from the RAM and the Color RAM that VICE's
    monitor saved, the photograph each program should give; every
    photograph is compared with it pixel by pixel;
  * tools/sim6502.py runs the book's own routines cycle by cycle, with the
    VIC-II's bad lines, from the clock at which the monitor saw the program
    start, and must reach every measured label at the clock the monitor
    printed. The ROMs' routines (CHROUT, STROUT, LINPRT, the KERNAL's
    clear) are measured, not modelled.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen08 as G                # noqa: E402
import cap08 as C                # noqa: E402
import meas as M                 # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STOP = re.compile(r"Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+\s*\n"
                  r"(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$", re.M)
# the registers each photographed program sets: $D018, background, border
REGS = {"codes": (0x15, G.PAPER, G.BORDER_GREY), "codes_lower": (0x17, G.PAPER, G.BORDER_GREY),
        "petscii": (0x15, G.PAPER, G.BORDER_GREY), "cells": (0x15, G.PAPER, G.BORDER_GREY),
        "print": (0x15, G.PAPER, G.BORDER_GREY), "title": (0x15, G.SKY, G.BORDER_TITLE),
        "box": (0x15, G.PAPER, G.BORDER_GREY),
        "broken": (0x17, G.PAPER, G.BORDER_GREY)}


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def clocks(prog):
    """{label: [clock, ...]}: every stop of the monitor, in order"""
    log = open(os.path.join(SHOTS, prog + ".log"), encoding="latin-1").read()
    lab = C.labels(prog)
    names = {a: k for k, a in lab.items() if k in C.JOBS[prog][3]}
    out = {}
    for a, _line, _cyc, clock in STOP.findall(log):
        a = int(a, 16)
        if a in names:
            out.setdefault(names[a], []).append(int(clock))
    return out


def memory(prog):
    ram = V.ram(os.path.join(SHOTS, prog + ".bin"))
    col = open(os.path.join(SHOTS, prog + "_col.bin"), "rb").read()
    assert len(col) == 1026 and col[:2] == b"\x00\xd8"
    return ram, [b & 15 for b in col[2:]]


def screen_rows(ram):
    return [list(ram[0x400 + 40 * r: 0x400 + 40 * r + 40]) for r in range(25)]


def drawn(prog):
    """the photograph against the model: pixels that differ"""
    ram, col = memory(prog)
    d018, background, border = REGS[prog]
    model = V.photo(V.text(V.view(ram, 0), d018, col, background), border)
    return V.wrong(model, V.shot(os.path.join(SHOTS, prog + ".png")))


def simulate(prog, start, labels, until):
    """sim6502 from `start` (the monitor's clock) until the time `until`:
    {label: [time, ...]} at every label, as the monitor counts (the cycles
    done before the instruction)"""
    lab = C.labels(prog)
    where = {lab[k]: k for k in labels}
    m = S.Machine(os.path.join(HERE, prog + ".prg"))
    m.pc, m.t = 0x810, start
    out = {}
    while m.t < until:
        if m.pc in where:
            out.setdefault(where[m.pc], []).append(m.t)
        m.step()
    return out, m


def stolen(m, a, b):
    """the cycles the processor waited for the VIC-II between times a and b"""
    return sum(v for k, v in m.waited.items() if a // m.cyc <= k < b // m.cyc + 1)


# --- 8.1 screen codes and PETSCII --------------------------------------------------
def codes():
    out = {}
    for prog in ("codes", "codes_lower"):
        ram, _col = memory(prog)
        rows = screen_rows(ram)
        grid = [[rows[G.GRID_ROW + r][G.GRID_COL + 2 * n] for n in range(16)] for r in range(16)]
        assert grid == [[16 * r + n for n in range(16)] for r in range(16)], prog
        out[prog] = {"wrong": drawn(prog), "screen": bytes(ram[0x400:0x400 + 1000]).hex()}
    same = out["codes"]["screen"] == out["codes_lower"]["screen"]
    # the ROM: in each set, codes 128-255 against codes 0-127 inverted
    rom = V.rom("chargen")
    reverse = []
    for base in (0, 0x800):
        a, b = rom[base:base + 0x400], rom[base + 0x400:base + 0x800]
        bad = [i for i in range(0x400) if a[i] ^ 0xFF != b[i]]
        reverse.append({"equal": 0x400 - len(bad),
                        "exceptions": [{"code": i // 8, "row": i % 8, "normal": a[i],
                                        "reversed": b[i]} for i in bad]})
    both = sum(rom[8 * c:8 * c + 8] == rom[0x800 + 8 * c:0x800 + 8 * c + 8] for c in range(256))
    return {"wrong": {p: out[p]["wrong"] for p in out}, "same_screen": same,
            "sample": G.SAMPLE, "reverse": reverse, "same_in_both_sets": both}


def scr_model(c):
    """the conversion of `scr`, as Python"""
    if c < 0x20:
        return c | 0x80
    if c < 0x60:
        return c & 0x3F
    if c < 0x80:
        return c & 0xDF
    if c < 0xA0:
        return c | 0x40
    if c < 0xC0:
        return c ^ 0xC0
    if c < 0xFF:
        return c & 0x7F
    return 0x5E


def petscii():
    ram, _col = memory("petscii")
    kern, ours = ram[G.KERN:G.KERN + 256], ram[G.OURS:G.OURS + 256]
    assert all(ours[c] == scr_model(c) for c in range(256))
    differ = [c for c in range(256) if kern[c] != ours[c]]
    blank = [c for c in range(256) if kern[c] == 0x20 and c != 0x20]
    rows = screen_rows(ram)
    shown = int(bytes(rows[G.GRID_ROW + 17][len(G.DIFFER):len(G.DIFFER) + 2]).decode("ascii"), 16)
    # ranges: (first, last, what the screen code is)
    ranges = []
    for lo, hi in ((0x00, 0x1F), (0x20, 0x3F), (0x40, 0x5F), (0x60, 0x7F), (0x80, 0x9F),
                   (0xA0, 0xBF), (0xC0, 0xDF), (0xE0, 0xFE), (0xFF, 0xFF)):
        printed = [c for c in range(lo, hi + 1) if c not in blank]
        ranges.append({"first": lo, "last": hi, "to_first": kern[printed[0]] if printed else None,
                       "to_last": kern[printed[-1]] if printed else None,
                       "printed": len(printed), "agree": sum(kern[c] == ours[c] for c in printed)})
    return {"wrong": drawn("petscii"), "differ": differ, "blank": blank, "shown": shown,
            "printed": 256 - len(blank), "ranges": ranges,
            "kernal_ff": kern[0xFF], "kernal_de": kern[0xDE]}


# --- 8.2 rows ----------------------------------------------------------------------
def cells():
    ram, _col = memory("cells")
    lab = C.labels("cells")
    tl, th, ml, mh = (ram[lab[k]:lab[k] + 25] for k in ("tlo", "thi", "mlo", "mhi"))
    for r in range(25):
        assert tl[r] | th[r] << 8 == 0x400 + 40 * r == ml[r] | mh[r] << 8
    rows = screen_rows(ram)
    shown = [bytes(rows[r]).decode("latin-1") for r in range(25)]
    k = clocks("cells")
    sim, m = simulate("cells", k["start"][0], C.JOBS["cells"][3], k["times_end"][0] + 1)
    assert all(sim[x] == k[x] for x in k), (sim, k)
    table = k["table_end"][0] - k["table"][0]
    times = k["times_end"][0] - k["times"][0]
    return {"wrong": drawn("cells"), "table": table, "times": times,
            "table_each": table / 25, "times_each": times / 25,
            "colour_high": [ram[lab["colhi"] + r] for r in range(25)],
            "row_12": shown[12].rstrip()}


# --- 8.3 printing ------------------------------------------------------------------
def printing():
    ram, _col = memory("print")
    k = clocks("print")
    lab = C.labels("print")
    ours_names = [n for n, _w in G.SPANS if not n.startswith("k_")]
    last = ours_names[-1] + "_end"
    sim, m = simulate("print", k["start"][0], [x for n in ours_names for x in (n, n + "_end")],
                      k[last][0] + 1)
    spans = []
    for n, what in G.SPANS:
        cyc = k[n + "_end"][0] - k[n][0]
        model = None
        if n in ours_names:
            assert sim[n] == k[n] and sim[n + "_end"] == k[n + "_end"], n
            model = sim[n + "_end"][0] - sim[n][0]
        spans.append({"name": n, "what": what, "cycles": cyc, "model": model})
    rows = screen_rows(ram)
    ours_line = rows[G.OURS_ROW + 1][:len(G.LINE)]
    kern_line = rows[G.KERNAL_ROW + 1][:len(G.LINE)]
    assert ours_line == kern_line
    nums_ours, nums_kern = [], []
    for i, n in enumerate(G.NUMBERS):
        o = bytes(rows[G.OURS_ROW + 3 + i][:5]).decode("ascii")
        kk = bytes(rows[G.KERNAL_ROW + 3 + i][:6]).decode("ascii").rstrip()
        assert o == f"{n:5d}" and kk == str(n), (o, kk)
        nums_ours.append(o)
        nums_kern.append(kk)
    hexrow = rows[G.OURS_ROW + 3 + len(G.NUMBERS)]
    assert bytes(hexrow[1:6]).decode("latin-1") == "$\x04\x30\x31\x38"   # $D018: d is screen code 4
    return {"wrong": drawn("print"), "spans": spans, "same_line": True,
            "ours": nums_ours, "kernal": nums_kern}


# --- 8.4 clearing ------------------------------------------------------------------
# the writes to $D020: in the cycle before `go` (the store that turns the
# border black) and in the sixth cycle from `back` (LDA #, then STA's write)
BLACK_AT, GREY_AT = -1, 5
K = 1                     # chapter 23: a write in cycle t shows from pixel 8 (t + 1) + K


def band_photo(prog, k, frame):
    """the debug photograph the clocks predict, border only: black from the
    pixel of each black write to the pixel of the grey write after it, grey
    elsewhere. Returns (wrong pixels, pixels compared)"""
    w, h, x0, y0 = M.DEBUG_PAL
    lo = frame * M.FRAME_PAL
    ends = k["back"] + [10 ** 12] * (len(k["go"]) - len(k["back"]))   # one still running
    p = np.arange(w * h)
    model = np.full(w * h, G.BORDER_GREY)
    for g, b in zip(k["go"], ends):
        pb = 8 * (g + BLACK_AT - lo + 1) + K
        pg = 8 * (b + GREY_AT - lo + 1) + K if b < 10 ** 12 else 10 ** 9
        model[(p >= pb) & (p < pg)] = G.BAND
    model = model.reshape(h, w)
    photo = V.shot(os.path.join(SHOTS, prog + ".png"))
    border = np.ones((h, w), bool)
    border[y0:y0 + 200, x0:x0 + 320] = False
    return int((model != photo)[border].sum()), int(border.sum()), model


def clearing():
    out = {}
    for how in G.CLEAR:
        prog = f"clear_{how}"
        k = clocks(prog)
        n = min(len(k["go"]), len(k["back"]))
        spans = [k["back"][i] - k["go"][i] for i in range(n)]
        lab = C.labels(prog)
        size = lab["page"] - lab["clear"] if how != "kernal" else None
        rec = {"cycles_min": min(spans), "cycles_max": max(spans), "runs": n,
               "lines_max": max(spans) / M.CYCLES_PER_LINE_PAL, "bytes": size,
               "frames": max(spans) / M.FRAME_PAL}
        if how != "kernal":
            first = 4                                   # the model runs the first four
            sim, m = simulate(prog, k["start"][0], ["go", "back"], k["back"][first - 1] + 1)
            assert sim["go"][:first] == k["go"][:first], (prog, sim["go"][:first], k["go"][:first])
            assert sim["back"][:first] == k["back"][:first], prog
            rec["stolen"] = [stolen(m, sim["go"][i], sim["back"][i]) for i in range(first)]
            rec["modelled"] = first
        # the photograph: frame N - 1 of -limitcycles N, every border pixel
        wrong, checked, model = band_photo(prog, k, C.CLEAR_FRAMES - 1)
        rec["photo_wrong"], rec["photo_pixels"] = wrong, checked
        rows = [int((model[r] == G.BAND).all()) for r in range(model.shape[0])]
        rec["black_lines"] = sum(rows)
        # the line of the grey write, in the frame where it lands
        f = C.CLEAR_FRAMES - 1
        shown = [b for g, b in zip(k["go"], k["back"]) if g // M.FRAME_PAL == f]
        rec["line_back"] = ((shown[0] + GREY_AT) % M.FRAME_PAL) // 63 if shown else None
        out[how] = rec
        assert wrong == 0, (how, wrong)
    return out


def box():
    ram, col = memory("box")
    k = clocks("box")
    names = [b[0] for b in G.BOXES]
    last = names[-1] + "_end"
    sim, _m = simulate("box", k["start"][0], [x for n in names for x in (n, n + "_end")],
                       k[last][0] + 1)
    out = []
    for name, row, c0, w, h, code, colour in G.BOXES:
        cyc = k[name + "_end"][0] - k[name][0]
        assert sim[name] == k[name] and sim[name + "_end"] == k[name + "_end"], name
        model = sim[name + "_end"][0] - sim[name][0]
        out.append({"name": name, "cells": w * h, "cycles": cyc, "model": model,
                    "per_cell": cyc / (w * h)})
    return {"wrong": drawn("box"), "fills": out}


# --- 8.6 and Where it breaks -------------------------------------------------------
def as_set2(code):
    """how a screen code looks in set 2, as text: [x] for reversed"""
    c = code & 0x7F
    ch = chr(c + 96) if 1 <= c <= 26 else chr(c) if 0x41 <= c <= 0x5A or 0x20 <= c <= 0x3F \
        else "?"
    return f"[{ch}]" if code & 0x80 else ch


def broken():
    ram, _col = memory("broken")
    rows = screen_rows(ram)
    out = {}
    pet = [b for b in G.PET_TEXT.encode("ascii")]
    for key, r in G.BROKEN_ROWS.items():
        cells = rows[r][:len(G.PET_TEXT)]
        out[key] = "".join(as_set2(c) for c in cells)
    assert out["scr"] == G.PET_TEXT, out
    return {"wrong": drawn("broken"), "rows": out, "pet": len(pet)}


def title():
    ram, col = memory("title")
    codes = ram[0x400:0x400 + 1000]
    used = sorted(set(codes))
    rom = V.rom("chargen")
    differ = [c for c in used if rom[8 * c:8 * c + 8] != rom[0x800 + 8 * c:0x800 + 8 * c + 8]]
    return {"wrong": drawn("title"), "codes_used": len(used), "set2_differ": differ,
            "colours_used": len(set(col[:1000])), "cells_not_space": sum(c != 0x20 for c in codes)}


def main():
    m = {"codes": codes(), "petscii": petscii(), "cells": cells(), "print": printing(),
         "clear": clearing(), "box": box(), "title": title(), "broken": broken(), "versions": versions()}
    for part in ("codes", ):
        assert all(v == 0 for v in m[part]["wrong"].values()), m[part]["wrong"]
    for part in ("petscii", "cells", "print", "box", "title", "broken"):
        assert m[part]["wrong"] == 0, (part, m[part]["wrong"])
    assert m["codes"]["same_screen"]
    assert m["petscii"]["differ"] == m["petscii"]["blank"] == [0x0D, 0x14, 0x8D]
    assert m["petscii"]["shown"] == len(m["petscii"]["differ"])
    with open(os.path.join(HERE, "meas08.json"), "w") as f:
        json.dump(m, f, indent=1, sort_keys=True)
    print(json.dumps({k: v for k, v in m.items() if k != "versions"}, indent=1)[:6000])


if __name__ == "__main__":
    main()
