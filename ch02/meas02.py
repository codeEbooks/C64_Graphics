#!/usr/bin/env python3
"""meas02.py -- the numbers of chapter 2, read from its photographs.

    python3 meas02.py            (after cap02.py)  -> meas02.json

  * steal: tools/sim6502.py runs steal.prg on paper, with the bad lines and
    the eight sprites' DMA, and paints the debug photograph from the writes
    to $D020 and $D021; it must agree with VICE on every pixel. The model
    also says how many cycles the processor waited in each line.
  * regs: the 64 values regs.prg prints, read with tools/screen.py, and the
    number of copies that agree.
  * control and control_small: the window, where the border is not.
  * the five modes: the window of each photograph is the picture scene02.py
    says the mode shows, pixel for pixel; and how much of the drawn picture
    that is. mode_sprites: the bitmap with the eight balloons drawn on it
    from the sprite registers' values, pixel for pixel.
  * dots: on each of the seven chips, the photograph's size (cycles in a
    line, and lines), the chip VICE reports, and the grey dots of a loop.
  * banks: how many cells show the checkerboard, how many show text.
  * den and den_bad: the text four lines lower; a screen of one colour.
"""
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import meas as M          # noqa: E402
import grey as G          # noqa: E402
import screen             # noqa: E402
import sim6502 as S       # noqa: E402
import gen02              # noqa: E402
import scene02 as SC      # noqa: E402
import cap02              # noqa: E402

SHOTS = os.path.join(HERE, "shots")


def photo(name):
    idx, w, h = G.indices(os.path.join(SHOTS, name + ".png"))
    return np.array(idx, dtype=np.int16).reshape(h, w)


def window(a):
    return a[M.WINDOW_Y0:M.WINDOW_Y0 + 200, M.WINDOW_X0:M.WINDOW_X0 + 320]


def runs(flat):
    cut = np.flatnonzero(flat[1:] != flat[:-1]) + 1
    starts = np.concatenate([[0], cut])
    ends = np.concatenate([cut, [flat.size]])
    return starts, ends - starts, flat[starts]


# ---------------------------------------------------------------------------
# 2.1 steal: the model against the photograph

FRAME_N = 6                       # the model's frame that is compared


def steal_model(t0):
    """the model started at t0 cycles after the frame's start: the loop runs
    free, so where it stands in the frame depends on when the program began,
    which the model cannot know; meas02 tries one line's worth of starts"""
    m = S.Machine(os.path.join(HERE, "steal.prg"))
    m.run(0x810, t0, (FRAME_N + 1) * m.frame)
    lo = FRAME_N * m.frame
    out = {}
    for reg in (0xD020, 0xD021):
        w = [(t - lo, v) for t, a, v in m.writes if a == reg and t < lo + m.frame]
        before = [(t, v) for t, v in w if t < -m.frame]    # the last frames' writes:
        w = [(-10 ** 7, before[-1][1])] + [(t, v) for t, v in w if t >= -m.frame]
        out[reg] = (np.array([8 * (t + 1) for t, v in w]), np.array([v & 15 for t, v in w]))
    waited = [m.waited.get(FRAME_N * m.lines + line, 0) for line in range(m.lines)]
    return out, waited


def paint(wr, k):
    """the debug photograph from the model: the border's colour outside the
    window, the background's inside (the screen shows only spaces)"""
    w, h, wx0, wy0 = M.DEBUG_PAL
    p = np.arange(h)[:, None] * w + np.arange(w)[None, :]
    out = {}
    for reg in (0xD020, 0xD021):
        pos, val = wr[reg]
        out[reg] = val[np.searchsorted(pos + k, p, side="right") - 1]
    img = out[0xD020].copy()
    img[wy0:wy0 + 200, wx0:wx0 + 320] = out[0xD021][wy0:wy0 + 200, wx0:wx0 + 320]
    return img


def steal():
    a = photo("steal_debug")
    starts, results = [], set()
    for t0 in range(1000, 1000 + 63):
        wr, waited = steal_model(t0)
        for k in (0, 1, 2):
            if (paint(wr, k) == a).all():
                starts.append(t0)
                results.add((k, tuple(waited)))
    assert len(results) == 1, f"{len(results)} different models fit"
    best, waited = results.pop()
    waited = list(waited)
    fits = {"starts_that_fit": len(starts), "starts_tried": 63}
    bad = [line for line in range(0x30, 0xF8) if line & 7 == 3]
    sprite_lines = sorted({line for line in range(312) if waited[line] and line not in bad})
    loop = sum(c for _, c in gen02.STEAL)
    # from the photograph alone: where each line's first black-to-white edge
    # in the left border falls, and how far it moves from the line before
    edge = []
    for line in range(312):
        row = a[line, :136]
        e = np.flatnonzero((row[1:] == 1) & (row[:-1] == 0))
        edge.append(int(e[0]) + 1 if e.size else None)
    moves = {}
    for line in range(1, 312):
        if edge[line] is not None and edge[line - 1] is not None:
            moves[line] = (edge[line] - edge[line - 1]) % (8 * loop)
    still = [line for line, d in moves.items() if d == 0]
    return {"wrong_pixels": 0, "k": best, "fits": fits,
            "loop_cycles": loop, "stripes_per_line": 63 / loop,
            "bad_lines": len(bad), "waited_bad": sorted({waited[l] for l in bad}),
            "waited_bad_each": {str(l): waited[l] for l in bad},
            "sprite_lines": [sprite_lines[0], sprite_lines[-1]] if sprite_lines else [],
            "waited_sprites": sorted({waited[l] for l in sprite_lines}),
            "waited_frame": int(sum(waited)), "cycles_frame": 312 * 63,
            "edge_moves": sorted(set(moves.values())), "lines_still": len(still)}


# ---------------------------------------------------------------------------
# 2.2 regs

def regs():
    rows = screen.read(os.path.join(SHOTS, "regs.png"))
    values = []
    for k in range(8):
        r = rows[gen02.DUMP_ROW + k]
        assert r[:4] == f"D0{8 * k:02X}", r
        values += [int(r[5 + 3 * i: 7 + 3 * i], 16) for i in range(8)]
    copies = int(rows[gen02.DUMP_ROW + 9][19:21], 16)
    ones = {f"D0{r:02X}": f"{v:02X}" for r, v in enumerate(values) if v and r not in (0x11, 0x12)}
    zero = [f"D0{r:02X}" for r, v in enumerate(values) if v == 0]
    return {"values": [f"{v:02X}" for v in values], "copies_agree": copies,
            "nonzero": ones, "zero": zero, "zero_count": len(zero),
            "unused_ff": all(values[r] == 0xFF for r in range(0x2F, 0x40)),
            "colours_f0": all(values[r] == 0xF0 for r in range(0x20, 0x2F)),
            "raster": values[0x12] + (256 if values[0x11] & 0x80 else 0)}


# ---------------------------------------------------------------------------
# 2.3 control

def control():
    out = {}
    for name in gen02.CONTROL:
        a = photo(name)
        inside = np.argwhere(a != gen02.EDGE_BORDER)
        y0, x0 = inside.min(axis=0)
        y1, x1 = inside.max(axis=0)
        win = a[y0:y1 + 1, x0:x1 + 1]
        assert (win != gen02.EDGE_BORDER).all(), "the window is a rectangle"
        c1, c2, _w = gen02.CONTROL[name]
        # the frame of reverse spaces: how many of its pixels in each edge show
        ink = (a == gen02.EDGE_INK)
        top = int(ink[M.WINDOW_Y0:M.WINDOW_Y0 + 8].any(axis=1).sum())
        bottom = int(ink[M.WINDOW_Y0 + 192:M.WINDOW_Y0 + 200].any(axis=1).sum())
        left = int(ink[:, M.WINDOW_X0:M.WINDOW_X0 + 8].any(axis=0).sum())
        right = int(ink[:, M.WINDOW_X0 + 312:M.WINDOW_X0 + 320].any(axis=0).sum())
        out[name] = {"ctrl1": f"{c1:02X}", "ctrl2": f"{c2:02X}",
                     "x0": int(x0) - M.WINDOW_X0, "x1": int(x1) - M.WINDOW_X0,
                     "y0": int(y0) - M.WINDOW_Y0, "y1": int(y1) - M.WINDOW_Y0,
                     "width": int(x1 - x0 + 1), "height": int(y1 - y0 + 1),
                     "frame_shown": {"top": top, "bottom": bottom, "left": left, "right": right}}
    return out


# ---------------------------------------------------------------------------
# 2.4 the modes

def cell_colours(a, cw=8):
    cs = a.reshape(25, 8, 40, 320 // 40).transpose(0, 2, 1, 3).reshape(1000, -1)
    return max(len(set(c.tolist())) for c in cs)


def render_sprites(base):
    """the hires bitmap's picture with the eight balloons on it, as the
    sprite registers set them; sprite 0 in front"""
    img = base.copy()
    shapes = open(os.path.join(HERE, "balloons.bin"), "rb").read()
    hires, multi = shapes[:63], shapes[64:127]
    for n in reversed(range(8)):
        x, y, colour, mc, ex = gen02.BALLOONS[n]
        data = multi if mc else hires
        s = 2 if ex else 1
        for row in range(21):
            for col in range(24):
                byte = data[3 * row + col // 8]
                if mc:
                    pair = byte >> (6 - 2 * ((col % 8) // 2)) & 3
                    c = {0: None, 1: gen02.BALLOON_MC[0], 2: colour, 3: gen02.BALLOON_MC[1]}[pair]
                else:
                    c = colour if byte >> (7 - col % 8) & 1 else None
                if c is None:
                    continue
                img[y + s * row: y + s * row + s, x + s * col: x + s * col + s] = c
    return img


def modes():
    px, data = gen02.mode_data()
    out = {}
    memory = {"text": 1000 + 2048, "multi": 1000 + 2048, "ecm": 1000 + 512,
              "bitmap": 8000 + 1000, "mcbitmap": 8000 + 1000}
    for name, (d, shown) in data.items():
        a = window(photo(f"mode_{name}"))
        out[name] = {"wrong_pixels": int((a != shown).sum()),
                     "kept": round(SC.kept(px, a), 4),
                     "most_colours_in_a_cell": cell_colours(a),
                     "characters": d.get("used"), "memory": memory[name],
                     "colour_ram": name != "bitmap",
                     "colours_used": sorted(set(a.ravel().tolist()))}
    base = window(photo("mode_bitmap"))
    spr = window(photo("mode_sprites"))
    want = render_sprites(base)
    diff = spr != base
    out["sprites"] = {"wrong_pixels": int((spr != want).sum()),
                      "pixels_covered": int(diff.sum()),
                      "same_outside_sprites": bool((spr[~diff] == base[~diff]).all())}
    out["picture"] = {"colours": sorted(set(px.ravel().tolist())),
                      "most_colours_in_a_cell": cell_colours(px)}
    return out


# ---------------------------------------------------------------------------
# 2.5 the family

CHIP_RE = re.compile(r'VIC-II: Initializing chip model "([^"]+)" \((\d+) cycles per line, (\d+) raster lines\)')


def dots():
    out = {}
    loop = sum(c for _, c in gen02.DOTS)
    for std, chip in cap02.CHIPS:
        name = f"dots_{std}"
        a = photo(name)
        h, w = a.shape
        log = open(os.path.join(SHOTS, name + ".log")).read()
        model, cyc, lines = CHIP_RE.search(log).groups()
        flat = a.reshape(-1)
        starts, lengths, colours = runs(flat)
        grey = int((flat == 15).sum())
        loops = int((colours == 1).sum())           # a white run is one loop: no dot splits it
        out[std] = {"chip": chip, "vice": model, "vice_cycles": int(cyc), "vice_lines": int(lines),
                    "width": w, "height": h, "cycles_per_line": w / 8,
                    "grey_pixels": grey, "grey_dot_width": sorted(set(lengths[colours == 15].tolist())),
                    "dots_per_loop": round(grey / loops, 3) if loops else None,
                    "colours": sorted(set(colours.tolist()))}
    for std in ("palnew", "pal"):
        a = photo(f"dots_sta_{std}").reshape(-1)
        _s, _l, colours = runs(a)
        out[f"sta_{std}"] = {"dots_per_loop": round(int((a == 15).sum()) / int((colours == 1).sum()), 3)}
    # where the dots fall within one loop of the 8565's photograph: the
    # distance from each to the start of the black run it belongs to
    a = photo("dots_palnew")[100]
    st, ln, co = runs(a)
    pattern = [(int(c), int(l)) for c, l in zip(co[2:14], ln[2:14])]
    out["palnew_pattern"] = pattern
    out["loop_cycles"] = loop
    return out


# ---------------------------------------------------------------------------
# 2.6 the banks

def banks():
    out = {}
    checker = np.array([[(gen02.CHECKER[j % 2] >> (7 - i)) & 1 for i in range(8)]
                        for j in range(8)], dtype=bool)
    for n in range(4):
        c = screen.cells(os.path.join(SHOTS, f"bank{n}.png"))
        cells = c.reshape(1000, 8, 8)
        n_checker = int(sum((cell == checker).all() for cell in cells))
        n_ink = int(sum(cell.any() for cell in cells))
        out[n] = {"checker_cells": n_checker, "cells_with_ink": n_ink,
                  "dd00_bits": f"{3 - n:02b}", "from": f"{0x4000 * n:04X}",
                  "to": f"{0x4000 * n + 0x3FFF:04X}",
                  "font": "ROM" if n_checker == 0 and n_ink else "RAM"}
    return out


# ---------------------------------------------------------------------------
# Where it breaks

def den():
    good = photo("den")
    bad = photo("den_bad")
    ink = np.argwhere(good == gen02.DEN_INK)
    ref = np.argwhere(photo("control") == gen02.EDGE_INK)       # YSCROLL 3, same font
    first_good = int(ink[:, 0].min())
    win = np.argwhere(good != gen02.DEN_BORDER)
    return {"first_ink_line": first_good - M.WINDOW_Y0,
            "first_ink_line_yscroll3": int(ref[:, 0].min()) - M.WINDOW_Y0,
            "window_y": [int(win[:, 0].min()) - M.WINDOW_Y0, int(win[:, 0].max()) - M.WINDOW_Y0],
            "bad_colours": sorted(set(bad.ravel().tolist())),
            "bad_pixels": int(bad.size)}


def main():
    out = {"steal": steal(), "regs": regs(), "control": control(), "modes": modes(),
           "dots": dots(), "banks": banks(), "den": den()}
    s = out["steal"]
    assert s["wrong_pixels"] == 0, s
    assert out["regs"]["copies_agree"] == 15 and out["regs"]["unused_ff"]
    for k, v in out["modes"].items():
        assert v.get("wrong_pixels", 0) == 0, (k, v)
    with open(os.path.join(HERE, "meas02.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: (v if k != "regs" else {kk: vv for kk, vv in v.items() if kk != "values"})
                      for k, v in out.items()}, indent=1)[:6000])
    print("all as expected")


if __name__ == "__main__":
    main()
