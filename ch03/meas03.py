#!/usr/bin/env python3
"""meas03.py -- every number of chapter 3, read from its photographs, from
what VICE's monitor printed, and from the lab itself.

    python3 meas03.py           (after cap03.py and cap03.py unfixed)

Writes meas03.json. Two of its parts change from computer to computer and
from run to run, and checkup.py leaves them out when it compares: the
versions of the tools ("versions") and the ten photographs that are not
taken at a fixed frame ("unfixed").
"""
import hashlib
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import meas as M                # noqa: E402
import screen                   # noqa: E402
import sim6502 as S             # noqa: E402
import vicecap as V             # noqa: E402
import gen03 as G               # noqa: E402
import cap03 as C               # noqa: E402

SHOTS = os.path.join(HERE, "shots")


def shot(name):
    return os.path.join(SHOTS, name + ".png")


def md5(name):
    return hashlib.md5(open(shot(name), "rb").read()).hexdigest()


def rgb(name):
    return np.asarray(Image.open(shot(name)).convert("RGB")).astype(int)


def counter(name):
    """the frames since RUN, as the test card printed them"""
    row, col = G.COUNT_AT
    text = screen.read(shot(name))[row][col:col + 4]
    assert "?" not in text, (name, text)
    return int(text, 16)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    vice = subprocess.run([V.vice(), "-version"], capture_output=True, text=True)
    import PIL
    return [["acme --version", acme.splitlines()[0].strip()],
            ["x64sc -version", (vice.stdout + vice.stderr).strip().splitlines()[0]],
            ["python3 --version", "Python " + sys.version.split()[0]],
            ["numpy, Pillow", f"{np.__version__}, {PIL.__version__}"]]


def window(name):
    """the window: every pixel that is not the border's colour"""
    a = rgb(name)
    border = a[0, 0]
    ys, xs = np.where((a != border).any(axis=2))
    h, w = a.shape[:2]
    return {"w": w, "h": h, "x0": int(xs.min()), "y0": int(ys.min()),
            "x1": int(xs.max()), "y1": int(ys.max())}


def chip_line(log):
    m = re.search(r'VIC-II: Initializing chip model "(\w+)" \((\d+) cycles per line, '
                  r'(\d+) raster lines\)', log)
    return m.group(1), int(m.group(2)), int(m.group(3))


def corners(name, std, borders):
    """the top-left pixel of each sprite of where.prg, in the photograph and in
    the chip's coordinates"""
    a = rgb(name)
    pal = {tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)): c for c, h in enumerate(M.PALETTE)}
    out = []
    for x, y, c in G.WHERE:
        col = tuple(int(M.PALETTE[c][i:i + 2], 16) for i in (0, 2, 4))
        ys, xs = np.where((a == col).all(axis=2))
        assert len(ys), (name, c)
        r = int(ys.min())
        k = int(xs[ys == r].min())
        cx, line = M.chip_xy(k, r, std, borders)
        out.append({"X": x, "Y": y, "colour": c, "col": k, "row": r,
                    "col_minus_X": k - x, "row_minus_Y": r - y,
                    "chip_X": cx, "chip_line": line})
    assert all(pal.get(tuple(p)) is not None for p in a.reshape(-1, 3)[::97])
    return out


def cells_differ(a, b):
    """the 8 x 8 cells of the window that are not the same in two photographs"""
    x0, y0 = M.WINDOW_X0, M.WINDOW_Y0
    out = []
    for r in range(25):
        for c in range(40):
            p = a[y0 + 8 * r:y0 + 8 * r + 8, x0 + 8 * c:x0 + 8 * c + 8]
            q = b[y0 + 8 * r:y0 + 8 * r + 8, x0 + 8 * c:x0 + 8 * c + 8]
            if (p != q).any():
                out.append((r, c))
    return out


def monitor(name):
    t = open(os.path.join(SHOTS, name + ".mon")).read()
    return t


def tree(path, skip=("__pycache__", "shots", "figures")):
    out = []
    for f in sorted(os.listdir(path)):
        if f in ("__pycache__",) or f.startswith("."):
            continue
        full = os.path.join(path, f)
        out.append(f + ("/" if os.path.isdir(full) else ""))
    return out


def main():
    m = {"versions": versions()}

    # ---- the program file
    data = open(os.path.join(HERE, "lab.prg"), "rb").read()
    m["lab_prg"] = {"size": len(data), "first_bytes": [f"{b:02X}" for b in data[:20]],
                    "code_bytes": [f"{b:02X}" for b in data[17:21]]}

    # ---- the command line, as vicecap.py builds it for lab.prg
    cmd = V.command("lab.prg", "shots/lab.png")
    cmd[0] = "x64sc"
    m["command"] = cmd
    m["frames"] = C.FRAMES
    m["limitcycles"] = C.FRAMES * M.FRAME_PAL

    # ---- the captures that break a rule
    lab = counter("lab")
    caps = {}
    for name, prog, std, borders, drop, extra in C.JOBS:
        if prog != "lab" or borders != "normal" or std != "pal" or "-moncommands" in extra:
            continue
        caps[name] = {"md5": md5(name), "same_as_lab": md5(name) == md5("lab"),
                      "counter": counter(name), "later_frames": lab - counter(name)}
    m["captures"] = caps
    # VICE's colour controls left as they come: the sixteen bars against the palette
    bars = []
    a, b = rgb("lab"), rgb("lab_colours")
    yb = M.WINDOW_Y0 + 8 * G.BAR_ROWS[0] + 4
    for n in range(16):
        xb = M.WINDOW_X0 + 8 * (G.BAR_COL + 2 * n) + 4
        want = tuple(int(M.PALETTE[n][i:i + 2], 16) for i in (0, 2, 4))
        bars.append({"colour": n, "palette": M.PALETTE[n],
                     "book": "%02X%02X%02X" % tuple(a[yb, xb]),
                     "vice": "%02X%02X%02X" % tuple(b[yb, xb]),
                     "worst": int(np.abs(b[yb, xb] - np.array(want)).max())})
    assert all(x["book"] == x["palette"] for x in bars)
    m["colours"] = {"bars": bars, "wrong": sum(x["vice"] != x["palette"] for x in bars),
                    "worst": max(x["worst"] for x in bars),
                    "unchanged": [x["colour"] for x in bars if x["vice"] == x["palette"]]}

    # ---- not at a fixed frame: VICE's own random start, and the clock
    m["unfixed"] = {"vice": [{"name": j[0], "md5": md5(j[0]), "counter": counter(j[0])}
                             for j in C.VICE_OWN],
                    "clock": [{"name": name, "md5": md5(name), "counter": counter(name),
                               "seconds": s} for name, s in C.CLOCK],
                    # autostart turns warp on while it loads, even with -warp left out
                    "autostart_warp": all("AUTOSTART: Turning Warp mode on." in
                                          open(os.path.join(SHOTS, name + ".log"),
                                               encoding="latin-1").read()
                                          for name, s in C.CLOCK)}

    # ---- the geometry, again, from the test card
    geo = {}
    for std in ("pal", "ntsc"):
        for borders in ("normal", "full", "debug"):
            name = "lab" + ("" if std == "pal" else "_ntsc") + ("" if borders == "normal" else "_" + borders)
            g = window(name)
            w, h, x0, y0 = M.GEOMETRY[std, borders]
            assert (g["w"], g["h"], g["x0"], g["y0"]) == (w, h, x0, y0), (name, g)
            assert (g["x1"] - g["x0"], g["y1"] - g["y0"]) == (319, 199), (name, g)
            g["first_line"] = M.chip_xy(0, 0, std, borders)[1]
            g["first_X"] = M.chip_xy(0, 0, std, borders)[0]
            geo[f"{std}_{borders}"] = g
    m["geometry"] = geo

    # ---- the seven machines
    mach = []
    for std, chip in [("pal", "6569"), ("palold", "6569R1"), ("palnew", "8565"),
                      ("paln", "6572"), ("ntsc", "6567R8"), ("ntscold", "6567R56A"),
                      ("ntscnew", "8562")]:
        name = "lab" if std == "pal" else "lab_" + std
        log = open(os.path.join(SHOTS, name + ".log"), encoding="latin-1").read()
        vic, cyc, lines = chip_line(log)
        im = Image.open(shot(name))
        mach.append({"machine": std, "model": V.MODEL[std], "chip": vic, "cycles": cyc,
                     "lines": lines, "size": list(im.size), "counter": counter(name),
                     "limitcycles": C.FRAMES * V.FRAME[std]})
    m["machines"] = mach

    # ---- where.prg: sprite coordinates and photograph pixels
    wh = {}
    for name, prog, std, borders, drop, extra in C.JOBS:
        if prog == "where":
            cs = corners(name, std, borders)
            dx = {c["col_minus_X"] for c in cs}
            dy = {c["row_minus_Y"] for c in cs}
            assert len(dx) == 1 and len(dy) == 1, (name, dx, dy)
            assert all(c["chip_X"] == c["X"] and c["chip_line"] == c["Y"] + 1 for c in cs), name
            wh[name] = {"col_minus_X": dx.pop(), "row_minus_Y": dy.pop(), "corners": cs}
    m["where"] = wh

    # ---- Where it breaks: !text instead of !scr
    d = cells_differ(rgb("lab"), rgb("lab_text"))
    rows = sorted({r for r, c in d})
    key_cols = sorted(c for r, c in d if r == 0)
    m["text"] = {"cells": len(d), "rows": rows, "key_columns": key_cols,
                 "counter_cells": sorted(c for r, c in d if r == G.COUNT_AT[0] and c >= G.COUNT_AT[1])}

    # ---- the monitor
    mon = monitor("lab_monitor")
    regs_head, regs = next((mon.split("\n")[i], mon.split("\n")[i + 1])
                           for i, l in enumerate(mon.split("\n")) if "ADDR A" in l)
    brk = re.search(r"\(Stop on  exec (\w+)\)\s+(\d+)/\$\w+,\s+(\d+)/", mon)
    io = re.search(r">C:d000\s+((?:[0-9a-f]{2}\s+){64})", mon).group(1).split()
    summary = mon[mon.index("Raster cycle/line"):mon.index("(C:) m 0400")].strip("\n").split("\n")
    mem = re.search(r">C:0400\s+((?:[0-9a-f]{2}\s+){40})", mon).group(1).split()
    log = open(os.path.join(SHOTS, "lab_monitor.log"), encoding="latin-1").read()
    later = [int(c) for c in re.findall(r"\(Stop on  exec 08cd\)\s+250/\$0fa,\s+(\d+)/", log)]
    m["monitor"] = {"break_at": brk.group(1), "line": int(brk.group(2)), "cycle": int(brk.group(3)),
                    "regs_head": regs_head, "regs": regs, "io": io, "summary": summary,
                    "screen_row0": mem, "cycles_later_frames": later[1:15],
                    "cycles_seen": sorted(set(later)), "count": C.address("count")}
    sw = monitor("lab_stopwatch")
    after = next(sw.split("\n")[i + 1] for i, l in enumerate(sw.split("\n")) if "ADDR A" in l)
    m["stopwatch"] = {"steps": G.STEPS, "cycles": int(re.search(r"Stopwatch:\s+(\d+)", sw).group(1)),
                      "line_after": int(after.split()[8]), "cycle_after": int(after.split()[9]),
                      "pc_after": after.split()[0].lstrip(".;")}
    # the same instructions on paper: sim6502, from the label count to the label shown
    mc = S.Machine(os.path.join(HERE, "lab.prg"))
    mc.pc, mc.t = int(C.address("count"), 16), 250 * 63 + 2
    stop = int(C.address("shown"), 16)
    n = 0
    while mc.pc != stop:
        mc.step()
        n += 1
    m["stopwatch"]["model_cycles"] = mc.t - (250 * 63 + 2)
    m["stopwatch"]["model_steps"] = n
    assert m["stopwatch"]["model_steps"] == G.STEPS
    assert m["stopwatch"]["model_cycles"] == m["stopwatch"]["cycles"]

    # ---- the repository as it stands at the end of chapter 3: the folders of
    # later chapters (some were written first) are left out, so that the
    # numbers stay the same as the book grows
    later = [f for f in tree(ROOT) if re.fullmatch(r"(ch\d\d|app\w)/", f)
             and not f.startswith(("ch01", "ch02", "ch03"))]
    m["repo_top"] = [f for f in tree(ROOT) if f not in later]
    folders = [f.rstrip("/") for f in m["repo_top"] if f.startswith(("ch", "day0", "instr"))]
    r = subprocess.run([sys.executable, os.path.join(ROOT, "verify.py")] + folders,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    m["verify"] = r.stdout.strip().splitlines()[-1]
    m["verify_folders"] = folders
    m["repo_ch03"] = tree(HERE)

    # ---- the instrument (instr/)
    ins = json.load(open(os.path.join(ROOT, "instr", "meas_cycles.json")))
    m["instrument"] = {"variants": [{"name": k, "sprites": v["sprites"], "stolen": v["stolen_total"],
                                     "values": v["values"], "fits": v["fits"]}
                                    for k, v in ins.items() if k != "_summary"],
                       "summary": ins["_summary"]}

    # ---- the figures' greys
    m["greys"] = [{"colour": c, "rgb": M.PALETTE[c], "grey": M.GREY[c]} for c in range(16)]

    json.dump(m, open(os.path.join(HERE, "meas03.json"), "w"), indent=1)

    # ---- what the chapter says
    assert caps["lab_again"]["same_as_lab"] and caps["lab_nowarp"]["same_as_lab"]
    assert caps["lab_crt"]["same_as_lab"] and not caps["lab_colours"]["same_as_lab"]
    assert all(caps[f"lab_random{s}"]["later_frames"] > 0 for s in (1, 2, 3))
    assert len({caps[f"lab_random{s}"]["md5"] for s in (1, 2, 3)}) == 3
    assert m["unfixed"]["autostart_warp"]
    print("lab", lab, {k: (v["counter"], v["same_as_lab"]) for k, v in caps.items()})
    print("unfixed", {k: [x["counter"] for x in m["unfixed"][k]] for k in ("vice", "clock")})
    print("colours wrong", m["colours"]["wrong"], "worst", m["colours"]["worst"])
    print("where", {k: (v["col_minus_X"], v["row_minus_Y"]) for k, v in wh.items()})
    print("text", m["text"])
    print("monitor", m["monitor"]["line"], m["monitor"]["cycle"], m["monitor"]["cycles_seen"])
    print("stopwatch", m["stopwatch"])
    print("verify", m["verify"])
    print("all as expected")


if __name__ == "__main__":
    main()
