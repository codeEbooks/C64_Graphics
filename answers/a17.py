"""The Workshop of chapter 17: the questions as printed, and the answers,
computed from ch17/meas17.json and gen17.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch17"))
import gen17 as G               # noqa: E402

QUESTIONS = [
    "The second ball of when.prg is {dx} pixels right of the first and {dy} down. What "
    "would the two rows show with it one pixel further right? One pixel further down? "
    "One pixel further up?",
    "If when.prg made its first read at cycle 60 of each line instead of at the start, "
    "from which line would the first row of digits show the bit, and from which would "
    "the second row show 0?",
    "whom1.prg and whom2.prg both read %00001111. Give a third way to place four balls "
    "that reads the same, and one that reads %00000111.",
    "Why can no placing of sprites make $D01E read %00000001?",
    "floor.prg moves its balls {s} pixels a frame. Why did ball 0 stop {d} lines into "
    "the rock, and not {s}?",
    "Ball 1 of floor.prg spent a frame with its lowest rows in the grass, and its bit "
    "stayed 0. Where would it have stopped if the grass were drawn with the pair 11?",
    "floor.prg reads $D01F once a frame, at line 252. If it turned on the interrupt for "
    "sprite against background instead, and stopped a ball in the handler, would ball 0 "
    "stop any higher than Y {y}?",
    "The handler of irq_lines.prg starts on lines {h}. On which line was the pixel "
    "drawn that caused each of the {n} interrupts?",
    "In the corner pair of boxes.prg the second ball is {d} pixels right and {d} down: "
    "the boxes meet, the balls do not. Sliding the second ball along that diagonal, "
    "at what distance do the balls stop touching, and at what distance do the "
    "{w} x {h} boxes stop meeting?",
    "boxes.prg tests four pairs with the sprite's own box in {c} cycles. About how "
    "many would a game need to test its player against 16 enemies, and what part of "
    "the PAL border's {b} cycles is that?",
    "tiles.prg looks at the cell under the foot before it lets the ball fall. What "
    "would happen if it let the ball fall {s} pixels and looked afterwards, as "
    "floor.prg does?",
    "The second read of twice.prg finds 0 in every frame. When could it find "
    "something else?",
]


def questions(m):
    w = m["when"]
    q = list(QUESTIONS)
    q[0] = q[0].format(dx=G.WHEN_B[0] - G.WHEN_A[0], dy=G.WHEN_B[1] - G.WHEN_A[1])
    q[4] = q[4].format(s=G.FALL, d=m["floor"]["balls"][0]["into"])
    q[6] = q[6].format(y=m["floor"]["balls"][0]["y"])
    h = m["irq_lines"]["lines"]
    q[7] = q[7].format(h=", ".join(str(x) for x in h[:-1]) + f" and {h[-1]}",
                       n=["no", "one", "two", "three", "four", "five", "six"][len(h)])
    q[8] = q[8].format(d=G.BOX_PAIRS[2][1], w=G.BOX_BIG[0], h=G.BOX_BIG[1])
    q[9] = q[9].format(c=m["boxes"]["cost_big"][0], b=f"{(312 - 252 + 51) * 63:,}")
    q[10] = q[10].format(s=G.TILE_FALL)
    return q


def late_read(cycle, b=G.WHEN_B):
    """when.prg's two rows if the first read came at `cycle` of its line, and
    the second ball were at `b`: (the line from which the first row shows the
    bits, the line from which the second shows 0), or None if they never touch"""
    times = sorted({(ln, (x + 111) // 8) for ln, x in G.shared(G.WHEN_A, b)})
    if not times:
        return None
    rows = []
    for n in range(G.WHEN_N):
        line = G.WHEN_FIRST + n
        rows.append((any(t < (line, cycle) for t in times), any(t >= (line, cycle) for t in times)))
    on = G.WHEN_FIRST + next(n for n, (a, _b) in enumerate(rows) if a)
    off = G.WHEN_FIRST + next(n for n, (_a, b) in enumerate(rows) if not b)
    return on, off


def first_cycle():
    """the cycle at which when.prg's first shared pixel is drawn"""
    return min(((ln, (x + 111) // 8) for ln, x in G.shared(G.WHEN_A, G.WHEN_B)))[1]


def causes(handlers):
    """the line of the pixel behind each handler of irq_lines.prg: the line
    before it, or the one before that when the line before is a bad line"""
    return [h - 2 if G.bad_line(h - 1) else h - 1 for h in handlers]


def diagonal():
    """(the first step at which the balls stop touching, the first at which
    the big boxes stop meeting), moving along the diagonal from the corner pair"""
    _n, dx, dy = G.BOX_PAIRS[2]
    a = (G.BOX_X[2], G.BOX_Y)
    step = 0
    touch = box = None
    while touch is None or box is None:
        b = (a[0] + dx + step, a[1] + dy + step)
        if touch is None and not G.shared(a, b):
            touch = (dx + step, dy + step)
        if box is None and not G.box_meets(dx + step, dy + step, G.BOX_BIG):
            box = (dx + step, dy + step)
        step += 1
    first = next(d for d in range(1, 30) if not G.shared((100, 100), (100 + d, 100 + d)))
    return first, box[0]


def answers(m):
    w, fl, io, iq, bx = m["when"], m["floor"], m["irq_once"], m["irq"], m["boxes"]
    on, off = late_read(60)
    a_ = G.WHEN_B
    up = (a_[0], a_[1] - 1)
    assert late_read(10, (a_[0] + 1, a_[1])) is None and late_read(10, (a_[0], a_[1] + 1)) is None
    upr = late_read(10, up)
    assert late_read(10) == (w["first_on"], w["second_off"])
    first, box = diagonal()
    per_pair = bx["cost_big"][0] / 4
    sixteen = round(16 * per_pair)
    border = (312 - 252 + 51) * 63
    b0, b1 = fl["balls"]
    hl = m["irq_lines"]["lines"]
    cz = causes(hl)
    assert cz[0] == m["irq_lines"]["shared_lines"][0]
    return [
        f"One pixel right, or one down, the balls share no pixel: both rows all 0. One "
        f"pixel up they share {len(G.shared(G.WHEN_A, up))} pixels on lines "
        f"{min(l for l, _x in G.shared(G.WHEN_A, up))}-{max(l for l, _x in G.shared(G.WHEN_A, up))}: "
        f"the first row shows the bits from line {upr[0]}, a line earlier, and the second "
        f"row shows 0 from line {upr[1]}, as before.",
        f"The first row from line {on}: a read at cycle 60 comes after the shared pixel of "
        f"its own line. The second row would show 0 from line {off}, the last line the "
        "balls share, for the same reason.",
        "Any four in which every ball touches at least one other: a chain 0-1-2-3, or a "
        "ring. %00000111: three that touch, 0-1 and 1-2 for instance, and ball 3 alone.",
        "A collision between sprites always has two sprites in it, and the chip sets the "
        "bit of each: the bits come at least two at a time.",
        f"It fell from Y {G.FLOOR_Y0}, {G.FALL} lines a frame. At Y {b0['y'] - G.FALL} its "
        f"lowest row was on line {b0['bottom_line'] - G.FALL}, above the rock's first "
        f"line, {fl['floor_line']}; one step later, at Y {b0['y']}, it was on line "
        f"{b0['bottom_line']}, {b0['into']} lines in. How deep a ball goes depends on "
        f"where its steps fall: from 1 to {G.FALL} lines.",
        f"Where ball 0 stopped: at Y {b0['y']}, {b0['into']} lines into the ground. The "
        "pair 11 is foreground, and the first frame that put the ball over it would have "
        "set its bit.",
        f"No. The step that put it at Y {b0['y']} was made in the border, before the chip "
        "drew the ball there; the interrupt would come in the frame that draws it, soon "
        "after line "
        f"{fl['floor_line']}, the rock's first, with the ball already drawn {b0['into']} "
        "lines deep. The interrupt tells the program earlier in the frame, not higher on "
        "the screen.",
        f"On lines {', '.join(str(x) for x in cz[:-1])} and {cz[-1]}. A handler starts on "
        "the line after its pixel, or two lines after when the line between is a bad "
        f"line, as {[h for h in hl if G.bad_line(h - 1)][0] - 1} is. Each handler empties "
        "$D01E after the shared pixel of the line it starts on has been drawn too, so the "
        "next interrupt comes from the line after that.",
        f"The balls stop touching at {first} pixels across and {first} down; the boxes "
        f"stop meeting only at {box} and {box}, when the difference in Y reaches 21. "
        f"From {first} to {box - 1} the boxes say yes and the pixels no.",
        f"About {per_pair:.0f} cycles a pair, so about {sixteen:,} for 16: about a "
        f"{'sixth' if 5.5 < border / sixteen < 6.5 else 'part'} of the {border:,} "
        "cycles from line 252 to line 50.",
        "The ball could end a line inside the platform, and the program would have to "
        "push it back out: the same trouble as $D01F, a frame "
        "late and too deep. Looking first, it stops on the top line every time.",
        "Only if the beam drew a pixel the balls share between the two reads. The reads "
        "are a few cycles apart in line 252, in the border, and the balls are in the "
        "window: nothing is drawn between them. Read on a line the balls share, the "
        "second could find a bit.",
    ]
