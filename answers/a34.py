"""The Workshop of chapter 34: the questions as printed, and the answers,
computed from ch34/meas34.json and gen34.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch34"))
import fliconv as F             # noqa: E402
import gen34 as G               # noqa: E402
import mcconv as MC             # noqa: E402

CYC, LINES = 63, 312
FRAME = CYC * LINES


def num(n):
    return f"{n:,}"


def kernel_line():
    """the cycles of a kernel line the processor runs: LDA #, the pad, STA,
    LDA #, STA; the rest the chip takes"""
    stolen = 54 - G.CYCLE
    return CYC - stolen, stolen


QUESTIONS = [
    "The kernel stores $D018 in cycle {m} and $D011 in cycle {w}. Why must the "
    "screen be chosen first, and why could the $D018 store not come after the other?",
    "In lines.prg, line 51 shows every character right and every line from 52 on "
    "loses three. What makes line 51 different?",
    "The three lost characters show colour 15 for pairs 01 and 10 and colour {bus} for "
    "pair 11. Where does each come from, and what would pair 11 show if a NOP followed "
    "each STA $D011?",
    "Each line of a cell has its own screen byte but not its own Color RAM nybble. "
    "Why not, and what would it take to give it one?",
    "fliconv.py gives lines 196-199 of every cell of row 24 one screen byte. Why, "
    "and which of the eight screens do those lines show?",
    "mcconv.py chose {kbg} as the Koala's background. With black, as the FLI has, "
    "would the Koala do better or worse?",
    "The cover took {covered} pixels of the moon. Where could the moon stand to lose "
    "none, and does the cover change anything the kernel does?",
    "Of the kernel's {kernel} cycles the chip takes {stolen}. Count the cycles the "
    "processor runs in one kernel line, and say what its NOPs are for.",
    "When an FLI picture is shown, which bytes of bank 1 are left over, and what "
    "would a sprite need from them?",
    "early.prg stores $D011 in cycle 13. Why does every line of its picture show "
    "the first line of row 0?",
    "unstable.prg's kernel starts in cycle {e0} or in cycle {e1}. Why does line 52 "
    "lose more characters in some frames, and why does no later line?",
    "In hires FLI the three columns cannot be hidden by the bitmap. What could hide "
    "them, and what would it cost the kernel?",
]


def questions(m):
    q = list(QUESTIONS)
    q[0] = q[0].format(m=G.CYCLE - G.GAP, w=G.CYCLE)
    q[2] = q[2].format(bus=m["bus"])
    q[5] = q[5].format(kbg=MC.NAMES[m["conversions"]["koala"]["background"]])
    q[6] = q[6].format(covered=num(m["conversions"]["fli"]["covered"]))
    q[7] = q[7].format(kernel=num(m["price"]["kernel"]), stolen=num(m["price"]["stolen"]))
    entries = sorted({int(k.split()[0]) for k in m["trace"]["pairs"]})
    q[10] = q[10].format(e0=entries[0], e1=entries[-1])
    return q


def answers(m):
    own, stolen = kernel_line()
    kb, kk = m["conversions"]["koala_black"], m["conversions"]["koala"]
    fli = m["conversions"]["fli"]
    pairs = {tuple(int(x) for x in k.split()): v for k, v in m["trace"]["pairs"].items()}
    (e0, w0), (e1, w1) = sorted(pairs)
    late = w1 - w0
    un = m["bugs"]["unstable129"]
    lost = next(k for k in un if k not in ("0 0", "0 3", "rc_reset", "vc_last"))
    old, ff = (int(x) for x in lost.split())
    nop = 0xEA & 15
    free_screen = 0x400 - 1000
    free_end = G.IDLE - G.BACK
    out = [
        f"The chip reads the screen from cycle 15 on, and in these lines from cycle "
        f"{G.CYCLE + 4}, three cycles after it asks for the bus: the pointer must be in "
        "$D018 before then. The $D011 store is the one that makes the line bad: from "
        f"the next cycle the processor stands still until cycle 55, so a $D018 store "
        "after it would come too late for this line's reads, and right for none.",
        "Line 51 is a bad line the usual way: the frame's interrupt left YSCROLL 3 "
        "in $D011 and screen 0 in $D018, so the condition holds from the start of the "
        "line. The chip asks for the bus in cycle 12 and reads in cycles 15-54, with "
        "the bus its own from the first read. In line 52 the condition begins only "
        f"with the store in cycle {G.CYCLE}: the chip asks then, and its first three "
        "reads come before it has the bus.",
        "The screen byte is $FF, so both nybbles are 15: pairs 01 and 10 show light "
        "grey. The Color RAM nybble is the low nybble of the byte the processor reads "
        "in those cycles, the opcode after the store: LDA #, $A9, so "
        f"{m['bus']}, brown. After a NOP, $EA, pair 11 would show {nop}, "
        f"{MC.NAMES[nop]}.",
        "$D018 moves the screen; nothing moves Color RAM, which is always at $D800, "
        "and the chip reads the same 1,000 nybbles whatever screen it reads. To give a "
        "line its own, the processor would have to write the 40 nybbles of the row "
        f"between two lines, and in a kernel line it runs {own} cycles, the most of "
        "them taken by its own two stores.",
        f"Bad lines can only happen up to line 247, which is line {F.LAST_BAD} of the "
        "picture, line 4 of row 24. Lines 248-250 cannot be bad lines: the chip draws "
        "them with what it read in line 247. That is screen "
        f"{(247 - G.TOP) & 7}, so lines {F.LAST_BAD}-199 share its byte, and the "
        "converter chooses one pair for all four.",
        f"Worse: with black, {kb['over']} cells have more colours than they can show "
        f"and {num(kb['changed'])} pixels change, against {kk['over']} and "
        f"{num(kk['changed'])} with {MC.NAMES[kk['background']]}. mcconv.py tries "
        "all sixteen and keeps the one that leaves the fewest cells over the limit. "
        "The sky's cells have few colours, black among them, and fit either way; the "
        "planet's cells are where colours run out, and a colour they all use is worth "
        "more there as the background.",
        "Anywhere from column 3 on, 24 pixels or more from the window's left edge: "
        "the converter then covers only black. The cover changes only the "
        "bitmap and the screen bytes of columns 0-2; the kernel is the same, and the "
        "three columns still lose their colours, which the bitmap's pair 00 hides.",
        f"{own}: LDA # 2, the pad 11 (JMP * + 3, four NOPs), STA $D018 4, LDA # 2, "
        f"STA $D011 4; the chip takes the other {stolen}, from the cycle after the "
        "store to cycle 54. The pad holds the next store back to its cycle: the "
        "processor is free again in cycle 55 and the next line's $D018 store must "
        f"wait for cycle {G.CYCLE - G.GAP}. Any instructions of the same 11 cycles "
        "could stand there instead, the same in every line.",
        f"The {free_screen} bytes after each screen, $3E8-$3FF of it, {8 * free_screen} "
        f"in all, and the {free_end} bytes from ${G.BACK + 1:04X} to "
        f"${G.IDLE - 1:04X}; $7FFF must stay 0. A sprite needs its pointer at $3F8 + "
        "n of every one of the eight screens, since each line reads another, and its "
        "63 bytes in a block of 64 the chip can see: two fit after the background, "
        "at $7F80 and $7FC0.",
        "The store is made in cycle 13 and holds from cycle 14, the cycle in which "
        "the chip sets RC = 0 if the condition holds: it does, in every line. VCBASE takes VC only "
        "in cycle 58 of a line whose RC is 7, and RC never gets past 1: VC stays at "
        "0, and every line draws bitmap line 0 of row 0's cells, with the colours of "
        "its own screen.",
        f"A bad line stops the processor wherever it is, and it still has as many "
        f"instructions to run after it; so the {late} cycles of a late start are "
        f"still there in line 52, and its store lands in cycle {w1}: {old} "
        f"characters are not read at all and {ff} more read as $FF. Then the "
        "processor stands still from the cycle after that store to cycle 54, and "
        "starts again at the same instruction in cycle 55 in every frame: from line "
        f"53 on each store lands in cycle {G.CYCLE}.",
        "Something in front of them: three sprites side by side, black, in front of "
        "the bitmap and stretched in Y, moved down the picture by a multiplexer "
        "(chapter 29). Each sprite takes the processor's cycles in every line it is "
        "drawn in (chapter 21), at the end of the line, where the kernel's pad is: "
        "the kernel would have to be placed again around them.",
    ]
    return out
