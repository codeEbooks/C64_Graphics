"""The Workshop of chapter 4: the questions as printed, and the answers,
computed from ch04/meas04.json and gen04.py. Appendix H prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch04"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen04 as G               # noqa: E402
import meas as M                # noqa: E402

QUESTIONS = [
    "Which two POKEs put the letter B, screen code 2, in the bottom-right cell of the "
    "screen, in red?",
    "On a C64 with the second KERNAL, a POKEd character took the colour 6, blue. What "
    "would the reader have seen of it without the POKE to 53281?",
    "hello.prg is 38 bytes long. How many of them are the load address, the BASIC line, "
    "the padding and the program itself?",
    "Why is the line number 2026 stored as the two bytes EA 07?",
    "One POKE statement took 7,114 cycles at best. How many lines of the beam is that, "
    "and how many such POKEs fit in a PAL frame?",
    "In which column and row of a photograph with debug borders does a write to $D020 "
    "in cycle 12 of line 150 first show?",
    "Which X and Y put a sprite's top-left pixel on the top-left pixel of the window?",
    "sprite.asm copies the shape with X going down from 62. Which byte of the shape is "
    "written first, and to which address?",
    "Why can bar.asm begin its bar in only nine places on line 150, and why cycles 11 to 19?",
    "With interrupts on, the bar never began in the same place two frames running. Why "
    "must at least one interrupt fall in every frame?",
    "Which lines of a PAL frame does a loop that reads only $D012 mistake for others, "
    "and would a bar at lines 60 to 70 have a twin?",
    "bar_top.asm waits with BIT CTRL1 and BMI. What would it draw with BPL in place of "
    "BMI?",
]


def answers(m):
    hl, pk, sp, b, bi = m["hello"], m["pokes"], m["sprite"], m["bar"], m["bar_irq"]
    prg = hl["prg"]
    code = len(hl["code"])
    line = hl["stub_len"] - 2
    assert 2 + line + hl["padding"] + code == len(prg) == 38
    best = pk["black"]["min"]
    assert best == 7114
    gap = bi["irq_gap"]
    on = [c for l, c, n in bi["on"] if c <= 19]
    places = [p[0][1] for p in b["places"]]
    assert on == places == list(range(11, 20))
    shape = G.shape_bytes()
    return [
        f"1. POKE {1024 + 999},2 and POKE {55296 + 999},2: the cell is the 1,000th, "
        f"number 999, in the screen at 1024 and in Color RAM at 55296; red is 2 as well.",
        "2. Nothing: the second KERNAL fills Color RAM with the background's colour when it "
        "clears the screen, 6 after power-on, and the letter is blue on a blue background.",
        f"3. 2 bytes of load address, {line} of the line 2026 SYS2064 (link, line number, "
        f"token, four digits, the zero that ends it, and the two zeros that end the "
        f"program), {hl['padding']} of padding to $0810, and {code} of program: "
        "four LDA and STA pairs of 5 bytes, and RTS.",
        f"4. 2026 = 7 × 256 + 234: $07EA. The 6510 keeps the low byte first: $EA, then $07.",
        f"5. {best:,} / 63 = {best / 63:.1f} lines; {M.FRAME_PAL:,} / {best:,} = "
        f"{M.FRAME_PAL / best:.2f}, so two in a frame, and part of a third. pokes.bas "
        f"made {pk['per_frame']:.2f} a frame with its GOTO and the interrupts.",
        "6. Column 8 × 12 + 1 = 97, row 150: in a photograph with debug borders, row r is "
        "line r.",
        f"7. X = {M.WINDOW_X}, Y = {M.WINDOW_LINE - 1}: the window begins at sprite X "
        f"{M.WINDOW_X} and on line {M.WINDOW_LINE}, and a sprite's top row is on line Y + 1.",
        f"8. Byte 62, the last of the bottom row, {shape[62]}, to $037E, "
        f"{G.SPRITE_BLOCK * 64 + 62}.",
        "9. The loop reads $D012 once every 9 cycles, in the fourth cycle of LDA, so the "
        "first read that sees line 150 falls in one of its cycles 1 to 9. CMP, BNE not "
        "taken, LDA # and the STA's own four cycles put the write 10 cycles after the read.",
        f"10. The KERNAL's interrupt came every {gap['min']:,} to {gap['max']:,} cycles, and a "
        f"frame is {M.FRAME_PAL:,}: there is never a whole frame between two of them. The "
        f"monitor counted {bi['interrupts_during']:,} between the first and the last of "
        f"{bi['frames']:,} bars.",
        "11. Lines 256 to 311 read as 0 to 55 in $D012. Lines 56 to 255 come once a frame: "
        "a bar at 60 to 70 has no twin.",
        f"12. Only the twin: it would wait for line {G.TWICE_TOP} + 256 = "
        f"{G.TWICE_TOP + 256} and draw the bar from there to line {G.TWICE_BOTTOM + 256}.",
    ]
