"""The Workshop of chapter 12: the questions as printed, and the answers,
computed from ch12/meas12.json and gen12.py. Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch11"))
sys.path.insert(0, os.path.join(HERE, "..", "ch12"))
import gen12 as G               # noqa: E402

FRAME = 19656                   # cycles in a PAL frame
BYTE, SCREEN, COLRAM, BACK = 0b10110100, 0xE3, 9, 6      # question 1
POINT = (100, 50)                                        # question 2
CELL = (2, 5, 3)                # question 7: high nybble, low nybble, Color RAM
NEW = 7
NAME = G.COLOUR_NAMES

QUESTIONS = [
    f"A byte of the bitmap is %{BYTE:08b}, its cell's screen byte ${SCREEN:02X}, its "
    f"Color RAM {COLRAM} and $D021 {BACK}. Which colours do its four wide pixels show?",
    f"Which byte of a bitmap at $2000 holds the wide pixel {POINT}, and which of its "
    "bits?",
    "Why can Color RAM give pair 11 all sixteen colours in the multicolour bitmap, when "
    "in multicolour text it gave only eight?",
    "X is one byte, 0-159. Why does mcplot still need the table xhi?",
    "Why do EOR, AND and EOR set a pair, where chapter 11's plot needed only an ORA?",
    "How long does mcplot take, and how many wide pixels of the sine curve could a "
    "frame hold?",
    f"A cell on a {NAME[0]} background has {NAME[CELL[0]]} in the screen's high "
    f"nybble, {NAME[CELL[1]]} in the low one and {NAME[CELL[2]]} in Color RAM. What "
    f"does mcpen do with a {NAME[NEW]} pixel there, and what does the cell show after it?",
    "In slots.prg, how many times did a cell get a fourth colour of its own, and why do "
    "fewer cells show the damage?",
    "Which of its nine colours could the landscape take as its background, and why "
    "black?",
    "How many colours of its own does a cell of the sky's blue and cyan dither need, "
    "and one of the black and blue dither?",
    "In panel.prg, why do the stores of line 205 spread over seven cycles, and why can "
    "none of the states between them be seen?",
    "In broken.prg, which wide pixels go wrong, how many, and why light blue?",
]


def answers(m):
    pairs = [(BYTE >> s) & 3 for s in (6, 4, 2, 0)]
    src = {0: BACK, 1: SCREEN >> 4, 2: SCREEN & 15, 3: COLRAM}
    x, y = POINT
    addr = G.BITMAP + 320 * (y >> 3) + 8 * (x >> 2) + (y & 7)
    pair = x & 3
    mask = 0xC0 >> (2 * pair)
    pr, wd, sl, la, pn, br = (m[k] for k in ("pairs", "wide", "slots", "landscape", "panel",
                                             "broken"))
    big = [x_ for x_ in range(160) if 8 * (x_ >> 2) > 255]
    mo, mw = wd["mcplot_own"], wd["mcplot"]
    per = wd["curve_per_pixel"]
    bgs = la["backgrounds"]
    fit = [int(k) for k, v in bgs.items() if v["over"] == 0]
    worst = max(v["over"] for v in bgs.values())
    turned = sl["turned"]
    tc = pn["last_store_cycles"]
    fc = pn["first_store_cycles"]
    assert fit == [0, 3] and len(tc) == 7
    out = [
        "From the left the pairs are " + ", ".join(f"{p:02b}" for p in pairs) + ": "
        + ", ".join(f"{src[p]} {NAME[src[p]]}" for p in pairs)
        + ". 00 is $D021, 01 the screen's high nybble, 10 its low one, 11 Color RAM.",
        f"Row of cells {y >> 3}, column {x >> 2}, line {y & 7}: $2000 + 320 × {y >> 3} + "
        f"8 × {x >> 2} + {y & 7} = ${addr:04X}. The pair is {x} AND 3 = {pair} from the "
        f"left, bits {7 - 2 * pair}-{6 - 2 * pair}: mask ${mask:02X}.",
        "In multicolour text bit 3 of Color RAM says whether the cell is multicolour, and "
        "only bits 2-0 are left for the colour. In the bitmap every cell is multicolour, "
        "and all four bits are the colour: pairs.prg shows "
        f"{pr['colour_ram_shown']} different ones in its upper blocks.",
        f"Because 8 × (X / 4) needs nine bits: from X = {big[0]}, 8 × {big[0] >> 2} = "
        f"{8 * (big[0] >> 2)}, up to 8 × 39 = 312 for X = 159. xhi is 0 for X 0-{big[0] - 1} "
        f"and 1 for X {big[0]}-159.",
        "An ORA can only set bits. A pair that holds 01 and must become 10 needs a bit "
        "cleared as well: byte EOR pen gives the bits that differ, AND the mask keeps "
        "those of this pair, and the second EOR flips them, so the pair becomes the "
        "pen's and the other six bits stay.",
        f"{mo['min']}-{mo['max']} cycles of its own, with the JSR and the RTS; "
        f"{mw['min']}-{mw['max']} on the screen, {mw['mean']:.1f} on average. With the "
        f"loop around it the curve took {per:.1f} cycles a wide pixel: about "
        f"{int(FRAME // per)} a frame.",
        f"{NAME[NEW].capitalize()} is in none of the four places, and neither nybble "
        f"is free, so mcpen writes {NEW} into Color RAM and plots pair 11. Every "
        f"{NAME[CELL[2]]} pixel of the cell is pair 11 too, and turns {NAME[NEW]}: the "
        f"cell shows {NAME[CELL[0]]}, {NAME[CELL[1]]}, {NAME[NEW]} and the background.",
        f"{sl['taken_over']} times, in {sl['clash_cells']} cells. Only "
        f"{sl['cells_differ']} of them still show it, {sl['differ']} wide pixels: "
        + ", ".join(f"{n} {NAME[int(k.split('>')[0])]} turned {NAME[int(k.split('>')[1])]}"
                    for k, n in turned.items())
        + ". In the others a later disc painted over every pixel that had changed.",
        f"Black and cyan: with either, no cell needs a fourth colour of its own. With "
        f"any other one, from {min(v['over'] for v in bgs.values() if v['over'])} to "
        f"{worst} cells would. Black leaves {bgs['0']['three']} cells at three colours "
        f"against cyan's {bgs['3']['three']}, and every outline and every dither with "
        "black costs the cells nothing.",
        "Two, blue and cyan; one, blue, since black is the background and costs "
        "nothing.",
        f"The wait loop, CMP $D012 and BNE, takes seven cycles a turn, and line 205 can "
        f"begin anywhere in it: the last store landed at cycles {tc[0]}-{tc[-1]}, the "
        f"first at {fc[0]}-{fc[-1]}, over {pn['frames']} frames. Row 19 is empty in all "
        "four states: zero bits in the bitmap, and, in the text modes, screen code 32, "
        "whose glyph is cell 32 of the bitmap while $D018 still says $2000, black sky, "
        "and the ROM's space after.",
        f"Every pixel of pair 11: {br['pixels_wrong']:,} of 32,000, in {br['cells_11']} "
        "cells, all those with a colour of their own. Color RAM held "
        f"{br['colour_ram_held'][0]}, light blue, in every cell: the cursor's colour, "
        "which VICE's KERNAL, the third, writes when it clears the screen (chapter 4).",
    ]
    return [f"{k}. {a}" for k, a in enumerate(out, start=1)]


if __name__ == "__main__":
    import json
    for a in answers(json.load(open(os.path.join(HERE, "..", "ch12", "meas12.json")))):
        print(a)
