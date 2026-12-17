"""The Workshop of chapter 19: the questions as printed, and the answers,
computed from ch19/meas19.json and gen19.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch19"))
import gen19 as G               # noqa: E402
import meas as M                # noqa: E402

SAVE_Y = 2 + 3 + 4 + 2           # TYA PHA, PLA TAY (6510 table)
FIRST_PAIR = 2 + 4               # LDA #, STA abs


def r(a):
    """a range of numbers as printed"""
    return f"{a[0]}-{a[-1]}" if a[0] != a[-1] else f"{a[0]}"


QUESTIONS = [
    "wait.prg's bar starts on cycles {w} of line {l}, called.prg's on cycles {c}. Why "
    "seven places for one, and why the later cycles for the other?",
    "called.prg's handler costs {a} cycles on line {l0} and {b} on line {l1}. Where do "
    "the {d} more go?",
    "hardware.prg's handler saves A and X, the KERNAL saves Y too. What would the "
    "processor's own way cost if it saved all three, and how much would it still save?",
    "hardware.prg's split starts at column {p} of its photograph. Where would it start "
    "if the handler stored the colour first and acknowledged after?",
    "chain.prg spends {f} cycles a frame in its eight handlers, {c} each. Could a "
    "handler like these run on every line of the window?",
    "ninth.prg sets bit 7 of $D011 with AND and ORA. What would LDA #$80 and "
    "STA $D011 do to the picture?",
    "On NTSC, ninth.prg's border turns grey once and stays grey. Why, and which line "
    "would draw the same picture there?",
    "ninth.prg's handler starts on cycles {a} of line 0 and on cycles {b} of line "
    "280. Where is the cycle, and why does it matter?",
    "skeleton.prg's handler costs {a} cycles in most frames and {b} when a note "
    "starts. How much of a PAL frame is that, in lines?",
    "On NTSC, skeleton.prg plays {n} notes a second, not {p}, and every note is {s} "
    "per cent sharper. Why both, and how would a player sound the same on both?",
    "noack.prg's border changes every {g} cycles, and every {b0}-{b1} on some lines. "
    "Account for both.",
    "noack.prg counted {u} times before line {l} and never again. Fix it.",
]


def questions(m):
    wa, ho, ch, ni, sk, no = (m[k] for k in ("waited", "hooks", "chain", "ninth",
                                             "skeleton", "noack"))
    h = wa["handler"]
    q = list(QUESTIONS)
    q[0] = q[0].format(w=r(wa["wait"]["on"]), l=G.BAR[0], c=r(wa["called"]["on"]))
    q[1] = q[1].format(a=h[str(G.BAR[0])][0], l0=G.BAR[0], b=h[str(G.BAR[1])][-1],
                       l1=G.BAR[1], d=h[str(G.BAR[1])][-1] - h[str(G.BAR[0])][0])
    q[3] = q[3].format(p=r(ho["hardware"]["pixels"]))
    q[4] = q[4].format(f=ch["frame"], c=r(ch["cost"]))
    q[7] = q[7].format(a=r(ni["line0"]), b=r(ni["line280"]))
    q[8] = q[8].format(a=sk["pal"]["cost"][0], b=sk["pal"]["cost"][-1])
    q[9] = q[9].format(n=sk["ntsc"]["notes_per_second"], p=sk["pal"]["notes_per_second"],
                       s=sk["sharper"])
    bad = sorted(int(k) for k in no["gaps"] if int(k) != no["gap"])
    q[10] = q[10].format(g=no["gap"], b0=bad[0], b1=bad[-1])
    q[11] = q[11].format(u=f"{no['units']:,}", l=G.NOACK_LINE)
    return q


def answers(m):
    wa, ho, ch, ni, sk, no = (m[k] for k in ("waited", "hooks", "chain", "ninth",
                                             "skeleton", "noack"))
    K, H = ho["kernal"], ho["hardware"]
    h = wa["handler"]
    a0, b1 = h[str(G.BAR[0])][0], h[str(G.BAR[1])][-1]
    three = H["total"] + SAVE_Y
    first = H["first"]
    store_first = [c + 8 + FIRST_PAIR for c in first]
    dx = M.GEOMETRY["pal", "debug"][2] - M.WINDOW_X0
    cols = [8 * c + 1 - dx for c in store_first]
    bad = sorted(int(k) for k in no["gaps"] if int(k) != no["gap"])
    p, n = sk["pal"], sk["ntsc"]
    return [
        "wait.prg reads $D012 in a loop of CMP and BNE, seven cycles a turn: the line "
        "can begin at any of the seven, and the store follows the turn that sees it. "
        "called.prg's interrupt waits for the work's instruction to end, up to four "
        "cycles of an INC; then come the processor's seven, the KERNAL's "
        f"{K['door']}, and the handler's own instructions up to the store: the same "
        "number every time, so the bar starts later but on fewer places.",
        f"The first line's handler ends at BNE OUT, three cycles taken. The second "
        f"does not take it (two), then LDA LEFT (three), BEQ (two) and DEC LEFT (five): "
        f"{b1 - a0} cycles more. When LEFT is already 0, BEQ is taken and DEC is not: "
        f"{h[str(G.BAR[1])][0]}.",
        f"TYA and PHA, PLA and TAY: {SAVE_Y} cycles, {three} in all against the "
        f"KERNAL's {K['total']}, still {K['total'] - three} less, and the handler "
        f"starts {K['door']} cycles sooner, because the {K['door']} of the KERNAL's "
        "door come before it.",
        f"The handler starts on cycles {r(first)}; PHA, TXA, PHA take eight, LDA # two "
        f"and STA four: the store on cycles {r(store_first)}, columns {r(cols)}. The "
        "acknowledgement can come anywhere before RTI.",
        f"Not on time. One costs {r(ch['cost'])} cycles, more than the 63 of a line: "
        "the next line's interrupt would wait for the RTI, each handler would start a "
        "few cycles later than the one before, and the colours would slide to the "
        "right, line after line, and further on every bad line. Every second line "
        f"fits, with {2 * 63 - ch['cost'][-1]} cycles to spare each time.",
        "$D011 holds the rest of the screen's control: YSCROLL in bits 0-2, 25 rows in "
        "bit 3, the screen on in bit 4, bitmap and extended colour in bits 5 and 6. "
        "$80 clears them all: the screen off, the whole frame in the border colour, "
        "with the compare line on 256 + $D012.",
        f"An NTSC frame has {ni['ntsc_lines']} lines, 0 to {ni['ntsc_lines'] - 1}: no "
        "line 280, so the comparison never matches, no more interrupts come, and "
        "the handler that would turn the border white never runs. Any line from 251, "
        "the first of the lower border, to 262 draws the band there, with bit 7 of "
        "$D011 at 0.",
        f"On every other line the comparison can match in cycle 0; the counter goes "
        "back to 0 one cycle into line 0, and the interrupt with it: the same places, "
        "one cycle later. A handler that counts cycles from the line's start, as "
        "chapter 22's will, has to allow for it on line 0.",
        f"{p['cost'][0]} cycles are {p['cost'][0] / M.FRAME_PAL:.2%} of "
        f"{M.FRAME_PAL:,}, {p['cost'][0] / 63:.1f} lines; {p['cost'][-1]} are "
        f"{p['cost'][-1] / M.FRAME_PAL:.2%}, {p['cost'][-1] / 63:.1f} lines: the two "
        "thin bands under the window in the figure.",
        f"A note lasts {G.TICKS} frames on both, and an NTSC frame comes "
        f"{n['hz']} times a second, not {p['hz']}: {sk['faster']} per cent faster. "
        "The SID "
        f"counts the machine's clock, {M.CLOCK_NTSC:,} cycles a second against "
        f"{M.CLOCK_PAL:,}: the same register value, {sk['sharper']} per cent higher. "
        "A player "
        "keeps a table of frequencies for each machine, and on NTSC skips its step in "
        "one frame of six.",
        f"Seven for the processor's way in, six for INC $D020 and six for RTI: "
        f"{no['gap']}, with not one instruction of the main program in between. On a "
        f"bad line the VIC-II takes 40 to 43 more: {bad[0]}-{bad[-1]}.",
        "Acknowledge in the handler, before RTI: PHA, LDA #1, STA $D019, PLA. Many "
        "programs write INC $D019 instead, which changes no register: it writes back "
        "the bit it read. Tried in VICE, both give one interrupt a frame on line "
        f"{G.NOACK_LINE}, and the count goes on.",
    ]
