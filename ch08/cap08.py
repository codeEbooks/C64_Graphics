#!/usr/bin/env python3
"""cap08.py -- the photographs of chapter 8, "Standard character mode", the
memory behind them and the clock of every measured call.

    python3 cap08.py [JOB ...]      (after gen08.py and ACME)

Every photograph is taken by tools/vicecap.py on the 6569. A program that
ends at `done` (gen08.done) has its memory saved by VICE's monitor: at
`done` the 64 KB of RAM (`bank ram`, `save`) to shots/NAME.bin, at `done_io`
the monitor turns to the I/O (`bank io`), and at `done_col` it saves Color
RAM's 1,024 places to shots/NAME_col.bin. Each of the three instructions
runs once. A breakpoint with no command, at `start` and at every label of a
measured call, prints the clock of the cycle in which the processor is about
to run it, in the log beside the photograph.

The clears run for ever, once a frame: they are photographed with the
borders of the debug view, all 312 lines, so that the black band of the
border shows how long each one takes.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402
import gen08 as G              # noqa: E402

FRAMES = 250                   # every program has long finished by then
CLEAR_FRAMES = 300             # the clears: long after they began (RUN is near frame 153)

# name: (borders, frames, save the memory?, labels traced)
JOBS = {"codes": ("normal", FRAMES, True, ["start"]),
        "codes_lower": ("normal", FRAMES, True, ["start"]),
        "petscii": ("normal", FRAMES, True, ["start"]),
        "cells": ("normal", FRAMES, True,
                  ["start", "table", "table_end", "times", "times_end"]),
        "print": ("normal", FRAMES, True,
                  ["start"] + [x for n, _w in G.SPANS for x in (n, n + "_end")]),
        "box": ("normal", FRAMES, True,
                ["start"] + [x for b in G.BOXES for x in (b[0], b[0] + "_end")]),
        "title": ("normal", FRAMES, True, ["start"]),
        "broken": ("normal", FRAMES, True, ["start"])}
for how in G.CLEAR:
    JOBS[f"clear_{how}"] = ("debug", CLEAR_FRAMES, False, ["start", "go", "back"])


def labels(prog):
    """every label of a program, from ACME's list of symbols: {name: address}"""
    out = {}
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["acme", "-f", "cbm", "-l", os.path.join(td, "s"), "-o",
                        os.path.join(td, "p"), prog + ".asm"], cwd=HERE, check=True)
        for line in open(os.path.join(td, "s")):
            k, _, v = line.partition("=")
            if v:
                out[k.strip()] = int(v.split(";")[0].strip().lstrip("$"), 16)
    return out


def take(name, outdir):
    borders, frames, save, trace = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(name)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram"]
        n = 0
        if save:
            ram = os.path.abspath(os.path.join(outdir, name + ".bin"))
            col = os.path.abspath(os.path.join(outdir, name + "_col.bin"))
            for f in (ram, col):
                if os.path.exists(f):
                    os.remove(f)
            lines += [f"break exec {lab['done']:04x}",
                      f'command {n + 1} "save \\"{ram}\\" 0 0000 ffff"',
                      f"break exec {lab['done_io']:04x}", f'command {n + 2} "bank io"',
                      f"break exec {lab['done_col']:04x}",
                      f'command {n + 3} "save \\"{col}\\" 0 d800 dbff"']
        lines += [f"break exec {lab[t]:04x}" for t in trace]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, name + ".prg"), png, "pal", borders, frames,
                  extra=("-moncommands", mon))
    return png


def main(names):
    out = os.path.join(HERE, "shots")
    os.makedirs(out, exist_ok=True)
    for name in JOBS:
        if names and name not in names:
            continue
        print(take(name, out))


if __name__ == "__main__":
    main(sys.argv[1:])
