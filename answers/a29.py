"""The Workshop of chapter 29: the questions as printed, and the answers,
computed from ch29/meas29.json and gen29.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch28"))
sys.path.insert(0, os.path.join(HERE, "..", "ch29"))
import gen29 as G               # noqa: E402

CYC, LINES = 63, 312
FRAME = CYC * LINES


def num(n):
    return f"{n:,}"


def photos(m, prog, key="objects"):
    return {n: v for n, v in m[key].items() if n[:-3] == prog}      # counts 128-137


def reuse_late(m):
    """sprite 3's stores of its new Y: (Y, line, cycle, shown) for every
    photograph, with the wait"""
    return {n: (v["wait"], [(x["y"], x["line"], x["cycle"], x["shown"]) for x in v["late"]])
            for n, v in m["reuse"].items()}


def margins(m, prog):
    """lines after the object before's last line, and before the object's Y,
    over the program's photographs: the smallest"""
    rs = [r for v in photos(m, prog).values() for r in v if r["after"] is not None]
    return min(r["after"] for r in rs), min(r["before"] for r in rs)


def lost(m, prog):
    return sum(not r["shown"] for v in photos(m, prog).values() for r in v)


def radix_fit(m):
    """the radix sort's cycles: a fixed part and a part for each object"""
    r = {m["sorting"][p]["n"]: m["sorting"][p]["median"]["rsort"]
         for p in ("mux16", "mux24", "mux32")}
    per = (r[32] - r[16]) // 16
    assert r[24] - r[16] == 8 * per
    return r[16] - 16 * per, per


def budget_of(m, prog):
    return m["budget"][prog][0]


QUESTIONS = [
    "reuse.prg gives sprite 1 a new Y 20 lines below the old one and shows only every "
    "other copy. Why, and what is the smallest step that shows them all?",
    "Sprite 3's copy at Y 83 never shows, whatever the wait. Why that copy, and by "
    "which cycle must a store land in the line it is meant for?",
    "The model sees sprites 0 and 1 start a DMA in line {late} of every frame, where "
    "nobody sees them. Why, and how would a multiplexer avoid it?",
    "The insertion sort takes {first} cycles in the first frame of mux32.prg and "
    "{median} in a typical one. Why, and how would a game avoid the dear frame?",
    "From the radix sort's cycles with 16, 24 and 32 objects, how much does it cost "
    "for each object, and how much whatever the number?",
    "chooseup gives an object the sprite of the object eight places before it in "
    "the order. Why eight, and why must that object be {gap} lines or more above?",
    "A record holds the line, the sprite, Y, X, $D010, the colour and the shape. Why "
    "does the interrupt store Y first, and why all of $D010?",
    "Compare mux24.prg and single24.prg in the same frame: interrupts, cycles, and "
    "the smallest margins. What does each interrupt cost on top of its stores?",
    "In crowd.prg, how often does each object of the band get a sprite? What would "
    "choosing from the top every frame do?",
    "game.asm copies the screen with the interrupts on. What would the objects see "
    "if the copy ran with them off, in a frame like game135's?",
    "mux32.prg shows a new picture only every other frame. Add up its main program's "
    "pass, and say what to take out.",
    "hasty.prg gives a sprite to its next object {early} lines too early. Which rows of "
    "the object before come out where, and why does nothing go wrong for the new one?",
]


def questions(m):
    q = list(QUESTIONS)
    border = sorted({ln for v in m["reuse"].values() for _n, ln in v["border"]})
    s = m["sorting"]["mux32"]
    q[2] = q[2].format(late=border[0])
    q[3] = q[3].format(first=num(s["first"]["isort"]), median=num(s["median"]["isort"]))
    q[5] = q[5].format(gap=G.GAP)
    q[11] = q[11].format(early=G.LINEOFF - G.PROGRAMS["hasty"]["lineoff"])
    return q


def answers(m):
    late = reuse_late(m)
    hits = sorted({c for _w, xs in late.values() for _y, ln, c, ok in xs if ok})
    misses = sorted({(ln - y, c) for _w, xs in late.values() for y, ln, c, ok in xs
                     if not ok and y != 83})
    border = sorted({(n, ln) for v in m["reuse"].values() for n, ln in v["border"]})
    s16, s24, s32 = (m["sorting"][p] for p in ("mux16", "mux24", "mux32"))
    fixed, per = radix_fit(m)
    i24 = m["interrupts"]["mux24128"]
    i1 = m["interrupts"]["single24128"]
    a24, b24 = margins(m, "mux24")
    a1, b1 = margins(m, "single24")
    cr = m["crowd"]
    band = cr["band"]
    top = [f for f in cr["frames"] if f["turn"] == 0]
    never_top = sorted(set(range(G.CROWD_BAND)) - set(i for f in top for i in f["objects"]))
    g = m["game"]["game135"]
    b32 = budget_of(m, "mux32")
    l32 = budget_of(m, "lean32")
    cut = m["cut"]["hasty128"]
    rows = sorted({len(v) for v in cut.values()})
    hs = [r for r in m["objects"]["hasty128"] if r["after"] is not None]
    out = [
        "A copy's DMA starts in cycle 55 or 56 of line Y and goes off in cycle 16 of "
        "line Y + 21, after its 21 fetches; while it is on, a Y that matches is not "
        "looked at. A step of 20 makes the new Y match in line Y + 20, with the DMA "
        "still on: that copy is lost, and the next, 40 lines on, is drawn. Sprite 1 "
        "shows 5 of its 9. A step of 21 matches in line Y + 21, after cycle 16: "
        "every copy, as sprite 0 shows with all 9.",
        "Line 83 is a bad line: its low three bits are 3, YSCROLL 3. The interrupt "
        "comes in the line, but the processor stops in cycle 12, and with sprites 0-2 "
        "fetched in cycles 58-63 it gets the bus back in the next line: the store "
        "lands in line 84 in every frame. Elsewhere the store must land by cycle 55 "
        f"of the line itself: stores in cycle {' and '.join(map(str, hits))} were in "
        "time; the next ones the handler could make land in cycles "
        f"{misses[0][1]}-{misses[-1][1]} of the next line, too late.",
        f"Y has eight bits and a PAL frame {LINES} lines: lines 256-311 are compared "
        f"with their low eight bits, so a Y of 0-55 matches twice a frame. Sprites 0 "
        f"and 1 are given Y 50 in line 251, and line {border[0][1]} = 50 + 256 comes "
        "first: their DMA runs 21 lines in the lower border and into the next frame, "
        "and ends before line 50 matches again. The cost is the DMA's cycles, two a "
        "line for each sprite and up to three before them. A multiplexer can store "
        "the frame's first Ys "
        "after line 311, in an interrupt at the top, or keep its objects at Y 56 or "
        "more.",
        f"The order starts as 0-31, nothing like the order of the objects' Ys: the "
        f"first pass moves objects past many others, {num(s32['first']['isort'])} "
        "cycles. After that the order of the frame before is nearly right, the "
        f"objects having moved a few lines, and a pass takes {num(s32['min']['isort'])}"
        f"-{num(s32['max']['isort'])}. A game can sort once in its setup, or start "
        "with the radix sort, whose cost does not depend on the order.",
        f"{num(s16['median']['rsort'])}, {num(s24['median']['rsort'])} and "
        f"{num(s32['median']['rsort'])} cycles: {per} more for each object, "
        f"{num(fixed)} whatever the number, the clearing and adding up of the 16 "
        "counts in each of the two passes.",
        "The objects come in Y order and the first eight take sprites 0-7; the ninth "
        "can only take the sprite that comes free first, the one whose object is "
        "highest, eight places before it, and so on down. That object draws its last "
        f"row in line Y + 21; the record's line is Y + {G.LINEOFF}, a line spare for an "
        "interrupt that takes it a line early; and the new object's Y must come "
        f"{G.MARGIN} lines after that, so that its stores land before its Y: "
        f"{G.LINEOFF} + {G.MARGIN} = {G.GAP}.",
        "The sprite starts when its Y matches in cycle 55 of a line, and an object's "
        "interrupt may be late: Y stored first gives it the most time. $D010 holds "
        "the ninth bit of all eight sprites, and a store sets all eight: build keeps "
        "the bits of the objects in the sprites at that point of the list, so the "
        "record's byte is right for the other seven too.",
        f"In mux24128 the objects past the first eight came in {i24['count']} "
        f"interrupts, {num(i24['cycles'])} cycles with line 251's; in single24128 in "
        f"{i1['count']}, {num(i1['cycles'])} cycles. The smallest margins over both "
        f"photographs: {a24} and {b24} lines for mux24, {a1} and {b1} for single24. "
        "The objects are the same, so the difference is the interrupts: "
        f"{num(i1['cycles'] - i24['cycles'])} cycles for {i1['count'] - i24['count']} "
        f"more, {round((i1['cycles'] - i24['cycles']) / (i1['count'] - i24['count']))} "
        "each: the interrupt's own seven cycles, three pushes and the answer to the "
        "chip, the next line's test and RASTER, three pulls and RTI.",
        f"Of the {G.CROWD_BAND} objects of the band, over four frames, "
        f"{sum(1 for v in band.values() if v == 4)} had a sprite in all four, "
        f"{sum(1 for v in band.values() if v == 3)} in three and "
        f"{sum(1 for v in band.values() if v == 2)} in two: each at least every other "
        "frame, flickering at 25 Hz. Chosen from the top every frame, objects "
        f"{', '.join(map(str, never_top))} would never have had one in these frames: "
        "gone, not flickering.",
        f"The copy ran from line {g['copy'][0][0]} to line {g['copy'][1][0]} of the "
        f"next frame, {num(g['copy_cycles'])} cycles, and {g['mux_in_copy']} of the "
        "objects' interrupts came in it, at lines "
        f"{' and '.join(str(x) for x in g['mux_lines'][:g['mux_in_copy']])}. With the "
        "interrupts off they would have waited for the copy's end: their stores in "
        f"line {g['copy'][1][0]}, past the Ys they were meant for. Those objects' "
        "sprites would have started again only where Y matched later, or not at all.",
        f"Pass {b32['photo']}: {num(b32['own'])} cycles of its own, "
        f"{num(b32['interrupts'])} in {b32['count']} interrupts, {num(b32['vic'])} "
        f"taken by the VIC-II: {num(b32['machine'])}, more than a frame's "
        f"{num(FRAME)}. Without the radix sort and the check, "
        f"{num(s32['median']['rsort'] + s32['median']['check'])} cycles, lean32.prg's "
        f"pass takes {num(l32['machine'])} and ends in line {l32['to'][0]}.",
        f"Its stores land {-max(r['after'] for r in hs)} to "
        f"{-min(r['after'] for r in hs)} lines before the object before has drawn its "
        "last row. Its DMA is on, so the new Y is not looked at yet; but X, the "
        "colour and the shape are, and the rows still to come are drawn at the new "
        f"object's X, in its colour, from its shape: {min(rows)}-{max(rows)} rows of "
        "each object. The new object's Y matches only after the DMA is off, so it "
        "comes out whole.",
    ]
    return out
