"""The Workshop of chapter 22: the questions as printed, and the answers,
computed from ch22/meas22.json and gen22.py. Appendix H prints the
answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch22"))
import gen22 as G               # noqa: E402


def r(a):
    """a range of numbers as printed"""
    return f"{a[0]}-{a[-1]}" if a[0] != a[-1] else f"{a[0]}"


def small(n):
    return ("zero one two three four five six seven eight nine ten eleven twelve "
            "thirteen").split()[n] if n < 14 else str(n)


def keys(d):
    return sorted(int(k) for k in d)


QUESTIONS = [
    "ragged.prg's handler never starts before cycle {a} of its line. Count the "
    "cycles that come first.",
    "The handler starts as late as cycle {b} only after one instruction of the main "
    "loop. Which one, and why that one?",
    "Chapter 19's main program was `jmp *`. How many places would ragged.prg's "
    "dashes have with it, and why might a photograph show only one of them?",
    "The double interrupt waits for its second interrupt in a run of NOPs. Why NOPs, "
    "and not a `jmp *` like chapter 19's main program?",
    "What would happen to the stack and to the main program if irq2 left out its "
    "TXS?",
    "In stable.asm, when irq2 starts in cycle {e} of its line, in which cycle does "
    "CMP read $D012, and what does it see?",
    "timer.asm loads timer A with {l}, not {c}. Why?",
    "Why is the slide made of $A9 bytes and one $A5, and not of NOPs?",
    "tsprites.prg's handler starts up to {k} cycles late. What would happen with "
    "timer.asm's slide of {m} bytes?",
    "counted.asm waits {w} cycles of its own where stable.asm waits {s}, though the "
    "bad line takes {b} of them. Why not {d}?",
    "What changes in stable.asm for the 6567R8, line by line of the handler?",
    "keep.asm calls stable_init with JSR, and its photograph is the same as "
    "timer.prg's. Why do the JSR and the RTS not move the timer?",
]


def questions(m):
    j = m["jobs"]
    q = list(QUESTIONS)
    q[0] = q[0].format(a=m["lateness"]["earliest"])
    q[1] = q[1].format(b=m["lateness"]["latest"])
    q[5] = q[5].format(e=keys(j["stable"]["irq2"])[0])
    q[6] = q[6].format(l=m["ntsc"]["pal"]["latch"], c=m["ntsc"]["pal"]["cycles"])
    late = keys(j["tsprites"]["late"])
    q[8] = q[8].format(k=late[-1], m=G.SLIDE)
    w = G.STD["pal"].cyc - 19
    q[9] = q[9].format(w=w + G.STD["pal"].cyc - G.BAD_STOLEN, s=w, b=G.BAD_STOLEN,
                       d=w - G.BAD_STOLEN)
    return q


def answers(m):
    j = m["jobs"]
    la = m["lateness"]
    worst = max(la["loop"], key=lambda x: x["late"])
    rg = keys(j["ragged"]["irq"])
    late = keys(j["tsprites"]["late"])
    e2 = keys(j["stable"]["irq2"])
    cyc = G.STD["pal"].cyc
    w = cyc - 19
    n = m["ntsc"]
    st = j["timer"]["timer_store"][0]
    return [
        "The interrupt comes in cycle 1 of the line. At the earliest, the instruction "
        "in progress makes its look for it in that very cycle, the one before its "
        "last: it ends in cycle 2. The processor's own sequence takes cycles 3-9, two "
        "reads, three bytes pushed and the vector read, and the handler's first "
        f"instruction starts in cycle {la['earliest']}.",
        f"{worst['then']}, after {worst['missed']}: if the interrupt comes just after "
        f"{worst['missed']} has looked, the processor runs the whole of the next "
        f"instruction before it looks again, and {worst['then']} is the longest of the "
        f"loop, {worst['cycles']} cycles. It looks in its last cycle but one, "
        f"{worst['late']} cycles later than the earliest look: cycle "
        f"{la['latest']}.",
        "Three: JMP takes three cycles, so the interrupt finds the handler 0, 1 or 2 "
        "cycles late (chapter 19 printed 9-11, the monitor's count; counted from 1, "
        "10-12). But 19,656 is a multiple of 3: a `jmp *` loop is in the same place "
        "every time the same line comes round, and the dash of each line can stay in "
        "one place for good. It looks stable and is not.",
        "A NOP takes two cycles, so the second interrupt can only be 0 or 1 cycle late: "
        f"irq2 starts in cycle {e2[0]} or {e2[-1]}. A `jmp *` would leave three places, "
        "and a single comparison of $D012 can only take one cycle away.",
        "TXS puts the stack pointer back where TSX found it, just below the first "
        "interrupt's three bytes: the second interrupt's three, an address in the NOPs "
        "and the flags, are forgotten, and the handler's one RTI goes back to the main "
        "program. Without it, RTI would pull the second three and return into the "
        "first handler's NOPs, with I clear, since those flags were pushed after CLI: "
        "irq2's code would run a second time, started by no interrupt and so in no "
        "fixed cycle, moving the next event on again, before a second RTI pulled the "
        "first three.",
        f"TXS takes cycles {e2[0]}-{e2[0] + 1}, the wait {w} cycles to {e2[0] + 1 + w}; "
        f"LDA reads in cycle {e2[0] + 1 + w + 4} and CMP in cycle {e2[0] + 1 + w + 8}, "
        "the line's last: both see the same line, BEQ is taken and spends the extra "
        "cycle. In the late case CMP reads in cycle 1 of the next line, when $D012 has "
        "already changed.",
        f"Timer A counts from its latch down to 0 and loads the latch again: {n['pal']['latch']} "
        f"... 0 is {n['pal']['cycles']} cycles, one line. A latch of "
        f"{n['pal']['cycles']} would make a timer of {n['pal']['cycles'] + 1} cycles, "
        "which would drift by a cycle every line.",
        "The slide has to take one cycle less for every byte it is entered later, and "
        "NOPs only give steps of two. $A9 is LDA immediate, and its operand $A9 is the "
        "same instruction again, so from any byte the processor sees LDA #$A9 to the "
        "end; the $A5 at the end is LDA zero page, three cycles, or the operand of the "
        "last LDA #, followed by NOP, $EA: the odd entries and the even ones come out "
        "one cycle apart.",
        f"Late by up to {G.SLIDE + 1}, the branch lands in the slide. Late by "
        f"{G.SLIDE + 2}, it lands on `fixed` itself, one cycle early; by "
        f"{late[-2]} or {late[-1]}, past it, in the middle of the instructions that "
        "follow, which the processor would read as other instructions. tsprites.asm "
        f"has {G.SLIDE_SPRITES} bytes: it corrects 0-{G.SLIDE_SPRITES + 1}.",
        f"Without the bad line, {w} cycles take LDA and CMP to the end of the line after "
        f"the event. The bad line takes {G.BAD_STOLEN} of them, and {w - G.BAD_STOLEN} "
        "cycle is too short for any instruction. So counted.asm aims at the end of the "
        f"next line instead: {w} + {cyc} − {G.BAD_STOLEN} = "
        f"{w + cyc - G.BAD_STOLEN} cycles of its own, and the dash moves a line down.",
        f"CYC becomes {n['ntsc']['cycles']}: {n['ntsc']['nops']} NOPs instead of "
        f"{n['pal']['nops']}, because the first handler's CLI comes further from the "
        f"end of a longer line; the wait before LDA becomes {n['ntsc']['wait']} instead "
        f"of {n['pal']['wait']}; the delay to the dash stays, since the dash is "
        "counted from the start of its line. The tail, the vector and the comparison "
        "do not change.",
        "stable_init starts the timer a fixed number of cycles after sync returns, "
        "and sync returns in the same cycle whatever came before it. The JSR to stable_init comes before "
        "sync, and the RTS after the store: neither is between sync's return and the "
        f"store, which falls in line {st[0]}, cycle {st[1]}, in both programs.",
    ]
