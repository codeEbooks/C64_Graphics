"""The Workshop of chapter 5: the questions as printed, and the answers,
computed from ch05/meas05.json and gen05.py. Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch05"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen05 as G               # noqa: E402
import meas as M                # noqa: E402

QUESTIONS = [
    "A program reads $2A in RASTER and 1 in bit 7 of CTRL1, and the two agree with a "
    "second read of CTRL1. Which line is it, and could a 6567R8 show it?",
    "At the change from line 255 to 256, RASTER then CTRL1 gave 511. What does CTRL1 "
    "then RASTER give at that change, and at the end of the frame, and why can raster.prg's "
    "map not show either?",
    "vernier.prg's blocks are 64 cycles. With blocks of 62 cycles on a 6569, what would "
    "the differences show, and how often?",
    "Why did vernier.prg find nothing odd on the 6567R56A, and how long would a block "
    "have to be to measure its line?",
    "With a period of 19,658 cycles on a 6569, how many frames would pass between two "
    "changes of the line the lock program reads?",
    "Which period locks CIA 1's timer to the frame of a Drean C64, whose 6572 draws 312 "
    "lines of 65 cycles?",
    "How many frames does tod.prg count in ten minutes of the clock of day on a 6569?",
    "With RSEL 0, how many lines of the top row of text does the border hide with "
    "YSCROLL 3, and with YSCROLL 0?",
    "A sprite stands at X 330 with CSEL 0. How many of its 24 columns of pixels show?",
    "In covered.prg, sprite 1 at Y 246 touched row 24 only under the bottom border, and "
    "bit 1 of $D01F stayed 0. What would it say with the sprite at Y 242?",
    "A program clears DEN in line 40 and sets it again in line 60, every frame. What "
    "does the screen show, and how many bad lines are there?",
    "box_fit.prg scrolls by 7 and 7. Which values of XSCROLL and YSCROLL would show its "
    "frame whole?",
]


def answers(m):
    r, v, lk, td, w, cv, dn, bx = (m[k] for k in ("raster", "vernier", "lock", "tod", "window",
                                                   "covered", "den", "box"))
    ten = 600 * M.CLOCK_PAL / M.FRAME_PAL
    assert bx["h_rows"] == [3, 4] and bx["v_cols"] == [3, 4]
    # Q12: the line characters use rows and columns 3 and 4 of their cells
    xs_ok = [s for s in range(8) if 24 + s + 3 >= 31 and 24 + 8 * 37 + s + 4 <= 334]
    ys_ok = [s for s in range(8) if 48 + s + 3 >= 55 and 48 + s + 8 * 23 + 4 <= 246]
    return [
        f"1. Line 256 + $2A = 256 + 42 = 298. No: the 6567R8's last line is "
        f"{r['ntsc']['lines'] - 1}.",
        "2. 0 at the change to 256 (the ninth bit still 0, RASTER already 0) and 256 at "
        "the end of the frame (the ninth bit still 1, RASTER already 0). Both are lines "
        "that exist, so the map marks them as seen; only the counters of raster.prg "
        f"tell the cases apart ({r['pal']['up_new']} and {r['pal']['end_new']} on the 6569).",
        "3. Each read would fall a cycle earlier in its line than the one before, so once "
        "every 63 blocks the same line is read twice: a difference of 00 every 63 blocks.",
        "4. Its line is 64 cycles, as long as the block: every read falls at the same "
        "place in its line and the line goes up by one each time. Blocks of 63 or 65 "
        "cycles show a skip or a repeat every 64 blocks.",
        "5. The timer gains two cycles a frame on the beam, so a line every 63 / 2 = 31.5 "
        "frames: 31 and 32 in turn.",
        "6. 312 × 65 = 20,280 cycles.",
        f"7. {ten:,.1f} frames begin in ten minutes: 30,074 or 30,075, depending on where "
        f"the first tick falls. In one minute it counted {td['pal']['frames']:,}.",
        f"8. Four, lines 51 to 54, with YSCROLL 3 (the row is lines 51-58 and the window "
        f"opens at 55). With YSCROLL 0 the row is lines 48-55: seven hidden, only line 55 "
        f"shows.",
        f"9. Five: the window ends at X {w['window_00_pal']['x'][1]}, so X 330 to 334.",
        "10. 1: lines 243 to 246 of row 24 are inside the window, and the sprite would "
        "touch the reverse spaces there.",
        "11. Only the border: DEN is 0 in line $30 (48), so there are no bad lines, and "
        "0 again in line 51, where the window would open, so it stays shut until the "
        "next frame.",
        f"12. XSCROLL {xs_ok[0]} to {xs_ok[-1]} and YSCROLL {ys_ok[0]} to {ys_ok[-1]}: the "
        "line characters use only rows and columns 3 and 4 of their cells, and those must "
        "fall inside X 31-334 and lines 55-246.",
    ]
