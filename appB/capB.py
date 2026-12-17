#!/usr/bin/env python3
"""capB.py -- the programs of appendix B run on each of VICE's seven C64s.

    python3 capB.py [MACHINE...]

The machines are tools/vicecap.py's: pal (6569), palold (6569R1), palnew
(8565), ntsc (6567R8), ntscold (6567R56A), ntscnew (8562) and paln (6572).

The six sleds (alone, alone3, stairs, stairs3, alternate, alternate3):
tools/perform.py stops the machine at `pass`, once after the reads of RASTER
and once after the sled, and asks VICE's binary monitor for the CPU history:
the last instructions the processor executed, each with a clock. The clock
is that of the cycle in which the processor read the opcode: VICE moves it
on past any cycle the processor waited for the bus there. Of the sled's NOPs
only what is needed is kept: the first one's clock and, for every NOP that
did not take two cycles, its place in the sled and its cycles; of the reads
of RASTER, the first one's clock and the bytes read (the history keeps A as
each instruction began: what the LDA before it read).

tables.prg: perform.py stops it once, at `done`, and reads the bytes it left
at RESULT: the chip detect.inc named, and that chip's entry of every table of
timing.inc.

All of it goes to shots/sled.json; measB.py makes the cycles of each line
out of it, and checks the tables against what it measured.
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
import genB as G                # noqa: E402

SHOTS = os.path.join(HERE, "shots")
MACHINES = ["pal", "palold", "palnew", "ntsc", "ntscold", "ntscnew", "paln"]
PROGRAMS = list(G.PROGRAMS)     # alone, alone3, stairs, stairs3, alternate, alternate3
FRAMES = 1400                   # autostart waits 20 s: 1,200 NTSC frames
NOP = 0xEA
A, PC = 0x00, 0x03              # the binary monitor's numbers for A and the PC
LDA_ABS, BIT_ZP = 0xAD, 0x24


def labels(name):
    out = {}
    for line in open(os.path.join(HERE, f"{name}.lbl")):
        m = re.match(r"\s*(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def history(m, count):
    """the last `count` instructions, oldest first: (pc, clock, opcode, a),
    with A as it was when the instruction began"""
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
        out.append((reg[PC], clock, item[-4], reg[A]))
        at += 1 + size
    return out


def squeeze(entries, first, count):
    """the sled's NOPs: the first one's clock and the ones that took more than
    two cycles, as [place in the sled, cycles]"""
    nops = [(pc, c) for pc, c, _op, _a in entries if first <= pc < first + count]
    assert [pc for pc, _c in nops] == list(range(first, first + count)), "not one sled"
    assert all(op == NOP for pc, _c, op, _a in entries if first <= pc < first + count)
    clocks = [c for _pc, c in nops]
    long = [[k, b - a] for k, (a, b) in enumerate(zip(clocks, clocks[1:])) if b - a != 2]
    return dict(first=clocks[0], nops=len(clocks), long=long)


def lines_read(entries, first, count):
    """the reads of RASTER: the clock of each read (the fourth cycle of its
    LDA) and what it read, which the history shows as A when the next
    instruction began"""
    at = [k for k, e in enumerate(entries) if first <= e[0] < first + count]
    ops = [entries[k][2] for k in at]
    assert ops == [LDA_ABS, LDA_ABS, BIT_ZP] * (len(at) // 3), "not the reads"
    clocks = [entries[k][1] for k in at]
    assert [b - a for a, b in zip(clocks, clocks[1:])] == ([4, 4, 3] * len(at))[:len(at) - 1], \
        "a read waited"
    lda = [k for k in at if entries[k][2] == LDA_ABS]
    return dict(first=clocks[0], values=[entries[k + 1][3] for k in lda])


def run(machine, name):
    lab = labels(name)
    got = []

    def act(n, m):
        if n == 0:
            got.append(lines_read(history(m, 3 * G.GROUPS + 8), lab["reads"],
                                  8 * G.GROUPS))
        else:
            got.append(squeeze(history(m, G.NOPS + 8), lab["sled"], G.NOPS))
    tmp = tempfile.mkdtemp(prefix="capB-")
    png = os.path.join(tmp, f"{name}_{machine}.png")
    P.run(os.path.join(HERE, f"{name}.prg"), png, FRAMES, lab["pass"], act,
          standard=machine)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    assert len(got) == 2, (machine, name, len(got))
    return dict(reads=got[0], sled=got[1])


def tables(machine):
    lab = labels("tables")
    got = []

    def act(n, m):
        got.append(m.mem(G.RESULT, G.RESULT + len(G.result_layout()) - 1))
    tmp = tempfile.mkdtemp(prefix="capB-")
    png = os.path.join(tmp, f"tables_{machine}.png")
    P.run(os.path.join(HERE, "tables.prg"), png, FRAMES, lab["done"], act,
          standard=machine)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    assert len(got) == 1, (machine, len(got))
    return got[0].hex()


def main(argv):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, "sled.json")
    res = json.load(open(path)) if os.path.exists(path) and argv else {}
    for machine in argv or MACHINES:
        res[machine] = dict(model=V.MODEL[machine],
                            **{name: run(machine, name) for name in PROGRAMS},
                            tables=tables(machine))
        print(machine, {k: len(res[machine][k]["sled"]["long"]) for k in PROGRAMS})
    with open(path, "w") as fh:
        json.dump({k: res[k] for k in MACHINES if k in res}, fh, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1:])
