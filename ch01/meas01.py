#!/usr/bin/env python3
"""meas01.py -- the numbers of chapter 1, read from its photographs.

    python3 meas01.py            (after cap01.py)  -> meas01.json

  * beam: along the path of the beam, the rows of a debug photograph one
    after the other, every run of one colour and its length. The loop's
    cycles come from the 6510's table (Appendix E), so length / cycles is
    the number of pixels the beam draws in one cycle. A run that starts at
    the end of one row and ends at the start of the next has the same
    length: the row is one whole line, and its width / 8 is the line's
    cycles. Two frames in a row tell whether the picture stands still, and
    if not, how far it moves.
  * lines: the number lines.prg prints, read with tools/screen.py.
  * bits and pairs: each test cell read back, pixel by pixel, as a byte.
  * cells: no cell of the window has more than two colours; the two discs
    are the disc gen01.py drew, pixel for pixel; each cell of the second has
    its own ink.
  * erase: the pixels left lit in the bar's row of cells.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import meas as M          # noqa: E402
import grey as G          # noqa: E402
import screen             # noqa: E402
import vicecap as V       # noqa: E402
import gen01              # noqa: E402

SHOTS = os.path.join(HERE, "shots")
STD_CLOCK = {"pal": V.CLOCK["pal"], "ntsc": V.CLOCK["ntsc"], "ntscold": V.CLOCK["ntsc"]}


def photo(name):
    idx, w, h = G.indices(os.path.join(SHOTS, name + ".png"))
    return np.array(idx, dtype=np.int16).reshape(h, w)


def window(a):
    """the 320 x 200 window of a normal PAL photograph"""
    return a[M.WINDOW_Y0:M.WINDOW_Y0 + 200, M.WINDOW_X0:M.WINDOW_X0 + 320]


# ---------------------------------------------------------------------------
def runs(flat):
    """the runs of one colour along a path: (start, length, colour)"""
    cut = np.flatnonzero(flat[1:] != flat[:-1]) + 1
    starts = np.concatenate([[0], cut])
    ends = np.concatenate([cut, [flat.size]])
    return starts, ends - starts, flat[starts]


# the debug photograph's first row: line 0 on PAL, line 20 on both NTSC chips
# (day 0 for the 6567R8; beam_ntscold_debug shows the same for the 6567R56A)
FIRST_LINE = {"pal": M.DEBUG_FIRST_LINE_PAL, "ntsc": M.DEBUG_FIRST_LINE_NTSC,
              "ntscold": M.DEBUG_FIRST_LINE_NTSC}


def beam(name, loop_cycles, std):
    """the runs along the beam's path. A debug photograph that does not start
    at line 0 holds two frames: rows from the first line to the last, then
    lines 0 onwards of the next frame; each part is read on its own"""
    a = photo(name)
    h, w = a.shape
    split = ((h - FIRST_LINE[std]) % h) * w
    flat = a.reshape(-1)
    parts = [flat[:split], flat[split:]] if split else [flat]
    inner, steps, crossing, n = [], set(), 0, 0
    offset = 0
    for part in parts:
        starts, lengths, colours = runs(part)
        n += len(lengths)
        inner += lengths[1:-1].tolist()
        steps |= set(((colours[1:] - colours[:-1]) % 16).tolist())
        st, en = starts[1:-1] + offset, starts[1:-1] + lengths[1:-1] - 1 + offset
        crossing += int(((st // w) != (en // w)).sum())
        offset += part.size
    lengths_set = sorted(set(inner))
    one = len(lengths_set) == 1
    s, l, _ = runs(flat)
    return {"photo": name, "width": w, "height": h, "runs": n,
            "lengths": lengths_set, "loop_cycles": loop_cycles,
            "frame_starts_at_row": split // w,
            "pixels_per_cycle": lengths_set[0] / loop_cycles if one else None,
            "cycles_per_line": w / (lengths_set[0] / loop_cycles) if one else None,
            "colour_steps": sorted(steps),
            "crossing_rows": crossing,
            "first_and_last": int(l[0] + l[-1])}


def moves(name, name_next, run_len, std):
    """from one frame to the next: how far the boundaries between colours
    move along the beam's path, and how many colours on the colours go.
    Only the rows of one frame are compared (see beam())."""
    a, b = photo(name), photo(name_next)
    h, w = a.shape
    split = ((h - FIRST_LINE[std]) % h) * w or h * w
    fa, fb = a.reshape(-1)[:split], b.reshape(-1)[:split]
    sa, _, ca = runs(fa)
    sb, _, cb = runs(fb)
    where_b = {int(p): int(c) for p, c in zip(sb[1:], cb[1:])}
    for shift in range(run_len):
        pos = [(int(p), int(c)) for p, c in zip(sa[1:], ca[1:]) if p + shift < split]
        if all(p + shift in where_b for p, _ in pos):
            offsets = {(where_b[p + shift] - c) % 16 for p, c in pos}
            return {"boundaries_move": shift, "backwards": shift - run_len if shift else 0,
                    "colour_offsets": sorted(offsets), "identical": bool((a == b).all()),
                    "compared": len(pos)}
    return {"boundaries_move": None}


# ---------------------------------------------------------------------------
def cell(win, row, col):
    return win[row * 8:row * 8 + 8, col * 8:col * 8 + 8]


def bits():
    win = window(photo("bits"))
    out = []
    a = gen01.BYTE
    for k, (op, f) in enumerate(gen01.OPS):
        c = cell(win, gen01.BITS_ROW0 + 2 * k, gen01.BITS_COL)
        lines = [int("".join("1" if p == 0 else "0" for p in row), 2) for row in c]
        expect = a if f is None else f(a, gen01.MASK)
        out.append({"op": op, "lines": sorted(set(lines)), "byte": lines[0],
                    "expected": expect, "ok": set(lines) == {expect}})
    return out


def pairs():
    win = window(photo("pairs"))
    code = {v: k for k, v in gen01.PAIR_COLOURS.items()}
    out = []
    for k, b in enumerate(gen01.PAIR_BYTES):
        col = gen01.PAIR_COL0 + 2 * k
        block = win[gen01.PAIR_ROW * 8:gen01.PAIR_ROW * 8 + 16, col * 8:col * 8 + 8]
        wide = bool((block[:, 0::2] == block[:, 1::2]).all())
        lines = set()
        for row in block:
            v = 0
            for p in row[0::2]:
                v = v << 2 | code[int(p)]
            lines.add(v)
        out.append({"byte": b, "read": sorted(lines), "wide": wide,
                    "ok": wide and lines == {b},
                    "colours": [gen01.PAIR_COLOURS[(b >> s) & 3] for s in (6, 4, 2, 0)]})
    return out


def cells():
    win = window(photo("cells"))
    most = max(len(set(cell(win, r, c).reshape(-1).tolist())) for r in range(25) for c in range(40))
    _, pix = gen01.disc()
    pix = np.array(pix)
    r0 = gen01.DISC_ROW * 8
    left = win[r0:r0 + 64, gen01.DISC_COLS[0] * 8:gen01.DISC_COLS[0] * 8 + 64]
    right = win[r0:r0 + 64, gen01.DISC_COLS[1] * 8:gen01.DISC_COLS[1] * 8 + 64]
    paper = gen01.PAPER
    inks_ok = all(set(cell(right, r, c)[cell(pix, r, c)].tolist()) <= {gen01.ink(r, c)}
                  for r in range(8) for c in range(8))
    return {"most_colours_in_a_cell": most,
            "disc_pixels": int(pix.sum()),
            "left_is_disc": bool(((left != paper) == pix).all()),
            "right_is_disc": bool(((right != paper) == pix).all()),
            "left_inks": sorted(set(left[pix].tolist())),
            "right_inks": sorted(set(right[pix].tolist())),
            "right_ink_per_cell": inks_ok}


def erase(name):
    win = window(photo(name))
    r, c = gen01.ERASE_ROW, gen01.ERASE_COL
    band = win[r * 8:r * 8 + 8, c * 8:c * 8 + 64]
    lit = band != 1
    cols = sorted(set(np.flatnonzero(lit.any(axis=0)).tolist()))
    return {"lit": int(lit.sum()), "columns": [cols[0], cols[-1]] if cols else None,
            "column_count": len(cols)}


def main():
    m = {}
    loop9 = sum(c for _, c in gen01.BEAM)
    loop11 = sum(c for _, c in gen01.BEAM_SLOW)
    m["beam"] = {
        "pal": beam("beam_debug", loop9, "pal"),
        "ntsc": beam("beam_ntsc_debug", loop9, "ntsc"),
        "ntscold": beam("beam_ntscold_debug", loop9, "ntscold"),
        "pal_slow": beam("beam_slow_debug", loop11, "pal"),
    }
    normal = photo("beam")
    m["beam"]["normal"] = {"width": normal.shape[1], "height": normal.shape[0]}
    L9, L11 = m["beam"]["pal"]["lengths"][0], m["beam"]["pal_slow"]["lengths"][0]
    m["moves"] = {"pal": moves("beam_debug", "beam_debug_next", L9, "pal"),
                  "ntsc": moves("beam_ntsc_debug", "beam_ntsc_debug_next", L9, "ntsc"),
                  "pal_slow": moves("beam_slow_debug", "beam_slow_debug_next", L11, "pal")}
    m["lines"] = {}
    for std in ("pal", "ntsc", "ntscold"):
        rows = screen.read(os.path.join(SHOTS, f"lines_{std}.png"))
        m["lines"][std] = {"key": rows[0], "printed": rows[2], "lines": int(rows[2])}
    m["frame"] = {}
    for std, b in (("pal", "pal"), ("ntsc", "ntsc"), ("ntscold", "ntscold")):
        lines, cyc = m["lines"][std]["lines"], m["beam"][b]["cycles_per_line"]
        frame = int(lines * cyc)
        m["frame"][std] = {"lines": lines, "cycles_per_line": int(cyc),
                           "pixels_per_line": int(cyc * 8), "cycles_per_frame": frame,
                           "clock": STD_CLOCK[std],
                           "frames_per_second": round(STD_CLOCK[std] / frame, 3),
                           "loop9_per_frame": frame / loop9}
    m["bits"] = bits()
    m["pairs"] = pairs()
    m["cells"] = cells()
    m["erase"] = {"good": erase("erase"), "bad": erase("erase_bad")}
    with open(os.path.join(HERE, "meas01.json"), "w") as f:
        json.dump(m, f, indent=1)
        f.write("\n")
    ok = (all(b["ok"] for b in m["bits"]) and all(p["ok"] for p in m["pairs"])
          and m["cells"]["most_colours_in_a_cell"] <= 2 and m["cells"]["left_is_disc"]
          and m["cells"]["right_is_disc"] and m["cells"]["right_ink_per_cell"]
          and all(len(b["lengths"]) == 1 for b in m["beam"].values() if "lengths" in b)
          and m["moves"]["pal"]["boundaries_move"] == 0)
    print(json.dumps(m, indent=1)[:3000])
    print("all as expected" if ok else "SOMETHING DIFFERS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
