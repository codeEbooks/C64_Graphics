"""The Workshop of chapter 18: the questions as printed, and the answers,
computed from ch18/meas18.json and gen18.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch18"))
import gen18 as G               # noqa: E402
import meas as M                # noqa: E402

BORDER = (312 - 252 + 51) * 63  # PAL, from line 252 to line 50: chapter 16

QUESTIONS = [
    "forms.bas prints {e} jiffies for an empty loop of {n}. How many cycles is a jiffy, "
    "and how many does a NEXT take on average?",
    "POKE {b},1 costs {x} cycles or more and POKE B,C {y} or more. Where do the other "
    "cycles go?",
    "POKE Z1,Z2 stores the same values as POKE B,C and costs {z} cycles or more. Why, "
    "and how would you make it as fast?",
    "Why can forms.bas not use B%={b}, and why is POKE B,C% slower than POKE B,C?",
    "How many POKE B,C fit in a PAL frame? How many in the border alone, from line "
    "252 to line 50?",
    "glide.bas moves its sprite a pixel a store, {s} stores in most frames. How long "
    "does a sweep from X {x0} to {x1} take, and how many pixels a second is that?",
    "synced.bas makes one step a frame. How long does its sweep take? What would STEP "
    "{s} in its FOR do?",
    "chars.bas draws the new ball and then erases the old one, and shows two balls in "
    "{t} of {f} frames. What would the other order show?",
    "bitmap.bas draws line A with 2^ and line B with a table. How much does the table "
    "save a pixel, and where do the other cycles go?",
    "mixed.bas spends {d} jiffies POKEing the clear from DATA, and the clear then takes "
    "{s}. How many clears does the loading take to pay for itself?",
    "The bar of frame.bas starts on lines {a}-{b}. How would you start it lower, and "
    "how fine is the step?",
    "The IF loop of bar.bas takes {a}-{b} cycles a turn, and line {l} lasts 63. In "
    "about how many frames should PEEK find line {l}, and why did bar.bas find it in "
    "fewer?",
]


def forms_by_name(m):
    return {o["name"]: o for o in m["forms"]["forms"]}


def questions(m):
    fo = forms_by_name(m)
    q = list(QUESTIONS)
    q[0] = q[0].format(e=fo["empty"]["jiffies"], n=G.HUNDRED)
    q[1] = q[1].format(b=G.BORDER, x=f"{fo['numbers']['cost']['POKE'][0]:,}",
                       y=f"{fo['variables']['cost']['POKE'][0]:,}")
    q[2] = q[2].format(z=f"{fo['late']['cost']['POKE'][0]:,}")
    q[3] = q[3].format(b=G.BORDER)
    gl = m["glide"]
    most = max(gl["per_frame"], key=lambda k: gl["per_frame"][k])
    q[5] = q[5].format(s=most, x0=G.X_FIRST, x1=G.X_LAST)
    q[6] = q[6].format(s=most)
    ch = m["chars"]
    q[7] = q[7].format(t=ch["balls"]["2"], f=ch["frames"])
    mx = m["mixed"]
    q[9] = q[9].format(d=mx["t0"], s=mx["t1"])
    fr = m["frame"]
    q[10] = q[10].format(a=fr["first_line"][0], b=fr["first_line"][-1])
    br = m["bar"]
    q[11] = q[11].format(a=f"{br['if_cycles'][0]:,}", b=f"{br['if_cycles'][1]:,}",
                         l=G.BAR_LINE)
    return q


def variables_before(name):
    """the variables forms.bas makes before `name`, in the order it makes them"""
    seen = []
    for line in G.forms_bas().splitlines():
        for part in line.split(" ", 1)[1].split(":"):
            if "=" in part and not part.startswith(("rem", "print", "poke", "for")):
                v = part.split("=")[0].strip()
                if v not in seen:
                    seen.append(v)
    return seen[:seen.index(name)]


def answers(m):
    fo = forms_by_name(m)
    j = m["forms"]["jiffy"]["mean"]
    e = fo["empty"]
    next_avg = e["cycles"] / G.HUNDRED
    num, var, ints, late = (fo[k]["cost"]["POKE"] for k in ("numbers", "variables",
                                                            "integers", "late"))
    before = variables_before("z1")
    in_frame, in_border = M.FRAME_PAL // var[1], BORDER // var[1]
    gl, sy, ch, bm, mx, fr, br = (m[k] for k in ("glide", "synced", "chars", "bitmap",
                                                  "mixed", "frame", "bar"))
    sweep_frames = gl["sweep_cycles"] / M.FRAME_PAL
    sweep_s = gl["sweep_cycles"] / M.CLOCK_PAL
    span = G.X_LAST - G.X_FIRST + 1
    most = int(max(gl["per_frame"], key=lambda k: gl["per_frame"][k]))
    synced_s = span / (M.CLOCK_PAL / M.FRAME_PAL)
    saved = bm["per_pixel_a"] - bm["per_pixel_b"]
    pay = (mx["t0"] + mx["t1"]) / bm["t1"]
    step = m["forms"]["next_alone"]
    if_mean = M.FRAME_PAL / br["if_per_frame"]
    chance = 63 / if_mean
    frames = br["frames"]
    gaps = sorted({b - a for a, b in zip(br["bar_frames"], br["bar_frames"][1:])})
    return [
        f"{j:,.1f} cycles on average, from one KERNAL interrupt to the next: {M.CLOCK_PAL:,} "
        f"cycles a second make 60 jiffies. The {G.HUNDRED} NEXTs took {e['cycles']:,} "
        f"cycles, {next_avg:,.0f} each, and TI counted the {e['jiffies']} interrupts that "
        "came in between.",
        f"Into the numbers. The interpreter reads {G.BORDER} and 1 as text, a digit at a "
        "time, and turns them into floating point, a multiplication by ten and an "
        f"addition for each digit: {num[0] - var[0]:,} cycles more than finding B and C "
        "in the table of variables.",
        f"BASIC looks for a variable from the start of its table, one at a time. Z1 and "
        f"Z2 come after the {len(before)} variables forms.bas made first, B and C after "
        f"{len(variables_before('b'))} and {len(variables_before('c'))}. Make the "
        "variables a loop uses first, and they cost what B and C cost.",
        f"An integer variable holds −32768 to 32767, and {G.BORDER} is more: ?ILLEGAL "
        "QUANTITY ERROR. And every value goes through floating point: C% is turned into a "
        f"floating-point number before POKE turns it back into a byte, {ints[0] - var[0]} "
        "cycles more than reading C.",
        f"{in_frame} at {var[1]:,} cycles, the most one took; in the border's {BORDER:,} "
        f"cycles, {in_border}. In machine code an LDA # and an STA take six cycles, and "
        f"{BORDER // 6:,} of them fit in the same border.",
        f"{gl['sweep_cycles']:,} cycles, {sweep_frames:.1f} frames, {sweep_s:.2f} seconds: "
        f"about {span / sweep_s:.0f} pixels a second, in steps of {most - 1} to {most} "
        "pixels a frame, and sometimes fewer.",
        f"{span} frames, one pixel each, {synced_s:.2f} seconds: {M.CLOCK_PAL / M.FRAME_PAL:.0f} "
        f"pixels a second. With STEP {most} every frame moves {most} pixels, as fast as "
        "glide.bas and steady, if a step still fits in a frame: here it does.",
        f"No ball at all in about as many frames: the beam would read the row between "
        f"the erase and the new ball, {ch['ball_to_erase'][0]:,}-{ch['ball_to_erase'][1]:,} "
        "cycles apart either way. Two balls or none: a step of two POKEs is seen half "
        "done whenever the beam passes between them.",
        f"{saved:,} cycles a pixel, from {bm['per_pixel_a']:,} to {bm['per_pixel_b']:,}. "
        "The rest is the arithmetic, all of it in floating point: INT(X*199/319), the "
        "address with its three ANDs and its multiplication, PEEK and OR, and a NEXT.",
        f"The first. The BASIC clear took {bm['t1']:,} jiffies; loading and clearing "
        f"took {mx['t0'] + mx['t1']}, {pay:.0%} of it.",
        f"Put a pause between the second WAIT and the POKE, a FOR loop: each turn of an "
        f"empty loop costs {step[0][1]:,}-{step[1][1]:,} cycles, about "
        f"{step[0][1] // 63}-{step[1][1] // 63} lines, so the bar moves down in steps of "
        "that size, never a line at a time.",
        f"A read falls on line {G.BAR_LINE} with a chance of 63 in {M.FRAME_PAL:,}, and "
        f"there are {br['if_per_frame']} reads a frame, one every {if_mean:,.0f} cycles: "
        f"a frame finds it with a chance of 63 in {if_mean:,.0f}, {chance:.1%}, about "
        f"{chance * frames:.0f} of {frames:,}. It found "
        f"{br['bars']}, {gaps[0]} or more frames apart: the loop keeps nearly in step with "
        "the frame, its reads fall on nearly the same lines frame after frame, and they "
        "pass over line 100 only now and then.",
    ]
