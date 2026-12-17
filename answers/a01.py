"""The Workshop of chapter 1: the questions as printed, and the answers,
computed from ch01/meas01.json and gen01.py. Appendix H prints the answers."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch01"))
import gen01 as G

QUESTIONS = [
    "beam.prg's loop takes 9 cycles. How long is each stripe of colour, in pixels?",
    "A loop of INC BORDER, two NOPs and JMP: how many cycles does it take, and how "
    "long are its stripes?",
    "Do that loop's boundaries stand still from frame to frame on PAL? On a 6567R8? Why?",
    "How many cycles does a frame last on each of the three chips, and how many frames "
    "does each draw in a second?",
    "Why are beam.prg's boundaries vertical on PAL and slanted on NTSC?",
    "From one frame to the next, how far do beam.prg's boundaries move on a 6567R8, "
    "and how far do beam_slow.prg's move on PAL?",
    "Which instruction and which mask turn on bits 0 and 1 of A and leave the rest alone?",
    "Which turn off bit 7 and leave the rest alone?",
    "What is left of a byte after EOR #%11111111 twice?",
    "In pairs.prg, which colour does the pair %10 show, and where does the chip find it?",
    "How many bytes does a hires bitmap take with its colours, and what share of the "
    "C64's 64 KB is that?",
    "How many pixels does erase_bad.prg leave lit in the bar's row, and why every one of them?",
]


def answers(m=None):
    if m is None:
        m = json.load(open(os.path.join(HERE, "..", "ch01", "meas01.json")))
    b, fr, mv = m["beam"], m["frame"], m["moves"]
    loop13 = 6 + 2 + 2 + 3
    ppc = b["pal"]["pixels_per_cycle"]
    still = {s: fr[s]["cycles_per_frame"] % loop13 == 0 for s in ("pal", "ntsc")}
    ntsc_shift = fr["ntsc"]["cycles_per_line"] % 9
    nf, pf = fr["ntsc"]["cycles_per_frame"], fr["pal"]["cycles_per_frame"]
    nq = divmod(nf, 9)                       # beam.prg's loop is 9 cycles
    sq = -(-pf // 11)                        # beam_slow.prg's is 11
    assert nq[1] * ppc == -mv["ntsc"]["backwards"] and (sq * 11 - pf) * ppc == \
        mv["pal_slow"]["boundaries_move"]
    return [
        f"1. {b['pal']['lengths'][0]}: 9 cycles of {ppc:.0f} pixels each.",
        f"2. 6 + 2 + 2 + 3 = {loop13} cycles; stripes of {loop13 * ppc:.0f} pixels.",
        f"3. On PAL {'yes' if still['pal'] else 'no'}: {fr['pal']['cycles_per_frame']:,} = "
        f"13 × {fr['pal']['cycles_per_frame'] // 13:,}. On a 6567R8 "
        f"{'yes' if still['ntsc'] else 'no'} as well: {fr['ntsc']['cycles_per_frame']:,} = "
        f"13 × {fr['ntsc']['cycles_per_frame'] // 13:,}. Each frame starts at the same "
        "point of the loop. The colours still change.",
        "4. " + "; ".join(f"{name}: {fr[s]['cycles_per_frame']:,} cycles, "
                          f"{fr[s]['frames_per_second']:.2f} frames a second"
                          for s, name in (("pal", "6569"), ("ntsc", "6567R8"),
                                          ("ntscold", "6567R56A"))) + ".",
        f"5. A PAL line is {fr['pal']['cycles_per_line']} cycles, 7 turns of the loop "
        f"exactly, so each line starts at the same point of it. An NTSC line is "
        f"{fr['ntsc']['cycles_per_line']}: {ntsc_shift} cycles over, so each line starts "
        f"{ntsc_shift * ppc:.0f} pixels further into the loop.",
        f"6. On the 6567R8 they move {-mv['ntsc']['backwards']} pixels back along the beam's "
        f"path ({nq[1]} cycles: {nf:,} = 9 × {nq[0]:,} + {nq[1]}). beam_slow.prg's move "
        f"{mv['pal_slow']['boundaries_move']} pixels on, one cycle "
        f"({pf:,} = 11 × {sq:,} − {sq * 11 - pf}).",
        "7. ORA #%00000011.",
        "8. AND #%01111111.",
        "9. The byte itself: each EOR turns every bit over, and the second turns it back.",
        f"10. {G.PAIR_COLOURS[0b10]} {G.NAMES[G.PAIR_COLOURS[0b10]]}: the low four bits of "
        "the cell's byte in screen memory.",
        f"11. 8,000 + 1,000 = 9,000 bytes, {9000 / 65536:.1%} of 65,536.",
        f"12. {m['erase']['bad']['lit']}, every pixel of the eight bytes the bar crossed: ORA "
        "with the mask meant for AND turns on the seven other bits, and the bar's own bit "
        "was on already.",
    ]


if __name__ == "__main__":
    for a in answers():
        print(a)
