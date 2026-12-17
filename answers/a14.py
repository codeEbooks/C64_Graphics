"""The Workshop of chapter 14: the questions as printed, and the answers,
computed from ch14/meas14.json and gen14.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch14"))
import gen14 as G               # noqa: E402
import meas14 as M14            # noqa: E402

NAME = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow", "orange",
        "brown", "light red", "dark grey", "grey", "light green", "light blue", "light grey"]
PIXEL = (8, 13)                 # question 1: row 8, column 13
PLACE = (330, 240)              # question 7


def words(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


QUESTIONS = [
    f"A sprite's pixel at row {PIXEL[0]}, column {PIXEL[1]}, both counted from 0: which "
    "of its 63 bytes holds it, and which bit?",
    f"The balloon is block {G.BALLOON} of bank 0. At which address are its bytes, and "
    "what does a pointer hold to show the wheel's first frame, at $3200?",
    "A program clears the screen with four loops of 256 stores from $0400. What happens "
    "to the sprites, and where do they take their shapes from?",
    "blocks.prg moves its eight pointers on in the lower border. What would a frame "
    "show if it moved them while the chip was drawing the wheels?",
    "In the grey of Figure 14.2 the last wheel almost vanishes. Why, and which colours "
    "would you give a sprite that crosses a blue background?",
    "blocks.prg writes 7 to $D028 and reads back $F7. Why?",
    f"A solid sprite at X {PLACE[0]}, Y {PLACE[1]}: how many of its 504 pixels show?",
    "For which X and Y does a sprite show whole, and for which does it show at all?",
    "A game on a PAL machine hides the sprites it is not using at Y 0. What does that "
    "cost, compared with turning them off in $D015?",
    "On an NTSC machine the eight sprites at Y 0 cost one pass a frame, not two. Why?",
    "In sixteen.prg the bottom row's registers are written in lines 92-96. Why not "
    "before line 92, and why could the bottom row not start at Y 80?",
    "In broken.prg the balloon jumps when the program's X passes 255. Where does it go, "
    "and at which X of the program is it out of sight altogether?",
]


def answers(m):
    vw, bl, wn, pk, sx, br = (m[k] for k in ("viewer", "blocks", "window", "parked",
                                            "sixteen", "broken"))
    r, c = PIXEL
    byte = 3 * r + c // 8
    bit = 7 - c % 8
    lv = bl["level_of"]
    blue = lv[6]
    good = [n for n in range(16) if abs(lv[n] - blue) >= 3]
    shown = M14.visible(*PLACE)
    took = dict(zip(pk["heights"], pk["took"]))
    b2 = br["broken2"]
    return [
        f"Byte {byte}: a row is three bytes, so row {r} starts at byte {3 * r}, and column "
        f"{c} is in the row's byte {c // 8}, bit {bit}: the leftmost pixel of a byte is "
        "bit 7.",
        f"At {G.BALLOON} × 64 = {64 * G.BALLOON}, ${64 * G.BALLOON:04X}. $3200 is "
        f"{0x3200} = {0x3200 // 64} × 64: the pointer holds {0x3200 // 64}.",
        "Four times 256 stores reach $07FF: the last 24 write spaces into $07E8-$07FF, "
        "and $07F8-$07FF are the pointers. Every pointer becomes 32, a space's code, and "
        "every sprite takes its shape from block 32, $0800-$083F: the start of the "
        "BASIC program, the stub that runs the machine code. Clear 1,000 cells, not "
        "1,024, as cls does.",
        "A frame drawn while the pointers changed would show some wheels in the old frame "
        "and some in the new, and a wheel whose pointer changed while the chip was "
        "drawing it would be cut in two: its rows read from two blocks. In the lower "
        f"border, from line {bl['step_at'][1]} to line {bl['stepped_at'][1]}, no wheel is "
        "being drawn.",
        f"Its colour, 9 brown, is {bl['levels'][-1]} level from black on the 6569 "
        "(chapter 7); 2 red, the one before it, is "
        f"{bl['levels'][-2]}. Blue is level {blue}: for three levels or more pick "
        f"{words(NAME[n] for n in good)}.",
        "A colour register keeps four bits, the colour's number. The other four are "
        "not there, and read as 1: $F0 + 7.",
        f"{shown}: columns {PLACE[0]}-343, {344 - PLACE[0]} of them, on lines "
        f"{PLACE[1] + 1}-250, {250 - PLACE[1]} of them.",
        f"Whole for X {wn['x_whole'][0]}-{wn['x_whole'][1]} and Y "
        f"{wn['y_whole'][0]}-{wn['y_whole'][1]}; at all for X {wn['x_partly'][0]}-"
        f"{wn['x_partly'][1]} and Y {wn['y_partly'][0]}-{wn['y_partly'][1]}. A "
        "sprite's columns are X to X + 23 and its lines Y + 1 to Y + 21; the window is "
        "X 24-343 and lines 51-250.",
        f"The chip still fetches them, and at Y 0 twice a frame: the eight took "
        f"{took[0]} cycles a frame, against {took[100]} at Y 100 and none when off. "
        "Raster lines 256-311 have the low eight bits 0-55, so a Y from 0 to 55 matches "
        "twice. Turn unused sprites off; parking costs.",
        "Lines 256-262 match Y 0-6 again, and the chip starts a pass in line 256. The "
        "pass lasts 21 lines, into line 13 of the next frame, so when line 0 matches, "
        "the sprites' DMA is still on and no second pass starts.",
        f"The top row's last line is {sx['last_line_a']}: before line 92 the chip is "
        "still drawing it, and a new pointer or colour would show in it. Line 80 has "
        "gone by when the program writes the Y, in lines 92-"
        f"{sx['end_lines'][0]}, and in the lower border the top row's Y comes back: a "
        "bottom row at Y 80 would never be drawn.",
        f"To the left edge: from 256 on the chip has X − 256, so at the program's "
        f"{b2['x']} the balloon is at {b2['chip']}. It is wholly hidden only at 256, chip "
        "X 0, where its 24 columns are all left of the window.",
    ]
