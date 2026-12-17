#!/usr/bin/env python3
"""measB.py -- appendix B: the numbers of the timing tables.

    python3 measB.py

Two kinds of numbers. The new ones come from shots/sled.json (capB.py): for
each of the seven machines and each of the six programs, the clocks of the
reads of RASTER and the clocks at which the sled's NOPs began. From them:

  * where a line begins. The 192 reads fall on every cycle of a line, so the
    clocks at which RASTER shows the next line's number give the clock of
    cycle 1, the same for the six programs (asserted);
  * the cycles the processor lost. A NOP reads in both its cycles, so the
    processor stands still in every cycle in which BA is low, and in no
    other. Between two NOPs that began t and t' there is exactly one cycle
    in which the processor ran, the second of the first NOP: either t + 1
    (and it stood still after it) or t' - 1 (and it stood still before it).
    The other program, one cycle off, runs in one of those two: that
    settles it, for every halt (asserted: none is left open). Then the
    processor is run again over the halts found, NOP by NOP, and must give
    back every clock of both programs (asserted);
  * the same halts from chapter 37's model (tools/vicline.py), placed by the
    layout's Ys and the KERNAL's YSCROLL: they must be the same set, cycle
    for cycle (asserted, on every line of the 42 sleds). The 6572 is given
    the 6567R8's line in PAL's 312 lines, as chapter 25 measured it;
  * tables.prg's bytes: on every machine, the chip detect.inc named and that
    chip's entry of every table of timing.inc. They must be what genB.py
    makes of the numbers of this run (asserted).

The old ones were measured by chapters 5, 19, 20, 21, 24 and 25 and are read
from their meas*.json, with the asserts that tie them to the new ones.
Everything goes to measB.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch25"))
sys.path.insert(0, HERE)
import vicline as VL            # noqa: E402
import gen25 as G25             # noqa: E402
import genB as G                # noqa: E402

MACHINES = ["pal", "palold", "palnew", "ntsc", "ntscold", "ntscnew", "paln"]
TIMING = {"pal": "pal", "palold": "pal", "palnew": "pal", "ntsc": "ntsc",
          "ntscnew": "ntsc", "ntscold": "ntscold", "paln": "paln"}
TIMINGS = ["pal", "ntsc", "ntscold", "paln"]
CHIP7 = {"pal": "6569", "palold": "6569R1", "palnew": "8565", "ntsc": "6567R8",
         "ntscold": "6567R56A", "ntscnew": "8562", "paln": "6572"}
# the 6572: the 6567R8's line (chapter 25: its sprites read in the same
# cycles) in PAL's 312 lines
VL.CHIPS.setdefault("6572", (65, 312, VL.CHIPS["6567R8"][2]))
BAD_RANGE = (VL.BAD_FIRST, VL.BAD_LAST)
YSCROLL = 3                     # the KERNAL's: CTRL1 = $1B
SPRITE_LINES = 21               # a sprite's DMA: its Y and the 20 lines after
QUIET = 46                      # a line of the sled with no DMA at all
BAD = 235                       # a bad line of the sled with no sprite near
EIGHT, BOTH = 65, 67            # stairs: all eight; all eight on a bad line


def load(path):
    return json.load(open(os.path.join(ROOT, path)))


def is_bad(line):
    return BAD_RANGE[0] <= line <= BAD_RANGE[1] and line & 7 == YSCROLL


def clocks(g):
    """the clock at which each NOP of a sled read its opcode"""
    long = dict(g["long"])
    t = [g["first"]]
    for k in range(g["nops"] - 1):
        t.append(t[-1] + long.get(k, 2))
    return t


def run_again(t0, n, halts):
    """the processor through n NOPs from t0, standing still in `halts`"""
    out, t = [], t0
    for _ in range(n):
        while t in halts:
            t += 1
        out.append(t)
        t += 1
        while t in halts:
            t += 1
        t += 1
    return out


def first_cycle(reads, cpl, lines):
    """the clock, modulo the line, at which RASTER shows the next line"""
    at = [reads["first"] + 3 + 11 * (k // 2) + 4 * (k % 2)
          for k in range(len(reads["values"]))]
    seen = list(zip(at, reads["values"]))
    left = set(range(cpl))
    changes = 0
    for (c0, v0), (c1, v1) in zip(seen, seen[1:]):
        if v1 != v0:
            left &= {c % cpl for c in range(c0 + 1, c1 + 1)}
            changes += 1
    assert len(left) == 1, left
    rho = left.pop()
    assert all(((c - rho) // cpl) % lines & 0xFF == v for c, v in seen), "a line misread"
    return rho, changes


def halts_of(ts):
    """the cycles in which the processor stood still, from the two programs'
    clocks; and how many halts the two settled"""
    ran = set()
    for t in ts:
        for a, b in zip(t, t[1:]):
            ran.add(a)
            if b - a == 2:
                ran.add(a + 1)
    halts, settled = set(), 0
    for t in ts:
        for a, b in zip(t, t[1:]):
            if b - a > 2:
                inner = range(a + 1, b)
                known = [c for c in inner if c in ran]
                assert len(known) == 1, ("a halt left open", a, b, known)
                halts |= {c for c in inner if c != known[0]}
                settled += 1
    lo, hi = max(t[0] for t in ts), min(t[-1] for t in ts)
    return {c for c in halts if lo <= c < hi}, settled, lo, hi


def model_halts(chip, ys, rho, lo, hi):
    """chapter 37's model: BA low in these clocks, for the layout's Ys"""
    cpl, lines = chip.cycles, chip.lines
    frame = cpl * lines
    f0 = (lo - rho) // frame
    out = set()
    for f in (f0, f0 + 1):
        for line in range(lines):
            base = f * frame + line * cpl + rho - 1        # + cycle: the clock
            if is_bad(line):
                out |= {base + c for c in range(VL.BA_WINDOW[0], VL.BA_WINDOW[-1] + 1)}
            for n in range(8):
                if ys[n] <= line < ys[n] + SPRITE_LINES:
                    p = chip.pointer[n]
                    at = base + p if p > VL.BA_WINDOW[-1] else base + cpl + p
                    out |= {at + k for k in range(-VL.BA_LEAD, 2)}
    return {c for c in out if lo <= c < hi}


def measure(machine, sled):
    t = TIMING[machine]
    chip = VL.Chip(G25.CHIP[t])
    cpl, lines = chip.cycles, chip.lines
    rhos = {first_cycle(sled[p]["reads"], cpl, lines)[0] for p in G.PROGRAMS}
    assert len(rhos) == 1, rhos
    rho = rhos.pop()

    def where(k):
        return (k - rho) // cpl % lines, (k - rho) % cpl + 1

    out = dict(rho=rho, layouts={}, lines={}, sprites={}, sets={})
    halts = {}
    for layout, ys in G.LAYOUTS:
        ts = [clocks(sled[p]["sled"]) for p in (layout, f"{layout}3")]
        assert ts[0][0] - ts[1][0] == 1, "the two programs are not one cycle apart"
        h, settled, lo, hi = halts_of(ts)
        assert all(run_again(x[0], len(x), h) == x for x in ts), "the halts do not run"
        m = model_halts(chip, ys, rho, lo, hi)
        assert h == m, (machine, layout, sorted(where(c) for c in h ^ m)[:8])
        out["layouts"][layout] = dict(halted=len(h), halts=settled, nops=len(ts[0]),
                                      first=where(lo), last=where(hi))
        halts[layout] = (h, lo)

    def in_line(layout, line):
        h, lo = halts[layout]
        f = (lo - rho) // (cpl * lines)
        base = f * cpl * lines + line * cpl + rho - 1
        return [c for c in range(1, cpl + 1) if base + c in h]

    def window(layout, line):
        """the DMA of one line: from its cycle 40 to cycle 39 of the next"""
        h, lo = halts[layout]
        f = (lo - rho) // (cpl * lines)
        base = f * cpl * lines + line * cpl + rho - 1
        return [(base + c - rho) % cpl + 1 for c in range(40, 40 + cpl) if base + c in h]

    ys = dict(G.LAYOUTS)
    out["lines"] = {"nothing": in_line("alone", QUIET), "bad": in_line("alone", BAD),
                    "eight": in_line("stairs", EIGHT), "both": in_line("stairs", BOTH)}
    assert not is_bad(QUIET) and is_bad(BAD) and is_bad(BOTH) and not is_bad(EIGHT)
    for n in range(8):
        y = ys["alone"][n]
        line = next(x for x in range(y + 1, y + SPRITE_LINES - 1)
                    if not is_bad(x) and not is_bad(x + 1))
        out["sprites"][n] = window("alone", line)
    # every line of the alone layout: how many hold each sprite's window, and
    # how many bad lines there are
    h, lo = halts["alone"]
    bad = out["lines"]["bad"]
    out["bad_lines"] = sum(1 for x in range(lines) if set(bad) <= set(in_line("alone", x)))
    count = {}
    for n in range(8):
        w = out["sprites"][n]
        count[n] = sum(1 for x in range(lines) if set(w) <= set(window("alone", x)))
    out["sprite_lines"] = count
    # the sets of the other two layouts: the window of each line, by the
    # sprites whose DMA is on in it
    for layout in ("stairs", "alternate"):
        found = {}
        for x in range(lines):
            on = [n for n in range(8) if ys[layout][n] <= x < ys[layout][n] + SPRITE_LINES]
            if on and not is_bad(x) and not is_bad(x + 1):
                key = "".join(str(n) for n in on)
                w = window(layout, x)
                assert found.setdefault(key, w) == w
        out["sets"][layout] = found
    # the model's line of a bad line with the eight sprites on: its BA
    assert out["lines"]["both"] == chip.stolen(range(8), bad=True)
    assert out["lines"]["bad"] == chip.stolen((), bad=True)
    return out


def main():
    sled = json.load(open(os.path.join(HERE, "shots", "sled.json")))
    m05, m19 = load("ch05/meas05.json"), load("ch19/meas19.json")
    m21, m24, m25 = load("ch21/meas21.json"), load("ch24/meas24.json"), load("ch25/meas25.json")
    got = {k: measure(k, sled[k]) for k in MACHINES}
    # the machines of one timing agree in everything but where their sleds began
    timing = {}
    for k in MACHINES:
        x = {a: b for a, b in got[k].items() if a != "layouts"}
        if TIMING[k] in timing:
            assert timing[TIMING[k]] == x, (k, "differs from its timing")
        else:
            timing[TIMING[k]] = x
    out = dict(machines={}, timings={}, sleds={})
    for k in MACHINES:
        t = TIMING[k]
        d = m25["detect"][k]
        assert (d["lines"], d["cycles"]) == (G25.LINES[t], G25.CYC[t])
        kn = m25["kernal"][k]
        frame = G25.LINES[t] * G25.CYC[t]
        out["machines"][k] = dict(chip=CHIP7[k], model=sled[k]["model"], timing=t,
                                  lines=d["lines"], cycles=d["cycles"], frame=frame,
                                  clock=G25.CLOCK[t], fps=round(G25.CLOCK[t] / frame, 3),
                                  kernal=kn["rev"], kernal_hz=kn["hz"],
                                  kernal_latch=kn["latch"])
        out["sleds"][k] = got[k]["layouts"]
    for t in TIMINGS:
        x = timing[t]
        cpl = G25.CYC[t]
        frame = cpl * G25.LINES[t]
        lines = x["lines"]
        cost = {k: len(v) for k, v in lines.items()}
        sprite = len(x["sprites"][0])
        assert all(len(w) == sprite for w in x["sprites"].values())
        assert set(x["sprite_lines"].values()) == {SPRITE_LINES}
        on = frame - x["bad_lines"] * cost["bad"]
        out["timings"][t] = dict(
            chip=G25.CHIP[t], cycles=cpl, lines=G25.LINES[t], frame=frame,
            rho=x["rho"], line=lines, cost=cost,
            free={k: cpl - v for k, v in cost.items()},
            sprites={str(n): w for n, w in x["sprites"].items()}, sprite=sprite,
            sets={k: {s: len(w) for s, w in v.items()} for k, v in x["sets"].items()},
            set_cycles={k: v for k, v in x["sets"].items()},
            bad_lines=x["bad_lines"], sprite_lines=SPRITE_LINES,
            budget={"the screen off": frame, "the screen on": on,
                    "one sprite": on - SPRITE_LINES * sprite,
                    "eight sprites": on - SPRITE_LINES * cost["eight"]})
    # what chapter 21 found on the 6569 and the 6567R8, with its meter
    pal, ntsc = out["timings"]["pal"], out["timings"]["ntsc"]
    assert m21["line_map"]["bad"] == pal["line"]["bad"]
    assert m21["line_map"]["alone"] == [pal["sprites"][str(n)] for n in range(8)]
    assert m21["line_map"]["ntsc8"]["per_line"] == ntsc["cost"]["eight"]
    assert sorted(m21["line_map"]["ntsc8"]["cycles"]) == ntsc["line"]["eight"]
    assert m21["line_map"]["spr1"]["per_line"] == pal["sprite"]
    for n in [n for n in range(2, 9) if "".join(str(k) for k in range(n)) in pal["sets"]["stairs"]]:
        assert m21["line_map"][f"spr{n}"]["per_line"] == pal["sets"]["stairs"][
            "".join(str(k) for k in range(n))]
    b21 = {b["what"]: b["free"] for b in m21["budgets"]}
    assert b21["pal, the screen on"] == pal["budget"]["the screen on"]
    assert b21["pal, the screen on, one sprite"] == pal["budget"]["one sprite"]
    assert b21["pal, the screen on, eight sprites"] == pal["budget"]["eight sprites"]
    assert b21["ntsc, the screen on, eight sprites"] == ntsc["budget"]["eight sprites"]
    assert m05["den"]["den_on"]["stolen"] == pal["bad_lines"] * pal["cost"]["bad"]
    # chapter 25's sprite reads: the first cycle of each sprite's two
    for t in TIMINGS:
        first = [w[VL.BA_LEAD] for w in (out["timings"][t]["sprites"][str(n)]
                                         for n in range(8))]
        assert first == m25["fetch"][t]["first"], (t, first)
    # the older measurements the appendix prints, as they were
    out["frame"] = dict(
        lock={k: v["period"] for k, v in m05["lock"].items()
              if v["fits"]["frame"] == max(w["fits"]["frame"] for w in m05["lock"].values()
                                            if w["chip"] == v["chip"])},
        tod={k: dict(frames=v["frames"], per_second=v["per_second"])
             for k, v in m05["tod"].items()},
        window={k: dict(chip=v["chip"], rsel=v["rsel"], csel=v["csel"], x=v["x"],
                        lines=v["lines"]) for k, v in m05["window"].items()
                if k.count("_") == 2},
        views={k: v for k, v in m05["views"].items()},
        border=m24["constants"], raster=m05["raster"])
    out["interrupt"] = dict(sequence=m19["sequence"], rti=m19["rti"],
                            hardware=m19["hooks"]["hardware"]["first"],
                            kernal=m19["hooks"]["kernal"]["first"],
                            line0=m19["ninth"]["later"], ntsc_line0=m19["ninth"]["ntsc"]["0"])
    out["den"] = m05["den"]
    out["writes"] = {k: m21["meters"]["meters"]["writes"][k]
                     for k in ("bad_values", "writes_won", "taken")}
    m20 = load("ch20/meas20.json")
    out["stores"] = dict(constants=m20["constants"], pinned=m20["pinned"])
    out["versions"] = m25["versions"]
    # tables.prg: detect.inc named the chip, and timing.inc holds this run's numbers
    want = G.expected(out)
    out["tables"] = {}
    for k in MACHINES:
        chip = out["timings"][TIMING[k]]["chip"]
        assert bytes.fromhex(sled[k]["tables"]) == want[chip], (k, sled[k]["tables"])
        out["tables"][k] = chip
    with open(os.path.join(HERE, "measB.json"), "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    for t in TIMINGS:
        x = out["timings"][t]
        print(t, x["cost"], x["free"], x["budget"])


if __name__ == "__main__":
    main()
