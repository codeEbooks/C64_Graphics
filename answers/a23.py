"""The Workshop of chapter 23: the questions as printed, and the answers,
computed from ch23/meas23.json and from the constants of ch23/gen23.py.
Appendix H prints the answers."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch23"))
import gen23 as G

NAMES = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow",
         "orange", "brown", "light red", "dark grey", "grey", "light green",
         "light blue", "light grey"]

QUESTIONS = [
    "How many cycles must one turn of a loop take, to change a colour once a "
    "line on a 6569? On a 6567R8?",
    "In which cycles of a PAL line can a write change the border without the "
    "change showing in a television's picture?",
    "bars_mid.prg writes the border in cycle 28. At which x of the normal "
    "photograph does each line change colour?",
    "bars_bad.prg has 148 lines in its table and counts 126. Which colour fills "
    "the top border, and why there?",
    "moving.prg steps its sine by 2 every frame. By how much has it moved 25 "
    "frames later, and how does the chapter know that no frame was missed?",
    "On a bad line, how many cycles does the processor get, and which?",
    "In naive.prg the first write falls in cycle 4 of line 51. Why does the "
    "second fall in cycle 47 of line 52?",
    "Which lines of the window does naive.prg never write, and what have they "
    "in common?",
    "Why are the stripes of inline.prg 32 pixels wide, and how many fit in the "
    "normal photograph?",
    "Band B of inline.prg runs a loop of 64 cycles. How far does the pattern "
    "move from one line to the next, and which way?",
    "sky.asm writes BG2 in cycle 20 of the last line of every row. Why does the "
    "change never show?",
    "bars.prg, counted for PAL, runs on a 6567R8 and on a 6567R56A. How far does "
    "a colour boundary move from one line to the next on each?",
]


def answers(m=None):
    if m is None:
        m = json.load(open(os.path.join(HERE, "..", "ch23", "meas23.json")))
    bad = m["bars_bad"]
    nv = m["naive"]
    mv = m["moving"]
    inl = m["inline"]
    k = m["k"]["0xd020"]
    x_mid = 8 * m["cycles"]["bars_mid"]["0xd020"][0] + k - 104
    skipped = nv["skipped"]
    return [
        f"1. {G.PAL.cyc} cycles on the 6569; {G.NTSC.cyc} on the 6567R8.",
        "2. Cycles 61 to 63, and 1 to 12 of the next line: a write in cycle c shows "
        f"from x = 8c + {k} of the debug photograph, and a television's picture "
        "starts at x = 104 and ends at 487.",
        f"3. At x = {x_mid}: 8 × 28 + {k} − 104.",
        f"4. {bad['stuck']} {NAMES[bad['stuck']]}: the loop stops after line "
        f"{bad['count']} of the table, in the added bar, and the last colour it wrote "
        "stays in the border until the next frame's first write, on line 41.",
        f"5. {mv['step']} steps. The two photographs are fitted separately: one "
        f"shows step {mv['phase']}, the other {mv['phase_later']}, and "
        f"{mv['phase_later']} − {mv['phase']} is {mv['step']} = 25 × 2: a missed "
        "frame would make it less.",
        "6. 20: cycles 1 to 11 and 55 to 63. The chip takes 12 to 54, 43 cycles.",
        f"7. The processor stops from cycle 12 to 54 of line 51: 43 cycles. The loop "
        f"counts 63, so its next write comes 63 + 43 cycles after the first: "
        f"cycle 4 + 43 = {nv['second'][1]} of line {nv['second'][0]}.",
        f"8. {len(skipped)} lines: " + ", ".join(str(x) for x in skipped)
        + ". Each is the first line of a row: a bad line.",
        f"9. Four cycles between stores, eight pixels a cycle; "
        f"{len(inl['edges_a'])} of them across 384 pixels.",
        f"10. {inl['steps_b'][0]} pixels to the right: each line starts one cycle later.",
        "11. The last line of row 13 is sand, drawn with the cell's own colour only "
        "(the bit pair 11); BG1 and BG2 appear nowhere on it, and below it the sea "
        "starts with the new colours already in place.",
        f"12. On the 6567R8, {-m['ntsc']['bars_on_ntsc']['x_change_per_2_lines'][0] // 2} "
        "pixels to the left a line (the loop is 2 cycles short); on the 6567R56A, "
        f"{-m['ntsc']['bars_on_ntscold']['x_change_per_2_lines'][0] // 2} (1 cycle short).",
    ]


if __name__ == "__main__":
    for a in answers():
        print(a)
