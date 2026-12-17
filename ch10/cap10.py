#!/usr/bin/env python3
"""cap10.py -- the photographs of chapter 10, "Multicolour and extended
background", the memory and the registers behind them, and the clock of
every measured piece.

    python3 cap10.py [JOB ...]      (after gen10.py and ACME)

The method of chapters 8 and 9 (ch09/cap09.py), with one thing more: at
`done_vic` the monitor saves the VIC-II's registers, $D000-$D03F, in
shots/NAME_vic.bin, so that the model takes the mode and the colours from
the chip itself. The monitor reads them without side effects: $D01F, which
a read by the processor empties, keeps its value, and the programs keep
their own reading of it too, at `hits`.

hide runs for ever, once a frame: it saves its memory before the loop and
is photographed with the normal borders and with those of the debug view.
VICE prints a stop of the monitor late, with the next one: the loop is
traced at `frame` as well, so that the stop at `show` is always printed.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402

FRAMES = 250                   # every program that ends has long finished by then
LOOP = 300                     # hide: long after it began (RUN is near frame 153)
INV = ["inv_text", "inv_den", "inv_ecm_mcm", "inv_ecm_bmm", "inv_ecm_bmm_mcm"]

# name: (program, borders, frames, save the memory?, labels traced)
JOBS = {"cells": ("cells", "normal", FRAMES, True, ["start"]),
        "mcroom": ("mcroom", "normal", FRAMES, True, ["start", "draw", "draw_end"]),
        "behind": ("behind", "normal", FRAMES, True, ["start"]),
        "menu": ("menu", "normal", FRAMES, True, ["start", "move", "move_end"]),
        "kernal_mcm": ("kernal_mcm", "normal", FRAMES, True, ["start"]),
        "kernal_ecm": ("kernal_ecm", "normal", FRAMES, True, ["start"])}
for _n in INV:
    JOBS[_n] = (_n, "normal", FRAMES, True, ["start", "work", "work_end"])
JOBS.update({"hide": ("hide", "normal", LOOP, True, ["start", "frame", "blank", "show"]),
             "hide_debug": ("hide", "debug", LOOP, False, ["start", "frame", "blank", "show"]),
             "broken": ("broken", "normal", FRAMES, True, ["start", "draw", "draw_end"])})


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
    prog, borders, frames, save, trace = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(prog)
    files = {s: os.path.abspath(os.path.join(outdir, name + s)) for s in (".bin", "_col.bin",
                                                                          "_vic.bin")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram"]
        if save:
            lines += [f"break exec {lab['done']:04x}",
                      f'command 1 "save \\"{files[".bin"]}\\" 0 0000 ffff"',
                      f"break exec {lab['done_io']:04x}", 'command 2 "bank io"',
                      f"break exec {lab['done_col']:04x}",
                      f'command 3 "save \\"{files["_col.bin"]}\\" 0 d800 dbff"',
                      f"break exec {lab['done_vic']:04x}",
                      f'command 4 "save \\"{files["_vic.bin"]}\\" 0 d000 d03f"']
        lines += [f"break exec {lab[t]:04x}" for t in trace]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", borders, frames,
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
