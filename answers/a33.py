"""The Workshop of chapter 33: the questions as printed, and the answers,
computed from ch33/meas33.json and gen33.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch33"))
import gen33 as G               # noqa: E402

CYC, LINES = 63, 312
FRAME = CYC * LINES


def num(n):
    return f"{n:,}"


def small(n):
    return ["None", "One", "Two", "Three", "Four", "Five", "Six"][n] if n < 7 else str(n)


def pct(n):
    return f"{100 * n / FRAME:.1f}%"


def cost(m, name, *keys):
    return sum(m["costs"][name][k] for k in keys)


def late_row(m, i):
    """(first line, VC, the screen row and column VC points at) of the i-th
    row late.prg shows"""
    ln, vc = m["rows"]["late128"][i]
    return ln, vc, vc // 40, vc % 40


QUESTIONS = [
    "fld.prg's loop stored each line's YSCROLL in cycles {lo} to {hi} of the line. "
    "Why do a few stores land after cycle 55, and why does it not matter?",
    "In line L the programs write the YSCROLL of line L + 2. Say what would happen "
    "if a line that starts no row wrote its own YSCROLL, or line L + 1's.",
    "bounce.prg puts n empty lines above the logo and {maxn} - n under it. Where would "
    "row 4 start if the gap under the logo were left out, with n = {n}?",
    "edge.prg stores in cycle 63 of line L and late.prg in cycle 1 of line L + 1. "
    "Which cycle of line L + 1 sees the difference, and what does the chip do in it?",
    "late.prg's first row, in line {line}, shows screen row {row}. Count the lines in "
    "display state before it and say where its VC came from.",
    "In late.prg the row in line {line} starts at VC {vc}. Why does it show text from "
    "the middle of a screen row, and what happens past VC 1,000?",
    "techtech.asm moves the logo 0-31 pixels with four character sets. How would it "
    "move it 0-63, and what would that cost in memory?",
    "techtech.asm stores $D018 in cycle {c18} and $D016 in cycle {c16}, also in a bad "
    "line. Why can neither come later in a bad line?",
    "dycp.asm gives each letter a column of five characters and heights 0-{top}. What "
    "is the largest height with four characters, and what does a sixth cost?",
    "dycp.asm took {cyc} cycles to move 40 letters. How much a letter, and what in "
    "the routine could be done once instead of every frame?",
    "plasma.asm took {cyc} cycles for {cells} cells. Count the cycles of a cell in "
    "the inner loop, and say where the rest goes.",
    "From the table of costs, which of the effects could share one frame, and which "
    "could not?",
]


def questions(m):
    q = list(QUESTIONS)
    ld = m["landing"]["fld128"]
    q[0] = q[0].format(lo=ld["min"], hi=ld["max"])
    q[2] = q[2].format(maxn=G.MAXN, n=G.bounce_n(144))
    ln, vc, row, _c = late_row(m, 0)
    q[4] = q[4].format(line=ln, row=row)
    k = next(i for i, (ln, vc) in enumerate(m["rows"]["late128"]) if vc % 40)
    ln, vc, _r, _c = late_row(m, k)
    q[5] = q[5].format(line=ln, vc=num(vc))
    tt = m["techtech"]["techtech128"]
    q[7] = q[7].format(c18=tt["d018"][0], c16=tt["d016"][0])
    q[8] = q[8].format(top=max(G.DY_WAVE))
    q[9] = q[9].format(cyc=num(m["costs"]["dycp128"]["dycp"]))
    q[10] = q[10].format(cyc=num(m["costs"]["plasma128"]["plasma"]),
                         cells=G.PL_ROWS * 40)
    return q


def answers(m):
    ld = m["landing"]
    f = ld["fld128"]
    late = m["rows"]["late128"]
    ln0, vc0, row0, _c0 = late_row(m, 0)
    k = next(i for i, (ln, vc) in enumerate(late) if vc % 40)
    lnk, vck, rowk, colk = late_row(m, k)
    n144 = G.bounce_n(144)
    b = m["bounce"]["bounce144"]
    tt = m["techtech"]["techtech128"]
    dy = m["costs"]["dycp128"]["dycp"]
    pl = m["costs"]["plasma128"]["plasma"]
    cells = G.PL_ROWS * 40
    c = {"fld": cost(m, "fld", "irq"),
         "bounce": cost(m, "bounce128", "irq", "prep"),
         "techtech": cost(m, "techtech128", "irq", "tech"),
         "dycp": dy, "plasma": pl}
    out = [
        f"The loop waits for $D012 to change, then loads and stores: {f['min']} cycles "
        "after the line's start at the soonest. The lines that start a row are bad "
        "lines: from cycle 12 the processor stops, and a store that was not done by "
        f"then waits until cycle 55, and lands in cycles {min(x for x in f['cycles'] if x > 50)}"
        f"-{f['max']}. Each store is still in the line it is meant for, and that is "
        "all the rule asks: what it changes is the comparison at the start of the next "
        "line.",
        "Its own: the comparison holds again for the rest of the line, from the store "
        "on: the chip goes to display state in the middle of an empty line, and if "
        "it is before cycle 14, the line becomes a bad line, a row starts there and "
        "the processor stops for 40 cycles. Line L + 1's: the comparison holds as "
        "line L + 1 begins, and a row starts in line L + 1 instead of later; the gap "
        "ends there.",
        f"The logo's four rows would take lines {b['logo']}-{b['logo'] + 31}, and row 4 "
        f"would start right under them, in line {b['logo'] + 32}, {G.MAXN - n144} lines "
        f"higher than {b['text'][0]}; and it would move with the logo, from line "
        f"{G.TOP + 32} to line {G.TOP + 32 + G.MAXN}, every frame.",
        "The first, the one in which the chip compares line L + 1 with YSCROLL. A "
        "store in cycle 63 of line L is in place for it; a store in cycle 1 of line "
        "L + 1 is not. The comparison holds, for that one cycle: the chip goes to "
        "display state. It is not a bad line, since by cycle 14 the store has made "
        "the comparison false; but the whole line is drawn in display state, and VC "
        "counts 40 more.",
        f"{small(ln0 - 49)}: lines {', '.join(str(x) for x in range(49, ln0))}. Line 49 "
        "begins with the YSCROLL stored for line 47, 1, its own: the store made for "
        "line 48, which changes it, lands in cycle 1 of line 49, one cycle after the "
        "comparison; and so on. Each of those lines is in display state with RC at 7, "
        "and VC goes up 40; in cycle 58 RC = 7, so VCBASE = VC. When the row starts "
        f"in line {ln0}, VC = VCBASE = {vc0}: screen row {row0}.",
        f"Every empty line before it added 40 to VC, and VC has ten bits: it counts "
        f"from 0 to 1,023 and starts again. {num(vck)} is row {rowk}, column {colk}: "
        f"the row shows the screen from there, 40 codes on. VC 1,000 to 1,023 read "
        "$07E8-$07FF, the bytes after the screen (the sprites' pointers are the last "
        "eight), shown as characters.",
        "Eight sets of 2,048 bytes fill a 16 KB bank, with no room for the screen. "
        "But $D018 picks the screen too: a second screen, at $0C00, whose rows of "
        "the logo hold the codes four columns on, gives with the four sets eight "
        "places of eight pixels, 0-63, still in one store a line. It costs 1,000 "
        "bytes, and every other row must be the same on both screens.",
        "In a bad line BA goes low in cycle 12 and the processor stops at its first "
        "read after that: STX, in cycles 9-12, writes in the last cycle it has before "
        "cycle 55, and a store after cycle 55 is too late, since the chip takes the "
        "line's set and XSCROLL in cycle 15 (chapter 28's model). $D018 goes first, "
        "in cycle 8, because the two stores cannot both be in cycle 12.",
        f"Four characters are 32 lines: an eight-line letter can start at 0-24. A "
        f"sixth character gives 48 lines and 0-40, and 240 codes for the 40 columns: "
        f"with the {len(G.ORDER)} letters of the text rows, {240 + len(G.ORDER)}, more "
        "than a set holds. The text rows would need a set of their own, switched in a "
        "split, or the strip fewer columns.",
        f"{num(dy)} cycles, {round(dy / 40)} a letter. The strip's address, the "
        "letter's address and the step of the wave are the same every frame for a "
        "column: tables of the 40 addresses instead of the two pointers each time, "
        "or the whole routine unrolled with the addresses in its instructions, and "
        "clearing only the bytes the new letter does not cover.",
        f"LDA xbuf,X 4, ADC # 2, TAY 2, LDA shade,Y 4, STA screen,X 5, DEX 2, BPL 3: "
        f"22 cycles, {num(22 * cells)} for {cells} cells. The rest, "
        f"{num(pl - 22 * cells)}, is the sums of the 40 columns and the 12 rows, two "
        "sines each, the 12 stores of the ADC, the branches not taken, and the bad "
        "lines it runs through, which stop the processor for 40 cycles or more each.",
        "A PAL frame is " + num(FRAME) + " cycles. FLD by waiting for $D012 holds the "
        f"processor {pct(c['fld'])} of it, the bouncing logo {pct(c['bounce'])}, the "
        f"tech-tech {pct(c['techtech'])}, the DYCP {pct(c['dycp'])} and the plasma "
        f"{pct(c['plasma'])}. The tech-tech and the DYCP fit together, "
        f"{pct(c['techtech'] + c['dycp'])}, and so do the bouncing logo and the DYCP, "
        f"{pct(c['bounce'] + c['dycp'])}, if the DYCP's work is put where the FLD "
        f"does not wait; the plasma and the DYCP do not, {pct(c['plasma'] + c['dycp'])}, "
        "nor the plasma with any FLD that waits for $D012.",
    ]
    return out
