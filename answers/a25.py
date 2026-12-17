"""The Workshop of chapter 25: the questions as printed, and the answers,
computed from ch25/meas25.json and gen25.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch25"))
import gen25 as G               # noqa: E402


def num(n):
    return f"{n:,}"


QUESTIONS = [
    "detect.inc counts the cycles from line {a} to line {b}. Why must neither be a "
    "bad line, when line {p}, the line before {a}, is one?",
    "On the 6569R1 detect.prg counted {c1} cycles from line {a} to line {b}; on the "
    "6569R3, {c3}. Why can the count differ from {span}, and by how much at most?",
    "detect.inc reads bit 8 of the line, in $D011, before the low eight bits, in "
    "$D012. What could go wrong the other way round?",
    "A program picks its timing from the KERNAL's flag at $02A6 alone. What does it "
    "do on a Drean C64, and on the first NTSC C64s?",
    "In fetch.prg a read that is late lands {late} cycles after the cycle it was "
    "placed in. Where do the {late} cycles go?",
    "On the 6567R8 the first late read of sprite 3 is the one asked for cycle {r3}. "
    "Which cycles does sprite 3 take from the processor?",
    "fetch.asm puts each sprite {step} lines below the one before it. What would "
    "go wrong with 20?",
    "On the 8565, greydot.prg's write in cycle {c} leaves its dot in column {col} of "
    "the debug photograph. Which X is that, and in which X does the new colour start?",
    "In which cycles can a program write a colour on an 8565 without a grey dot in "
    "the picture of VICE's normal geometry?",
    "anyside.asm's loop for the 6572 is the same as the 6567R8's, {c} cycles a turn. "
    "Why does the 6572 need a kernel of its own?",
    "On the 6567R8, speed.prg's balls stop at X {x0}, {x1} and {x2}. How many pixels "
    "a second did the third one move?",
    "On the 6567R8, sidepal.prg opens three lines in one frame and none in the next. "
    "Why only every other frame?",
]


def questions(m):
    d, f, g = m["detect"], m["fetch"], m["greydot"]
    q = list(QUESTIONS)
    q[0] = q[0].format(a=G.DETECT_FROM, b=G.DETECT_TO, p=G.DETECT_FROM - 1)
    q[1] = q[1].format(c1=num(d["palold"]["count"]), c3=num(d["pal"]["count"]),
                       a=G.DETECT_FROM, b=G.DETECT_TO, span=num(G.SPAN * 63))
    q[4] = q[4].format(late=late_by(m))
    asked = f["ntsc"]["asked"][27:36]
    got = f["ntsc"]["got"][27:36]
    r3 = next(a for a, b in zip(asked, got) if a != b)
    q[5] = q[5].format(r3=r3)
    q[6] = q[6].format(step=G.FETCH_STEP)
    q[7] = q[7].format(c=30, col=g["palnew"]["debug"]["30"][1][0])
    q[9] = q[9].format(c=G.CYC["paln"])
    s = m["speed"]["ntsc"]
    q[10] = q[10].format(x0=s["x_step"], x1=s["x_tick"], x2=s["x_frame"])
    return q


def late_by(m):
    f = m["fetch"]["pal"]
    d = {(g - a) % 63 for a, g in zip(f["asked"], f["got"]) if a != g}
    assert len(d) == 1
    return d.pop()


def answers(m):
    d, f, g, k, s = m["detect"], m["fetch"], m["greydot"], m["kernal"], m["speed"]
    span = G.SPAN * 63
    lo = [x for x in G.LIMITS]
    late = late_by(m)
    first = f["ntsc"]["first"]
    col = g["palnew"]["debug"]["30"][1][0]
    x_dot = col - 112
    start = g["colour_starts"]["30"]
    normal_lo, normal_hi = g["normal_columns"]
    first_seen = (normal_lo + 7) // 8
    last_seen = normal_hi // 8
    pps = G.fps("ntsc")
    w = m["sidepal_ntsc"]
    return [
        "The loop sees the new line in its cycles 1-7 and writes to the timer a few "
        "cycles later. On a bad line the chip takes the bus from cycle 12 to 54, and "
        "that write could wait until cycle 55, at one end and not at the other: the "
        f"count would be some 40 cycles off. Line {G.DETECT_FROM - 1}'s bad line is "
        "over in its cycle 54, and the loop is reading again before line "
        f"{G.DETECT_FROM} begins.",
        "The loop that waits for each line is seven cycles a turn: it sees the new "
        "line from 0 to 6 cycles after it begins, at both ends, so the count is the "
        f"lines' {num(span)} cycles, give or take 6, plus what the CIA adds in "
        "starting and stopping, the same every time. The limits, "
        f"{', '.join(num(x) for x in lo)}, lie 50 cycles from 6,300, 6,400 and 6,500.",
        "Bit 8 and the low bits change together, in the same cycle. Read the low bits "
        "first, in the last line of the frame, and bit 8 a few cycles later, in line "
        "0: the loop would stop before it kept the last line's low bits, and a 6569 "
        "would have 311 lines. Read bit 8 first: if the frame ends between the two "
        "reads, the low bits read 0, which is never kept as the highest.",
        "On a Drean C64 the flag is 1, PAL, and the program takes the 6569's timing, "
        "63 cycles a line, on a chip of 65: every cycle-exact effect fails, and so "
        "does the KERNAL's own clock, which runs at "
        f"{k['paln']['hz']:.2f} interrupts a second instead of 60. On the first NTSC "
        "C64s the KERNAL is revision 1, which never writes the flag: the program reads "
        "whatever the RAM held, 0 in VICE.",
        f"BA goes low three cycles before the sprite's first cycle, and the processor "
        "stops at its first read after that; it starts again when the sprite's two "
        f"cycles are over. Three and two: {late} cycles, for every read placed from "
        "BA's first low cycle on.",
        f"Cycles {first[3]} and 1: {first[3]} is the last cycle of the line, 1 the "
        "first of the next. On the 6567R8 sprite 0 starts in cycle "
        f"{first[0]}, and each sprite takes two cycles after the one before it, so "
        "sprite 3's pair straddles the end of the line; on the 6569, with 63 cycles, "
        "it falls in cycles 1 and 2.",
        "A sprite takes the bus on 21 lines, from the line of its Y. With 20 lines "
        "between them, the line of sprite n + 1's reads would be the last of sprite "
        "n's: the reads would meet both sprites' cycles, and the first late one would "
        "be sprite n's. For sprites 3-7, whose cycles come at the start of the next "
        "line, the handler's own correction would lose cycles too.",
        f"Column {col} is X {x_dot} (X 0 is column 112). The new colour starts one "
        f"pixel later, in column {start}, X {start - 112}: the dot takes the last "
        "pixel the old colour would have had.",
        f"In cycles {last_seen + 1}-63 and 1-{first_seen - 1}: a write in cycle c leaves "
        f"its dot in column 8c, and VICE's normal geometry shows columns {normal_lo}-"
        f"{normal_hi}. Chapter 23's bars write in cycle 4.",
        "The loop is the same, but sync is not: it counts the lines to wait to line "
        f"{G.G23.TOPLINE} from the line it finds itself in, and the 6572 has 312 lines, the "
        "6567R8 263. With the 6567R8's sync, the 6572 would come back to its kernel "
        "in the wrong line.",
        f"One pixel a frame: {pps:.2f} pixels a second, the 6567R8's frames a second. "
        f"The other two move {G.SPEED} a second.",
        f"sync, counted for 312 lines, comes back in line {w['d011'][0][0]} instead of "
        f"{G.G23.TOPLINE}, and the loop of 196 turns then runs past the end of the frame, "
        "into the next. There the jump back to sync finds it past line 248, and sync "
        "waits for line 248 of that frame: one frame in two goes by with the loop's "
        "tail in its first lines, where nothing is drawn.",
    ]

