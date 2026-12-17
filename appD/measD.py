#!/usr/bin/env python3
"""measD.py -- reads the photographs of appendix D and VICE's model of the
colours, and writes measD.json.

    python3 measD.py

Every number appendix D prints comes from here, or from chapter 7's
meas07.json, which it reads again. Four sources:

  * shots/: grid.prg on the seven chips. The diagonal gives each chip's
    sixteen colours (in VICE's model) and their sixteen greys; every other
    cell is flat, one grey, or two. Flat must mean equal greys, and the
    colours of the 6569 must be chapter 7's;
  * VICE's source, src/vicii/vicii-color.c (setup/setup_build.sh unpacks it
    in /opt/src, or set VICE_SRC): the luminance of each colour in VICE's
    model, as a fraction of white, the chip each model serves, and the
    voltages measured on four real chips that the file quotes. The greys
    of the photographs must be the fractions times 256, and the voltages
    must sort the colours into the same groups;
  * the book's palettes, pepto-pal and pepto-ntsc, from VICE's palette files,
    and what a PAL television makes of each pair (chapter 7's arithmetic);
  * the printed figures of every chapter, chNN/figures: how many are grey
    photographs, which use only the nine greys, and how many are hatched.
"""
import glob
import hashlib
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch07"))
sys.path.insert(0, HERE)
import meas as M
import grey as GR
import genD as G
import capD as C
import figD as FG
import meas07 as M7
import gen07 as G7

VICE_SRC = os.environ.get("VICE_SRC", "/opt/src/vice-3.10")
COLOR_C = os.path.join(VICE_SRC, "src", "vicii", "vicii-color.c")
MODEL_OF = {"6569": "6569", "6569R1": "6569R1", "8565": "8565", "6567R8": "6567",
            "6567R56A": "6567R56A", "8562": "8562", "6572": "6572"}
NAMES = None


def photo(name):
    return np.array(Image.open(os.path.join(HERE, "shots", name + ".png")).convert("RGB"))


def cells(name, machine):
    """the 16 x 16 cells of a photograph: the set of colours in each"""
    im = photo(name)
    std = "ntsc" if machine.startswith("ntsc") else "pal"
    w, h, x0, y0 = M.GEOMETRY[std, "normal"]
    assert im.shape[:2] == (h, w), (name, im.shape)
    out = {}
    for a in range(16):
        for b in range(16):
            y, x = y0 + (G.ROW0 + a) * 8, x0 + (G.COL0 + G.CELLS * b) * 8
            blk = im[y:y + 8, x:x + 8 * G.CELLS]
            out[a, b] = (blk, {"%02X%02X%02X" % tuple(p) for p in blk.reshape(-1, 3).tolist()})
    return out


def chip_of(name):
    log = open(os.path.join(HERE, "shots", name + ".log"), encoding="latin-1").read()
    return re.search(r'VIC-II: Initializing chip model "MOS(\w+)"', log).group(1)


# --- VICE's source -----------------------------------------------------------

def section(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


def tables(text):
    """every `static video_cbm_color_t vicii_colors_NAME[...] = { ... };`"""
    out = {}
    for m in re.finditer(r"static video_cbm_color_t vicii_colors_(\w+)\[VICII_NUM_COLORS\] =\s*"
                         r"\{(.*?)\};", text, re.S):
        out[m.group(1)] = re.findall(r"\{\s*([^,]+),[^\"]*\"([^\"]+)\"\s*\}", m.group(2))
    return out


def source():
    raw = open(COLOR_C, "rb").read()
    text = raw.decode("latin-1")
    tob = section(text, "#ifdef TOBIAS_COLORS\n\nstatic", "int vicii_color_update_palette")
    luma = {}
    for name, rows in tables(tob).items():
        if name.endswith(("_even", "_odd")):
            continue
        assert len(rows) == 16
        luma[name] = [float(re.match(r"([\d.]+) \* 256\.0", y).group(1)) for y, _n in rows]
    # which palette each chip gets: the switch after "/* now setup palette"
    sw = section(text, "/* now setup palette according to selected VICII */", "video_color_palette")
    serves, pending = {}, []
    for line in sw.splitlines():
        m = re.search(r"case VICII_MODEL_(\w+):", line)
        if m:
            pending.append(m.group(1))
        m = re.search(r"cp = &vicii_palette_(\w+);", line)
        if m:
            for chip in pending:
                serves[chip] = m.group(1)
            pending = []
    # the voltages: Marko's tables, LUMA(voltage, black, white) for each colour
    mk = section(text, "#if defined(MARKO_LUMAS)", "#endif")
    volts = {}
    for name, rows in tables(mk).items():
        volts[name] = [int(re.match(r"LUMA\(\s*(\d+)", y).group(1)) for y, _n in rows]
    # ... and the comment they come from: levels 1-9 of 6569R3, R4 and R5
    cm = section(text, "6569R3 (PAL)", "FIXME")
    levels = {"6569R3": [], "6569R4": [], "6569R5": []}
    for line in cm.splitlines():
        m = re.match(r"(\d) +(\d+)", line)
        if m:
            nums = [int(x) for x in re.sub(r"\(\d+-\d+\)", " ", line).split()]
            k, vals = nums[0], nums[1:]
            assert len(vals) == 3 and k == len(levels["6569R3"]) + 1
            for chip, v in zip(levels, vals):
                levels[chip].append(v)
    missing = re.search(r"FIXME: measurements missing for: (.*)", text).group(1).strip()
    names = [n for _y, n in tables(tob)["6569r5"]]
    return {"sha256": hashlib.sha256(raw).hexdigest(), "luma": luma, "serves": serves,
            "volts": volts, "levels_r3_r4_r5": levels, "missing": missing, "names": names}


def groups_of(values):
    """the colours in groups of equal value, lowest first"""
    by = {}
    for c, v in enumerate(values):
        by.setdefault(v, []).append(c)
    return [by[v] for v in sorted(by)]


def mix(a, b, pal):
    """what a PAL television shows of a and b: the luminance of each, kept;
    the colour, U and V, averaged (chapter 7). As RGB, with the luminance
    of the two averaged too: in a pair they are one step apart at most."""
    ya, yb = M7.y601(pal[a]), M7.y601(pal[b])

    def uv(h, y):
        r, g, bb = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return 0.492 * (bb - y), 0.877 * (r - y)
    (ua, va), (ub, vb) = uv(pal[a], ya), uv(pal[b], yb)
    y, u, v = (ya + yb) / 2, (ua + ub) / 2, (va + vb) / 2
    r, bb = y + v / 0.877, y + u / 0.492
    g = (y - 0.299 * r - 0.114 * bb) / 0.587
    return "%02X%02X%02X" % tuple(max(0, min(255, round(x))) for x in (r, g, bb))


def figures():
    """the printed figures of the chapters, by kind"""
    nine = set(M.GREY)
    hatch = {GR.hatch_value(c) for c in GR.HATCHED}
    kinds = {"grey": 0, "index": 0, "other": 0}
    used = {g: 0 for g in sorted(nine)}
    levels = sorted(nine)                      # the two closest greys
    k = min(range(len(levels) - 1), key=lambda i: levels[i + 1] - levels[i])
    closest = {levels[k], levels[k + 1]}
    both = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "ch[0-9][0-9]", "figures", "*.png"))):
        a = np.array(Image.open(f))
        assert a.ndim == 2, f                      # every printed figure is grey
        vals = set(np.unique(a).tolist())
        if vals <= nine:
            kinds["grey"] += 1
            for g in vals:
                used[g] += 1
            both += closest <= vals
        else:
            # an index photograph: the greys and their hatches, and below
            # them, where there is one, the legend, whose figures are
            # drawn with every grey. Anything else is not a photograph
            bad = np.where((~np.isin(a, list(nine | hatch))).any(axis=1))[0]
            if len(bad) == 0 or bad.min() > 0:
                kinds["index"] += 1
            else:
                kinds["other"] += 1
    return {"kinds": kinds, "total": sum(kinds.values()), "used": used,
            "closest": sorted(closest), "closest_both": both}


def main():
    m7 = json.load(open(os.path.join(ROOT, "ch07", "meas07.json")))
    out = {}

    # --- the program: every cell holds its two colours, in pepto-pal ---------
    pep = cells("grid", "pal")
    for (a, b), (blk, cols) in pep.items():
        want = {M.PALETTE[a], M.PALETTE[b]}
        assert cols == want, (a, b, cols)
        if a != b:                              # alternate dots: b on the even
            first = "%02X%02X%02X" % tuple(blk[0, 0])   # lines' first pixel
            assert first == M.PALETTE[b] and "%02X%02X%02X" % tuple(blk[1, 0]) == M.PALETTE[a]
    out["cells"] = len(pep)

    # --- the seven chips -----------------------------------------------------
    chips = {}
    for mach in C.MACHINES:
        col = cells(f"grid_int_{mach}", mach)
        gry = cells(f"grid_int_{mach}_grey", mach)
        chip = chip_of(f"grid_int_{mach}")
        assert chip == chip_of(f"grid_int_{mach}_grey") == C.CHIP[mach].replace("6569", "6569R3") \
            if mach == "pal" else chip == C.CHIP[mach], (mach, chip)
        rgb, grey = [], []
        for c in range(16):
            assert len(col[c, c][1]) == 1 and len(gry[c, c][1]) == 1, (mach, c)
            rgb.append(next(iter(col[c, c][1])))
            h = next(iter(gry[c, c][1]))
            assert h[0:2] == h[2:4] == h[4:6], (mach, c, h)       # a grey
            grey.append(int(h[:2], 16))
        flat = []
        for a in range(16):
            for b in range(a + 1, 16):
                for k in ((a, b), (b, a)):
                    assert col[k][1] == {rgb[a], rgb[b]}, (mach, k)   # two colours, no third
                    assert len(gry[k][1]) == (1 if grey[a] == grey[b] else 2), (mach, k)
                if grey[a] == grey[b]:
                    flat.append([a, b])
        chips[mach] = {"chip": C.CHIP[mach], "rgb": rgb, "grey": grey,
                       "groups": groups_of(grey), "levels": len(set(grey)), "flat": flat}
        if mach in m7["chips"]:                  # chapter 7, bars.prg on six chips
            assert rgb == m7["chips"][mach]["rgb"] and grey == m7["chips"][mach]["grey"], mach
    assert chips["pal"]["grey"] == M.GREY
    out["chips"] = chips

    # --- VICE's model ----------------------------------------------------------
    src = source()
    out["vice"] = {k: src[k] for k in ("sha256", "luma", "serves", "volts",
                                       "levels_r3_r4_r5", "missing")}
    for mach in C.MACHINES:
        pal_name = src["serves"][MODEL_OF[C.CHIP[mach]]]
        f = src["luma"][pal_name]
        model = [min(255, round(256 * x)) for x in f]
        assert model == chips[mach]["grey"], (mach, pal_name, model)
        chips[mach]["vice_palette"] = pal_name
    # the voltages sort the colours as the photographs do
    for name, mach in (("6569r1", "palold"), ("6569r3", "pal"), ("6567r56a", "ntscold"),
                       ("6567r8", "ntsc")):
        assert groups_of(src["volts"][name]) == chips[mach]["groups"], name
    r3 = src["levels_r3_r4_r5"]["6569R3"]
    assert sorted(set(src["volts"]["6569r3"])) == r3

    # --- the two kinds: levels, with Pepto's scale of 32 -------------------------
    kinds = {}
    for kind, mach, pep32, vnames in (
            ("later", "pal", G7.PEPTO_LUMA, ["6569r3", "6567r8"]),
            ("first", "palold", G7.PEPTO_LUMA_FIRST, ["6569r1", "6567r56a"])):
        rows = []
        for grp in chips[mach]["groups"]:
            c = grp[0]
            assert len({pep32[x] for x in grp}) == 1
            row = {"colours": grp, "pepto32": pep32[c], "grey": chips[mach]["grey"][c],
                   "luma": src["luma"][chips[mach]["vice_palette"]][c],
                   "volts": {v: src["volts"][v][c] for v in vnames}}
            if kind == "later":
                k = r3.index(src["volts"]["6569r3"][c])
                row["volts"].update({chip: src["levels_r3_r4_r5"][chip][k]
                                     for chip in ("6569R4", "6569R5")})
            rows.append(row)
        kinds[kind] = rows
    out["kinds"] = kinds
    later = [r["grey"] for r in kinds["later"]]
    out["steps"] = [b - a for a, b in zip(later, later[1:])]

    # --- the palettes: the book's, for PAL and for NTSC ---------------------------
    pal = M7.vpl(os.path.join(M7.VPL_DIR, "pepto-pal.vpl"))
    ntsc = M7.vpl(os.path.join(M7.VPL_DIR, "pepto-ntsc.vpl"))
    assert pal == M.PALETTE
    out["pepto_pal"], out["pepto_ntsc"] = pal, ntsc
    out["names"] = [r["name"] for r in m7["luma"]]

    # --- the pairs, and what a television makes of them ---------------------------
    pairs = []
    for (a, b), t in zip(G7.PAIRS, m7["tv_mix"]):
        assert (t["a"], t["b"]) == (a, b) and [a, b] in chips["pal"]["flat"]
        pairs.append({"a": a, "b": b, "grey": M.GREY[a], "angle": t["angle"], "kept": t["kept"],
                      "mix": mix(a, b, pal)})
    assert sorted([p["a"], p["b"]] for p in pairs) == sorted(chips["pal"]["flat"])
    out["pairs"] = pairs
    out["first_flat"] = len(chips["palold"]["flat"])
    out["vpl"] = sorted(((k, round(v["worst_pair"], 1)) for k, v in m7["vpl_files"].items()),
                        key=lambda kv: (kv[1], kv[0]))

    # --- the print ------------------------------------------------------------------
    # a photograph of 384 pixels printed beside another: x3, at 7.44 cm
    f = FG.factor(M.SHOT_W, FG.HALF_CM)
    dpi = round(M.SHOT_W * f / (FG.HALF_CM / 2.54))
    out["print"] = {"hatched": sorted(GR.HATCHED),
                    "hatch": {c: GR.hatch_value(c) for c in sorted(GR.HATCHED)},
                    "period_mm": round(GR.HATCH_PERIOD * 25.4 / dpi, 2),
                    "width_mm": round(GR.HATCH_WIDTH * 25.4 / dpi, 2), "dpi": dpi,
                    "figures": figures()}

    with open(os.path.join(HERE, "measD.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    k = out["print"]["figures"]["kinds"]
    print("measD.json:", ", ".join(f"{c['chip']} {c['levels']} levels {len(c['flat'])} flat"
                                   for c in chips.values()),
          f"| figures {k}")


if __name__ == "__main__":
    main()
