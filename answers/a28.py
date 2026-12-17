"""The Workshop of chapter 28: the questions as printed, and the answers,
computed from ch28/meas28.json and gen28.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch28"))
import gen28 as G               # noqa: E402

CYC = 63


def num(n):
    return f"{n:,}"


def mark(m, bad):
    """the white border's store, in a frame whose line 198 is (not) a bad line"""
    return next(x for x in m["marks"] if x["bad_198"] == bad)


def late(m):
    a, b = mark(m, False), mark(m, True)
    return (b["line"] - a["line"]) * CYC + b["cycle"] - a["cycle"]


def leg_start(m, leg):
    """XSCROLL and YSCROLL as eight.asm's leg begins (count 128 + 16 leg - 1)"""
    s = m["simulate"]["eight"][str(128 + G.LEG * leg - 1)]
    return s[0], s[1]


def coarse(m, leg):
    """the counts (from 128) of the leg's coarse steps: across, down"""
    sim = m["simulate"]["eight"]
    lo = 128 + G.LEG * leg
    xs = [n - 128 for n in range(lo, lo + G.LEG) if sim[str(n)][4]]
    ys = [n - 128 for n in range(lo, lo + G.LEG) if sim[str(n)][5]]
    return xs, ys


def band_steps(start, first=128, last=159):
    """parallax.asm: the counts first-last whose interrupt makes each band's
    coarse step, from its XSCROLL at the start"""
    xs = list(start)
    out = [[] for _b in G.BANDS]
    for n in range(1, last + 1):
        for k, (_rows, shift, _c) in enumerate(G.BANDS):
            if n % (1 << shift) == 0:
                xs[k] -= 1
                if xs[k] < 0:
                    xs[k] = 7
                    if n >= first:
                        out[k].append(n)
    return out


def handler_of(m, photo):
    return m["handlers"][photo]


QUESTIONS = [
    "vertical.prg shows 24 rows, but each of its screens holds 25. Which rows does the "
    "window show with YSCROLL 7, and which with YSCROLL 0?",
    "The interrupt of line {line} in vertical.prg stores white in cycle {c} of line "
    "{line}, but in cycle {c6} of line {l6} when YSCROLL is 6. Why that YSCROLL and no "
    "other, and how many cycles late is the store?",
    "vertical.prg copies the screen for a coarse step in the frame before, into the "
    "screen behind. What would the beam see if the copy ran after the flip, in the "
    "frame of the step?",
    "On the leg down and right eight.prg makes its coarse steps across and down in "
    "different frames; on the leg down and left, in the same frames. Why?",
    "In the step down and left, which cell does eight.prg write twice, and why is "
    "the second store not worth a test?",
    "How many bytes does each copy of eight.prg move, across, down and both together, "
    "and what does the busiest step cost in all?",
    "The cut writes YSCROLL 6 in line 199, and 7 only in line 200. What would YSCROLL "
    "7 in line 199 do, with YSCROLL 3 above it?",
    "Follow Bauer's counters from line 195 to line 207 in eight.prg with YSCROLL 3.",
    "In jumpy.prg, by how many lines does the panel move when YSCROLL goes from 0 to "
    "7, and what does line 200 show with YSCROLL 7?",
    "In which frames of counts 128-159 do parallax.prg's three bands make their "
    "coarse steps? Could band 1 start with XSCROLL 1 instead of 0?",
    "charpar.prg turns the wall's glyph a pixel right every other frame. What would "
    "the wall do if it turned every frame? And a pixel left every other frame?",
    "stars.prg gives each of its {n} character stars a glyph of its own. How many bytes "
    "of the set is that, and why can two stars not share a glyph?",
]


def questions(m):
    q = list(QUESTIONS)
    a, b = mark(m, False), mark(m, True)
    q[1] = q[1].format(line=G.MARK_LINE, c=a["cycle"], c6=b["cycle"], l6=b["line"])
    q[11] = q[11].format(n=2 * G.N_STARS)
    return q


def signed(v):
    """+1, and -7 with the minus sign of print"""
    return f"{v:+d}".replace("-", "\u2212")


def answers(m):
    a, b = mark(m, False), mark(m, True)
    v = handler_of(m, "vertical103")
    xs0, ys0 = leg_start(m, 1)
    xs1, ys1 = leg_start(m, 3)
    dr, dl = coarse(m, 1), coarse(m, 3)
    c = m["corner"]["eight182"]
    h = {k: handler_of(m, p) for k, p in (("across", "eight135"), ("down", "eight166"),
                                          ("both", "eight182"))}
    busiest = max(x["cycles"] for n, x in m["handlers"].items() if n.startswith("eight"))
    busy_photo = next(n for n, x in m["handlers"].items() if n.startswith("eight")
                      and x["cycles"] == busiest)
    off = m["panel_offset"]
    o0 = off["jumpy174"][0]
    o7 = off["jumpy167"][0]
    steps = band_steps(G.BAND_START)
    alt = band_steps([G.BAND_START[0], 1, G.BAND_START[2]], 1, 255)
    clash = sorted(set(alt[1]) & (set(alt[0]) | set(alt[2])))
    out = [
        "Row r is fetched in line 48 + YSCROLL + 8r and the window is lines 55-246. "
        "With YSCROLL 7, rows 0-23 fill lines 55-246 exactly and row 24, lines "
        "247-254, is under the border. With YSCROLL 0, row 0 is lines 48-55 and shows "
        "only its last line; rows 1-23 are lines 56-239; row 24 is lines 240-247 and "
        "shows seven of them. With YSCROLL 0-6 the window shows parts of 25 rows.",
        f"Line {G.MARK_LINE} is row 18's bad line when 48 + YSCROLL + 8 × 18 = "
        f"{G.MARK_LINE}, YSCROLL 6: the low three bits of {G.MARK_LINE} are 6. The "
        "processor stops from cycle 12 to cycle 54 of that line, in the middle of the "
        f"handler's wait, and the store lands in cycle {b['cycle']} of line {b['line']} "
        f"instead of cycle {a['cycle']} of line {a['line']}: {late(m)} cycles late.",
        f"The copy takes {num(v['jump']['cycles'])} cycles and runs from line "
        f"{v['jump']['from'][0]} to line {v['jump']['to'][0]} of the next frame; it "
        "writes all the rows together, a column at a time. Into the screen in front, "
        "the beam would read rows 0-5 or so while they were half copied: their left "
        "columns from the new screen, their right columns still the old one, a row "
        "apart. Into the screen behind, a frame early, the beam never sees it.",
        f"On the leg down and right XSCROLL and YSCROLL both count down; it starts with "
        f"XSCROLL {xs0} and YSCROLL {ys0}, so they pass 0 in different frames, the "
        f"steps across at {', '.join(map(str, dr[0]))} and down at "
        f"{', '.join(map(str, dr[1]))}. They would come together only if the two were "
        f"equal. Down and left, XSCROLL counts up and YSCROLL down, from {xs1} and "
        f"{ys1}: their sum is 7, so XSCROLL reaches 7 as YSCROLL reaches 0, and both "
        f"steps come at {', '.join(map(str, dl[0]))}.",
        f"Row {c['row']}, column {c['column']}: putcol writes column {c['column']}, rows "
        f"0-18, and putrowx writes row {c['row']}, columns 0-39; the monitor saw "
        f"{c['stores']} stores to it. Both store the same map byte. Leaving one out "
        "takes a test of cdx in putrowx, or a second entry to it, for one cell in the "
        "steps of two legs out of eight: more code than the six cycles of one STA "
        "(dst),y.",
        f"Across, {num(h['across']['jump']['stores'])} bytes (19 rows of 39); down, "
        f"{num(h['down']['jump']['stores'])} (18 rows of 40); both, "
        f"{num(h['both']['jump']['stores'])} (18 of 39), plus the column's 19 and the "
        f"row's 40. The busiest frame is {busy_photo}'s step: "
        f"{num(busiest)} cycles from the interrupt's first instruction to the end of "
        f"its RTI, to line {m['handlers'][busy_photo]['to_line']}.",
        "Line 199's low three bits are 7: the line would become a bad line half way "
        "through, after cycle 14, when the counters have already been set for an "
        "ordinary line. The VIC-II would start its row fetch late, the trick called "
        "DMA delay, which shifts the whole screen sideways; VICE says as it starts "
        "that it does not emulate the memory it can corrupt on a real machine. "
        "YSCROLL 6 matches no line before 206, and line 200 sets 7, which matches 207.",
        "Line 195 = 48 + 3 + 8 × 18 is row 18's bad line: VC = VCBASE = 720, RC = 0. "
        "Lines 195-202 show its glyph lines 0-7, 199-202 black under the invalid mode; "
        "in cycle 58 of line 202 RC is 7: VCBASE = VC = 760 and the chip goes idle. "
        "Lines 203-206 are idle, black too. Line 207, with YSCROLL 7, is a bad line: "
        "RC = 0, VC = 760, row 19, the panel's first row.",
        f"Measured against eight.prg's panel: {signed(o0)} lines with YSCROLL 0, "
        f"{signed(o7)} with "
        f"YSCROLL 7, so {o7 - o0} lines. With YSCROLL 7 row 18's bad line is 199; "
        "line 200, a bad line now that YSCROLL is 0, comes when RC is 1, not 7: VCBASE "
        "is still 720 and the row fetched is row 18 again. Lines 200-207 show row 18's "
        "top lines once more, and the panel starts in line 208.",
        f"Band 2 in {', '.join(map(str, steps[2]))}; band 1 in "
        f"{', '.join(map(str, steps[1]))}; band 0 in {', '.join(map(str, steps[0]))}: "
        "never two in one frame. Band 2 steps in counts 1 more than a multiple of 8, "
        "band 1 in counts 2 more than a multiple of 16, band 0 only in multiples of 4. "
        "With XSCROLL 1, band 1 would step one move earlier, in counts 4 more than a "
        f"multiple of 16, and in {len(clash)} of every 256 frames, from count "
        f"{clash[0]}, it would meet band 0: two copies in one interrupt.",
        "Turned right every frame, the wall moves a pixel right while XSCROLL moves "
        "the screen a pixel left: it stands still, like a sky at infinity. Turned left "
        "every other frame, it moves a pixel and a half a frame, faster than the "
        "pillars: the eye reads it as nearer than they are, though they cover it.",
        f"{2 * G.N_STARS} glyphs of 8 bytes, 256 bytes, codes ${G.STAR_CODE:02X}-"
        f"${G.STAR_CODE + 2 * G.N_STARS - 1:02X}. A glyph is drawn the same in every "
        "cell that shows it: two stars sharing one would have their pixel on the same "
        "glyph line at the same place in the cell, and layer would shift the shared "
        "byte once for each star, two pixels a frame.",
    ]
    return out
