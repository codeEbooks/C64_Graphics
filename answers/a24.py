"""The Workshop of chapter 24: the questions as printed, and the answers,
computed from ch24/meas24.json and gen24.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch24"))
import gen24 as G               # noqa: E402

CYC, LINES = 63, 312


def small(n):
    return ("zero one two three four five six seven eight nine ten eleven twelve "
            "thirteen").split()[n] if n < 14 else str(n)


def num(n):
    return f"{n:,}"


def consts(m):
    c = m["constants"]
    return ({int(k): v for k, v in c["top"].items()},
            {int(k): v for k, v in c["bottom"].items()},
            {int(k): v for k, v in c["left"].items()},
            {int(k): v for k, v in c["right"].items()}, c["sprite_col"])


QUESTIONS = [
    "topbottom.asm writes 24 rows in line {o}. What goes wrong in line {lt}, and "
    "what in line {e}?",
    "What would topbottom.prg show if irq2 left 24 rows in place?",
    "Sprite 0, at Y {y}, is drawn twice. What is the highest Y that is drawn twice on "
    "a PAL machine, and on which lines is its second copy?",
    "In sidecycle.prg the window ends at X {x38} in the band of cycle {c0} and at X "
    "{x40} in the band of cycle {c1}. Explain both with the table of compares.",
    "On a bad line, sidetext.asm's STA starts in cycle {s}. Why not one cycle later?",
    "sides.asm's DEC writes $08 to $D016 in cycle {d0} before it writes $07 in "
    "cycle {d1}. Why does the $08 do no harm?",
    "sidetext.asm keeps its bad lines; sides.asm takes them away. What would a "
    "program need to keep both its bad lines and its sprites?",
    "sidesta.asm's first 38 columns land {f} cycles late. Where did the {f} cycles go?",
    "On lines {n} of sidesta.prg there is no window at all. Why?",
    "ghostecm.asm puts $FF in $3FFF and writes its shapes to $39FF. What would its "
    "photograph show if the idle chip read $3FFF with ECM on?",
    "open.asm comes back to `frame` every {fr} cycles. What would one more NOP "
    "anywhere in the frame do?",
    "On the 6567R8 the right compare is in the same cycle as on PAL. Why does "
    "sidecycle65.asm need a kernel of its own?",
]


def _sidesta(m):
    ss = m["sidesta"]
    c0, c1 = ss["csel0"], ss["csel1"]
    first = c0[0]
    late = first[0] * CYC + first[1] - (51 * CYC + G.SIDE_CYCLE)
    return ss, c0, c1, first, late


def questions(m):
    top, bottom, left, right, sc = consts(m)
    q = list(QUESTIONS)
    q[0] = q[0].format(o=G.OPEN_LINE, lt=bottom[1], e=bottom[0])
    q[2] = q[2].format(y=G.SPRITES[0][1])
    x40, x38 = 8 * right[1] - sc, 8 * right[0] - sc - 1
    q[3] = q[3].format(x38=x38, x40=x40, c0=G.SIDE_CYCLE - 1, c1=G.SIDE_CYCLE + 1)
    q[4] = q[4].format(s=m["sidetext"]["starts"][0])
    q[5] = q[5].format(d0=G.SIDE_CYCLE - 1, d1=G.SIDE_CYCLE)
    ss, _c0, _c1, _first, late = _sidesta(m)
    q[7] = q[7].format(f=late)
    n = ss["rows"]["none"]
    q[8] = q[8].format(n=" and ".join(str(x) for x in n))
    q[10] = q[10].format(fr=num(m["open"]["frame_steps"][0]))
    return q


def answers(m):
    top, bottom, left, right, sc = consts(m)
    j = m["jobs"]
    early, late = j["early"]["rows24"][0], j["late"]["rows24"][0]
    x40, x38 = 8 * right[1] - sc, 8 * right[0] - sc - 1
    twice = LINES - 257
    ss, c0, c1, first, late_by = _sidesta(m)
    step = 5
    assert late_by == 3 * step, late_by
    none = ss["rows"]["none"]
    a0 = next(c for l_, c in c0 if l_ == none[0])
    b0 = next(c for l_, c in c1 if l_ == none[0])
    s = m["sidetext"]["starts"][0]
    fr = m["open"]["frame_steps"][0]
    return [
        f"In line {bottom[1]} the compare with {bottom[1]} has already matched when the "
        f"write comes (late.asm writes in cycle {late[1]}): the vertical flip-flop is "
        f"set, and the border comes down as usual. In line {bottom[0]} the write comes "
        f"in time to move the compare to {bottom[0]}, and that compare then matches in "
        f"the same line: early.prg's border comes down on line {bottom[0] + 1}, "
        "three lines early.",
        f"One open frame. With 24 rows always on, the compare with {bottom[0]} matches "
        f"in the next frame, and from then on the one with {top[0]} clears the vertical "
        f"flip-flop and the one with {bottom[0]} sets it: a 24-row screen, its window "
        f"on lines {top[0]}-{bottom[0] - 1}, and nothing open.",
        f"Y {twice}. A sprite starts on every line whose low eight bits are its Y; "
        f"line {twice + 256} is the last of a PAL frame, so Y {twice} starts there "
        f"too, and its second copy is drawn on lines 0-20 of the next frame. From Y "
        f"{twice + 1}, Y + 256 is not a line.",
        f"With 38 columns written in cycle {G.SIDE_CYCLE - 1}, the check in cycle "
        f"{right[0]} sees 38 columns, whose compare is in cycle {right[0]}: it "
        f"matches, and the border starts at X {x38}, nine pixels early. Written in "
        f"cycle {G.SIDE_CYCLE + 1}, the check in {right[0]} saw 40 columns and did not "
        f"match, but the one in {right[1]} sees 40 columns still, whose compare is in "
        f"{right[1]}: the border starts at X {x40}, where it always does.",
        f"STA reads its opcode, its two operand bytes, and writes. Started in cycle {s}, "
        "it reads the opcode and the low byte before the chip takes the bus, waits on "
        "the high byte until cycle 55, and writes in cycle "
        f"{G.SIDE_CYCLE}. Started in cycle {s + 1}, it already waits on the low byte, "
        f"reads the high byte in cycle {G.SIDE_CYCLE}, and writes in "
        f"{G.SIDE_CYCLE + 1}, too late: the border is as usual.",
        f"$08 is the value $D016 already holds: 40 columns. The check in cycle "
        f"{right[0]} sees it, and the compare of 40 columns is in cycle {right[1]}, so "
        "it does not match. $07, written in cycle "
        f"{G.SIDE_CYCLE}, is seen by the check in {right[1]}, too late for its own "
        f"compare in {right[0]}.",
        "STA on its bad lines, as sidetext.asm, and DEC or STA on the other lines "
        "according to its sprites, and sprite 0 kept off every bad line: on a bad line "
        "STA has to start before the chip takes the bus and still read its last "
        "operand byte in cycle 55, which sprite 0 takes, and DEC cannot write in "
        f"cycle {G.SIDE_CYCLE} of a bad line at all.",
        f"Sprite 2, at Y {G.SPRITES[2][1]}, is on lines {G.SPRITES[2][1] + 1}-"
        f"{G.SPRITES[2][1] + 21}, and the kernel was counted as if no sprite were "
        f"there. From the handler's fixed cycle in line {G.EVENT} to the first write, "
        f"lines {G.EVENT}, {G.EVENT + 1} and {G.EVENT + 2} each lose {step} cycles to "
        f"sprite 2: {late_by} cycles, and the write meant for line {G.EVENT + 2}, cycle "
        f"{G.SIDE_CYCLE}, lands in line {first[0]}, cycle {first[1]}.",
        f"38 columns land in cycle {a0} and 40 columns in cycle {b0}. The left compare "
        f"is in cycle {left[1]} with 40 columns and {left[0]} with 38. The check in "
        f"{left[1]} sees the stores up to cycle {left[1] - 1}: 38 columns, no match. "
        f"The check in {left[0]} sees 40 columns, whose compare was in {left[1]}: no "
        "match. The main flip-flop, set at the right compare of the line before, is "
        "never cleared, and the whole line is border.",
        "Black wherever the chip is idle: $FF is eight black pixels, so the open top "
        "and bottom border would be black across the 320 pixels of the window, on all "
        "its lines, and the shapes would not be there. The photograph has the shapes, "
        "pixel for pixel as ghost.prg's: the idle chip read $39FF.",
        f"The frame would be {num(fr + 2)} cycles long, two more than the chip's: every "
        "write would come two cycles later each frame. From the second frame the DECs "
        f"would land in cycle {G.SIDE_CYCLE + 2} and the side border would stay shut; "
        "as the frames go on, every write walks along its line and on into the next "
        "ones.",
        "Its lines are 65 cycles, not 63, and its frame 263 lines: every wait between "
        "one line's INC and the next line's DEC or STA is two cycles longer, the frame "
        "has other lines to go through, and sync, from chapter 23, is written for each "
        "chip. The cycle in the line where the write must land is the same.",
    ]
