#!/usr/bin/env python3
"""meas05.py -- every number of chapter 5, read from its photographs and set
beside a model that does not come from VICE.

    python3 meas05.py           (after gen05.py, ACME and cap05.py)

Writes meas05.json. The part "versions" changes from computer to computer,
and checkup.py leaves it out when it compares.

The models, one for each instrument, are written from the rules of
Christian Bauer's article on the VIC-II and from the program's own cycles:

  * raster:  the line is the line; a pair of reads is wrong only when the
             line changes between them, and a change falls in either of the
             two 4-cycle gaps of CTRL1 / RASTER / CTRL1 as often as in the other;
  * vernier: a read every 64 cycles, a line of L cycles, a frame of N lines,
             RASTER going back to 0 one cycle late in line 0 (Bauer);
  * lock:    the timer runs out every P cycles, the frame is F; the program's
             polling loop, cycle by cycle, decides when it reads RASTER;
  * tod:     the clock of day counts real seconds; a frame lasts F cycles of a
             clock of 985,248 (PAL) or 1,022,727 (NTSC) a second;
  * window:  Bauer's comparison values for the border;
  * covered: Bauer: under the top and bottom border the graphics are switched
             off, so nothing collides with them; under the side border they
             are only covered;
  * den:     instr/model_cycles.py, with Bauer's rule that bad lines happen in
             a frame only if DEN was 1 in some cycle of line $30;
  * box:     the photograph of box.prg, cut to the window of window_00.prg,
             and its characters moved by the scroll registers.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "instr"))
sys.path.insert(0, HERE)
import meas as M                # noqa: E402
import grey                     # noqa: E402
import screen                   # noqa: E402
import vicecap as V             # noqa: E402
import model_cycles as MC       # noqa: E402
import gen05 as G               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
CHIPS = list(G.CHIPS)
CLOCK = {"pal": M.CLOCK_PAL, "ntsc": M.CLOCK_NTSC, "ntscold": M.CLOCK_NTSC}
# the debug photograph of each chip: width, height, window x0, y0, line of row 0.
# PAL and the 6567R8 are tools/meas.py's (day 0, chapter 3); the 6567R56A's
# photograph puts the window at the same place as the 6567R8's (measured below)
DEBUG = {"pal": (*M.GEOMETRY["pal", "debug"], 0), "ntsc": (*M.GEOMETRY["ntsc", "debug"], 20),
         "ntscold": (512, 262, 136, 31, 20)}


def shot(name):
    return os.path.join(SHOTS, name + ".png")


def idx(name):
    i, w, h = grey.indices(shot(name))
    return np.array(i, dtype=np.int8).reshape(h, w)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout
    vice = subprocess.run([V.vice(), "-version"], capture_output=True, text=True)
    import PIL
    return [["acme --version", acme.splitlines()[0].strip()],
            ["x64sc -version", (vice.stdout + vice.stderr).strip().splitlines()[0]],
            ["python3 --version", "Python " + sys.version.split()[0]],
            ["numpy, Pillow", f"{np.__version__}, {PIL.__version__}"]]


def report(name, rows=range(2, 18), n=None):
    """the bytes an instrument printed: two hex digits each, 20 to a row"""
    r = screen.read(shot(name), key=G.READ_KEY)
    assert r[0] == G.READ_KEY.rstrip() or r[0].startswith("0123456789ABCDEF"), (name, r[0])
    text = "".join(r[k] for k in rows)
    vals = [int(text[i:i + 2], 16) for i in range(0, len(text), 2)]
    if n is not None:
        assert len(vals) == n, (name, len(vals))
    return vals


# --------------------------------------------------------------------------
# 5.1 raster.asm
def raster():
    out = {}
    for c in CHIPS:
        lines, cyc = G.CHIPS[c]
        frame = lines * cyc
        r = screen.read(shot(f"raster_{c}"), key=G.READ_KEY)
        seen, wrong = [], []
        for k in range(16):
            row = r[2 + k]
            assert int(row[:3], 16) == 32 * k, row
            for j, ch in enumerate(row[4:36]):
                v = 32 * k + j
                assert ch in "#.X", (c, v, ch)
                if ch == "#":
                    seen.append(v)
                elif ch == "X":
                    wrong.append(v)
        counts = [int(r[row][30:], 16) for _, _, row in G.RASTER_ROWS]
        reads, up_old, up_new, end_old, end_new = counts
        assert reads == G.RASTER_READS
        assert seen == list(range(lines)), (c, len(seen))     # every line, and no other
        assert wrong == [511], wrong                            # 255 read with the bit of 256
        # the model: four gaps of 4 cycles, each as likely as the others. A
        # reading lands in a given gap of the frame about reads / frames-worth
        # times; the bad lines (25 a frame, 40-43 cycles) slow the loop down
        # elsewhere, so the readings are a little denser where the gaps are
        stolen = 25 * 43
        expect = reads * 4 / frame / (1 - stolen / frame)
        sigma = expect ** 0.5
        for x in (up_old, up_new, end_old, end_new):
            assert abs(x - expect) < 4 * sigma, (c, x, expect)
        out[c] = dict(lines=len(seen), impossible=wrong, reads=reads, up_old=up_old, up_new=up_new,
                      end_old=end_old, end_new=end_new, changes=sum(counts[1:]),
                      expect_each=round(expect, 1), sigma=round(sigma, 1),
                      one_in=round(reads / sum(counts[1:]) * 4 / 4))
    return out


# --------------------------------------------------------------------------
# 5.2 vernier.asm
def raster_at(p, lines, cyc, late0=True):
    """RASTER at cycle position p of the frame (0 = the first cycle of line 0):
    in line 0 the counter goes back to 0 one cycle late (Bauer)"""
    frame = lines * cyc
    p %= frame
    line, c = divmod(p, cyc)
    if late0 and line == 0 and c == 0:
        return lines - 1
    return line


def vernier_predict(s, lines, cyc, late0=True, block=G.VERNIER_BLOCK, n=G.VERNIER_BLOCKS):
    v = [raster_at(s + block * i, lines, cyc, late0) & 255 for i in range(n)]
    return [(b - a) % 256 for a, b in zip(v, v[1:])]


def vernier():
    out = {}
    for c in CHIPS:
        lines, cyc = G.CHIPS[c]
        d = report(f"vernier_{c}", n=G.VERNIER_BLOCKS - 1)
        odd = [(i, x) for i, x in enumerate(d) if x != 1]
        anomalies = [i for i, x in odd if x in (0, 2)]
        gaps = [b - a for a, b in zip(anomalies, anomalies[1:])]
        wrap = [(i, x) for i, x in odd if x not in (0, 2)]
        res = {}
        for label, L, late in (("model", cyc, True), ("no late reset in line 0", cyc, False),
                               ("a cycle shorter", cyc - 1, True), ("a cycle longer", cyc + 1, True)):
            fits = [s for s in range(lines * cyc) if vernier_predict(s, lines, L, late) == d]
            res[label] = fits
        assert len(res["model"]) >= 1
        assert not res["a cycle shorter"] and not res["a cycle longer"]
        out[c] = dict(differences=d, anomalies=anomalies, gaps=gaps, wrap=wrap,
                      kind="skip" if any(x == 2 for _, x in odd) else ("repeat" if anomalies else "none"),
                      fits={k: len(v) for k, v in res.items()},
                      first_fit=res["model"][0] if res["model"] else None,
                      start_line=divmod(res["model"][0], cyc) if res["model"] else None)
        print(f"vernier {c}: anomalies {anomalies} gaps {gaps} wrap {wrap} fits {out[c]['fits']}")
    return out


# --------------------------------------------------------------------------
# 5.2 lock_P.asm
def lock_predict(u0, phi, period, frame, cyc, n=G.LOCK_FRAMES):
    """the lines the program reads: the timer runs out at u0 + k * period; the
    polling loop reads the interrupt register every 9 cycles (LDA 4, LSR 2,
    BCC 3), the first time phi cycles after u0; once it sees the flag it reads
    RASTER 8 cycles later, and polls again 22 cycles after the read that saw it"""
    out = []
    r = u0 + phi
    for k in range(n):
        u = u0 + k * period
        if r < u:
            r += -(-(u - r) // 9) * 9
        out.append(((r + 8) % frame // cyc) & 255)
        r += 22
    return out


def lock():
    out = {}
    for c in CHIPS:
        lines, cyc = G.CHIPS[c]
        frame = lines * cyc
        for p in G.LOCKS[c]:
            v = report(f"lock_{p}", rows=range(2, 15), n=G.LOCK_FRAMES)
            changes = [i for i in range(1, len(v)) if v[i] != v[i - 1]]
            lo = G.LOCK_LINE * cyc - 40
            space = [(u0, phi) for u0 in range(lo, lo + cyc + 40) for phi in range(9)]
            fits = {}
            for label, f in (("frame", frame), ("frame - 1", frame - 1), ("frame + 1", frame + 1)):
                fits[label] = sum(lock_predict(u0, phi, p, f, cyc) == v for u0, phi in space)
            assert fits["frame"] > 0, (p, fits)
            if p != frame:
                assert fits["frame - 1"] == 0 and fits["frame + 1"] == 0, (p, fits)
            # where the line moves for good: the first reading of each new line
            # that is never read as the old one again
            firsts = []
            for line in sorted(set(v), key=v.index)[1:]:
                firsts.append(v.index(line))
            out[str(p)] = dict(chip=c, period=p, frame=frame, readings=v, lines=sorted(set(v)),
                               first=v[0], last=v[-1], changes=len(changes), firsts=firsts,
                               steps=[b - a for a, b in zip(firsts, firsts[1:])], fits=fits)
            print(f"lock {p} ({c}): lines {sorted(set(v))} firsts {firsts} fits {fits}")
    return out


# --------------------------------------------------------------------------
# 5.2 tod.asm
def tod():
    out = {}
    secs = 60 * G.TOD_MINUTES
    for c in CHIPS:
        lines, cyc = G.CHIPS[c]
        frame = lines * cyc
        n = report(f"tod_{c}", rows=[2], n=2)
        n = n[0] * 256 + n[1]
        exact = secs * CLOCK[c] / frame
        # frames that begin inside an interval of exactly `secs` seconds: the
        # whole number below `exact`, or the one above
        assert int(exact) <= n <= int(exact) + 1, (c, n, exact)
        out[c] = dict(frames=n, seconds=secs, computed=round(exact, 2),
                      per_second=round(n / secs, 3), computed_per_second=round(CLOCK[c] / frame, 4),
                      error=round(1 / secs, 3))
    return out


# --------------------------------------------------------------------------
# 5.3, 5.4 the window
def chip(c, col, row):
    w, h, x0, y0, first = DEBUG[c]
    lines = G.CHIPS[c][0]
    return col - x0 + M.WINDOW_X, (row - y0 + M.WINDOW_LINE) % lines


# Bauer's comparison values: (left, right) by CSEL, (top, bottom) by RSEL.
# The border closes at right and bottom: the window's last pixel is one before
COMPARE_X = {0: (31, 335), 1: (24, 344)}
COMPARE_Y = {0: (55, 247), 1: (51, 251)}


def window():
    out = {}
    for c in CHIPS:
        for w in G.WINDOWS:
            rsel, csel = int(w[-2]), int(w[-1])
            a = idx(f"{w}_{c}")
            border = a[2, 2]
            assert border == G.BORDER_GREY
            ys, xs = np.nonzero(a != border)
            x0, line0 = chip(c, xs.min(), ys.min())
            x1, line1 = chip(c, xs.max(), ys.max())
            # it is a rectangle: every pixel inside is not the border's
            inside = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            assert (inside != border).all()
            l, r = COMPARE_X[csel]
            t, b = COMPARE_Y[rsel]
            assert (x0, x1, line0, line1) == (l, r - 1, t, b - 1), (c, w, x0, x1, line0, line1)
            out[f"{w}_{c}"] = dict(chip=c, rsel=rsel, csel=csel, cols=[int(xs.min()), int(xs.max())],
                                   rows=[int(ys.min()), int(ys.max())], x=[x0, x1], lines=[line0, line1],
                                   width=int(xs.max() - xs.min() + 1), height=int(ys.max() - ys.min() + 1))
    # the normal photographs, for the figures: the same rectangles
    for w in G.WINDOWS:
        a = idx(w)
        ys, xs = np.nonzero(a != G.BORDER_GREY)
        out[w] = dict(cols=[int(xs.min()), int(xs.max())], rows=[int(ys.min()), int(ys.max())])
    # the cells the border hides with RSEL = CSEL = 0: rows and columns of text
    # (row r is lines 51 + 8r ... + 7 with YSCROLL 3; column k X 24 + 8k ...)
    t, b = COMPARE_Y[0]
    l, r = COMPARE_X[0]
    hidden = {"top row": [51 + y for y in range(8) if 51 + y < t],
              "bottom row": [243 + y for y in range(8) if 243 + y >= b],
              "left column": [24 + x for x in range(8) if 24 + x < l],
              "right columns": [x for x in range(328, 344) if x >= r]}
    out["hidden"] = {k: [v[0], v[-1], len(v)] for k, v in hidden.items()}
    return out


# --------------------------------------------------------------------------
# 5.4 covered.asm
def covered():
    c = screen.cells(shot("covered"))
    key = {c[15, 2].tobytes(): "0", c[15, 3].tobytes(): "1"}
    assert len(key) == 2
    ss = "".join(key.get(c[15, k].tobytes(), "?") for k in range(5, 13))
    sb = "".join(key.get(c[16, k].tobytes(), "?") for k in range(5, 13))
    assert set(ss + sb) <= set("01"), (ss, sb)
    ss_bits = [int(ss[7 - n]) for n in range(8)]          # bit n of $D01E
    sb_bits = [int(sb[7 - n]) for n in range(8)]
    # Bauer: sprites collide with each other everywhere; with the graphics
    # under the side border (only covered) but not under the top and bottom
    # border (switched off)
    predict_ss = [0, 0, 1, 1, 0, 1, 1, 0]
    predict_sb = [1, 0, 0, 0, 1, 1, 1, 0]
    assert ss_bits == predict_ss, ss_bits
    assert sb_bits == predict_sb, sb_bits
    # where each sprite is, and how much of it shows
    a = idx("covered_debug")
    shown = []
    for n, (x, y, what) in enumerate(G.SPRITES):
        col = G.COVERED_COLOURS[n]
        shown.append(int((a == col).sum()))
    return dict(d01e=ss, d01f=sb, sprite_sprite=ss_bits, sprite_background=sb_bits,
                sprites=[dict(n=n, x=x, y=y, what=what, pixels_shown=shown[n], of=24 * 21)
                         for n, (x, y, what) in enumerate(G.SPRITES)])


# --------------------------------------------------------------------------
# 5.6 DEN: the instrument, and the model of instr/
BLOCK = "RRRT" + "RRRW" + "RRR" + "RR" * 26
BLOCK_DEN = "RRRT" + "RRRW" + "RR" + "RRRW" + "RRR" + "RR" * 23
assert len(BLOCK) == len(BLOCK_DEN) == 63


def den_run(ba, start, change=None, samples=G.SAMPLES):
    """model_cycles.run with one block of another shape; also returns the
    frame position of that block's write to CTRL1"""
    t, pos, first, reads, wrote = 0, start, True, [], None
    for i in range(samples):
        blk = BLOCK_DEN if i == change else BLOCK
        for k, kind in enumerate(blk):
            if first and kind != "T":
                continue
            while kind != "W" and ba[pos % MC.FRAME]:
                pos += 1
                t += 1
            if kind == "T":
                reads.append(t)
                first = False
            if i == change and kind == "W" and k > 8:
                wrote = pos
            pos += 1
            t += 1
    return [b - a for a, b in zip(reads, reads[1:])], wrote


def need_from(line_from=0, line_to=MC.LINES):
    """bad lines only in lines line_from .. line_to - 1"""
    need = MC.bus_needed(0)
    for p in range(MC.FRAME):
        if not (line_from <= p // MC.CYC < line_to):
            need[p] = False
    return need


def den():
    out = {}
    no_bad = MC.ba_low(MC.bus_needed(0, badlines=False))
    bad = MC.ba_low(MC.bus_needed(0))
    for name, (den_start, change) in G.INSTRUMENTS.items():
        d = report(name, n=G.SAMPLES - 1)
        stolen = [x - 63 for x in d]
        # Bauer's rule: bad lines in this frame if and only if DEN was 1 in line $30
        ba = bad if den_start else no_bad
        fits = [s for s in range(8 * 63) if den_run(ba, s, change)[0] == d]
        assert fits, name
        wrote = den_run(ba, fits[0], change)[1]
        alt = None
        if change is not None:
            # the other rule: DEN acts at once, bad lines stop (or start) at the write
            line = wrote // MC.CYC
            alt_need = need_from(0, line) if den_start else need_from(line, MC.LINES)
            alt_ba = MC.ba_low(alt_need)
            alt = sum(den_run(alt_ba, s, change)[0] == d for s in range(8 * 63))
            assert alt == 0, name
            assert line == G.DEN_LINE, (name, line)
        out[name] = dict(stolen=sum(stolen), values=sorted(set(stolen)), bad_lines=sum(1 for x in stolen if x),
                         fits=len(fits), start=fits[0],
                         write_line=None if wrote is None else divmod(wrote, MC.CYC),
                         other_rule_fits=alt)
        print(f"{name}: stolen {sum(stolen)} values {sorted(set(stolen))} fits {len(fits)} "
              f"write {out[name]['write_line']} other rule {alt}")
    # what each frame leaves the processor
    out["free_on"] = MC.FRAME - out["den_on"]["stolen"]
    return out


def screens():
    full = idx("screen_cleared")
    off = idx("screen_set")
    w0 = idx("window_11")
    return dict(cleared_same_as_window_11=bool((full == w0).all()),
                set_all_border=bool((off == G.BORDER_GREY).all()),
                set_pixels=int(off.size))


# --------------------------------------------------------------------------
# Where it breaks: the boxes
def box():
    win = M.GEOMETRY["pal", "normal"]
    x0, y0 = win[2], win[3]                      # the window's top-left pixel: X 24, line 51
    full = idx("box")
    small = idx("box_small")
    fit = idx("box_fit")
    wrows, wcols = (lambda d: (d["rows"], d["cols"]))(window()["window_00"])
    ink = 1                                        # white
    paper, edge = 6, 14

    def sides(a, rows, cols, dy=0, dx=0):
        """the white pixels of each side of a frame drawn round `rows` x `cols`
        cells, moved by dy lines and dx pixels"""
        top, left = y0 + dy, x0 + dx
        bottom, right = top + 8 * (rows - 1), left + 8 * (cols - 1)
        w = a == ink
        return {"top": int(w[top:top + 8, :].sum()), "bottom": int(w[bottom:bottom + 8, :].sum()),
                "left": int(w[top + 8:bottom, left:left + 8].sum()),
                "right": int(w[top + 8:bottom, right:right + 8].sum())}
    s_full = sides(full, 25, 40)
    s_small = sides(small, 25, 40)
    s_fit = sides(fit, 24, 38, 4, 7)
    # the model of box_small: box.png, the border of window_00 put over it
    model = full.copy()
    mask = np.ones(full.shape, bool)
    mask[wrows[0]:wrows[1] + 1, wcols[0]:wcols[1] + 1] = False
    model[mask] = edge
    small_ok = bool((model == small).all())
    # the model of box_fit: each character of box.png's frame, at its new cell,
    # moved 4 lines down and 7 pixels right (YSCROLL 7, XSCROLL 7), and the
    # border of window_00 over it
    cell = lambda a, r, k: a[y0 + 8 * r: y0 + 8 * r + 8, x0 + 8 * k: x0 + 8 * k + 8]
    glyph = {"tl": cell(full, 0, 0), "tr": cell(full, 0, 39), "bl": cell(full, 24, 0),
             "br": cell(full, 24, 39), "h": cell(full, 0, 1), "v": cell(full, 1, 0)}
    model2 = np.full(full.shape, edge, np.int8)
    model2[wrows[0]:wrows[1] + 1, wcols[0]:wcols[1] + 1] = paper
    rows, cols = 24, 38
    for r in range(rows):
        for k in range(cols):
            g = None
            if (r, k) == (0, 0):
                g = "tl"
            elif (r, k) == (0, cols - 1):
                g = "tr"
            elif (r, k) == (rows - 1, 0):
                g = "bl"
            elif (r, k) == (rows - 1, cols - 1):
                g = "br"
            elif r in (0, rows - 1):
                g = "h"
            elif k in (0, cols - 1):
                g = "v"
            if g:
                yy, xx = y0 + 4 + 8 * r, x0 + 7 + 8 * k
                part = model2[yy:yy + 8, xx:xx + 8]
                inside = part != edge
                part[inside] = glyph[g][inside]
    fit_ok = bool((model2 == fit).all())
    assert small_ok and fit_ok, (small_ok, fit_ok)
    # the line characters: which rows and columns of the cell they use
    h_rows = [int(y) for y in np.nonzero((glyph["h"] == ink).any(axis=1))[0]]
    v_cols = [int(x) for x in np.nonzero((glyph["v"] == ink).any(axis=0))[0]]
    return dict(full=s_full, small=s_small, fit=s_fit, small_is_model=small_ok, fit_is_model=fit_ok,
                h_rows=h_rows, v_cols=v_cols,
                lost={k: s_full[k] - s_small[k] for k in s_full})


# --------------------------------------------------------------------------
# 5.5 what each view keeps
# Bauer's table (section 3.4): the lines the chip does not blank, and the X
# coordinates of the first and last visible pixel. Not measured here: no
# photograph of VICE shows the blanking, and no television is in the lab.
BAUER = {"pal": dict(visible_lines=284, vblank=(300, 15), first_x=480, last_x=380, visible_pixels=403),
         "ntsc": dict(visible_lines=235, vblank=(13, 40), first_x=489, last_x=396, visible_pixels=418)}


def views():
    out = {}
    for c, b in (("pal", "normal"), ("pal", "full"), ("pal", "debug"),
                 ("ntsc", "normal"), ("ntsc", "full"), ("ntsc", "debug")):
        name = {"normal": "box", "debug": "box_debug"}[b] if c == "pal" and b != "full" else f"box_{b}_{c}"
        a = idx(name)
        h, w = a.shape
        gw, gh, gx0, gy0 = M.GEOMETRY[c, b]
        assert (w, h) == (gw, gh), (c, b, w, h)
        lines = G.CHIPS[c][0]
        # the window is where box.prg's paper or ink is: check the geometry against it
        ys, xs = np.nonzero((a == 6) | (a == 1))
        assert (xs.min(), ys.min(), xs.max(), ys.max()) == (gx0, gy0, gx0 + 319, gy0 + 199), (c, b)
        first = (M.WINDOW_LINE - gy0) % lines
        last = (first + h - 1) % lines
        out[f"{c}_{b}"] = dict(width=w, height=h, first_line=first, last_line=last,
                               above=gy0, below=h - gy0 - 200, left=gx0, right=w - gx0 - 320)
    for c, v in BAUER.items():
        per_line = G.CHIPS[c][1] * 8
        lines = G.CHIPS[c][0]
        first, last = (v["vblank"][1] + 1) % lines, v["vblank"][0] - 1
        out[f"{c}_bauer"] = dict(width=v["visible_pixels"], height=v["visible_lines"],
                                 first_line=first, last_line=last % lines,
                                 above=(M.WINDOW_LINE - first) % lines,
                                 below=(last - 250) % lines,
                                 left=(M.WINDOW_X - v["first_x"]) % 512 if c == "ntsc" else (M.WINDOW_X - v["first_x"]) % per_line,
                                 right=v["last_x"] - 343)
        o = out[f"{c}_bauer"]
        assert o["above"] + 200 + o["below"] == o["height"], (c, o)
    return out


def main():
    out = {"versions": versions()}
    out["raster"] = raster()
    out["vernier"] = vernier()
    out["lock"] = lock()
    out["tod"] = tod()
    out["window"] = window()
    out["covered"] = covered()
    out["den"] = den()
    out["screens"] = screens()
    out["box"] = box()
    out["views"] = views()
    with open(os.path.join(HERE, "meas05.json"), "w") as f:
        json.dump(out, f, indent=1, default=int)
    print(json.dumps({k: v for k, v in out.items() if k not in ("versions", "lock", "vernier")},
                     default=int)[:6000])


if __name__ == "__main__":
    main()
