"""The Workshop of chapter 11: the questions as printed, and the answers,
computed from ch11/meas11.json and gen11.py. Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch11"))
import gen11 as G               # noqa: E402

FRAME = 19656                   # cycles in a PAL frame
POINT = (100, 50)               # question 1
SCREEN_BYTE = 0xE6              # question 4
NAME = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow", "orange",
        "brown", "light red", "dark grey", "grey", "light green", "light blue", "light grey"]

QUESTIONS = [
    f"Which byte of a bitmap at $2000 holds the pixel {POINT}, and which bit of it?",
    "In bank 2, with $D018 = $18, where are the screen and the bitmap, and is the "
    "character ROM's image in the way?",
    f"A cell's screen byte is ${SCREEN_BYTE:02X}. Which colours does it show, and "
    "where?",
    "In clash.prg, how many of the black line's pixels kept their colour, and why did "
    "the red line keep all of its own?",
    "How long does plot take, and how many pixels of the sine curve could a frame "
    "hold?",
    "Why did the line to (160, 0) cost fewer cycles a pixel than the one to (0, 0)?",
    "The midpoint loop drew the circle of radius 44 in 32 steps, eight points a step. "
    "Why does the photograph have fewer than 256 pixels?",
    "The filled box is 125 pixels wide. How many bytes does one of its spans write, "
    "and what would plot have cost?",
    "How much faster is clear than clear1, and what does it pay for it?",
    "Why does swap.prg switch the bank on line 251 and not as soon as a picture is "
    "drawn?",
    "How long does btext take for a character, and how long would a full screen of "
    "text take?",
    "In broken.prg, where does the pixel (160, 50) land, and why there?",
]


def byte_of(x, y, base=G.BITMAP):
    return base + 320 * (y >> 3) + 8 * (x >> 3) + (y & 7)


def answers(m):
    x, y = POINT
    addr = byte_of(x, y)
    bit = 7 - (x & 7)
    pl, cl, sh, li, sw, tx, br = (m[k] for k in ("plot", "clash", "shapes", "lines", "swap",
                                                 "text", "broken"))
    black = cl["lines"][0]
    assert cl["lines"][2]["colours"] == {str(G.CLASH_LINES[2][4]): black["pixels"]}
    per_plot = pl["cycles"] / pl["plots"]
    steps = G.midpoint(G.CIRC[2])
    pts = len(G.circle_pixels(*G.CIRC))
    assert len(steps) == m["shapes"]["midpoint_steps"]["circ"] and pts == sh["shapes"]["circ"]["pixels"]
    diag = steps[-1][0] == steps[-1][1]
    x0, x1 = G.FBOX[0], G.FBOX[2]
    cells = (x1 >> 3) - (x0 >> 3) + 1
    span = sh["span"]
    c1, c2 = m["clear"]["clear1"], m["clear"]["clear"]
    lines = sw["swap_lines"]
    cyc = [p["swap_cycle"] for p in sw["pictures"]]
    draw = [p["draw"] for p in sw["pictures"]]
    own = tx["own_per_char"]
    mean_char = sum(own) / len(own)
    bx, by = br["example"]["x"], br["example"]["y"]
    wrong = G.BITMAP + 40 * by + (bx >> 3) - G.BITMAP
    cell, line = wrong >> 3, wrong & 7
    lands = (8 * (cell % 40) + (bx & 7), 8 * (cell // 40) + line)
    assert list(lands) == br["example"]["lands"]
    ink, paper = SCREEN_BYTE >> 4, SCREEN_BYTE & 15
    fan = {tuple(l["to"]): l for l in li["lines"]}
    up, corner = fan[(160, 0)], fan[(0, 0)]
    cx, cy = G.CENTRE
    out = [
        f"Row of cells {y >> 3}, column {x >> 3}, line {y & 7} of the cell: $2000 + "
        f"320 × {y >> 3} + 8 × {x >> 3} + {y & 7} = ${addr:04X}. The bit is "
        f"{x & 7} from the left, bit {bit}: ${1 << bit:02X}.",
        "Bank 2 is $8000-$BFFF, $DD00's bits 1-0 at %01: the screen at $8000 + $0400 = "
        "$8400, the bitmap at $8000 + $2000 = $A000. The ROM's image lies at "
        "$9000-$9FFF, under neither of them.",
        f"Ink {ink}, {NAME[ink]}, where the cell's bits are 1, and paper {paper}, "
        f"{NAME[paper]}, where they are 0.",
        f"{black['colours'][str(G.CLASH_LINES[0][4])]} of {black['pixels']}: "
        f"{black['colours'][str(G.CLASH_LINES[1][4])]} turned cyan and "
        f"{black['colours'][str(G.CLASH_LINES[2][4])]} red, in {black['cells_lost']} of "
        f"its {black['cells']} cells. The red line was drawn last, so every cell it "
        "touched took its ink, and nothing came after it.",
        f"{pl['plot_own']['min']}-{pl['plot_own']['max']} cycles of its own, with the "
        f"JSR and the RTS; {pl['plot']['min']}-{pl['plot']['max']} on the screen, "
        f"{pl['plot']['mean']:.1f} on average, with the bad lines. With the loop around "
        f"it the curve took {per_plot:.1f} cycles a pixel: about "
        f"{int(FRAME // per_plot)} pixels a frame.",
        f"It is a vertical line: Y is the longer axis and dx is 0, so the error never "
        "goes below 0 and X never moves. Each pixel is one step of Y and one "
        f"subtraction: {up['per_pixel']:.1f} cycles against {corner['per_pixel']:.1f} "
        "for the line to (0, 0), where X steps every pixel with a 16-bit count and Y "
        f"every {cx / cy:.1f} pixels.",
        f"{pts} pixels: some are drawn twice. At v = 0 the eight points are four "
        "pixels, (cx ± u, cy) and (cx, cy ± u), each drawn twice"
        + ("; at the last step u = v, and the swapped points are the first four again."
           if diag else ".") + f" 256 − {pts} = {256 - pts}.",
        f"Pixels {x0}-{x1} cross {cells} cells: {cells} bytes, the two ends with "
        f"their masks and {cells - 2} whole ones. {span['min']}-{span['max']} cycles a span, "
        f"against {x1 - x0 + 1} plots at {pl['plot_own']['min']} or more: "
        f"{(x1 - x0 + 1) * pl['plot_own']['min']:,} cycles.",
        f"{c1:,} cycles against {c2:,}: {c1 / c2:.2f} times. It pays in memory: "
        f"{m['clear']['clear_bytes']} bytes of code against {m['clear']['clear1_bytes']}, "
        "32 stores where clear1 has one.",
        f"Line {lines[0]} is in the lower border, after the window's last line: the "
        "whole picture has been shown, and the next one starts whole. A switch in "
        "mid-window would show the top of one picture and the bottom of the other. All "
        f"{len(cyc)} swaps landed on line {lines[0]}, cycles {min(cyc)}-{max(cyc)}; "
        f"a picture took {min(draw):,}-{max(draw):,} cycles to draw, so each was "
        f"shown for {sw['frames_between_swaps'][0]:.0f} frames.",
        f"About {mean_char:.0f} cycles of its own: eight bytes copied, the ROM in and out, "
        f"and the next cell. 1,000 characters: {1000 * mean_char:,.0f} cycles, "
        f"{1000 * mean_char / FRAME:.0f} frames.",
        f"At ({lands[0]}, {lands[1]}). broken's plot takes byte $2000 + 40 × {by} + "
        f"{bx >> 3} = ${G.BITMAP + wrong:04X}: byte {wrong} of the bitmap, which is in "
        f"cell {cell}, row {cell // 40} and column {cell % 40}, line {line}.",
    ]
    return [f"{k}. {a}" for k, a in enumerate(out, start=1)]


if __name__ == "__main__":
    import json
    for a in answers(json.load(open(os.path.join(HERE, "..", "ch11", "meas11.json")))):
        print(a)
