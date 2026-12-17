"""The Workshop of chapter 27: the questions as printed, and the answers,
computed from ch27/meas27.json and gen27.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch27"))
import gen27 as G               # noqa: E402
import fig27 as FG              # noqa: E402

CYC = 63


def num(n):
    return f"{n:,}"


def phase(m, step, prog="budget9"):
    """the first time the monitor saw a step of the calendar"""
    return next(p for p in m["phases"][prog] if p["step"] == step)


def busiest(m, run="world8"):
    return max(h.get("irq", 0) + h.get("irqtop", 0) for h in m["handlers"][run])


QUESTIONS = [
    "The map is {cols} x {rows} tiles of two cells by two. How many bytes would the "
    "same map take as screen codes and colours, a byte a cell, and how many does it "
    "take as tiles?",
    "fetch ORs `half`, 0 or 16, into the tile's number and reads its tables with "
    "the result. Why 16, with only {n} tiles?",
    "What does $D018 hold for SCREEN and for SCREEN_B? Why could the second screen "
    "not be at $1000 in bank 0?",
    "The copies into the screen behind run from line {line}, through the vertical "
    "blank and on into the next frame. Why need they not keep ahead of the beam?",
    "The Color RAM's top half is copied from line {top}. What is the earliest line "
    "in which it could start, and by when must its row 0 be done?",
    "Why is the bottom half not copied in line {top} with the top half?",
    "In fixed.prg the Color RAM is never written after the start. Which tiles may the "
    "map then put in row {r}?",
    "How many bytes of code does unrolling the six copies cost, and what does "
    "loop.prg lose for saving them?",
    "Balloon 1 is at the world's X {wx}. Which X register and which ninth bit does it "
    "get with the camera at {cam1}, and at {cam2}?",
    "The busiest frame of world.prg spends {cycles} cycles in its two handlers. How "
    "many raster lines' worth does it leave to a game?",
    "In early.prg's frame with the screens swapped early, by how many pixels does "
    "the map jump, and why do the balloons not jump with it?",
    "A map scrolling to the right instead: what changes in the calendar, and which "
    "copy must now run from the right?",
]


def questions(m):
    q = list(QUESTIONS)
    q[0] = q[0].format(cols=G.MAP_COLUMNS, rows=G.MAP_ROWS)
    q[1] = q[1].format(n=len(G.TILES))
    q[3] = q[3].format(line=phase(m, "btoa1")["from"][0])
    q[4] = q[4].format(top=G.TOP_LINE)
    q[5] = q[5].format(top=G.TOP_LINE)
    q[6] = q[6].format(r=20)
    q[8] = q[8].format(wx=G.BALLOON_X[1], cam1=235, cam2=0)
    q[9] = q[9].format(cycles=num(busiest(m)))
    return q


def balloon(wx, cam):
    d = (wx + G.EDGE - cam) % 1024
    if d < G.RIGHT:
        return d % 256, d >> 8
    return G.PARK & 0xFF, 1


def answers(m):
    cells = 2 * G.MAP_COLUMNS * 2 * G.MAP_ROWS
    tiles = G.MAP_COLUMNS * G.MAP_ROWS
    a = [
        f"As cells it is {2 * G.MAP_COLUMNS} columns of {2 * G.MAP_ROWS}: {num(cells)} "
        f"codes and {num(cells)} colours, {num(2 * cells)} bytes. As tiles it is "
        f"{num(tiles)} bytes, one a tile, plus the 128 bytes of `tiletop`, `tilebot` "
        f"and `tilecol`, which say what each tile is made of: {num(tiles + 4 * 32)} bytes, "
        f"{2 * cells / (tiles + 4 * 32):.1f} times fewer.",
        "With tile numbers below 16, OR 16 is the same as adding 16, and ORA half takes "
        "three cycles where CLC and ADC take five. Each table, and each half of "
        "`tilecol`, has 32 entries: the left cells of tiles 0-15, then the right "
        "cells. Up to 16 tiles fit; with 13 the last three entries of each half are "
        "never read.",
        f"${G.MEMPTR_A:02X} and ${G.MEMPTR_B:02X}: the screen's address over $400 in the "
        "high four bits ($0400 is 1, $3800 is 14) and the set's over $800 in bits 1-3 "
        "($3000 is 6). In bank 0 the VIC-II sees the character ROM at $1000-$1FFF "
        "(chapter 6): a screen there would show the ROM's bytes as codes, whatever the "
        "processor stored in the RAM under it.",
        "The beam reads the screen that $D018 names, and the copies write the other "
        "one. Nothing written there is seen until the swap, several frames later. Only "
        "the screen in front must not change while it is shown, and nothing writes "
        f"it: the monitor saw {m['front_stores']} stores to it in nine frames.",
        "Row 11 is read in its bad line, 51 + 8 × 11 = 139, in cycles 15-54: the copy "
        "may begin in line 139 after cycle 54. Row 0 is read again in line 51 of the "
        "next frame, which shows the new screen; the copy writes row 0 in line "
        f"{m['race']['world8'][0]['first'][0]} and is done with it "
        f"{num(m['race']['world8'][0]['ahead'])} cycles before that read.",
        "Rows 12-23 are read in lines 147-235 of the same frame, which still shows the "
        "old screen. Copied from line 140, their new colours would be under the old "
        "codes for the rest of the frame: the colours of the next column in every cell "
        "below the middle.",
        f"Row 20's fourth colour is {G.ROW_COLOURS[20]}, green, for every cell, and "
        "the other three are the shared ones, black, brown and grey. Any tile may go "
        "there, but whatever it draws with its own colour comes out green: the water's "
        f"surface and the fire in row 20 are green in Figure 27.{FG.NUMBER['fixed1']}. A map "
        "designed for it puts in each row only tiles drawn in that row's colour.",
        "", "", "", "", ""]
    w, lp = m["code_bytes"]["world"], m["code_bytes"]["loop"]
    extra = sum(w.values()) - sum(lp.values())
    lost = [n for n, v in m["shown"].items() if n.startswith("loop") and
            v.get("wrong_colours")]
    a[7] = (f"Written out, the six copies take {num(sum(w.values()))} bytes, against "
            f"{num(sum(lp.values()))} as loops: {num(extra)} bytes more. loop.prg's "
            f"top half of the Color RAM takes {num(phase(m, 'coltop', 'loop11')['cycles'])} "
            f"cycles and ends in line {phase(m, 'coltop', 'loop11')['to_line']}, past "
            f"line {G.FRAME_LINE}: the frame's interrupt is missed, a frame shows the "
            f"same picture twice and, in it, {m['shown'][lost[0]]['wrong_colours']} "
            "cells have the next column's colour.")
    wx = G.BALLOON_X[1]
    x1, b1 = balloon(wx, 235)
    x2, b2 = balloon(wx, 0)
    a[8] = (f"X = {wx} + 31 − camera. At {235}: {wx + 31 - 235}, which is ${x1:02X} in "
            f"$D002 and bit 1 of $D010 at {b1}. At 0: {wx + 31}, behind the right border "
            f"(the routine's limit is {G.RIGHT}): it parks the balloon at X ${G.PARK:03X}, "
            f"${x2:02X} and the ninth bit at 1, which a PAL VIC-II never shows.")
    b = busiest(m)
    left = m["frame_cycles"] - b
    a[9] = (f"A frame leaves the processor {num(m['frame_cycles'])} cycles with the "
            f"screen and three balloons on. {num(b)} go to the handlers, "
            f"{num(left)} remain: {left // CYC} lines of 63 cycles.")
    em = m["early_map"]
    a[10] = (f"{em[0][0]} pixels instead of 1, then {-em[1][0]} back. The map is shown "
             "from the new screen with XSCROLL 0, a column further on than XSCROLL 7 "
             "would show it; the balloons are placed by the camera, which moved one "
             f"pixel: they sit {m['shown']['early1']['camera'] - m['shown']['early1']['balloon_camera'][1]} "
             "pixels to the right of their towers for one frame.")
    a[11] = ("XSCROLL counts up, the copies move cell x into cell x + 1 and the new "
             "column goes into column 0. Between the two screens the order does not "
             "matter, since each cell is read from one screen and written to the "
             "other. The Color RAM is copied in place, so its copy must run from the "
             "right, cell 38 into 39 first, as chapter 26's rightway.asm does.")
    return a


def torn(m):
    return [n for n, v in m["shown"].items() if v.get("wrong_colours")]
