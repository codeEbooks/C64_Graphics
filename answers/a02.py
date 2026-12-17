"""The Workshop of chapter 2: the questions as printed, and the answers,
computed from ch02/meas02.json and gen02.py. Appendix H prints the answers."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch02"))
import gen02 as G

QUESTIONS = [
    "steal.prg's loop takes 21 cycles. Why do its stripes stand in columns on every "
    "line where the processor does not wait?",
    "On a bad line the processor waits 42 or 43 cycles. How many does it have left for "
    "the program on that line?",
    "In the lower border the eight sprites take 19 cycles of most lines. How far does "
    "each of those lines move the stripes, in pixels?",
    "How many cycles of a frame does steal.prg lose to the VIC-II, and what share of "
    "the frame is that?",
    "Which three instructions turn on multicolour, bit 4 of $D016, and leave the other "
    "bits as they are?",
    "After 0 is written to it, $D016 reads $C0. Which bits does the chip not have?",
    "Why does regs.prg leave $D011, $D012, $D019, $D01E and $D01F out when it compares "
    "the copies?",
    "With RSEL and CSEL at 0, how many pixels of the window does the border cover at "
    "the top, the bottom, the left and the right?",
    "Which of the five modes showed the most of the picture, and which the least?",
    "How many bytes does each mode need for its picture, not counting Color RAM?",
    "dots.prg leaves three grey dots on an 8565 for each turn of its loop. Where does "
    "the second come from?",
    "Which value must bits 0 and 1 of $DD00 hold for the VIC-II to see bank 2, "
    "$8000-$BFFF, and does it find the character ROM there?",
]


def answers(m=None):
    if m is None:
        m = json.load(open(os.path.join(HERE, "..", "ch02", "meas02.json")))
    s, c, md, d, b = m["steal"], m["control"]["control_small"], m["modes"], m["dots"], m["banks"]
    loop = s["loop_cycles"]
    left = [63 - w for w in reversed(s["waited_bad"])]
    spr = max(s["waited_sprites"])
    order = sorted(("text", "multi", "ecm", "bitmap", "mcbitmap"), key=lambda k: md[k]["kept"])
    names = {"text": "Standard characters", "multi": "multicolour characters",
             "ecm": "extended background", "bitmap": "hires bitmap",
             "mcbitmap": "multicolour bitmap"}
    fr = c["frame_shown"]
    return [
        f"1. A line is 63 cycles, {63 // loop} turns of {loop} exactly: every line starts "
        "at the same point of the loop.",
        f"2. {left[0]} or {left[1]} of 63.",
        f"3. {spr} cycles of {8} pixels: {8 * spr} pixels, the move meas02.py finds.",
        f"4. {s['waited_frame']:,} of {s['cycles_frame']:,} cycles, "
        f"{s['waited_frame'] / s['cycles_frame']:.1%}.",
        "5. LDA $D016, ORA #%00010000, STA $D016.",
        "6. Bits 7 and 6: they are not there, and read as 1.",
        "7. They change by themselves between two reads: the line in $D012 and in bit 7 "
        "of $D011, the interrupt latch in $D019, and the collision registers, which a "
        "read clears.",
        f"8. Top {c['y0']}, bottom {199 - c['y1']}, left {c['x0']}, right "
        f"{319 - c['x1']}: a window of {c['width']} × {c['height']}. Of the frame's edge "
        f"cells, {fr['top']} lines of the top row show, {fr['bottom']} of the bottom, "
        f"{fr['left']} column of the left and {fr['right']} of the right.",
        f"9. The most: {names[order[-1]].lower()}, {md[order[-1]]['kept']:.1%} of the pixels. "
        f"The least: {names[order[0]].lower()}, {md[order[0]]['kept']:.1%}.",
        "10. " + "; ".join(f"{names[k]}: {md[k]['memory']:,}"
                           for k in ("text", "multi", "ecm", "bitmap", "mcbitmap")) + ".",
        "11. INC writes twice: first the value it read, unchanged, then the new one. "
        f"Each write to a colour register leaves a dot on the 8565; STA writes once, and "
        f"dots_sta.prg leaves {d['sta_palnew']['dots_per_loop']:.0f} dots for its two STAs.",
        f"12. %{b['2']['dd00_bits']}. Yes: bank2.prg shows text, not the checkerboard; the "
        "VIC-II finds the character ROM at $9000.",
    ]


if __name__ == "__main__":
    for a in answers():
        print(a)
