#!/usr/bin/env python3
"""capE.py -- the tests of appendix E run on each of VICE's seven C64s.

    python3 capE.py [tests] [irq] [MACHINE...]

The machines are tools/vicecap.py's: pal (6569), palold (6569R1), palnew
(8565), ntsc (6567R8), ntscold (6567R56A), ntscnew (8562) and paln (6572).
Each runs two programs: cycles.prg (the screen off) and bus.prg (the
screen on); and then irq.prg.

tools/perform.py stops the machine at `pass`, once after each of the 199
tests, and asks VICE's binary monitor for the CPU history since the stop
before: every instruction the processor executed, with the clock of the
cycle in which it read the opcode (VICE moves that clock on past any cycle
the processor waited for the bus there) and the registers as they were
when it began. Of that history only what measE.py needs is kept, for every
turn of a test:

  * the turn's look at RASTER that saw the line it waited for: the clock of
    the read (the CMP's fourth cycle) and how many cycles before it the
    look that did not see it was made (0 if there was none); and the count
    of CIA 1's timer A, a line long, that the program read just after;
  * every instruction from the slide's RTS to the next turn's INC DVEC:
    the turn's timed path, the instruction, and what follows it; for each,
    its address, the cycles from the one before (for the first, from the
    poll's RTS), P, X and Y.
  * the clock of the poll's RTS, from which the first of those cycles count.

The same for the first look of all, which only sets the program's table of
corrections; it has no test after it.

All of it goes to shots/tests.json; measE.py makes the cycles out of it.

irq.prg (capE.py irq) goes to shots/irq.json the same way; its windows go
on past INC DVEC until the interrupt has been taken, and of the
interrupt's own instructions keep only the first, at $FF48.
"""
import json
import os
import re
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import perform as P             # noqa: E402
import vicecap as V             # noqa: E402
import genE as G                # noqa: E402

SHOTS = os.path.join(HERE, "shots")
MACHINES = ["pal", "palold", "palnew", "ntsc", "ntscold", "ntscnew", "paln"]
FRAMES = 1500                   # autostart waits 20 s: 1,200 NTSC frames
HISTORY = 65535                 # VICE keeps this many instructions (-monchislines)
A, X, Y, PC, SP, FL = 0, 1, 2, 3, 4, 5      # the binary monitor's register numbers
CMP_ABS = 0xCD
ROM = 0xE000                    # the KERNAL: the interrupt's entry and exit
KERNAL_IRQ = 0xFF48             # where $FFFE points: the entry's first instruction
RUNS = {"tests.json": ["cycles", "bus"], "irq.json": ["irq"]}


def labels(name):
    out = {}
    for line in open(os.path.join(HERE, f"{name}.lbl")):
        m = re.match(r"\s*(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def history(m, count):
    """the last `count` instructions, oldest first: (pc, clock, opcode, a, x,
    y, p), the registers as they were when the instruction began"""
    body = m.request(P.CPU_HISTORY, struct.pack("<BI", 0, count))
    n, at, out = struct.unpack("<I", body[:4])[0], 4, []
    for _ in range(n):
        size = body[at]
        item = body[at + 1:at + 1 + size]
        regs = struct.unpack("<H", item[:2])[0]
        reg = {}
        for r in range(regs):
            rsize, rid, val = struct.unpack("<BBH", item[2 + 4 * r:6 + 4 * r])
            assert rsize == 3
            reg[rid] = val
        clock = struct.unpack("<Q", item[-13:-5])[0]
        out.append((reg[PC], clock, item[-4], reg[A], reg[X], reg[Y], reg[FL]))
        at += 1 + size
    return out


def reduce(entries, lab, irq=False):
    """the turns, out of the whole history; and the first look, which only
    set the timer's table. For irq.prg the window goes on until the
    interrupt has come and gone: of its instructions only the first, at
    $FF48, is kept"""
    ends = {lab[f"n{num:03d}"] for num, *_ in (G.irq_tests() if irq else G.tests())}

    def handler(pc):
        return irq and (pc >= ROM or lab["irq"] <= pc < lab["irqend"])
    poll, phase, back, slidend = lab["poll"], lab["phase"], lab["back"], lab["slidend"]
    turns, first, k = [], None, 0
    while k < len(entries):
        if entries[k][0] != back:
            k += 1
            continue
        i = k
        while entries[i][0] != phase:
            i -= 1
        cmp_ = entries[i - 2]
        assert cmp_[0] == poll and cmp_[2] == CMP_ABS
        assert entries[i - 1][1] - cmp_[1] == 4, "a look waited"
        read = cmp_[1] + 3
        before = entries[i - 4] if entries[i - 4][0] == poll else None
        gap = read - (before[1] + 3) if before else 0
        count = entries[i + 1][4]          # X after LDX TA_LO
        if entries[k + 2][0] != lab["delay"]:
            assert first is None
            first = [read, gap, count]
            k += 1
            continue
        # the timed path: from the slide's RTS to INC DVEC
        j = k + 1
        while entries[j][0] != slidend:
            j += 1
        win, last, came, reached = [], entries[k][1], not irq, False
        while True:
            e = entries[j]
            assert e[0] != back, "a turn without its interrupt"
            if not handler(e[0]) or e[0] == KERNAL_IRQ:
                win.append(f"{e[0]:x}:{e[1] - last:x}:{e[6]:x}:{e[4]:x}:{e[5]:x}")
                last = e[1]
            came = came or e[0] == KERNAL_IRQ
            reached = reached or e[0] in ends
            if came and reached and not handler(e[0]):
                break
            j += 1
        turns.append([read, gap, count, entries[k][1], " ".join(win)])
        k = j
    return turns, first


def run(machine, name):
    lab = labels(name)
    got, last, got_passes = [], [0], []

    def act(n, m):
        got_passes.append(n)
        now = m.clock()
        count = min(HISTORY, (now - last[0]) // 4 + 64)
        while True:             # enough to reach back to the stop before
            h = history(m, count)
            if not last[0] or h[0][1] <= last[0] or count == HISTORY:
                break
            count = min(HISTORY, 2 * count)
        assert not last[0] or h[0][1] <= last[0], "the history was too short"
        got.extend(e for e in h if e[1] > last[0])
        last[0] = now
    tmp = tempfile.mkdtemp(prefix="capE-")
    png = os.path.join(tmp, f"{name}_{machine}.png")
    P.run(os.path.join(HERE, f"{name}.prg"), png, FRAMES, lab["pass"], act,
          standard=machine, extra=["-monchislines", str(HISTORY)])
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    turns, first = reduce(got, lab, name == "irq")
    assert len(got_passes) == len(G.irq_tests() if name == "irq" else G.tests()), \
        (machine, name, len(got_passes))
    return dict(first=first, turns=turns)


def main(argv):
    os.makedirs(SHOTS, exist_ok=True)
    files = [f for f in RUNS if f.split(".")[0] in argv] or list(RUNS)
    machines = [a for a in argv if a in MACHINES]
    for f in files:
        path = os.path.join(SHOTS, f)
        res = json.load(open(path)) if os.path.exists(path) and machines else {}
        for machine in machines or MACHINES:
            res[machine] = dict(model=V.MODEL[machine],
                                **{name: run(machine, name) for name in RUNS[f]})
            print(machine, {name: len(res[machine][name]["turns"]) for name in RUNS[f]})
        with open(path, "w") as fh:
            json.dump({k: res[k] for k in MACHINES if k in res}, fh, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1:])
