"""The Workshop of chapter 20: the questions as printed, and the answers,
computed from ch20/meas20.json and gen20.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch20"))
import gen20 as G               # noqa: E402
import meas as M                # noqa: E402

STORE = 4 + 4                    # LDA abs,X and STA abs: one more value and its store


def r(a):
    """a range of numbers as printed"""
    return f"{a[0]}-{a[-1]}" if a[0] != a[-1] else f"{a[0]}"


def cy(a):
    """'cycle 60' or 'cycles 59-61'"""
    return ("cycles " if a[0] != a[-1] else "cycle ") + r(a)


QUESTIONS = [
    "split.prg changes $D011 and $D018 at the cut and never touches $D021 or Color "
    "RAM, yet the text below has its own background and its own letters' colour. How?",
    "split.prg's stores land on cycle {a} of line {l} and cycle {b} of line {l1}. "
    "Why may the second not come much later, and why not earlier than cycle {c}?",
    "dirty.prg's line {l} is white to pixel {w} of the window, light grey to {g}, "
    "dark grey after. Which store makes each change, and why is the middle part "
    "light grey?",
    "gap.prg's line {l} is one colour, whatever cycle its stores land on. Which four "
    "colours had to agree, and what did the picture give up for it?",
    "midrow.prg stores $D018 on line {l}. Which lines of row {r} show which set, and "
    "which screen's codes, and why do the register's two halves act at different "
    "times?",
    "sets.prg puts screen 2 at $2C00 and the bold set at $3000. Why not the bold "
    "set at $1000?",
    "dirty.prg's cut lands on cycles {a} of line {l}, a different one in each frame. "
    "Where do the three places come from, and how many pixels do they make?",
    "short.prg's bars start on {s} places, long.prg's on {n}. How far would a cut in "
    "the middle of a line tremble with each main program, and how far in the border?",
    "panel.prg's last store lands on cycles {a} of line {l}. What would a fourth "
    "store, loaded and stored the same way, do?",
    "Why could the panel's light grey letters not share the play area's mode?",
    "cross.prg's handler is panel.prg's, yet its stores land {a} cycles later, and "
    "$D026 misses line {l}. Account for both.",
    "badcut.prg's handler starts on cycle {a} of line {l} and stores on cycle {b} of "
    "line {l1}: {c} cycles for {w} cycles of work. Where are the other {s}, and what "
    "fixes it?",
]


def questions(m):
    sp, di, se, ba, pa, cr = (m[k] for k in ("split", "dirty", "sets", "bars", "panel", "cross"))
    s = sp["split"]
    cut = G.CUT
    runs = di["photo"]["runs"]
    q = list(QUESTIONS)
    q[1] = q[1].format(a=r(s["d011"][str(cut)]), l=cut, b=r(s["d018"][str(cut + 1)]),
                       l1=cut + 1, c=G.BORDER_CYCLE)
    q[2] = q[2].format(l=cut, w=runs[0][1], g=runs[1][1])
    q[3] = q[3].format(l=cut)
    q[4] = q[4].format(l=G.MIDROW_CUT, r=G.SETS_ROW)
    q[6] = q[6].format(a=r(di["d011"]), l=cut)
    q[7] = q[7].format(s=ba["short"]["places"], n=ba["long"]["places"])
    q[8] = q[8].format(a=r(pa["pal"]["d021"][str(G.PANEL_CUT + 1)]), l=G.PANEL_CUT + 1)
    q[10] = q[10].format(a=r(cr["late"]), l=G.CROSS_CUT + 1)
    late = se["badcut_late"]
    q[11] = q[11].format(a=late["irq"][1], l=late["irq"][0], b=late["store"][1],
                         l1=late["store"][0], c=late["cycles"], w=late["work"],
                         s=late["stopped"])
    return q


def answers(m):
    sp, di, ga, se, ba, pa, cr = (m[k] for k in ("split", "dirty", "gap", "sets", "bars",
                                                 "panel", "cross"))
    s = sp["split"]
    cut = G.CUT
    ph = di["photo"]
    runs = ph["runs"]
    late = se["badcut_late"]
    p = pa["pal"]
    last = p["d021"][str(G.PANEL_CUT + 1)]
    fourth = [c + STORE for c in last]
    c2 = cr["cross"]
    room = 63 - G.BORDER_CYCLE + G.BA_CYCLE
    slip = c2["d025_by_start"][-1]
    assert slip[1] == G.CROSS_CUT + 2 and slip[3] == 1 and len(c2["d025_by_start"]) == 2
    return [
        "A hires bitmap takes both its colours from the screen and never reads $D021 or "
        "Color RAM. split.prg sets $D021 once, to the text's background, and Color "
        "RAM's rows 18-24 to the letters' colour: the picture above ignores both, the "
        "text below uses both, and only the mode and the set have to change.",
        f"Line {cut + 1} is row 18's bad line: from about cycle {G.BA_CYCLE} the chip "
        "stops the processor and reads the row's codes, and a store after that waits "
        "for the end of the reading and lands in the middle of the line. Before cycle "
        f"{G.BORDER_CYCLE} of line {cut} the beam is still in the window: the window's "
        f"last pixel is {8 * G.BORDER_CYCLE - 1} of the line, and a store to $D011 "
        "changes the mode six pixels after its cycle's first.",
        f"The store to $D011 on cycle {ph['d011']} turns the mode to text from pixel "
        f"8 × {ph['d011']} + 6 of the line, {ph['mode_x']} of the window: from there the "
        "bits already read for the bitmap are drawn as text, and a 1 in text takes the "
        f"colour of Color RAM, {G.TEXT_INK}, not the screen's ink. From cell "
        f"{ph['fetch_cell']}, pixel {8 * ph['fetch_cell']}, the bits are read at the text "
        "address, row 7 of character $10 in the set $D018 still names, $2000: line 7 of "
        "the picture, empty there. Every bit is 0, and 0 is $D021. The store to $D018 "
        f"reaches cell {ph['set_cell']} on, where row 7 of the ROM's character is empty "
        "too: it changes nothing that shows.",
        "The paper of row 17's cells (a 0 of the bitmap), the ink (a 1: there is none on "
        f"the line), Color RAM's row 17 (a 1 drawn as text) and $D021 (a 0 drawn as "
        f"text): all {G.TEXT_BACK}. The picture gave up its last row of cells, eight "
        "lines; a picture whose last line is empty and whose last row's paper is the "
        "text's background would give up one line.",
        f"Lines {G.row_line(G.SETS_ROW)}-{G.MIDROW_CUT} show screen 1's row 12 in the "
        f"bold set, lines {G.MIDROW_CUT + 1}-{G.row_line(G.SETS_ROW + 1) - 1} screen 1's "
        "row 12 in the ROM's set, and from line "
        f"{G.row_line(G.SETS_ROW + 1)}, row 13's bad line, screen 2. The set is read on "
        "every line, as each cell's eight bits are fetched; the screen's codes only on "
        "the row's bad line, and kept for its eight lines.",
        "In banks 0 and 2 the VIC-II sees the character ROM at $1000-$1FFF of the bank, "
        "not the RAM there (chapter 6): a set written to $1000 would never be seen. "
        "$3000-$37FF and $2C00-$2FFF are RAM the chip sees, above the program.",
        f"The handler starts on cycles {r(di['first'])}, wherever the interrupt finds "
        "the main program's JMP, three cycles long: three places, a cycle apart, the "
        f"same {di['first_store']} cycles of handler after each. A cycle is eight "
        f"pixels: the dirty line's step moves over {di['tremble_px']}.",
        f"{ba['short']['px']} pixels with JMP, {ba['long']['px']} with the longer "
        "instructions: the interrupt waits for the instruction in progress. In the "
        f"border just as far, and none of it shows: the border has {room} cycles "
        f"before the bad line, from cycle {G.BORDER_CYCLE} to the next line's "
        f"{G.BA_CYCLE}, and long.prg's spread is {len(ba['long']['start'])}.",
        f"It would need cycles {r(fourth)} of line {G.PANEL_CUT + 1}, after the bad "
        f"line has stopped the processor (cycle {G.BA_CYCLE}): it would wait for the end "
        f"of the chip's reading, as badcut.prg's store waits {late['stopped']} cycles, "
        "and change its register in the middle of the panel's first line.",
        "In multicolour text a cell whose Color RAM is 8-15 is drawn in pairs, and a "
        "hires cell has only colours 0-7 (chapter 10's Where it breaks). Light grey is "
        "15. The panel needs MCM off.",
        f"Four sprites on the cut line: the chip reads their data at the end of each "
        f"line, in the right border, and stops the processor for it; those are the "
        f"{r(cr['late'])} cycles. The stores land on {cy(c2['d021'][str(G.CROSS_CUT + 1)])} "
        f"and {r(c2['d025'][str(G.CROSS_CUT + 1)])} of line {G.CROSS_CUT + 1}; $D026's "
        f"would come {STORE} cycles after $D025's, "
        "after the bad line has stopped the processor: it waits, and lands on "
        f"{cy(c2['d026'][str(G.CROSS_CUT + 2)])} of line {G.CROSS_CUT + 2}. In the one "
        f"frame whose handler started on cycle {slip[0]}, $D025's store met the bad line "
        f"too, and landed on cycle {slip[2]} of line {slip[1]}.",
        f"Line {late['irq'][0]} is row 12's bad line: the chip stopped the processor "
        f"for {late['stopped']} cycles while it read the row's codes, from screen 1, "
        "before the store. Put the interrupt on the line before and wait for the "
        f"border, as sets.prg does: its store lands on "
        f"{cy(se['sets']['store'][str(G.SETS_CUT)])} of line {G.SETS_CUT}.",
    ]
