"""The Workshop of chapter 37: the questions as printed, and the answers,
computed from ch37/meas37.json, gen37.py and the model of the line,
tools/vicline.py. Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch37"))
import gen37 as G               # noqa: E402
import vicline as VL            # noqa: E402

CHIP = VL.Chip("6569")
CYC = CHIP.cycles


def ranges(cs):
    """cycles as a reader writes them: 55-59, 2-6"""
    out, run = [], [cs[0]]
    for c in cs[1:]:
        if c == run[-1] + 1:
            run.append(c)
        else:
            out.append(run)
            run = [c]
    out.append(run)
    return ", ".join(f"{r[0]}-{r[-1]}" if len(r) > 1 else f"{r[0]}" for r in out)


def in_line_order(cs):
    """a line's cycles as the chip takes them: from the run that follows the
    longest gap, round the end of the line"""
    cs = sorted(cs)
    gaps = [((cs[i] - cs[i - 1]) % CYC, i) for i in range(len(cs))]
    _g, i = max(gaps)
    return cs[i:] + cs[:i]


WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four"}


def fli(w):
    st = [(ln, w, 0x11, 0x18 | (ln & 7)) for ln in range(52, 120)]
    _s, _c, lines = VL.run(CHIP, 40, 119, st, VL.State({0x11: 0x1B}))
    ln = {x.line: x for x in lines}
    k = ln[60].kinds
    return k.count("ff"), ln[60].rc_reset, ln[119].vcbase


def ghost_line(line, clear):
    """the first and last column inked in a line of the stair, with the
    clear stored in cycle `clear` instead"""
    c = G.stair_cycle(line)
    first = max(0, c + 1 - VL.G_ACCESS[0])
    last = min(39, clear - VL.G_ACCESS[0])
    return first, last


QUESTIONS = [
    "In which lines of ghost.prg's stair is column 0 inked? Which is the last "
    "cycle a store could come in and still ink it?",
    "ghost.asm clears $3FFF in cycle {clear}. Which columns of line {line} would "
    "be inked if the clear came in cycle {early} instead?",
    "A store of YSCROLL in cycle 63 of line L keeps line L + 1 from being a bad "
    "line; one in cycle 1 of line L + 1 does not. Why?",
    "With $D011 stored in cycle 12 of every line, how many pointers come out $FF, "
    "and what happens to RC and to VC?",
    "Sprites 0, 1 and 2 are on. Which cycles of a line does the model take from "
    "the processor?",
    "Sprites 0 and 7 alone are on. Which cycles, and why more than 2 x 2 + 3?",
    "The model puts the left border's comparison, for 40 columns, in cycle {left}. "
    "In the first half of which cycle does X reach Bauer's ${x:X}?",
    "lightpen.prg's edge for delay 0 is stored in cycle {c0} of line {l0}, and "
    "$D013 reads {lpx0}. What would it read for an edge stored in cycle {c1}?",
    "$D013 falls from ${hi:02X} to {lo} between delays {d0} and {d1}, but $D014 "
    "changed at delay {dy}. Why not together?",
    "The second edge of each frame comes {gap} cycles after the first, and $D013 "
    "keeps the first. What would it read for delay 0 if every edge were latched?",
    "How would you check, on a real C64, whether VICE's $D013 is the chip's? Which "
    "program, and which numbers?",
    "The model says which byte each read finds, not which pixel it becomes. What "
    "must a painter of the photograph add?",
]


def questions(m):
    q = list(QUESTIONS)
    st = m["ghost"]["stair"]
    line = st[5][0]
    q[1] = q[1].format(clear=G.CLEAR_CYCLE, line=line, early=40)
    q[6] = q[6].format(left=VL.LEFT[1], x=VL.LEFT_X[1])
    p = m["lightpen"]
    (l0, c0), lpx0 = p["edges"][0], p["lpx"][0]
    q[7] = q[7].format(c0=c0, l0=l0, lpx0=lpx0, c1=c0 - 12)
    d1 = p["wrap"][0]
    q[8] = q[8].format(hi=p["lpx"][d1 - 1], lo=p["lpx"][d1], d0=d1 - 1, d1=d1,
                       dy=p["line_change"][0])
    q[9] = q[9].format(gap=p["second_gap"][0])
    return q


def answers(m):
    st = m["ghost"]["stair"]
    full = m["ghost"]["full"]
    g0 = VL.G_ACCESS[0]
    line = st[5][0]
    first, last = ghost_line(line, 40)
    c = G.stair_cycle(line)
    assert first == c + 1 - g0 > 0
    ff12, rc12, vc12 = fli(12)
    s012 = in_line_order(CHIP.stolen([0, 1, 2]))
    s07 = in_line_order(CHIP.stolen([0, 7]))
    p = m["lightpen"]
    (l0, c0) = p["edges"][0]
    lp1 = VL.lightpen(CHIP, l0, c0 - 12)
    assert lp1[0] == (p["lpx"][0] - 4 * 12)
    d1 = p["wrap"][0]
    wl, wc = p["edges"][d1]
    yl, yc = p["edges"][p["line_change"][0]]
    gap = p["second_gap"][0]
    t = l0 * CYC + c0 - 1 + gap
    second = VL.lightpen(CHIP, t // CYC, t % CYC + 1)
    cyc_x = VL.cycle_of_x(VL.LEFT_X[1])
    return [
        f"Lines {full[0]}-{full[-1]}: their stores come in cycles "
        f"{G.stair_cycle(full[0])}-{G.stair_cycle(full[-1])}, before column 0's read "
        f"in cycle {g0}. The last store in time is one in cycle {g0 - 1}: the chip "
        f"sees it from cycle {g0}, the read's own.",
        f"Columns {first}-{last}. Column p is read in cycle {g0} + p. Line {line}'s "
        f"ink is stored in cycle {c} and seen from cycle {c + 1}, column {first}'s "
        f"read; the clear in cycle 40 is seen from cycle 41, column {last + 1}'s. "
        f"Columns 0-{first - 1} read the line's start, 0; {first}-{last} the ink; "
        f"{last + 1}-39 the clear.",
        "The chip sees a store from the cycle after it. A store in cycle 63 of line "
        "L is seen from cycle 1 of line L + 1, so the condition is false in every "
        "cycle of L + 1. A store in cycle 1 of L + 1 is seen from cycle 2: in cycle "
        "1 the old YSCROLL still matches, the condition holds for that cycle, and "
        "the display state switches on. No pointers are read (BA may fall only from "
        "cycle 12) and RC stays 7: the line shows the row's last line again, and VC "
        "moves on 40 (chapter 33's late.prg).",
        f"{WORDS[ff12]} pointer{'s' if ff12 > 1 else ''}. The chip sees the store from cycle 13: the condition holds "
        "in cycle 13, so BA falls there, and in cycle 14, so RC goes back to 0. "
        "Column 0's pointer, in cycle 15, is two cycles after BA fell, before the "
        "chip owns the bus: $FF. Column 1's, in cycle 16, is the third: in time. RC "
        "is 0 in every line, never 7, so VCBASE never moves: every line shows the "
        f"first row's first line (VCBASE after 68 lines: {vc12}), as with cycle 13 in "
        "chapter 34.",
        f"Cycles {ranges(s012)}: {len(s012)}. BA falls three cycles before sprite "
        "0's pointer, in cycle 55, and each sprite holds it to the end of its second "
        "cycle; the three sprites' cycles touch, so the lead is paid once: "
        "2 × 3 + 3.",
        f"Cycles {ranges(s07)}: {len(s07)}. Sprite 0 holds BA in cycles 55-59, "
        f"sprite 7 in cycles {ranges(CHIP.sprite_ba(7))}: two runs far apart, and "
        "each pays its own three cycles of lead, 2 × (2 + 3) = 10.",
        f"Cycle {cyc_x}: its first half begins at X ${VL.x_at(cyc_x):03X}, and X "
        f"${VL.LEFT_X[1]:X} is among its eight. The rule adds one: a comparison acts "
        "in the cycle after the one that holds its X, as chapter 24 measured on "
        "all four.",
        f"It would read {lp1[0]}. The chip latches the X of the first half of the cycle after the "
        f"store, cycle {c0 - 11}: ${VL.x_at(c0 - 11):03X}, halved. Twelve cycles "
        f"earlier is 12 × 8 = 96 X, 48 in $D013.",
        f"X and the line counter do not turn over together. The line starts in cycle "
        f"1: delay {p['line_change'][0]}'s edge, in cycle {yc} of line {yl}, is seen "
        f"in cycle 1 of line {yl + 1}. X wraps from $1F7 to 0 in cycle 13: delay "
        f"{d1}'s edge, in cycle {wc} of line {wl}, is seen in cycle {wc + 1}, whose X "
        f"is ${VL.x_at(wc + 1):03X}.",
        f"It would read {second[0]}: the second edge is stored in cycle {t % CYC + 1} of line "
        f"{t // CYC}, and the chip would latch the X of the cycle after. It keeps "
        "the first edge's X until the frame ends: one latch a frame.",
        "Run lightpen.prg on the real machine and read the 64 bytes at $0C00-$0C3F "
        f"(the monitor of a cartridge, or a program that prints them). VICE's are "
        f"{p['lpx'][0]}, {p['lpx'][1]}, {p['lpx'][2]} ... on the 6569 and one less on "
        "the 8565; the bars of the photograph show the same at one pixel.",
        "Where the reads become pixels: column p's eight pixels at X 24 + 8p (in "
        "chapter 24's terms, the window's X), the border's flip-flops in front of "
        "them, the colours each mode takes from the screen, Color RAM and the "
        "registers, and the sprites' pixels from their X. The model reads; a "
        "painter draws (meas37.py does both for ghost.prg).",
    ]
