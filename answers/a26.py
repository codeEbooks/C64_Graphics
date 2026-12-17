"""The Workshop of chapter 26: the questions as printed, and the answers,
computed from ch26/meas26.json and gen26.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch26"))
import gen26 as G               # noqa: E402

CYC = 63
ROW_CYCLES = 8 * CYC            # the beam goes down a row of text in 504 cycles


def num(n):
    return f"{n:,}"


def bad_line(row, yscroll):
    return 48 + yscroll + 8 * row


QUESTIONS = [
    "In 38 columns, how many of column 0's eight pixels does XSCROLL {k} show, and "
    "how many of column 38's?",
    "In bands40.prg's band with XSCROLL {k}, what fills X 24-{x1}, and what becomes "
    "of column 39?",
    "scroller.prg writes row {row}'s XSCROLL in line {line}, cycle {cyc}. Why not in "
    "line {bad}, the row's first line?",
    "What would row {row} look like if its copy were still running when line {bad} "
    "began?",
    "coarse.prg's copy takes {cycles} cycles, and starts only {head} cycles before "
    "row 0 is read. Why does the frame show no cell before its copy?",
    "Which rows does columns.prg tear, and why do only {old} cells show it?",
    "How many cycles does coarse.asm's loop spend on a byte, and unrolled.asm? What "
    "does unrolled.asm pay for its speed?",
    "With which YSCROLL are lines {a} and {b} bad lines? Which lines are bad lines "
    "with YSCROLL 7?",
    "vscroll.prg writes the new row 24 in the frame in which it sets YSCROLL 7. In "
    "which lines is row 24 then, and why does nobody see it written?",
    "In stuck.prg, {wrong} of the town's {cells} cells have the wrong colour. Why "
    "not all of them?",
    "colours.asm copies a row of the screen, then the same row of the Color RAM. "
    "Why not the whole screen first, and then the whole Color RAM?",
    "wrongway.asm copies cell x to cell x + 1 from x = 0 up. How must the loop run, "
    "and where does the new column go?",
]


def questions(m):
    q = list(QUESTIONS)
    sc, co = m["scroller"], m["coarse"]
    on = sc["d016"][0]
    q[0] = q[0].format(k=2)
    q[1] = q[1].format(k=5, x1=24 + 5 - 1)
    q[2] = q[2].format(row=G.SCROLL_ROW, line=on[0], cyc=on[1],
                       bad=bad_line(G.SCROLL_ROW, 3))
    q[3] = q[3].format(row=G.SCROLL_ROW, bad=bad_line(G.SCROLL_ROW, 3))
    q[4] = q[4].format(cycles=num(co["coarse"]["copy_cycles"]),
                       head=num(co["coarse"]["head"]))
    q[5] = q[5].format(old=co["columns"]["old_cells"])
    v = m["vscroll"]
    both = [f for f in v if all(f["bad"])]
    q[7] = q[7].format(a=both[0]["bar"][0][0], b=both[0]["bar"][1][0])
    q[9] = q[9].format(wrong=m["stuck"]["wrong_colour"], cells=m["stuck"]["cells"])
    return q


def torn_rows(m):
    race = m["coarse"]["columns"]["race"]
    return [r for r, x in enumerate(race) if x < 0]


def answers(m):
    b, b40, sc, co = m["bands"], m["bands40"], m["scroller"], m["coarse"]
    k = 2
    assert b[k]["col0"] == k + 1 and b[k]["col38"] == 7 - k and b[k]["col39"] == 0
    k5 = b40[5]
    assert k5["gap"] == 5 and k5["col39"] == 3
    on, off = sc["d016"]
    bad = bad_line(G.SCROLL_ROW, 3)
    assert on[0] == bad - 1 and off[0] == bad + 7
    c = co["coarse"]
    lost = (c["race"][0] - c["race"][-1]) / (len(c["race"]) - 1)
    per_row = ROW_CYCLES + lost
    torn = torn_rows(m)
    col = co["columns"]
    u = co["unrolled"]
    v = m["vscroll"]
    both = [f for f in v if all(f["bad"])][0]
    ys_both = both["yscroll"]
    late = [c_ for _l, c_ in both["bar"]]
    assert (both["bar"][0][0] - 48) % 8 == ys_both
    bad7 = [bad_line(r, 7) for r in range(25)]
    assert bad7[-1] == 247
    st = m["stuck"]
    cl = co["colours"]
    screen_only = u["own_cycles"]
    rw = co["rightway"]
    assert m["in_order"]["rightway"] == 40 and rw["old_cells"] == 0
    return [
        f"{k + 1} and {7 - k}. Column 0 starts at X {24 + k}, X 24 + XSCROLL, and the "
        f"window at X 31: its last {k + 1} pixels show. Column 38 ends at X "
        f"{335 + k} and the window at X 334: its first {7 - k} show. In general k + 1 "
        "and 7 − k: together always eight, one character.",
        "The background: the row starts five pixels late, and nothing is drawn in "
        "front of it. Column 39 shows its first three pixels; the other five are "
        "under the right border, which starts at X 344 whatever XSCROLL says.",
        f"Line {bad} is the row's bad line: the processor stops in its cycle 12 and "
        "goes on in cycle 55, and the row's first pixel is drawn while it waits. "
        "vscroll.prg measures it: a handler whose first instruction is its store "
        f"stores in cycle {late[0]} or {late[1]} when its line is a bad line. The last "
        f"chance is the end of line {bad - 1}, after row {G.SCROLL_ROW - 1}'s last "
        "pixel: its right border.",
        f"The row is read once, in line {bad}, cycles 15-54, while the processor "
        "waits. The cells copied by then would show the new characters, the rest the "
        "old ones, all with XSCROLL 7: where the two meet, one character would show "
        "twice, and the text to its right would stand seven pixels further right "
        "than in the frame before.",
        f"The copy goes down the screen as the beam does, a row at a time. It "
        f"finishes a row about every {per_row:,.0f} cycles, the beam reads one every "
        f"{ROW_CYCLES}: the beam gains some {lost:,.0f} cycles a row, but it starts "
        f"{num(c['head'])} behind. Row 0 is copied {num(c['race'][0])} cycles before "
        f"its read, row 24 still {num(c['race'][-1])}.",
        f"Rows {torn[0]}-{torn[-1]}. The copy finishes a row only with its last "
        f"column, {num(col['copy_cycles'])} cycles after it began, and row r is read "
        f"{num(col['head'])} + 504 r cycles after: before the copy ends for rows "
        f"{torn[0]}-{torn[-1]}, after it from row {torn[-1] + 1}. Most of the cells "
        "it is late for hold a space before and after the copy.",
        "The loop: 16, from LDA abs,X 4, STA abs,X 5, INX 2, CPX 2 and BNE 3, and 17 "
        "when the read crosses a page; written out, 8, LDA abs and STA abs. In "
        f"cycles of instructions, {num(c['own_cycles'])} against "
        f"{num(u['own_cycles'])}; in bytes of code, {num(c['copy_bytes'])} against "
        f"{num(u['copy_bytes'])}.",
        f"YSCROLL {ys_both}: lines {both['bar'][0][0]} and {both['bar'][1][0]} are "
        f"{both['bar'][0][0] - 48} and {both['bar'][1][0] - 48} lines after line 48, "
        f"and a bad line's low three bits are YSCROLL. With 7: lines 55, 63, 71 and "
        f"every eighth line to {bad7[-1]}, the last of the 25.",
        f"Lines {bad7[-1]}-{bad7[-1] + 7}, below the 24-row window, which ends with "
        "line 246. The row comes into the window one line a frame as YSCROLL goes "
        "down, from the frame after.",
        "The colours stay in their cells while the characters move. A cell is right "
        "when the character that has come to it had, in the map, the colour of the "
        "one that was there at the start: the same building, or another of the "
        f"same grey. {num(st['cells'] - st['wrong_colour'])} cells are.",
        f"Row 0 is read {num(cl['head'])} cycles after the copy begins, and the "
        "screen alone "
        f"takes {num(screen_only)} cycles of instructions: row 0's colours would "
        "come too late, and the top rows would show new characters in old colours. "
        "Row by row, each row's two copies stay together ahead of the beam: "
        f"{num(cl['race_min'])} cycles ahead at row {cl['race_row']}.",
        "From the right: X from 38 down to 0, cell x to cell x + 1, so that every "
        "cell is read before it is written. The new column goes into cell 0, which "
        "XSCROLL 0 shows a pixel of: rightway.asm writes it at the end of each row's "
        "copy, so that the beam finds every row whole, "
        f"{num(rw['race_min'])} cycles ahead at row {rw['race_row']}.",
    ]
