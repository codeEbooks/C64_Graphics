"""The Workshop of chapter 16: the questions as printed, and the answers,
computed from ch16/meas16.json and gen16.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch16"))
import gen16 as G               # noqa: E402

# torn.asm from `step` to setx's STA SP0X, X below 256: CLC 2, LDA zp 3, ADC # 2,
# STA zp 3, LDA zp 3, ADC # 2, STA zp 3, BEQ taken 3, JSR 6, LDA zp 3; the STA
# writes in its fourth cycle, 3 more. Measured in VICE on the photographed frame:
# step in cycle 11 of line 121, the STA's first cycle 41, so its write in 44.
TO_STORE = 2 + 3 + 2 + 3 + 3 + 2 + 3 + 3 + 6 + 3

QUESTIONS = [
    "once.prg moves the ball with one INC $D000 a frame. Where is it after {n} frames, "
    "and what happens when X goes past 255?",
    "again.prg moves the ball three times a frame. At which lines and cycles do the "
    "three moves start, and why is there no fourth?",
    "On which of its first eight frames does the 3/8 ball of speeds.prg move, and "
    "why on those?",
    "pace.prg picks ${pal:04X} on PAL for {px} pixels a second. Which steps would it "
    "need for 50 pixels a second on PAL and on NTSC?",
    "Thrown up at 4 pixels a frame with 1/16 of a pixel of gravity, a ball should rise "
    "128 pixels in 64 frames and land after 128. gravity.prg's rises {h} and lands "
    "after {f}. Why?",
    "The three flights of gravity.prg rise {h0}, {h1} and {h2} pixels. Why is each about "
    "three quarters of the one before, when the bounce keeps 7/8 of the speed?",
    "How would you make the wave of wave.prg move half as fast, and make it twice as "
    "long, with the same eight balls?",
    "orbit.prg takes {o0}-{o1} cycles a frame for its eight balls, wave.prg {w0}-{w1}. "
    "Where do the extra cycles go?",
    "animate takes {a0} cycles in most frames of strip.prg and {a1} in some. Which "
    "frames, and how would you spread the work?",
    "The walker of stroll.prg moves ${s:04X} of a pixel a frame. Where does the number "
    "come from, and what would one pixel a frame look like?",
    "With right held, joy.prg has the ball at X {x}. What do $D000 and bit 0 of "
    "$D010 hold?",
    "torn.asm waits for line {t} and its end. For which lines would the same program "
    "move the block whole?",
]


def flights(g):
    return [f["height"] for f in g["flights"]]


def questions(m):
    g, o, w, s = m["gravity"], m["orbit"], m["wave"], m["strip"]
    h = flights(g)
    q = list(QUESTIONS)
    q[0] = q[0].format(n=m["once"]["steps"])
    q[3] = q[3].format(pal=m["pace_pal"]["step"], px=G.PIXELS_A_SECOND)
    q[4] = q[4].format(h=h[0], f=g["bounces"][0])
    q[5] = q[5].format(h0=h[0], h1=h[1], h2=h[2])
    q[7] = q[7].format(o0=o["cost"][0], o1=o["cost"][1], w0=w["cost"][0], w1=w["cost"][1])
    q[8] = q[8].format(a0=s["cost"][0], a1=s["cost"][1])
    q[9] = q[9].format(s=m["stroll"]["step"])
    q[10] = q[10].format(x=m["joy_right"]["x"])
    q[11] = q[11].format(t=G.TORN_LINE)
    return q


def answers(m):
    on, ag, sp, g, o, w, s, st = (m[k] for k in ("once", "again", "speeds", "gravity", "orbit",
                                                 "wave", "strip", "stroll"))
    h = flights(g)
    moved = [i + 1 for i, d in enumerate(sp["moves_3_8"][:8]) if d]
    fps = [m["pace_pal"]["fps"], m["pace_ntsc"]["fps"]]
    fifty = [round(256 * 50 / f) for f in fps]
    x = m["joy_right"]["x"]
    first, last = G.TORN_Y + 1, G.TORN_Y + 42
    return [
        f"At X {on['x']}: {G.ONCE_X} + {on['steps']}. INC counts in eight bits: after 255 "
        "comes 0, and $D010 is never touched, so the ball jumps back to X 0, under the "
        "left border, and comes in again from there (chapter 14).",
        f"In line {ag['lines'][0]} at cycles 10 and 39, and in line {ag['lines'][1]} at "
        "cycle 5: a pass of the loop, the step and the wait that finds line 251, takes 29 "
        "cycles. The third wait still reads 251 in the line's last cycles; the fourth "
        f"reads {ag['lines'][1]}, and waits for the next frame.",
        f"On frames {moved[0]}, {moved[1]} and {moved[2]}: the fraction gains $60 a frame, "
        "and the ball moves whenever the total passes another $100: $120 after three "
        "frames, $240 after six, $300 after eight. Three pixels in eight frames.",
        f"${fifty[0]:04X} on PAL and ${fifty[1]:04X} on NTSC: 256 × 50 divided by "
        f"{fps[0]:.3f} and by {fps[1]:.3f} frames a second.",
        "The program adds gravity before it moves, so the first step is already 4 − 1/16 "
        "pixels up, and the 64 steps up add to 4 × 64 − (1 + 2 + ... + 64)/16 = "
        f"{h[0]} pixels. Falling back the same way, Y is under the floor first after "
        f"step {g['bounces'][0]}.",
        "The height goes with the square of the speed: (7/8)² = 49/64, a little more "
        f"than three quarters. {h[1]}/{h[0]} and {h[2]}/{h[1]} are both about 0.75; the "
        "fractions the program drops make them a little less than 0.77.",
        f"Half as fast: add {G.WAVE_STEP // 2} to the phase each frame instead of "
        f"{G.WAVE_STEP}. Twice as long: {G.WAVE_GAP // 2} places between the balls "
        f"instead of {G.WAVE_GAP}, so that the eight cover half a wave instead of a "
        "whole one. Only two numbers change, not the table.",
        f"To X: wave.prg sets only Y; orbit.prg takes X's low eight bits and its ninth "
        "from two more tables, builds $D010 a bit at a time and stores it: about "
        f"{round((o['cost'][0] - w['cost'][0]) / 8)} cycles more a ball, "
        f"{o['cost'][0] - w['cost'][0]} for the eight.",
        f"Every {G.DUR}th frame, when all eight timers run out together, because all "
        f"eight started at {G.DUR}. Starting walker n with a timer of n mod {G.DUR} + 1 "
        f"spreads the changes over the {G.DUR} frames, two walkers a frame.",
        f"The foot on the ground moves back {st['stride']} pixels while four shapes of "
        f"{G.DUR} frames go by: {st['stride']}/16 of a pixel a frame, × 256 = "
        f"{st['step']}, ${st['step']:04X}. At one pixel a frame the walker would move "
        "almost twice as fast as its feet, and slide.",
        f"$D000 holds {x & 255} (${x & 255:02X}) and bit 0 of $D010 is 1: {x} = 256 + "
        f"{x & 255}.",
        f"Any line up to {first - 2}, or from {last - 1} on. The block is drawn on lines "
        f"{first}-{last}. The store to $D000 comes in the line after the one the program "
        f"waits for, at cycle {m['torn']['step_cycle'] + TO_STORE + 3}, when the beam has "
        "passed the block on that line, and "
        "the new X is drawn from the line after that. Waiting for line "
        f"{G.WHOLE_LINE}, in the lower border, leaves the most time before the beam is "
        "back.",
    ]
