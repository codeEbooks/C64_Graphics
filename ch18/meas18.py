#!/usr/bin/env python3
"""meas18.py -- the measurements of chapter 18, "How far BASIC can go".

    python3 meas18.py            (after cap18.py)

Writes meas18.json. The part "versions" changes from computer to computer,
the rest must not. Every photograph is drawn by tools/vicmem.py from the
RAM, Color RAM and registers the monitor saved at the marks ($CFF0-$CFF4),
and then brought up to the frame photographed with the stores the monitor
saw after them: the sprite's X for glide and synced, the row of chars.bas,
the border of frame.bas and bar.bas (chapter 4's rule: a store in cycle c
shows from pixel 8c + 1 of the whole frame). The times come from the clocks
of the monitor's stops; what the programs read in TI, and print or keep in
their variables, must agree with them.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch04"))
sys.path.insert(0, os.path.join(HERE, "..", "ch11"))
sys.path.insert(0, HERE)
import gen18 as G                # noqa: E402
import cap18 as C                # noqa: E402
import meas as M                 # noqa: E402
import vicmem as V               # noqa: E402
import meas04 as M04             # noqa: E402

SHOTS = os.path.join(HERE, "shots")
FRAME, CYC = M.FRAME_PAL, M.CYCLES_PER_LINE_PAL
DW, _DH, DX0, _DY0 = M.GEOMETRY["pal", "debug"]
W, H, X0, Y0 = M.GEOMETRY["pal", "normal"]
DX = DX0 - X0                    # 104 columns
LINE0 = M.FIRST_LINE_PAL         # row 0 is line 16
TOKENS = {0x81: "FOR", 0x82: "NEXT", 0x86: "DIM", 0x87: "READ", 0x89: "GOTO",
          0x8B: "IF", 0x92: "WAIT", 0x97: "POKE", 0x99: "PRINT", 0x9E: "SYS"}
POKE_AT = 0xB82A                 # STA ($14),Y: the store of every POKE
SPRITE_LINE = G.SPRITE_Y + 1     # the sprite's first line
FETCH_LINE = 51 + 8 * G.ROW      # the bad line that reads row 10 (YSCROLL 3)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def where(clock):
    """a clock -> (frame, line, cycle from 1)"""
    f, p = divmod(clock, FRAME)
    return f, p // CYC, p % CYC + 1


def hits(job):
    """every stop: (kind, address, clock, pc, A)"""
    log = open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()
    out = []
    for kind, a, line, cycle, pc, acc, clk in M04.HIT.findall(log):
        clk = int(clk)
        assert clk % FRAME == int(line) * CYC + int(cycle)
        out.append((kind, int(a, 16), clk, int(pc, 16), int(acc, 16)))
    return out


def marked(job):
    """the clock of the first mark: the program's work is done"""
    return [h[2] for h in hits(job) if h[0] == "store" and h[1] == G.MARKS[0]][0]


def stores(job, lo, hi=None):
    """the program's own stores into lo..hi after RUN: (clock, address, value)"""
    hi = lo if hi is None else hi
    return [(clk, a, acc) for kind, a, clk, pc, acc in hits(job)
            if kind == "store" and lo <= a <= hi and pc < 0xE000]


def execs(job, at):
    return [clk for kind, a, clk, _pc, _acc in hits(job) if kind == "exec" and a == at]


def statements(job):
    """(clock, token) of every statement the interpreter started"""
    return [(clk, acc) for kind, a, clk, _pc, acc in hits(job)
            if kind == "exec" and a == C.STATEMENT]


def memory(job):
    ram = V.ram(os.path.join(SHOTS, job + ".bin"))
    col = open(os.path.join(SHOTS, job + "_col.bin"), "rb").read()
    vic = open(os.path.join(SHOTS, job + "_vic.bin"), "rb").read()
    cia = open(os.path.join(SHOTS, job + "_cia.bin"), "rb").read()
    assert len(col) == 1026 and len(vic) == 66 and vic[:2] == b"\x00\xd0"
    assert len(cia) == 6 and cia[:2] == b"\x00\xdd"
    return bytearray(ram), [b & 15 for b in col[2:]], bytearray(vic[2:]), cia[2:]


def model_of(ram, col, vic, cia):
    v = V.view(bytes(ram), V.bank_of(cia[0]))
    win, fg = V.display(v, col, vic[0x11], vic[0x16], vic[0x18], vic[0x21:0x25])
    return V.photo(win, vic[0x20] & 15, V.sprites_of(v, vic), fg)


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def frame_of(job):
    """the frame a photograph shows, counted from 0: the last one VICE drew"""
    return C.JOBS[job][1] - 1


def checked(job, m):
    a = shot(job)
    wrong = V.wrong(m, a)
    assert wrong == 0, (job, wrong)
    return a


# --- BASIC's own variables ----------------------------------------------------------------
def variables(ram):
    """{name: value} of the simple variables, from VARTAB ($2D) to ARYTAB ($2F):
    seven bytes each, the name in two, then a float in five (MFLPT) or an
    integer in two (both name bytes with bit 7 set)"""
    lo, hi = ram[0x2D] | ram[0x2E] << 8, ram[0x2F] | ram[0x30] << 8
    out = {}
    for p in range(lo, hi, 7):
        a, b = ram[p], ram[p + 1]
        name = chr(a & 0x7F).lower() + (chr(b & 0x7F).lower() if b & 0x7F else "")
        if a & 0x80 and b & 0x80:
            v = ram[p + 2] << 8 | ram[p + 3]
            out[name + "%"] = v - 65536 if v & 0x8000 else v
        elif not a & 0x80 and not b & 0x80:
            out[name] = mflpt(ram[p + 2:p + 7])
    return out


def mflpt(b):
    if b[0] == 0:
        return 0.0
    m = ((b[1] | 0x80) << 24 | b[2] << 16 | b[3] << 8 | b[4]) / 2 ** 32
    return (-m if b[1] & 0x80 else m) * 2.0 ** (b[0] - 128)


def screen_rows(ram, first, n):
    """rows of the text screen at $0400 as letters (screen codes 1-26 and 32-63)"""
    out = []
    for r in range(first, first + n):
        s = ""
        for c in ram[0x400 + 40 * r:0x400 + 40 * r + 40]:
            c &= 0x7F
            s += chr(c + 64) if 1 <= c <= 26 else chr(c) if 32 <= c < 64 else "?"
        out.append(s.rstrip())
    return out


# --- 18.1 ---------------------------------------------------------------------------------
def bad_lines(a, b):
    """the bad lines of a text screen (YSCROLL 3: lines 51-243 with line & 7 = 3)
    whose stolen cycles, from cycle 15 on, fall between clocks a and b"""
    n = 0
    for f in range(a // FRAME, b // FRAME + 1):
        for line in range(51, 244, 8):
            t = f * FRAME + line * CYC + 14
            n += a <= t < b
    return n


def jiffy():
    """the KERNAL's interrupt, from forms: cycles from one to the next, on
    average over the whole run, and the fewest and the most (the CPU finishes
    the instruction it is in before it answers)"""
    t = execs("forms", C.KERNAL_IRQ)
    d = [b - a for a, b in zip(t, t[1:])]
    return {"mean": round((t[-1] - t[0]) / (len(t) - 1), 1), "spread": [min(d), max(d)],
            "count": len(t)}


def forms():
    ram, col, vic, cia = memory("forms")
    checked("forms", model_of(ram, col, vic, cia))
    var = variables(ram)
    rows = screen_rows(ram, 0, 1 + len(G.FORMS))
    st = statements("forms")
    irq = execs("forms", C.KERNAL_IRQ)
    fors = [k for k, (_t, tok) in enumerate(st) if tok == 0x81]
    assert len(fors) == len(G.FORMS)
    out = []
    period = jiffy()
    for n, (name, form, shown) in enumerate(G.FORMS):
        k0 = fors[n]
        body = st[k0 + 1:k0 + 1 + (2 if form else 1) * G.HUNDRED]
        after = st[k0 + 1 + len(body)]
        assert all(tok == (0x82 if not form or j % 2 else 0x97) for j, (_t, tok) in enumerate(body))
        assert after[1] not in (0x82, 0x97)
        ends = [t for t, _tok in body[1:]] + [after[0]]

        def clean(j):
            return not any(body[j][0] <= q < ends[j] for q in irq)
        cost = {}
        for tok in (0x97, 0x82):
            d = [ends[j] - body[j][0] for j in range(len(body)) if body[j][1] == tok and clean(j)]
            if d:
                cost[TOKENS[tok]] = [min(d), max(d)]
        loop = after[0] - body[0][0]
        if not form:
            # NEXT alone, with no bad line and no interrupt inside: (i, cycles)
            alone = [(j + 1, ends[j] - body[j][0]) for j in range(len(body))
                     if clean(j) and not bad_lines(body[j][0], ends[j])]
        jiffies = round(var["r%d" % n])
        assert rows[1 + n].split()[-1] == str(jiffies)
        assert rows[1 + n].lower().startswith(shown)
        hit = sum(1 for q in irq if body[0][0] <= q < after[0])
        out.append({"name": name, "form": form, "jiffies": jiffies, "cycles": loop,
                    "interrupts": hit, "cost": cost})
    # what TI counted agrees with the clock: within the jiffy it started in
    for o in out:
        assert abs(o["cycles"] / period["mean"] - o["jiffies"]) < 1.5, o
    empty = out[0]["cost"]["NEXT"]
    assert all(a[1] <= b[1] for a, b in zip(alone, alone[1:]))   # grows with i
    for o in out[1:]:
        o["poke_per_frame"] = FRAME // o["cost"]["POKE"][1]
        o["loop_per_frame"] = FRAME // (o["cost"]["POKE"][1] + o["cost"]["NEXT"][1])
    return {"forms": out, "jiffy": period, "next_empty": empty, "screen": rows,
            "next_alone": [alone[0], alone[-1]],
            "fillers": len(G.FILLERS)}


# --- 18.2 ---------------------------------------------------------------------------------
def sprite_x(job):
    """the X the sprite has on its first line, frame by frame, after the marks"""
    m = marked(job)
    s = [(clk, a) for clk, _ad, a in stores(job, G.V) if clk > m]
    f0, f1 = s[0][0] // FRAME, frame_of(job)
    out = {}
    q, x = 0, None
    for f in range(f0, f1 + 1):
        top = f * FRAME + SPRITE_LINE * CYC
        while q < len(s) and s[q][0] < top:
            x = s[q][1]
            q += 1
        out[f] = x
    return s, out


def torn(s):
    """frames with a store while the beam draws the sprite (lines 121-141)"""
    bad = set()
    for clk, _x in s:
        f, line, _c = where(clk)
        if SPRITE_LINE <= line < SPRITE_LINE + 21:
            bad.add(f)
    return sorted(bad)


def pixel_cycles(x):
    """the cycles of its line in which the beam draws a 24-pixel sprite at X:
    chapter 4's rule, pixel 8c + 1 of the whole frame, X 24 at pixel 136"""
    first = (x + DX0 - M.WINDOW_X - 1) // 8
    return first, (x + 23 + DX0 - M.WINDOW_X - 1) // 8


def tear(s, f):
    """the store that splits the sprite of frame f: (line, cycle, old X, new X),
    or None. The lines above the store's line keep the old X, the lines under
    it get the new one; the store's own line keeps the old X, as the store
    comes after the beam has drawn the sprite there (asserted)."""
    last = None
    for clk, x in s:
        g, line, cycle = where(clk)
        if g == f and SPRITE_LINE <= line < SPRITE_LINE + 21:
            assert last is not None and cycle > max(pixel_cycles(last)[1], pixel_cycles(x)[1])
            return line, cycle, last, x
        last = x
    return None


def mover(job):
    s, xs = sprite_x(job)
    ram, col, vic, cia = memory(job)
    f = frame_of(job)
    cut = tear(s, f)
    vic[0] = xs[f]
    m = model_of(ram, col, vic, cia)
    if cut:
        line, _cycle, old, new = cut
        assert xs[f] == old
        vic[0] = new
        under = model_of(ram, col, vic, cia)
        m[line + 1 - LINE0:] = under[line + 1 - LINE0:]
    checked(job, m)
    by_frame = {}
    for clk, _x in s:
        by_frame[clk // FRAME] = by_frame.get(clk // FRAME, 0) + 1
    whole = [k for k in by_frame if min(by_frame) < k < max(by_frame)]
    counts = {}
    for k in whole:
        counts[by_frame[k]] = counts.get(by_frame[k], 0) + 1
    sweep = [clk for clk, x in s if x == G.X_FIRST]
    frames = sorted(xs)
    return {"stores": len(s), "per_frame": {str(k): v for k, v in sorted(counts.items())},
            "torn": len([t for t in torn(s) if t in whole]), "frames": len(whole),
            "sweep_cycles": sweep[1] - sweep[0] if len(sweep) > 1 else None,
            "first_frame": frames[0], "x": [xs[k] for k in frames], "photo_x": xs[f],
            "tear": list(cut) if cut else None,
            "store_lines": [min(where(c)[1] for c, _x in s), max(where(c)[1] for c, _x in s)],
            "step_cycles": sorted({b - a for (a, _x), (b, _y) in zip(s, s[1:])})[:1]
            + sorted({b - a for (a, _x), (b, _y) in zip(s, s[1:])})[-1:]}


def chars():
    m = marked("chars")
    base = 0x400 + 40 * G.ROW
    s = stores("chars", base, base + 39)
    ram, col, vic, cia = memory("chars")
    f_photo = frame_of("chars")
    counts, near = {}, 0
    row = list(ram[base:base + 40])
    q = 0
    first = s[0][0] // FRAME + 1
    two = []
    for f in range(first, f_photo + 1):
        top = f * FRAME + FETCH_LINE * CYC
        while q < len(s) and s[q][0] < top:
            row[s[q][1] - base] = s[q][2]
            q += 1
        if q < len(s) and s[q][0] < top + CYC:
            near += 1             # a store on the fetch line itself
        n = row.count(G.BALL)
        counts[n] = counts.get(n, 0) + 1
        if n == 2:
            two.append(f)
        if f == f_photo:
            shown = list(row)
    assert near == 0
    assert f_photo in two
    ram[base:base + 40] = bytes(shown)
    checked("chars", model_of(ram, col, vic, cia))
    balls = [clk for clk, _a, v in s if v == G.BALL]
    spaces = [clk for clk, _a, v in s if v == G.SPACE]
    steps = [b - a for a, b in zip(balls, balls[1:])]
    gap = [e - b for b, e in zip(balls, spaces) if e > b]
    return {"frames": f_photo + 1 - first, "balls": {str(k): v for k, v in sorted(counts.items())},
            "photo": f_photo, "photo_balls": [k for k in range(40) if shown[k] == G.BALL],
            "step": [min(steps), max(steps)], "ball_to_erase": [min(gap), max(gap)],
            "after_marks": m, "per_frame_columns": round(FRAME / (sum(steps) / len(steps)), 2)}


# --- 18.3 and 18.5 ------------------------------------------------------------------------
def line_pixels(line, table):
    (xa, ya), (xb, yb) = line
    out = []
    for x in range(xa, xb + 1):
        y = (x * 199) // 319
        out.append((x, 199 - y if table else y))
    return out


def picture():
    """the bitmap both programs must leave: the two lines, nothing else"""
    want = bytearray(8000)
    for line, table in ((G.LINE_A, False), (G.LINE_B, True)):
        for x, y in line_pixels(line, table):
            want[(y & 248) * 40 + (x & 504) + (y & 7)] |= 0x80 >> (x & 7)
    return want


def drawn(job):
    """(first store, last store) of the clear and of each line"""
    s = [(clk, a, v) for clk, a, v in stores(job, 0x2000, 0x3F3F)]
    first_clear = [c for c, a, v in s if a == 0x2000 and v == 0][0]
    last_clear = [c for c, a, v in s if a == 0x3F3F and v == 0][0]
    a0 = [c for c, a, v in s if a == 0x2000 and v != 0][0]
    a1 = [c for c, a, v in s if a == 0x3F3F and v != 0][0]
    b0 = [c for c, a, v in s if a == 0x3E07 and v != 0][0]
    b1 = [c for c, a, v in s if a == 0x2138 and v != 0][0]
    return first_clear, last_clear, (a0, a1), (b0, b1)


def bitmap_job(job):
    ram, col, vic, cia = memory(job)
    assert bytes(ram[0x2000:0x2000 + 8000]) == bytes(picture())
    a = checked(job, model_of(ram, col, vic, cia))
    var = variables(ram)
    c0, c1, la, lb = drawn(job)
    steps = G.LINE_A[1][0] - G.LINE_A[0][0]
    return a, var, {"clear": c1 - c0, "line_a": la[1] - la[0], "line_b": lb[1] - lb[0],
                    "per_pixel_a": round((la[1] - la[0]) / steps),
                    "per_pixel_b": round((lb[1] - lb[0]) / steps),
                    "t1": round(var["t1"]), "t2": round(var["t2"]), "t3": round(var["t3"]),
                    "done": marked(job), "variables": list(var)}


def eleven():
    """chapter 11's clear and its lines, cycles a pixel: fewest and most"""
    m11 = json.load(open(os.path.join(HERE, "..", "ch11", "meas11.json")))
    pixel = [ln["per_pixel"] for ln in m11["lines"]["lines"]]
    return m11["clear"]["clear"], m11["plot"]["plot"]["mean"], [min(pixel), max(pixel)]


def bitmap():
    shot_b, var, out = bitmap_job("bitmap")
    clear11, plot11, pixel11 = eleven()
    out["store_cycles"] = round(out["clear"] / 7999)
    out["clear_ratio"] = round(out["clear"] / clear11)
    out["clear11"] = clear11
    out["plot11"] = plot11
    out["pixel11"] = pixel11
    out["ratio_a"] = [round(out["per_pixel_a"] / pixel11[1]), round(out["per_pixel_a"] / pixel11[0])]
    out["ratio_b"] = [round(out["per_pixel_b"] / pixel11[1]), round(out["per_pixel_b"] / pixel11[0])]
    out["seconds"] = round(out["done"] / M.CLOCK_PAL, 1)
    return shot_b, out


def mixed(shot_b):
    shot_m, var, out = bitmap_job("mixed")
    assert V.wrong(shot_m, shot_b) == 0          # the same picture
    data = stores("mixed", C.ML, C.ML_END)
    sys_in, sys_out = execs("mixed", C.ML)[0], execs("mixed", C.ML_END)[0]
    ram = memory("mixed")[0]
    assert bytes(ram[C.ML:C.ML_END + 1]) == bytes(G.clear_bytes())
    del out["clear"]              # the SYS clears it: "sys"
    out.update({"t0": round(var["t0"]), "data": data[-1][0] - data[0][0],
                "data_bytes": len(G.clear_bytes()),
                "sys": sys_out - sys_in, "seconds": round(out["done"] / M.CLOCK_PAL, 1)})
    return out


# --- 18.4 ---------------------------------------------------------------------------------
def painted(job, base):
    """the photograph's border, painted from the stores to $D020"""
    f = frame_of(job)
    s = stores(job, 0xD020)
    before = [v for clk, _a, v in s if clk < f * FRAME]
    colour = before[-1] & 15 if before else base[0, 0]
    w = [(8 * (clk - f * FRAME) + 1, v & 15) for clk, _a, v in s
         if f * FRAME <= clk < (f + 1) * FRAME]
    out = base.copy()
    inside = np.zeros((H, W), bool)
    inside[Y0:Y0 + 200, X0:X0 + 320] = True
    q = 0
    for row in range(H):
        for col in range(W):
            p = (row + LINE0) * DW + col + DX
            while q < len(w) and w[q][0] <= p:
                colour = w[q][1]
                q += 1
            if not inside[row, col]:
                out[row, col] = colour
    return out


def bars(job):
    """(frame, first line, last line, cycles) of every bar after the marks"""
    m = marked(job)
    s = [(clk, v & 15) for clk, _a, v in stores(job, 0xD020) if clk > m]
    out = []
    for (c0, v0), (c1, v1) in zip(s, s[1:]):
        if v0 == G.WHITE and v1 == 0:
            f0, l0, _ = where(c0)
            f1, l1, _ = where(c1)
            out.append((f0, l0, l1 + (f1 - f0) * M.LINES_PAL, c1 - c0))
    return out


def bar_photo(job):
    ram, col, vic, cia = memory(job)
    base = model_of(ram, col, vic, cia)
    checked(job, painted(job, base))


def frame():
    bar_photo("frame")
    b = bars("frame")
    st = statements("frame")
    m = marked("frame")
    waits = [(t, tok) for t, tok in st if t > m]
    ends = {}
    for (t, tok), (t2, _tok2) in zip(waits, waits[1:]):
        ends.setdefault(TOKENS.get(tok, tok), []).append(where(t2)[1])
    first_w = sorted({where(t2)[1] for (t, tok), (t2, _x) in zip(waits, waits[1:])
                      if tok == 0x92 and where(t2)[1] >= 200})
    second_w = sorted({where(t2)[1] for (t, tok), (t2, _x) in zip(waits, waits[1:])
                       if tok == 0x92 and where(t2)[1] < 200})
    frames = sorted({x[0] for x in b})
    return {"bars": len(b), "frames": frames[-1] - frames[0] + 1,
            "first_line": sorted({x[1] for x in b}), "last_line": sorted({x[2] for x in b}),
            "cycles": sorted({x[3] for x in b}), "first_wait_ends": first_w,
            "second_wait_ends": second_w, "photo": frame_of("frame")}


def bar():
    bar_photo("bar")
    bar_photo("caught")
    b = bars("bar")
    m = marked("bar")
    last = frame_of("bar")
    st = [(t, tok) for t, tok in statements("caught") if t > marked("caught")]
    irq_free = [b2 - a for (a, ta), (b2, tb) in zip(st, st[1:]) if ta == tb == 0x8B]
    caught = bars("caught")
    assert caught and caught[-1][0] == frame_of("caught")
    return {"bars": len(b), "frames": last - m // FRAME,
            "bar_frames": [x[0] for x in b], "first_line": sorted({x[1] for x in b}),
            "last_line": sorted({x[2] for x in b}), "cycles": sorted({x[3] for x in b}),
            "if_cycles": [min(irq_free), max(irq_free)],
            "if_per_frame": round(FRAME / (sum(irq_free) / len(irq_free)), 2),
            "photo": frame_of("caught"), "photo_none": last,
            "wanted": G.BAR_LINE}


def main():
    shot_b, bm = bitmap()
    m = {"versions": versions(), "forms": forms(), "glide": mover("glide"),
         "synced": mover("synced"), "chars": chars(), "bitmap": bm, "mixed": mixed(shot_b),
         "frame": frame(), "bar": bar()}
    with open(os.path.join(HERE, "meas18.json"), "w") as f:
        json.dump(m, f, indent=1)
    show = {k: v for k, v in m.items() if k != "versions"}
    for k in ("glide", "synced"):
        show[k] = {a: b for a, b in show[k].items() if a != "x"}
    print(json.dumps(show, indent=None)[:5000])


if __name__ == "__main__":
    main()
