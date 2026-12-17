#!/usr/bin/env python3
"""meas07.py -- reads the photographs of chapter 7 and writes meas07.json.

    python3 meas07.py

Every number chapter 7 prints comes from here. The model the photographs
are held to is Pepto's: the luminance of each colour on a scale of 32, nine
levels on the later chips and five on the first revision (gen07.PEPTO_LUMA).
The script stops with an error if a photograph disagrees with it.
"""
import glob
import json
import math
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import meas as M
import grey as G
import gen07 as GEN
import cap07 as CAP

VPL_DIR = "/opt/vice-3.10/share/vice/C64"     # setup/setup_build.sh puts VICE here
TOL = 1                                       # greys that differ by 1 are one level


def shot(name):
    return Image.open(os.path.join(HERE, "shots", name + ".png")).convert("RGB")


def window(std):
    return (M.WINDOW_X0, M.WINDOW_Y0_NTSC) if std.startswith("ntsc") else (M.WINDOW_X0, M.WINDOW_Y0)


def bars(name, std="pal"):
    """the colour of each of the sixteen bars, as hex"""
    im = shot(name)
    x0, y0 = window(std)
    out = []
    for c in range(16):
        # bar c: columns 4 + 2c and 5 + 2c, rows 2-21; the middle of it
        x, y = x0 + (4 + 2 * c) * 8 + 8, y0 + 12 * 8
        vals = {im.getpixel((x + i, y + j)) for i in range(-6, 6) for j in range(-40, 40)}
        assert len(vals) == 1, (name, c, vals)
        out.append("%02X%02X%02X" % vals.pop())
    return out


def vpl(path):
    rows = []
    for line in open(path):
        f = line.split("#")[0].split()
        if len(f) >= 3:
            rows.append("".join(x.upper().zfill(2) for x in f[:3]))
    return rows[:16]


def y601(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b


def groups(values):
    """colours whose greys are within TOL, darkest first"""
    order = sorted(range(16), key=lambda c: (values[c], c))
    out = []
    for c in order:
        if out and values[c] - values[out[-1][-1]] <= TOL:
            out[-1].append(c)
        else:
            out.append([c])
    return [sorted(g) for g in out]


def model_groups(table):
    by = {}
    for c, v in table.items():
        by.setdefault(v, []).append(c)
    return [sorted(by[v]) for v in sorted(by)]


def chip_name(name):
    log = open(os.path.join(HERE, "shots", name + ".log"), encoding="latin-1").read()
    return re.search(r'VIC-II: Initializing chip model "MOS(\w+)"', log).group(1)


def main():
    m = {}
    # --- the palettes ----------------------------------------------------
    pep = bars("bars")
    assert pep == M.PALETTE, "the book's palette is not what VICE draws"
    m["pepto"] = pep
    pal = {}
    for p in ["pepto-pal"] + CAP.OTHER_PALETTES:
        got = pep if p == "pepto-pal" else bars("bars_" + p)
        f = vpl(os.path.join(VPL_DIR, p + ".vpl"))
        pal[p] = {"rgb": got, "same_as_file": got == f}
        assert got == f, p
    m["palettes"] = pal
    files = {}
    for path in sorted(glob.glob(os.path.join(VPL_DIR, "*.vpl"))):
        f = vpl(path)
        Y = [y601(h) for h in f]
        files[os.path.basename(path)[:-4]] = {
            "worst_pair": max(abs(Y[a] - Y[b]) for a, b in GEN.PAIRS),
            "grey": [round(v, 1) for v in Y]}
    m["vpl_files"] = files

    # --- the chips: colour and grey ---------------------------------------
    nine = model_groups(GEN.PEPTO_LUMA)
    five = model_groups(GEN.PEPTO_LUMA_FIRST)
    chips = {}
    for std, label in CAP.CHIPS:
        col = bars(f"bars_int_{std}", std)
        gry = [int(h[:2], 16) for h in bars(f"bars_int_{std}_grey", std)]
        assert all(h[:2] == h[2:4] == h[4:] for h in bars(f"bars_int_{std}_grey", std))
        g = groups(gry)
        model = five if len(g) == 5 else nine
        chips[std] = {"chip": chip_name(f"bars_int_{std}_grey"), "label": label,
                      "rgb": col, "grey": gry, "groups": g, "levels": len(g),
                      "agrees_with_pepto": g == model,
                      "off_by_one": [c for c in range(16)
                                     if gry[c] != max(gry[k] for k in next(x for x in g if c in x))]}
        assert g == model, (std, g)
    m["chips"] = chips
    assert chips["pal"]["grey"] == M.GREY, "tools/meas.py GREY is not the 6569's"
    # the luminance of each colour, three ways
    lum = []
    for c in range(16):
        lum.append({"colour": c, "name": GEN.NAMES[c], "pepto32": GEN.PEPTO_LUMA[c],
                    "pepto32_first": GEN.PEPTO_LUMA_FIRST[c],
                    "vice_6569": M.GREY[c], "vice_6569r1": chips["palold"]["grey"][c],
                    "y601_pepto": round(y601(M.PALETTE[c]), 1)})
    m["luma"] = lum

    # --- the CRT emulation does not reach the photograph -------------------
    m["crt_identical"] = list(shot("bars").getdata()) == list(shot("bars_crt").getdata())

    # --- grey.py is the photograph at saturation 0 --------------------------
    same = {}
    for prog in ("ramp", "ramp_bad", "mix", "text", "pic"):
        ours = list(G.grey(os.path.join(HERE, "shots", prog + ".png")).getdata())
        vice = [p[0] for p in shot(prog + "_grey").getdata()]
        same[prog] = ours == vice
        assert same[prog], prog
    m["grey_equals_saturation0"] = same

    # --- the ramps -------------------------------------------------------
    for prog, order in (("ramp", GEN.RAMP), ("ramp_bad", GEN.RAMP_BAD)):
        im = shot(prog + "_grey")
        band = [im.getpixel((M.WINDOW_X0 + 20 * 8, M.WINDOW_Y0 + (4 + k) * 8 + 4))[0] for k in range(16)]
        assert band == [M.GREY[c] for c in order]
        steps = [band[k + 1] - band[k] for k in range(15)]
        m[prog] = {"order": order, "grey": band, "down": sum(1 for s in steps if s < 0),
                   "flat": sum(1 for s in steps if s == 0), "up": sum(1 for s in steps if s > 0),
                   "worst_drop": -min(steps)}

    m["ramps"] = {}
    for k, r in GEN.RAMPS.items():
        g = [M.GREY[c] for c in r]
        assert all(b > a for a, b in zip(g, g[1:])), k
        m["ramps"][k] = {"colours": r, "grey": g}

    # --- the pairs, mixed --------------------------------------------------
    im = shot("mix_grey")
    rows, _ = GEN.mix_table()
    mix = []
    for k, (a, b) in enumerate(list(GEN.PAIRS) + [GEN.CONTROL]):
        r = 1 + 3 * k
        out = {"a": a, "b": b}
        for key, (row, col, w, h, *_rest) in zip(("a_alone", "b_alone", "lines", "dots"), rows[4 * k:4 * k + 4]):
            vals = [im.getpixel((M.WINDOW_X0 + col * 8 + i, M.WINDOW_Y0 + row * 8 + j))[0]
                    for j in range(h * 8) for i in range(w * 8)]
            out[key] = {"min": min(vals), "max": max(vals)}
        mix.append(out)
    m["mix"] = mix
    # what a PAL television makes of a pair: luminance kept line by line, the
    # colour (U, V) averaged -- the delay line between two lines, the narrow
    # colour band between two dots. U and V from the palette, Rec. 601.
    def uv(h):
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        y = y601(h)
        return 0.492 * (b - y), 0.877 * (r - y)
    tv = []
    for a, b in GEN.PAIRS + [GEN.CONTROL]:
        ua, va = uv(M.PALETTE[a])
        ub, vb = uv(M.PALETTE[b])
        sa, sb = math.hypot(ua, va), math.hypot(ub, vb)
        mixed = math.hypot((ua + ub) / 2, (va + vb) / 2)
        base = (sa + sb) / 2
        tv.append({"a": a, "b": b, "sat_a": round(sa, 1), "sat_b": round(sb, 1),
                   "sat_mix": round(mixed, 1),
                   "kept": None if base < 1 else round(mixed / base, 2),
                   "angle": None if min(sa, sb) < 1 else
                   round(math.degrees(abs((math.atan2(va, ua) - math.atan2(vb, ub) + math.pi)
                                          % (2 * math.pi) - math.pi)), 1)})
    m["tv_mix"] = tv

    # --- the text --------------------------------------------------------
    im = shot("text_grey")
    txt = []
    for k, (fg, bg) in enumerate(GEN.TEXT_LINES):
        r = 2 + 2 * k
        vals = {im.getpixel((M.WINDOW_X0 + 9 * 8 + i, M.WINDOW_Y0 + r * 8 + j))[0]
                for j in range(8) for i in range(len(GEN.TEXT) * 8 + 16)}
        level = {c: k for k, grp in enumerate(chips["pal"]["groups"]) for c in grp}
        txt.append({"fg": fg, "bg": bg, "grey_fg": M.GREY[fg], "grey_bg": M.GREY[bg],
                    "levels": abs(level[fg] - level[bg]),
                    "values_seen": sorted(vals), "contrast": max(vals) - min(vals)})
        assert max(vals) - min(vals) == abs(M.GREY[fg] - M.GREY[bg])
    m["text"] = txt

    # --- the picture -----------------------------------------------------
    idx, w, h = G.indices(os.path.join(HERE, "shots", "pic.png"))
    x0, y0 = M.WINDOW_X0, M.WINDOW_Y0
    win = [[idx[(y0 + y) * w + x0 + x] for x in range(320)] for y in range(200)]
    count = {}
    for row in win:
        for c in row:
            count[c] = count.get(c, 0) + 1
    edges, lost = 0, {}
    for y in range(200):
        for x in range(320):
            for dx, dy in ((1, 0), (0, 1)):
                if x + dx < 320 and y + dy < 200:
                    a, b = win[y][x], win[y + dy][x + dx]
                    if a != b:
                        edges += 1
                        if M.GREY[a] == M.GREY[b]:
                            k = f"{min(a, b)}-{max(a, b)}"
                            lost[k] = lost.get(k, 0) + 1
    cells = max(len({win[r * 8 + j][c * 8 + i] for j in range(8) for i in range(8)})
                for r in range(25) for c in range(40))
    m["pic"] = {"pixels": {str(c): n for c, n in sorted(count.items())},
                "colours": len(count), "most_in_a_cell": cells,
                "edges": edges, "edges_lost": sum(lost.values()), "lost": lost}

    # --- the timing of a pixel (the arithmetic of the section on wide pixels)
    dot = 8 * M.CLOCK_PAL
    m["pixel"] = {"dot_clock_hz": dot, "hires_ns": round(1e9 / dot, 1),
                  "multi_ns": round(2e9 / dot, 1),
                  "luma_mhz": 5.0, "chroma_mhz": 1.3,
                  "luma_half_period_ns": round(1e9 / 5e6 / 2, 1),
                  "chroma_half_period_ns": round(1e9 / 1.3e6 / 2, 1),
                  "chroma_pixels": round(1e9 / 1.3e6 / 2 / (1e9 / dot), 2),
                  "alternate_dots_mhz": round(dot / 2 / 1e6, 3)}

    json.dump(m, open(os.path.join(HERE, "meas07.json"), "w"), indent=1)
    print("meas07.json:", ", ".join(f"{k} {v['levels']} levels" for k, v in chips.items()),
          "| ramp down", m["ramp"]["down"], "bad down", m["ramp_bad"]["down"],
          "| pic edges lost", m["pic"]["edges_lost"], "of", m["pic"]["edges"],
          "| crt identical", m["crt_identical"])


if __name__ == "__main__":
    main()
