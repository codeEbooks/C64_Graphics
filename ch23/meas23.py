#!/usr/bin/env python3
"""meas23.py -- the numbers of chapter 23, read from its photographs.

    python3 meas23.py           (after cap23.py)

The chapter's claim is that its programs are understood, not just seen to
work: tools/sim6502.py, a 6510 written from the 6502's timing tables and
Bauer's rules for the bad lines, says in which cycle every write lands, and
from that this script paints every pixel of every debug photograph. One
number is not in the model and is fitted here, once for all programs: K,
the pixel of the debug photograph where a write in cycle c shows, x = 8c + K,
for the border and for the background. The cycle in which the raster
register changes is Bauer's, cycle 1: a change in cycle 2 would move every
write one cycle later and fit as well with K eight pixels smaller, so the
photographs alone cannot decide it, and the script says so.

Then: every pixel of the eight PAL debug photographs and of the normal ones
must be as predicted; bars.prg started at fifteen different moments must give
the same photograph; moving.prg must step its sine exactly SPEED a frame;
and the NTSC photographs give the drift of a PAL program on an NTSC machine.
Writes meas23.json; stops with an error if any check fails.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import grey as G
import gen23
import meas as M
import sim6502 as S
import vicecap as V

SHOTS = os.path.join(HERE, "shots")
REGS = (0xD020, 0xD021, 0xD022, 0xD023)
STD = {"pal": S.PAL, "ntsc": S.NTSC, "ntscold": S.NTSC_OLD}
DEBUG = {"pal": (M.DEBUG_PAL, M.DEBUG_FIRST_LINE_PAL),
         "ntsc": (M.DEBUG_NTSC, M.DEBUG_FIRST_LINE_NTSC)}


def photo(name):
    idx, w, h = G.indices(os.path.join(SHOTS, name + ".png"))
    return np.array(idx, dtype=np.int16).reshape(h, w)


# ---------------------------------------------------------------------------
# the model: the writes of one steady frame

def writes(prog, std=S.PAL, rc=1, frame=6):
    """{register: (positions, values)}: position = 8 * (cycles from the start
    of the frame to the write's cycle, counted from 1), before K is added.
    The last writes of the frame before come first, at negative positions,
    so that every pixel has a colour."""
    m = S.Machine(os.path.join(HERE, prog + ".prg"), std=std, raster_change=rc)
    m.run(0x810, 1000, (frame + 1) * m.frame)
    lo = frame * m.frame
    out = {}
    for reg in REGS:
        allw = [(t - lo, v) for t, a, v in m.writes if a == reg and t < lo + m.frame]
        if not allw:
            continue
        before = [(t, v) for t, v in allw if t < -m.frame]
        w = ([(-10 ** 7, before[-1][1])] if before else []) + \
            [(t, v) for t, v in allw if t >= -m.frame]
        pos = np.array([8 * (t + 1) for t, v in w])       # t + 1: cycles count from 1
        out[reg] = (pos, np.array([v for t, v in w]))
    return out


def paint(wr, reg, k, width, height, first, lines_in_frame):
    """the value of `reg` at every pixel: the last write whose pixel is not
    after this one"""
    pos, val = wr[reg]
    line = (np.arange(height) + first) % lines_in_frame
    p = line[:, None] * width + np.arange(width)[None, :]
    i = np.searchsorted(pos + k, p, side="right") - 1
    if (i < 0).any():
        raise SystemExit("a pixel before the first write: run the model longer")
    return val[i]


# ---------------------------------------------------------------------------
# what each pixel shows: border, background, or a character's own pixel

CHARGEN = "chargen-901225-01.bin"


def chargen():
    """the character ROM, read from VICE's installation (it is not in the
    book's repository: it belongs to Commodore)"""
    root = os.path.dirname(os.path.dirname(os.path.realpath(V.vice())))
    path = os.path.join(root, "share", "vice", "C64", CHARGEN)
    return open(path, "rb").read()


def text_source():
    """per pixel of the window, -1 for the background, else the colour of a
    character's pixel: black text (naive, behind, full)"""
    rom = chargen()
    codes = []
    for t in gen23.text_rows():
        for ch in t:
            o = ord(ch)
            codes.append(o - 64 if 65 <= o <= 90 else o)
    src = np.full((200, 320), -1, dtype=np.int16)
    for r in range(25):
        for c in range(40):
            code = codes[r * 40 + c]
            for y in range(8):
                b = rom[code * 8 + y]
                for x in range(8):
                    if b >> (7 - x) & 1:
                        src[r * 8 + y, c * 8 + x] = 0
    return src


def sky_source():
    """per pixel of the window: -1 background, -2 BG1, -3 BG2, else the
    cell's own colour (multicolour: two pixels for each pair)"""
    pix, _, _, colour = gen23.sky_scene()
    src = np.zeros((200, 320), dtype=np.int16)
    for y in range(200):
        for x in range(160):
            v = pix[y][x]
            s = (-1, -2, -3, colour[(y // 8) * 40 + x // 4] & 7)[v]
            src[y, 2 * x] = src[y, 2 * x + 1] = s
    return src


def predict(prog, std_name, ks, rc, wr=None, source=None):
    """the debug photograph of `prog`, pixel by pixel, from the model"""
    (w, h, wx0, wy0), first = DEBUG[std_name]
    std = STD[std_name]
    wr = wr or writes(prog, std, rc)
    img = paint(wr, 0xD020, ks[0xD020], w, h, first, std["lines"])
    if source is not None:
        win = (slice(wy0, wy0 + 200), slice(wx0, wx0 + 320))
        bg = paint(wr, 0xD021, ks[0xD021], w, h, first, std["lines"])[win]
        out = np.where(source == -1, bg, source)
        for reg, code in ((0xD022, -2), (0xD023, -3)):
            if (source == code).any():
                v = paint(wr, reg, ks[reg], w, h, first, std["lines"])[win]
                out = np.where(source == code, v, out)
        img[win] = out
    return img


# ---------------------------------------------------------------------------

PAL_DEBUG = ["bars", "bars_mid", "bars_bad", "naive", "behind", "full", "inline", "sky"]


def sources():
    t = text_source()
    return {"naive": t, "behind": t, "full": t, "sky": sky_source()}


def fit(srcs):
    """K for the border and the background registers, for a raster change in
    cycle 1 (Bauer) and in cycle 2: the K that leaves fewest pixels wrong.
    BG1 and BG2 (sky.asm) change only where no pixel uses them, so their K
    cannot be seen: they are given the background's."""
    photos = {p: photo(p + "_debug") for p in PAL_DEBUG}
    result = {}
    for rc in (1, 2):
        wrs = {p: writes(p, S.PAL, rc) for p in PAL_DEBUG}
        ks = {r: 0 for r in REGS}
        for reg in (0xD020, 0xD021):
            best = None
            for k in range(-16, 17):
                ks[reg] = k
                if reg == 0xD021:
                    ks[0xD022] = ks[0xD023] = k
                bad = 0
                for p in PAL_DEBUG:
                    if reg not in wrs[p] or (reg == 0xD021 and p not in srcs):
                        continue
                    bad += int((predict(p, "pal", ks, rc, wrs[p], srcs.get(p)) != photos[p]).sum())
                if best is None or bad < best[0]:
                    best = (bad, k)
            ks[reg] = best[1]
            if reg == 0xD021:
                ks[0xD022] = ks[0xD023] = best[1]
        total = {p: int((predict(p, "pal", ks, rc, wrs[p], srcs.get(p)) != photos[p]).sum())
                 for p in PAL_DEBUG}
        result[rc] = (ks.copy(), total)
    return result


def normal_from_debug(img, std_name="pal"):
    """the normal photograph is a part of the debug one"""
    if std_name == "pal":
        y0 = M.FIRST_LINE_PAL - M.DEBUG_FIRST_LINE_PAL
        return img[y0:y0 + M.SHOT_H, 104:104 + M.SHOT_W]
    y0 = M.FIRST_LINE_NTSC - M.DEBUG_FIRST_LINE_NTSC
    return img[y0:y0 + M.SHOT_H_NTSC, 104:104 + M.SHOT_W]


def states(prog, std, starts=63, frame=10, frames=3):
    """the different frames a program shows, from `starts` start times and
    over `frames` frames in a row: one if it is stable"""
    fr = std["lines"] * std["cycles"]
    seen = {}
    for t0 in range(0, fr, fr // starts + 1):
        m = S.Machine(os.path.join(HERE, prog + ".prg"), std=std)
        m.run(0x810, t0, (frame + frames + 1) * m.frame)
        for f in range(frame, frame + frames):
            lo = f * m.frame
            w = [(t - lo, a, v) for t, a, v in m.writes if a == 0xD020 and t < lo + m.frame]
            key = tuple((t, v) for t, a, v in w if t >= -m.frame)
            before = [v for t, a, v in w if t < -m.frame]
            key = ((before[-1] if before else None),) + key
            seen.setdefault(key, 0)
            seen[key] += 1
    return list(seen)


def paint_state(state, k, width, height, first, lines_in_frame):
    wr = {0xD020: (np.array([-8 * 10 ** 7] + [8 * (t + 1) for t, v in state[1:]]),
                   np.array([state[0] if state[0] is not None else 0] + [v for t, v in state[1:]]))}
    return paint(wr, 0xD020, k, width, height, first, lines_in_frame)


# ---------------------------------------------------------------------------
# stability: the same photograph from fifteen different starts

PADS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 100, 1000, 1234]


def padded_photos(std_name, std, prog_name):
    """bars (or bars_ntsc) with a delay of PADS[i] cycles before anything
    else, assembled and photographed in a temporary folder"""
    tmp = tempfile.mkdtemp(prefix="pad23-")
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(HERE, inc), tmp)
    out = []
    for pad in PADS:
        src = gen23.bars(gen23.bars_table(), prog_name, "a later start.", std=std, pad=pad)
        asm = os.path.join(tmp, f"pad{pad}.asm")
        prg = asm[:-4] + ".prg"
        open(asm, "w").write(src)
        subprocess.run(["acme", "-f", "cbm", "-o", prg, asm], check=True, cwd=tmp)
        png = os.path.join(tmp, f"pad{pad}.png")
        V.capture(prg, png, std_name, "normal", 250)
        out.append(G.indices(png)[0])
    shutil.rmtree(tmp)
    return out


# ---------------------------------------------------------------------------

def labels(path):
    """ACME's label file: name -> value"""
    out = {}
    for ln in open(path):
        if "=" in ln:
            name, val = ln.split("=", 1)
            out[name.strip()] = int(val.split(";")[0].strip().replace("$", "0x"), 16)
    return out


def edges(row):
    """x of every pixel whose colour differs from the one before"""
    return [x for x in range(1, len(row)) if row[x] != row[x - 1]]


def moving_phase(img):
    """the step of the sine shown in a normal photograph of moving.prg"""
    col = img[gen23.TOPLINE + 1 - M.FIRST_LINE_PAL:
              gen23.TOPLINE + 1 + gen23.MOVE_H - M.FIRST_LINE_PAL, 200]
    hits = [p for p in range(256) if list(col) == gen23.moving_frame(p)]
    if len(hits) != 1:
        raise SystemExit(f"moving: {len(hits)} steps of the sine fit the photograph")
    return hits[0]


def drift(img, first_line, cyc_pixels=8):
    """the NTSC photographs: for every colour boundary that falls inside a
    line, its x; and the slope, pixels per line, of a run of boundaries"""
    pts = []
    for y in range(img.shape[0]):
        for x in edges(list(img[y])):
            pts.append((y + first_line, x))
    return pts


def main():
    srcs = sources()
    res = fit(srcs)
    for rc, (ks, total) in res.items():
        print(f"RC={rc}: K", {hex(r): k for r, k in ks.items()}, "pixels wrong", total)
    # Bauer's raster change, cycle 1, must fit every pixel. A change in cycle
    # 2 moves every write one cycle later and fits as well, with K eight
    # pixels smaller: these photographs cannot tell the two apart
    rc = 1
    ks, total = res[rc]
    assert sum(total.values()) == 0, total
    out = {"rc": rc, "k": {hex(r): k for r, k in ks.items()},
           "wrong_by_rc": {str(r): sum(t.values()) for r, (_, t) in res.items()},
           "k_by_rc": {str(r): {hex(g): k for g, k in kk.items()} for r, (kk, _) in res.items()},
           "pixels_checked": {p: int(np.prod(photo(p + "_debug").shape)) for p in PAL_DEBUG}}

    # the normal photographs, from the same prediction
    normal = {}
    for p in PAL_DEBUG:
        pred = normal_from_debug(predict(p, "pal", ks, rc, source=srcs.get(p)))
        normal[p] = int((pred != photo(p)).sum())
    print("normal photographs, pixels wrong:", normal)
    assert not any(normal.values()), normal
    out["normal_wrong"] = normal

    # where the writes land (the model, confirmed by the photographs)
    land = {}
    for p in ("bars", "bars_mid", "behind", "full", "sky", "moving"):
        wr = writes(p, S.PAL, rc)
        land[p] = {}
        for reg, (pos, val) in wr.items():
            cyc = sorted({int(x // 8 - 1) % 63 + 1 for x in pos[pos > 0]})
            land[p][hex(reg)] = cyc
    out["cycles"] = land
    print("cycles of the writes:", land)

    # naive: where each row's writes land, and the lines with no write
    m = S.Machine(os.path.join(HERE, "naive.prg"), raster_change=rc)
    m.run(0x810, 1000, 7 * m.frame)
    lo = 6 * m.frame
    nw = [m.where(t) for t, a, v in m.writes if a == 0xD021 and lo <= t < lo + m.frame]
    lines_written = {l for l, c in nw}
    out["naive"] = {"first": nw[0], "second": nw[1], "last": nw[-1],
                    "count": len(nw),
                    "skipped": sorted(set(range(nw[0][0], nw[-1][0] + 1)) - lines_written),
                    "row_cycles": [c for (l, c) in nw if (l - gen23.FIRST_BAD) % 8 == 1][:8]}
    rows = {}
    for l, c in nw:
        rows.setdefault((l - gen23.FIRST_BAD) // 8, set()).add(c)
    out["naive"]["rows"] = [[r, sorted(cs)] for r, cs in sorted(rows.items())]
    print("naive:", out["naive"])

    # moving: in which line the drawing of the next frame ends
    tmp = tempfile.mkdtemp(prefix="lbl23-")
    subprocess.run(["acme", "-f", "cbm", "-l", os.path.join(tmp, "moving.lbl"),
                    "-o", os.path.join(tmp, "moving.prg"), "moving.asm"], check=True, cwd=HERE)
    lbl = labels(os.path.join(tmp, "moving.lbl"))
    shutil.rmtree(tmp)
    m = S.Machine(os.path.join(HERE, "moving.prg"), raster_change=rc)
    m.pc, m.t = 0x810, 1000
    ends = []
    while m.t < 8 * m.frame:
        if m.pc == lbl["drawn"]:
            ends.append(m.where())
        m.step()
    assert len(set(ends[2:])) <= 2, ends
    out["moving_drawn"] = max(ends[2:])
    print("moving: drawing ends in", out["moving_drawn"])

    # bars_bad: the colour left in the border
    img = photo("bars_bad")
    out["bars_bad"] = {"top": int(img[0, 0]), "bottom": int(img[-1, 0]),
                       "cut_line": None}
    t = gen23.bars_bad_table()
    out["bars_bad"]["stuck"] = t[len(gen23.bars_table()) - 1]
    out["bars_bad"]["table"] = len(t)
    out["bars_bad"]["count"] = len(gen23.bars_table())
    assert out["bars_bad"]["top"] == out["bars_bad"]["stuck"] == out["bars_bad"]["bottom"]

    # stability: fifteen starts
    base = G.indices(os.path.join(SHOTS, "bars.png"))[0]
    pal = padded_photos("pal", gen23.PAL, "bars")
    same = sum(p == base for p in pal)
    print(f"bars.prg from {len(PADS)} starts: {same} photographs identical to bars.png")
    assert same == len(PADS)
    base_n = G.indices(os.path.join(SHOTS, "bars_ntsc.png"))[0]
    ntsc = padded_photos("ntsc", gen23.NTSC, "bars_ntsc")
    same_n = sum(p == base_n for p in ntsc)
    print(f"bars_ntsc.prg on NTSC from {len(PADS)} starts: {same_n} identical")
    assert same_n == len(PADS)
    out["stable"] = {"pads": PADS, "pal_identical": same, "ntsc_identical": same_n}

    # moving: the step of the sine in two photographs 25 frames apart
    p1 = moving_phase(photo("moving"))
    p2 = moving_phase(photo("moving_later"))
    step = (p2 - p1) % 256
    print(f"moving: sine step {p1}, then {p2}: {step} in 25 frames")
    assert step == (25 * gen23.MOVE_SPEED) % 256
    out["moving"] = {"phase": p1, "phase_later": p2, "frames": 25, "step": step}

    # inline: stripe width in band A, step per line in band B
    img = photo("inline")
    ya = gen23.BAND_A + 5 - M.FIRST_LINE_PAL
    ea = edges(list(img[ya]))
    widths = sorted({b - a for a, b in zip(ea, ea[1:])})
    yb = gen23.BAND_B + 10 - M.FIRST_LINE_PAL
    shift = [edges(list(img[yb + i])) for i in range(4)]
    steps = sorted({b[0] - a[0] for a, b in zip(shift, shift[1:])})
    print("inline: edges", ea, "widths", widths, "band B steps", steps)
    out["inline"] = {"edges_a": ea, "widths": widths, "steps_b": steps}

    # NTSC: the PAL program drifts. Each colour step starts on a line, with
    # the boundary at some x; the next step two lines lower, 2 x 2 cycles left
    nt = {}
    for name, std_name, first in (("bars_on_ntsc", "ntsc", M.FIRST_LINE_NTSC),
                                  ("bars_on_ntscold", "ntscold", M.FIRST_LINE_NTSC)):
        img = photo(name)
        pts = drift(img, first)
        xs = {}
        for line, x in pts:
            xs.setdefault(line, []).append(x)
        lines_ = sorted(l for l in xs if len(xs[l]) == 1)
        d = [(b, xs[b][0] - xs[a][0]) for a, b in zip(lines_, lines_[1:]) if b - a == 2]
        nt[name] = {"boundaries": len(pts), "first_line": pts[0][0] if pts else None,
                    "x_change_per_2_lines": sorted({dx for _, dx in d})}
    print("NTSC:", nt)
    out["ntsc"] = nt

    # NTSC, pixel by pixel: K on the 6567R8 from the program counted for it;
    # then the PAL program, whose frame depends on when it started; on the
    # 6567R56A it changes from frame to frame. Every photograph must be one
    # of the frames the model says the program can show.
    (w, h, _, _), first = DEBUG["ntsc"]
    st_n = states("bars_ntsc", S.NTSC)
    assert len(st_n) == 1
    ph = photo("bars_ntsc_debug")
    k_n = min(range(-16, 17), key=lambda k: int((paint_state(st_n[0], k, w, h, first, 263) != ph).sum()))
    wrong_n = int((paint_state(st_n[0], k_n, w, h, first, 263) != ph).sum())
    print(f"NTSC: K = {k_n}, bars_ntsc_debug pixels wrong: {wrong_n}")
    assert wrong_n == 0
    ntsc_states = {}
    for name, std, std_name in (("bars_on_ntsc", S.NTSC, "ntsc"),
                                ("bars_on_ntscold", S.NTSC_OLD, "ntscold")):
        sts = states("bars", std)
        ph = photo(name + "_debug")
        hh, ww = ph.shape
        best = min(((int((paint_state(st, k, ww, hh, f0, std["lines"]) != ph).sum()), k, f0, i)
                    for i, st in enumerate(sts) for k in (k_n,) for f0 in range(0, 41)))
        print(f"{name}: {len(sts)} different frames in the model; the photograph is frame "
              f"{best[3]} with {best[0]} pixels wrong (first line of the photograph {best[2]})")
        assert best[0] == 0
        ntsc_states[name] = {"model_frames": len(sts), "first_line_debug": best[2]}
    out["ntsc_k"] = k_n
    out["ntsc_states"] = ntsc_states
    # frame after frame: the same on the 6567R8, a cycle of frames on the 6567R56A
    tmp = tempfile.mkdtemp(prefix="frames23-")
    for name, std_name in (("bars_on_ntsc", "ntsc"), ("bars_on_ntscold", "ntscold")):
        seq = []
        for f in range(250, 254):
            png = os.path.join(tmp, f"{std_name}_{f}.png")
            V.capture(os.path.join(HERE, "bars.prg"), png, std_name, "normal", f)
            seq.append(tuple(G.indices(png)[0]))
        order = [seq.index(x) for x in seq]
        ntsc_states[name]["frames_250_253"] = order
        print(f"{name}, frames 250 to 253: {order}")
    shutil.rmtree(tmp)
    assert ntsc_states["bars_on_ntsc"]["frames_250_253"] == [0, 0, 0, 0]
    assert len(set(ntsc_states["bars_on_ntscold"]["frames_250_253"])) == \
        ntsc_states["bars_on_ntscold"]["model_frames"]
    pal_on_ntsc = padded_photos("ntsc", gen23.PAL, "bars")
    distinct = len({tuple(p) for p in pal_on_ntsc})
    print(f"bars.prg on NTSC from {len(PADS)} starts: {distinct} different photographs")
    assert distinct > 1
    out["stable"]["pal_on_ntsc_distinct"] = distinct

    with open(os.path.join(HERE, "meas23.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("meas23.json written")


if __name__ == "__main__":
    main()
