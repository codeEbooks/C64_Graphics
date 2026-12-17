"""The Workshop of chapter 21: the questions as printed, and the answers,
computed from ch21/meas21.json and gen21.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch21"))
import gen21 as G               # noqa: E402
import model21 as MD            # noqa: E402

READINGS = 4 + 4                 # STA abs, then LDA abs up to its read


def r(a):
    """a range of numbers as printed"""
    return f"{a[0]}-{a[-1]}" if a[0] != a[-1] else f"{a[0]}"


def num(n):
    return f"{n:,}"


def small(n):
    return ("zero one two three four five six seven eight nine ten eleven twelve "
            "thirteen").split()[n] if n < 14 else str(n)


def cost_of(m, what):
    return next(c["measured"] for c in m["cost"] if c["instruction"].startswith(what))


QUESTIONS = [
    "cost.prg takes 8 cycles from every difference of two readings. Where do the 8 "
    "come from?",
    "LDA $C000,X costs {a} cycles with X = 1, and STA $C000,X costs {b}. Why does the "
    "store pay a cycle that the load does not?",
    "In cost.asm, what makes sure that the branch of test 14 really goes to a new "
    "page, and what would the photograph show if it did not?",
    "The thirteen PAL meters that run the same code up to their first reading must "
    "fit one start, cycle {c} of line 0. Why is one start for all worth more than a "
    "start for each?",
    "Each bad line takes {a} cycles from meter.prg, though the chip reads for {b}. "
    "Where are the other {c}?",
    "writes.prg's bad lines take {v} cycles. What decides the number, and why is it "
    "never less than {lo}?",
    "Sprites 0 and 2 take {a} cycles a line, as many as sprites 0, 1 and 2; sprites "
    "0 and 5 take {b}. Why?",
    "A program sets YSCROLL to 7 to hide a row it scrolls in. How many cycles does "
    "it lose to bad lines in a frame, against YSCROLL 3, and on which lines?",
    "The 319 differences took {a} cycles in meter.prg and {b} in writes.prg, with "
    "the same bad lines. Why fewer, and how many could a program win back on one "
    "bad line at most?",
    "crooked.prg's first {n} bands are level, and band {b} starts {late} cycles "
    "late. Why there?",
    "{k} of crooked.prg's bands are {d} cycles later than the band before them, not "
    "{s}. How?",
    "With the screen on and eight sprites, an NTSC frame leaves {n} cycles and a PAL "
    "frame {p}, though an NTSC line has two cycles more. Why?",
]


def questions(m):
    me, lm, bu, ba = m["meters"], m["line_map"], m["budgets"], m["bands"]["crooked"]
    w = me["meters"]["writes"]["bad_values"]
    q = list(QUESTIONS)
    q[1] = q[1].format(a=cost_of(m, "lda $c000,x"), b=cost_of(m, "sta $c000,x"))
    q[3] = q[3].format(c=me["start"] + 1)
    q[4] = q[4].format(a=len(lm["bad"]), b=MD.BAD_TO - MD.BAD_FROM + 1,
                       c=small(len(lm["bad"]) - (MD.BAD_TO - MD.BAD_FROM + 1)))
    q[5] = q[5].format(v=", ".join(str(v) for v, _n in w[:-1]) + f" or {w[-1][0]}",
                       lo=w[0][0])
    q[6] = q[6].format(a=lm["spr02"]["per_line"], b=lm["spr05"]["per_line"])
    q[8] = q[8].format(a=num(me["meters"]["meter"]["taken"]),
                       b=num(me["meters"]["writes"]["taken"]))
    first = next(b for b, x in enumerate(ba["late"]) if x)
    q[9] = q[9].format(n=small(first), b=first, late=ba["late"][first])
    two = [s for s in ba["steps"] if s > len(lm["bad"])]
    q[10] = q[10].format(k=small(len(two)).capitalize(), d=two[0], s=len(lm["bad"]))
    budget = {b["what"]: b["free"] for b in bu}
    q[11] = q[11].format(n=num(budget["ntsc, the screen on, eight sprites"]),
                         p=num(budget["pal, the screen on, eight sprites"]))
    return q


def answers(m):
    me, lm, bu, ba = m["meters"], m["line_map"], m["budgets"], m["bands"]["crooked"]
    mm = me["meters"]
    w = mm["writes"]["bad_values"]
    lead = len(lm["bad"]) - (MD.BAD_TO - MD.BAD_FROM + 1)
    budget = {b["what"]: b for b in bu}
    first = next(b for b, x in enumerate(ba["late"]) if x)
    two = [b + 1 for b, s in enumerate(ba["steps"]) if s > len(lm["bad"])]
    b2 = two[0] - 1
    saved = mm["meter"]["taken"] - mm["writes"]["taken"]
    assert saved == sum((len(lm["bad"]) - v) * n for v, n in w)
    n8, p8 = (budget[f"{s}, the screen on, eight sprites"] for s in ("ntsc", "pal"))
    assert n8["taken"] == p8["taken"]
    ys = {k: [b[0] for b in mm[k]["bad"]] for k in ("ysc7", "meter")}
    plain = [k for k, v in mm.items() if v["standard"] == "pal" and k not in ("off", "writes")]
    assert len(plain) == me["tested"]
    assert mm["ysc7"]["taken"] == mm["meter"]["taken"]
    two_starts = sum(len(mm[k]["fits"]) > 1 for k in plain)
    assert two_starts and all(me["start"] in mm[k]["fits"] for k in plain)
    frames = MD.STANDARDS["pal"]["lines"] - MD.STANDARDS["ntsc"]["lines"]
    return [
        f"The reading is taken on LDA's fourth cycle, its last. From one reading to the "
        f"next come the STA that keeps the first, {4} cycles, and the second LDA's "
        f"{4} cycles up to its read: {READINGS}. The test with nothing between the "
        f"readings measured {cost_of(m, 'nothing')}.",
        "The 6510 adds X to the low byte of the address and reads at once, before it "
        "knows whether the high byte must change. For a load that read is right when no "
        "page is crossed, and it is done; when one is, it reads again, a cycle later "
        f"({cost_of(m, 'lda $c0ff,x')} cycles for LDA $C0FF,X). A store cannot write to "
        "an address that may be wrong, so it always spends the cycle that fixes the "
        "high byte, and writes after it.",
        "`!align $ff, $f6, $ea` fills with NOPs up to the next address whose low byte "
        "is $F6: LDA and STA take six bytes, so BCS sits at $xxFC and the instruction "
        "after it at $xxFE; the target `far` is four bytes on, in the next page. The "
        "`!if` stops the assembly if the two high bytes are the same. Without the "
        f"crossing the photograph would show {cost_of(m, 'bcs, taken')}, the taken "
        f"branch's cost, not {cost_of(m, 'bcs, taken to')}.",
        "Where the first reading falls depends on how the wait for line 0 ended, which "
        "the model cannot know, so it tries every place. With a start for each program "
        "a wrong model could hide an error by moving the start; thirteen programs that "
        f"must share one start leave it nothing to move. Alone, {small(two_starts)} of "
        "them fit two starts; together, only "
        f"cycle {me['start'] + 1} of line 0.",
        f"BA goes low {lead} cycles before the chip needs the bus, on cycle "
        f"{lm['bad'][0]}, because a write the processor has begun must be allowed to "
        "finish. The 6510 stops on its first read while BA is low; the meter's blocks "
        f"read in almost every cycle, so they stop at once and lose all {len(lm['bad'])}.",
        f"How many of the {lead} warning cycles the processor spends writing: BRK "
        "pushes three bytes in a row, INC writes twice, and a write goes on while BA is "
        f"low. Three writes in a row is the most any 6510 instruction makes, so "
        f"{len(lm['bad']) - lead} is the least a bad line takes.",
        f"Sprite 0 needs cycles 58-59 and sprite 2 cycles 62-63; sprite 2's warning "
        f"starts on cycle 59, while BA is still low for sprite 0, so the stop runs on: "
        f"cycles {r(lm['spr02']['cycles'])}, {lm['spr02']['per_line']} cycles. Sprite 5 "
        f"needs cycles 5-6 of the next line, and BA is high between: two stops of "
        f"{len(lm['alone'][0])} cycles, {lm['spr05']['per_line']} in all.",
        f"Nothing more: ysc7.prg and meter.prg both lost {num(mm['ysc7']['taken'])} "
        f"cycles, {len(ys['ysc7'])} bad lines of {len(lm['bad'])}. They are lines "
        f"{ys['ysc7'][0]}, {ys['ysc7'][1]} ... "
        f"{ys['ysc7'][-1]} instead of {ys['meter'][0]}, {ys['meter'][1]} ... "
        f"{ys['meter'][-1]}: four lines lower.",
        f"{saved} cycles fewer: on the bad lines where BA's warning fell on BRK's three "
        "writes, or on an INC's two, the processor went on through them, and stopped "
        f"only at the next read. At most {lead} on one bad line: a stop never saves "
        "more than the warning.",
        f"Bands 0-{first - 1} are lines 0-{G.BAND_LINES * first - 1}. The first bad "
        f"line, 51, is in band {first - 1}: the delay lost {ba['late'][first]} cycles "
        f"there, and band {first} starts on line {ba['stores'][first][0]}, cycle "
        f"{ba['stores'][first][1]}, instead of line {G.BAND_LINES * first}, cycle "
        f"{ba['stores'][0][1]}. Every bad line after it adds as many, "
        f"{num(ba['late'][-1])} cycles by the last band.",
        f"Band {b2} starts on line {ba['stores'][b2][0]}, cycle "
        f"{ba['stores'][b2][1]}: a bad line, before its warning. That bad line stops "
        f"its delay, and the {len(lm['bad'])} cycles stretch the band so far that the "
        f"next bad line, {ba['stores'][b2][0] + 8}, falls in it too.",
        f"An NTSC frame has {MD.STANDARDS['ntsc']['lines']} lines of "
        f"{MD.STANDARDS['ntsc']['cycles']} cycles, {num(n8['frame'])} in all, against "
        f"PAL's {num(p8['frame'])}; the chip takes the same {num(n8['taken'])} from "
        f"both, the same {len(ys['meter'])} bad lines and the same {MD.ROWS} lines of "
        "eight sprites. The two extra cycles of a line do not make up for "
        f"{frames} fewer lines.",
    ]
