"""The Workshop of chapter 35: the questions as printed, and the answers,
computed from ch35/meas35.json and gen35.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch35"))
import gen35 as G               # noqa: E402
import mcconv as MC             # noqa: E402
import meas as M                # noqa: E402

CYC, LINES = 63, 312
FRAME = CYC * LINES


def num(n):
    return f"{n:,}"


def sprite_free():
    """the processor's cycles in a line with all eight sprites on, as the model
    of chapter 29 has them: sprite 7's data ends in cycle 10, and BA falls for
    sprite 0 three cycles before its pointer, in cycle 55"""
    import meas35
    first = meas35.FETCH[7][1] + 2           # pointer, then two cycles of data
    last = meas35.FETCH[0][1] - 3 - 1        # BA falls three cycles before
    return first, last


def swap_cost():
    """eight pointers stored one by one: LDA # and STA for each, against one
    STA $D018 after one LDA #"""
    return 8 * (2 + 4), 2 + 4


QUESTIONS = [
    "overlay.asm leaves SPPRIO at 0. What would the letters look like over the "
    "planet with its eight bits set?",
    "{one_wide} pixels of overlay.prg's photograph are one pixel wide, and not one of "
    "the planet's. Why can the bitmap not draw them?",
    "rows.prg swaps the screen in cycle {swap} of line {line}. By the model's rules, "
    "which cycles of that line would do as well, and why no others?",
    "Why does rows.asm swap the screen instead of storing the eight pointers? Count "
    "the cycles of both.",
    "The interrupt in line {y2} waits for line {wait}, but the sprites' Y is stored "
    "in line {moved}. Why the line after?",
    "The four screens of rows.asm hold the same 1,000 bytes. What would the photograph "
    "show if screen 2's were another picture's?",
    "early.prg's photograph differs from rows.prg's in {px} pixels, all in lines "
    "{lines}. What do those lines show, and why only them?",
    "interlace.asm's two pictures share Color RAM. Which pairs of a cell can differ "
    "between them, and which cannot?",
    "mixed.asm stores $D016 in line {hl}, cycle {hc}, yet line {hl} is drawn in "
    "multicolour and line {first} is the first in hires. Why not line {hl} itself?",
    "mixed.asm's text takes its letters from $1000, where the program's code is. Why "
    "does the screen show letters and not the code?",
    "dither.asm's middle panel has {steps} steps from nine colours. How many would a "
    "4 x 4 pattern give, and what does a monochrome monitor show of them?",
    "Which band of flicker.prg flickers least and which most, and why?",
]


def questions(m):
    q = list(QUESTIONS)
    sw = m["rows"]["rows"]["swaps"][0]
    q[1] = q[1].format(one_wide=num(m["overlay"]["one_wide"]))
    q[2] = q[2].format(swap=sw[1], line=sw[0])
    q[4] = q[4].format(y2=G.YS[2], wait=G.YS[2] + 1, moved=m["rows"]["rows"]["moves"][2])
    el = m["rows"]["early_lines"]
    q[6] = q[6].format(px=num(m["rows"]["early_pixels"]),
                       lines=", ".join(str(x) for x in el[:-1]) + f" and {el[-1]}")
    st = [s for s in m["mixed"]["stores"] if s[2] == "$D016"][0]
    q[8] = q[8].format(hl=st[0], hc=st[1], first=m["mixed"]["first_hires"])
    q[10] = q[10].format(steps=G.STEPS)
    return q


def answers(m):
    eight, one = swap_cost()
    spr = m["cost"]["sprite_line"]
    free = sprite_free()
    assert free[1] - free[0] + 1 == CYC - spr
    w = m["rows"]["window"]
    assert w[0] <= free[0] and free[1] <= w[1]
    bad2 = [ln for ln in range(G.YS[2] + 1, G.YS[3] + 1)
            if ln & 7 == G.CTRL_BITMAP & 7]
    rows2 = [(ln - G.TOP) // 8 for ln in bad2]
    bad_text = ", ".join(str(x) for x in bad2[:-1]) + f" and {bad2[-1]}"
    hst = [s for s in m["mixed"]["stores"] if s[2] == "$D016"][0]
    assert m["mixed"]["first_hires"] == hst[0] + 1
    reads = m["rows"]["reads"]
    fl = m["interlace"]["flicker"]
    lo = min(range(len(fl["flicker"])), key=lambda k: fl["flicker"][k])
    hi = max(range(len(fl["flicker"])), key=lambda k: fl["flicker"][k])
    pa, pb = fl["pairs"][lo], fl["pairs"][hi]
    out = [
        "Behind the window's foreground: in multicolour bitmap that is the pixels of "
        "pairs 10 and 11, the screen's low nybble and Color RAM. The letters would show "
        "only over pairs 00 and 01, the background and the screen's high nybble, and "
        "break up wherever the planet used the other two.",
        "A multicolour pixel is two pixels wide: the chip reads the bitmap's bits in "
        "pairs. Two neighbours of the same pair are always one colour, so no pixel of "
        "the bitmap can differ from both of its neighbours. A hires sprite's bits are "
        "one each.",
        f"Any from {w[0]} to {w[1]}. Sprite 7 reads its pointer in cycle {reads['7']}, "
        f"the last of sprites 3-7 (cycles {reads['3']}-{reads['7'] + 1}), for the old "
        f"row's last line: it must still find the old screen. Sprite 0 reads in cycle "
        f"{reads['0']} for the new row's first line: it must find the new one.",
        f"One LDA # and one STA $D018: {one} cycles, anywhere in the {w[1] - w[0] + 1} "
        f"from cycle {w[0]} to {w[1]}. Eight LDA # and STA: {eight}, and with eight "
        f"sprites on the processor has only {CYC} − {spr} = {CYC - spr} cycles of the "
        f"line, from {free[0]} to {free[1]}: the stores would not fit. The swap's price "
        "is memory: four screens instead of one, 3 KB more.",
        f"Line {G.YS[2] + 1} is a bad line with eight sprites on: the chip leaves the "
        f"processor one cycle of it, cycle {free[0]}, between the sprites and the "
        f"screen's bytes. The loop's LDA $D012 reads the raster before the halt, in "
        f"line {G.YS[2]}, and after it, in line {G.YS[2] + 2}. A loop that waited for "
        f"{G.YS[2] + 1} exactly would wait for ever; this one takes {G.YS[2] + 1} or "
        "later.",
        f"Screen 2 is in $D018 from its swap in line {G.YS[2]} to the next in line "
        f"{G.YS[3]}. The bad lines in between, {bad_text}, read their colours from it: "
        f"character rows {rows2[0]} to {rows2[-1]}, lines {bad2[0]}-{bad2[-1] + 7}, "
        "would show the other picture's colours over this picture's bitmap. The "
        "rest of the screen would not change.",
        "The last line of rows 0-2. The swap came a line early, before the sprites "
        "read their pointers for that line: each read the next row's shape at the old "
        "row's place, bytes 60-62, the next row's last line. Every other line reads "
        "its pointers after the right swap.",
        "Pairs 00, 01 and 10 come from the background and the two nybbles of the "
        "screen, and the two pictures have screens of their own: those can differ. "
        "Pair 11 comes from Color RAM, the one copy both pictures use: it must be the "
        "same colour in both, cell by cell, or the program must rewrite 1,000 nybbles "
        "every frame.",
        "By this chapter's rules a line is drawn in the mode the registers hold in "
        "cycle 15, and no store may fall in cycles 16 to 56, while its pixels are "
        f"drawn. Cycle {hst[1]} comes after the last of them, in the right border: "
        f"line {hst[0]} stays multicolour, the planet's last, and the new mode starts "
        f"with line {m['mixed']['first_hires']}'s first pixel.",
        "In banks 0 and 2 the chip sees the character ROM at $1000-$1FFF of the bank, "
        "not the RAM; the processor sees RAM there. $D018 = $14 points the chip at "
        "$1000 of bank 0: the ROM's letters.",
        f"Sixteen steps between two colours: 8 × 16 + 1 = {8 * 16 + 1}. A monochrome "
        "monitor shows each as a pattern of two greys whose mean rises step by step; "
        "from far enough, a finer ramp.",
        f"Least: band {lo + 1}, {pa[0]} and {pa[1]}, whose greys differ by "
        f"{fl['flicker'][lo]}. Most: band {hi + 1}, {pb[0]} and {pb[1]}, "
        f"{fl['flicker'][hi]}. The brightness jumps by that much 25 times a second "
        "each way, and that jump is what the eye sees.",
    ]
    return out
