#!/usr/bin/env python3
"""meas25.py -- the numbers of chapter 25, read from the photographs and the
monitor's logs of cap25.py, and checked against models that know nothing of
VICE.

    python3 meas25.py           (after cap25.py) -> meas25.json

  * detect: the report of detect.prg on the seven chips, read from the
    photograph (tools/screen.py), and the same numbers from the monitor's
    watch on detect.inc's results; the chip it names against the table of
    lines and cycles (VICE's source, src/c64/c64.h).
  * kernal: the cycles between two of the KERNAL's interrupts, at READY.
  * speed: speed.prg's report on the seven: ticks, frames and the three X;
    each X worked out again from the frames it reports.
  * fetch: the cycles the timer reads landed in, from the photograph and
    from the watch on the table they were kept in; a model of the bus (one
    pair of cycles a sprite, the first at s0 + 2n, BA low three cycles
    before) for every s0 from 55 to 62: the one that gives all 72 is the
    chip's.
  * greydot, bars23: the light grey pixels of each band, and their columns.
  * sides: the lines the side border is open on, for sidepal.prg and
    anyside.prg on the seven; and Bauer's border (chapter 24's model) fed
    with the stores the monitor logged, painted and compared pixel by pixel.
  * open24: chapter 24's open.prg on the seven, against its PAL photograph.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch04", "ch22", "ch24"):
    sys.path.insert(0, os.path.join(ROOT, d))
sys.path.insert(0, HERE)
import cap25 as C                # noqa: E402
import gen25 as G                # noqa: E402
import meas04 as M04             # noqa: E402
import meas22 as M22             # noqa: E402
import meas24 as M24             # noqa: E402
import screen                    # noqa: E402
import sim6502 as S              # noqa: E402
import vicmem as V               # noqa: E402

SHOTS = os.path.join(HERE, "shots")
ALL = C.ALL
TIMING = {"pal": "pal", "palold": "pal", "palnew": "pal", "ntsc": "ntsc",
          "ntscnew": "ntsc", "ntscold": "ntscold", "paln": "paln"}
VICE_CHIP = {"pal": "6569R3", "palold": "6569R1", "palnew": "8565", "ntsc": "6567R8",
             "ntscnew": "8562", "ntscold": "6567R56A", "paln": "6572"}
KERNAL_REV = {"pal": 3, "palold": 2, "palnew": 3, "ntsc": 3, "ntscnew": 3, "ntscold": 1,
              "paln": 3}          # VICE's src/c64/c64model.c
GREY = 15                         # light grey: the dot's colour
STD = {s: {"lines": G.LINES[TIMING[s]], "cycles": G.CYC[TIMING[s]]} for s in ALL}

# chapter 24's border model, told about the seven chips and this chapter's jobs
M24.C = C
M24.SHOTS = SHOTS
M24.STD.update(STD)
for _s in ALL:
    if _s not in M24.DEBUG:
        M24.DEBUG[_s] = M24.DEBUG[{"pal": "pal", "ntsc": "ntsc", "ntscold": "ntscold",
                                   "paln": "pal"}[TIMING[_s]]]
M24.DEBUG["paln"] = (520, 312, 136, 51, 0)


def versions():
    acme = subprocess.run(["acme", "--version"], capture_output=True,
                          text=True).stdout.split("\n")[0]
    return {"acme": acme.strip(), "vice": "3.10"}


def log(job):
    return open(os.path.join(SHOTS, job + ".log"), encoding="latin-1").read()


def raw_hits(job):
    """(kind, address, line, cycle, A, clock)"""
    return [(k, int(a, 16), int(ln), int(c), int(acc, 16), int(clk))
            for k, a, ln, c, _pc, acc, clk in M04.HIT.findall(log(job))]


def shot(job):
    return V.shot(os.path.join(SHOTS, job + ".png"))


def rows(job, key=G.KEY):
    return screen.read(os.path.join(SHOTS, job + ".png"), key=key, key_row=24)


def value(row):
    return int(row.split()[-1])


# --------------------------------------------------------------------------- detect

NAME = {"6569 PAL": "pal", "6567R8 NTSC": "ntsc", "6567R56A NTSC": "ntscold",
        "6572 PAL-N": "paln"}


def detect():
    out = {}
    for s in ALL:
        job = f"detect{s}"
        r = rows(job)
        assert r[1] == "WHICH VIC-II IS THIS?", r[1]
        lines, count, cyc, kflag = value(r[3]), value(r[4]), value(r[5]), value(r[9])
        name = r[7][16:].strip()
        t = TIMING[s]
        assert NAME[name] == t and lines == G.LINES[t] and cyc == G.CYC[t], (s, r)
        # the monitor: the last store to each result
        lab = C.labels("detect")
        last = {}
        for k, a, _l, _c, acc, _clk in raw_hits(job):
            if k == "store":
                last[a] = acc
        assert last[lab["dlines"]] | last[lab["dlines"] + 1] << 8 == lines
        assert last[lab["dcount"]] | last[lab["dcount"] + 1] << 8 == count
        assert last[lab["dcyc"]] == cyc and last[lab["dchip"]] == G.CHIPS.index(t)
        span = G.SPAN * cyc
        assert abs(count - span) <= 7, (s, count)
        out[s] = {"lines": lines, "count": count, "cycles": cyc, "chip": name,
                  "kernal_flag": kflag, "over": count - span,
                  "margin": min(abs(count - v) for v in G.LIMITS)}
    return out


# --------------------------------------------------------------------------- the KERNAL's clock

def kernal():
    out = {}
    for s in ALL:
        clk = [h[5] for h in raw_hits(f"kernal{s}") if h[0] == "exec" and h[1] == 0xEA31]
        clk = clk[20:]                            # READY. long since
        n = len(clk) - 1
        period = (clk[-1] - clk[0]) / n
        clock = G.CLOCK[TIMING[s]]
        # the stores to $02A6: the start-up clears page 2 at $FD56; the flag
        # itself is written later, at $FF68, by the KERNAL's revision 3 and 2
        flag = [(pc, int(acc, 16)) for k, a, _l, _c, pc, acc, _clk
                in M04.HIT.findall(log(f"kernal{s}")) if k == "store" and a == "02a6"
                and pc != "fd56"]
        out[s] = {"interrupts": n, "period": round(period, 2), "flag_stores": flag,
                  "latch": round(period) - 1, "hz": round(clock / period, 3),
                  "frames_hz": round(clock / (STD[s]["lines"] * STD[s]["cycles"]), 3),
                  "rev": KERNAL_REV[s]}
    return out


# --------------------------------------------------------------------------- speed

def speed():
    out = {}
    for s in ALL:
        r = rows(f"speed{s}")
        t = TIMING[s]
        assert NAME[r[3][16:].strip()] == t, r[3]
        ticks, frames = value(r[5]), value(r[6])
        x0, x1, x2 = value(r[8]), value(r[9]), value(r[10])
        assert ticks == G.TICKS and x1 == G.BALL_X + ticks and x2 == G.BALL_X + frames
        assert x0 == G.BALL_X + (frames * G.step(t) >> 8), (s, x0)
        seconds = G.TICKS * (G.latch(t) + 1) / G.CLOCK[t]
        fps = G.fps(t)
        assert seconds * fps <= frames <= seconds * fps + 2, (s, frames)
        out[s] = {"ticks": ticks, "frames": frames, "x_step": x0, "x_tick": x1,
                  "x_frame": x2, "step": G.step(t), "latch": G.latch(t),
                  "seconds": round(seconds, 5), "fps": round(fps, 3),
                  "frames_in_3s": round(seconds * fps, 2)}
    return out


# --------------------------------------------------------------------------- fetch

class Bus(S.Machine):
    """sim6502's machine with the sprites' accesses anywhere: sprite n takes
    the bus in cycles s0 + 2n and s0 + 2n + 1 of the line whose low eight
    bits are its Y and the 20 after it, counted on past the line's end"""

    def __init__(self, std, s0):
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".prg", delete=False) as f:
            f.write(bytes([0, 0x10, 0xEA]))
        super().__init__(f.name, std=std)
        os.unlink(f.name)
        self.s0 = s0
        self.vic[0x11] = G.ROWS25_OFF
        self.vic[0x15] = 0xFF
        for n in range(8):
            self.vic[1 + 2 * n] = G.fetch_y(n)

    def sprite_ba(self):
        if self._sprite_ba is not None:
            return self._sprite_ba
        need = bytearray(self.frame)
        for n in range(8):
            y = self.vic[1 + 2 * n]
            for r in range(21):
                for d in (0, 1):
                    need[((y + r) * self.cyc + self.s0 + 2 * n + d - 1) % self.frame] = 1
        ba = bytearray(self.frame)
        for p in range(self.frame):
            if need[p]:
                for k in range(4):
                    ba[(p - k) % self.frame] = 1
        self._sprite_ba = ba
        return ba


def predict(std, s0):
    """the cycle (from 1) of every read of fetch.asm for that chip, sprite
    by sprite, as the model with sprite 0 at s0 has it"""
    m = Bus({"lines": G.LINES[std], "cycles": G.CYC[std]}, s0)
    got = {}
    for n, k, t0, pats, _want in G.PROBES[std]:
        m.t = t0
        seen = []
        for p in pats:
            m.cycles(p, io_read=lambda tt: seen.append(tt) or 0)
        got[(n, k)] = seen[-1] % m.cyc + 1
    return [got[(n, k)] for n in range(8) for k in range(G.SWEEP)]


def fetch():
    G.sources()                                   # fills G.PROBES
    out = {}
    for std in G.CHIPS:
        job = f"fetch{std}"
        cyc = G.CYC[std]
        r = screen.read(os.path.join(SHOTS, job + ".png"), key=G.KEY_DIGITS, key_row=24)
        asked, got = [], []
        for n in range(8):
            a = [int(v) for v in r[2 + 2 * n].split()[-G.SWEEP:]]
            g = [int(v) for v in r[3 + 2 * n].split()[-G.SWEEP:]]
            assert a == [(G.asked(n, k) - 1) % cyc + 1 for k in range(G.SWEEP)], (std, n)
            asked += a
            got += g
        # the watch: the timer's values as they were stored
        lab = C.labels(G.FETCH[std])
        base = lab["GOT"]
        raw = {}
        for k, a, _l, _c, acc, _clk in raw_hits(job):
            if k == "store" and base <= a < base + 72:
                raw[a - base] = acc
        assert len(raw) == 72
        conv = []
        for j in range(72):
            c_ = G.TA_AT + cyc - raw[j]
            conv.append(c_ - cyc if c_ > cyc else c_)
        assert conv == got, std
        fits = [s0 for s0 in range(55, 63) if predict(std, s0) == got]
        first = []
        for n in range(8):
            late = [k for k in range(G.SWEEP) if got[9 * n + k] != asked[9 * n + k]]
            k0 = late[0]
            assert all(k in late for k in range(k0, G.SWEEP))
            fc = G.asked(n, k0) + 3                    # BA low three cycles before
            first.append((fc - 1) % cyc + 1)
            # a late read lands 5 cycles on: 3 of BA, 2 of the sprite
            assert all((got[9 * n + k] - asked[9 * n + k]) % cyc == 5 for k in late)
        out[std] = {"asked": asked, "got": got, "fits": fits, "first": first}
    assert out["pal"]["first"] == [58, 60, 62, 1, 3, 5, 7, 9]      # Bauer, chapter 21
    return out


# --------------------------------------------------------------------------- the grey dots

def dots(job, debug=True):
    """{band: (dots, [columns in the debug geometry])}"""
    a = shot(job)
    dx, dy = (0, 0) if debug else M24.NORMAL["pal"]
    out = {}
    ys, xs = np.where(a == GREY)
    for b, c in enumerate(G.DOT_CYCLES):
        l0 = G.DOT_FIRST + b * G.DOT_LINES
        sel = [(y + dy, x + dx) for y, x in zip(ys, xs) if l0 <= y + dy < l0 + G.DOT_LINES]
        out[c] = (len(sel), sorted({int(x) for _y, x in sel}))
    return out, int((a == GREY).sum())


def greydot():
    out = {}
    for s in ("pal", "palold", "palnew"):
        d, total = dots(f"greydot{s}")
        dn, total_n = dots(f"greydot{s}normal", debug=False)
        out[s] = {"debug": {str(c): v for c, v in d.items()}, "debug_total": total,
                  "normal": {str(c): v for c, v in dn.items()}, "normal_total": total_n}
    nd = out["palnew"]["debug"]
    for c in G.DOT_CYCLES:
        assert nd[str(c)] == (G.DOT_LINES, [8 * c]), (c, nd[str(c)])
    seen = [c for c in G.DOT_CYCLES if out["palnew"]["normal"][str(c)][0]]
    out["seen_normal"] = seen
    w, _h, _x, _y = 384, 272, 0, 0
    lo, hi = M24.NORMAL["pal"][0], M24.NORMAL["pal"][0] + w - 1
    out["normal_columns"] = [lo, hi]
    assert seen == [c for c in G.DOT_CYCLES if lo <= 8 * c <= hi]
    for s in ("pal", "palold"):
        assert out[s]["debug_total"] == 0 and out[s]["normal_total"] == 0
    # where the new colour starts: the first column of the line in the new colour
    a = shot("greydotpal")
    starts = {}
    for b, c in enumerate(G.DOT_CYCLES):
        ln = G.DOT_FIRST + b * G.DOT_LINES + 1          # white after black
        row = a[ln]
        starts[str(c)] = int(np.argmax(row == G.DOT_COLOURS[1]))
    out["colour_starts"] = starts
    # chapter 23's bars: the same frame on a 6569 and an 8565
    b = {}
    for s in ("pal", "palnew"):
        b[s] = (shot(f"bars23{s}"), shot(f"bars23{s}normal"))
    out["bars23"] = {"debug_differ": int((b["pal"][0] != b["palnew"][0]).sum()),
                     "normal_differ": int((b["pal"][1] != b["palnew"][1]).sum()),
                     "debug_dots_only": bool(((b["pal"][0] != b["palnew"][0]) <=
                                              (b["palnew"][0] == GREY)).all())}
    return out


# --------------------------------------------------------------------------- the sides

def open_lines(job):
    """the rows of a debug photograph that are white from edge to edge"""
    a = shot(job)
    return [int(y) for y in range(a.shape[0]) if (a[y] == G.PAPER).all()]


def runs(v):
    out = []
    for x in v:
        if out and x == out[-1][1] + 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out


def side_stores(job):
    """(clock, address, value) of the watched stores: STA to $D011 writes A;
    the stores to $D016 are DEC ($C7, 38 columns) and INC ($C8), in turn"""
    st, dec = [], True
    lab = C.labels(C.JOBS[job][0])
    hs = raw_hits(job)
    start = [h[5] for h in hs if h[0] == "exec" and h[1] == lab["start"]]
    for k, a, _l, _c, acc, clk in hs:
        if k != "store" or clk < start[0]:
            continue
        if a == 0xD011:
            st.append((clk, a, acc))
        elif a == 0xD016:
            st.append((clk, a, 0xC7 if dec else 0xC8))
            dec = not dec
    return st


def painted(job):
    rows_ = M24.border(job, side_stores(job))
    w, h = M24.DEBUG[C.JOBS[job][2]][:2]
    out = np.full((h, w), G.PAPER, np.uint8)
    for i, (brd, _ghost, _display) in enumerate(rows_):
        b = np.array(brd[:w], bool)
        out[i][b] = G.BORDER_COLOUR
    return out


def sides():
    out = {}
    for prog in ("sidepal", "anyside"):
        for s in ALL:
            job = f"{prog}{s}"
            a = shot(job)
            m = painted(job)
            wrong = int((a != m).sum())
            lines = open_lines(job)
            w, h, x0, y0, line0 = M24.DEBUG[s]
            to_line = [(y + line0) % STD[s]["lines"] for y in lines]
            right = [(int(y) + line0) % STD[s]["lines"] for y in range(a.shape[0])
                     if a[y][-1] == G.PAPER]
            out[job] = {"open": runs(sorted(to_line)), "count": len(lines), "wrong": wrong,
                        "right": runs(sorted(right))}
    for s in ALL:
        assert out[f"anyside{s}"]["open"] == [[G.SIDE_FIRST + 1, G.SIDE_LAST]], s
        assert out[f"anyside{s}"]["wrong"] == 0
    return out


LEFT40 = 17      # the left compare for 40 columns (chapter 24)


def sidepal_writes(job="sidepalntsc"):
    """the frame of the photograph: sync's return, the DEN store, the lines
    where DEC lands in cycle 56"""
    s = C.JOBS[job][2]
    f = (C.JOBS[job][1] - 1)
    fl = STD[s]["lines"] * STD[s]["cycles"]
    lab = C.labels("sidepal")
    hs = [h for h in raw_hits(job) if f * fl <= h[5] < (f + 1) * fl]
    d011 = [(ln, c) for k, a, ln, c, _acc, _clk in hs if k == "store" and a == 0xD011]
    d016 = [(ln, c) for k, a, ln, c, _acc, _clk in hs if k == "store" and a == 0xD016]
    decs = d016[0::2]
    at56 = [ln for ln, c in decs if c == G.SIDE_CYCLE]
    # INC in cycle 17: the compare of cycle 17 (40 columns) still sees 38, the
    # one of cycle 18 (38 columns) already sees 40, and the line stays border
    win = range(G.SIDE_FIRST, G.SIDE_LAST + 1)
    at17 = [ln for ln, c in d016[1::2] if c == LEFT40 and ln in win]
    a = shot(job)
    line0 = M24.DEBUG[s][4]
    shut = [(y + line0) % STD[s]["lines"] for y in range(a.shape[0])
            if not (a[y] == G.PAPER).any()]
    assert [ln for ln in shut if ln in win] == at17, (shut, at17)
    return {"d011": d011, "decs_at_56": at56, "incs_at_17": at17,
            "first_dec": decs[0], "last_dec": decs[-1],
            "turn": G.CYC["pal"], "line": STD[s]["cycles"]}


def open24():
    ref = shot("open24pal")
    out = {}
    for s in ALL:
        a = shot(f"open24{s}")
        out[s] = {"same": a.shape == ref.shape and bool((a == ref).all()),
                  "white": int((a == G.PAPER).sum())}
    return out


# --------------------------------------------------------------------------- all

def results():
    res = {"versions": versions(), "detect": detect(), "kernal": kernal(), "speed": speed(),
           "fetch": fetch(), "greydot": greydot(), "sides": sides(),
           "sidepal_ntsc": sidepal_writes(), "open24": open24()}
    res["photos"] = len(C.JOBS)
    return res


def main():
    res = results()
    with open(os.path.join(HERE, "meas25.json"), "w") as f:
        json.dump(res, f, indent=1)
    wrong = sum(v["wrong"] for v in res["sides"].values())
    print(f"{res['photos']} photographs; side border, pixels wrong: {wrong}; "
          f"fetch fits: " + ", ".join(f"{k} {v['fits']}" for k, v in res["fetch"].items()))


if __name__ == "__main__":
    main()
