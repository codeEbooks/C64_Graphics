"""The Workshop of chapter 3: the questions as printed, and the answers,
computed from ch03/meas03.json and gen03.py. Appendix H prints the answers."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch03"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen03 as G               # noqa: E402
import meas as M                # noqa: E402

QUESTIONS = [
    "Which bytes of lab.prg are the line 2026 SYS2064, and which byte is the first "
    "instruction of the program?",
    "Why is a photograph taken without -warp the same file as one taken with it?",
    "With autostart's random delay and seed 2, lab.prg counted 39 frames where the "
    "book's options count 47. About how much later did RUN come, in cycles and in "
    "seconds?",
    "Photographed at their 200th frame, the PAL C64 counted 47 frames since RUN and the "
    "NTSC C64 18. When did RUN come on each, in seconds after power-on?",
    "Where in a photograph with normal borders, on a PAL machine, is the top-left pixel "
    "of a sprite at X = 100, Y = 80?",
    "The five photographs taken by the clock after four seconds counted 186 to 188 "
    "frames since RUN; at the cycle limit, four seconds of the C64's time, the count is "
    "47. Why so many more?",
    "The monitor stopped lab.prg at cycle 3 of line 250 the first time, and at cycles "
    "between 3 and 9 in the frames after. Why seven cycles?",
    "Add up, from the 6510's tables, the cycles of the 28 instructions the stopwatch "
    "timed, the first time through.",
    "lab_text.asm writes the label with !text. Which bytes does that put in memory for "
    "\"run:\", and why does the colon come out right?",
    "VICE's own colour controls changed 14 of the 16 colours of the photograph. Which "
    "two did they leave alone, and what did they do to the greys?",
    "Why does verify.py compare day0/cover.asm with a .bin file, when every other "
    "source is compared with a .prg?",
    "Which colour prints in the same grey as 6, blue, and how does a reader of the "
    "printed page tell the two apart?",
]


def answers(m=None):
    if m is None:
        m = json.load(open(os.path.join(HERE, "..", "ch03", "meas03.json")))
    fb = m["lab_prg"]["first_bytes"]
    caps = m["captures"]
    mach = {x["machine"]: x for x in m["machines"]}
    pal, ntsc = mach["pal"], mach["ntsc"]
    run_pal = (m["frames"] - pal["counter"]) * pal["cycles"] * pal["lines"] / M.CLOCK_PAL
    run_ntsc = (m["frames"] - ntsc["counter"]) * ntsc["cycles"] * ntsc["lines"] / M.CLOCK_NTSC
    r2 = caps["lab_random2"]["later_frames"]
    wn = m["where"]["where_normal"]
    x, y = 100, 80
    col, row = x + wn["col_minus_X"], y + wn["row_minus_Y"]
    clock = [c["counter"] for c in m["unfixed"]["clock"]]
    seen = m["monitor"]["cycles_seen"]
    greys = [b for b in m["colours"]["bars"] if b["palette"][:2] == b["palette"][2:4] == b["palette"][4:]
             and b["colour"] not in (0, 1)]
    for b in greys:
        v = int(b["palette"][:2], 16)
        assert int(b["vice"][:2], 16) == min(255, round(1.25 * v)), b
    assert M.GREY[6] == M.GREY[9] and (6, 9) in __import__("grey").PAIRS
    assert (min(clock), max(clock)) == (186, 188) and caps["lab"]["counter"] == 47
    sw = m["stopwatch"]
    assert sw["cycles"] == 6 + 3 + 2 * (4 + 4 * 2 + 2 + 4 + 4 + 4 + 2 + 2 + 4 + 4)
    label = "run:"
    return [
        f"1. After the load address, {fb[2]} {fb[3]} is the link to the next line, "
        f"{fb[4]} {fb[5]} the number 2026, {fb[6]} the token of SYS, "
        f"{' '.join(fb[7:11])} the characters 2064 and {fb[11]} the end of the line; "
        f"{fb[12]} {fb[13]} end the program. The first instruction is {fb[17]}, SEI, at "
        "$0810, the 18th byte of the file.",
        "2. The photograph is taken when the emulated C64 has run a number of cycles, "
        "-limitcycles, and the C64's cycles are the same whether the computer runs them "
        "fast or slowly. With no sound emulated, nothing in the lab depends on the "
        "computer's own time.",
        f"3. {r2} frames: {r2 * M.FRAME_PAL:,} cycles, {r2 * M.FRAME_PAL / M.CLOCK_PAL:.2f} s, "
        "to within a frame either way.",
        f"4. PAL: {m['frames'] - pal['counter']} frames of {M.FRAME_PAL:,} cycles at "
        f"{M.CLOCK_PAL:,} a second, {run_pal:.2f} s. NTSC: {m['frames'] - ntsc['counter']} "
        f"frames of {M.FRAME_NTSC:,} cycles at {M.CLOCK_NTSC:,}, {run_ntsc:.2f} s. BASIC "
        "takes the same time to start on both; the NTSC frame is shorter.",
        f"5. Column {x} + {wn['col_minus_X']} = {col}, row {y} + 1 − {M.FIRST_LINE_PAL} = {row}: "
        f"line {y + 1}, the line after Y.",
        f"6. Autostart switches warp on while it loads a program, so the three seconds of "
        f"start-up take a fraction of a second of the computer's time, and the rest of the "
        f"four seconds is spent at the C64's own speed: {min(clock)}-{max(clock)} frames, "
        f"{sum(clock) / len(clock) * M.FRAME_PAL / M.CLOCK_PAL:.2f} s of the C64's time.",
        f"7. The loop that waits, CMP RASTER and BNE, takes 4 + 3 = 7 cycles: the line "
        f"changes somewhere inside one turn, and the program leaves the loop at one of "
        f"seven cycles, {seen[0]} to {seen[-1]}.",
        f"8. INC 6, BNE taken 3; then twice LDA 4, four LSR 8, TAX 2, LDA abs,X 4, "
        f"STA 4, LDA 4, AND 2, TAX 2, LDA abs,X 4, STA 4, which is 38: "
        f"9 + 2 × 38 = {sw['cycles']}.",
        "9. " + " ".join(f"{ord(c):02X}" for c in label) + ": ASCII. As screen codes "
        "$72, $75 and $6E are graphics characters; $3A is the colon in ASCII and in "
        "screen codes alike, like the digits $30-$39 and the space $20.",
        "10. Black and white. Every grey went up by a quarter: "
        + ", ".join(f"{b['palette'][:2]} to {b['vice'][:2]}" for b in greys)
        + "; black, 0, stays 0, and white cannot go above FF.",
        "11. cover.asm is not a program to load: it is the ten bytes printed on the "
        "front cover, assembled with -f plain, which writes no load address.",
        f"12. 9, brown: both print as grey ${M.GREY[6]:02X}. Brown, the higher number of the pair, "
        "carries the diagonal hatch, and the legend under an index photograph shows it.",
    ]
