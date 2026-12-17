#!/usr/bin/env python3
"""capF.py -- the programs of appendix F run in VICE.

    python3 capF.py [JOB ...]       (after genF.py and petcat)

Every job loads a BASIC program tokenized by petcat, NAME_bas.prg, and lets
VICE type RUN, as chapter 18's jobs do. The monitor watches the five marks
every program stores after its work ($CFF0-$CFF4) and saves at them the
RAM, Color RAM and the VIC-II's registers, into shots/NAME.bin,
NAME_col.bin and NAME_vic.bin; the photograph is the frame before the
job's frame count, as in every chapter. A job whose marks the monitor never
saw leaves no .bin, and measF.py stops.

The photographs of codes and codes2 are the appendix's two figures; those
of the other three show nothing the appendix needs.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402

# name: frames (RUN comes at about frame 153; the marks came at frames 197,
# 1262, 459, 459 and 3510, the clock of the monitor divided by 19,656)
JOBS = {"ready": 400, "recipes": 1700, "codes": 700, "codes2": 700, "ctrl": 4200}
SHOTS = os.path.join(HERE, "shots")


def take(name, outdir=SHOTS):
    png = os.path.join(outdir, name + ".png")
    files = {s: os.path.abspath(os.path.join(outdir, name + s))
             for s in (".bin", "_col.bin", "_vic.bin")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram",
                 "watch store cff0",
                 f'command 1 "save \\"{files[".bin"]}\\" 0 0000 ffff"',
                 "watch store cff1", 'command 2 "bank io"',
                 "watch store cff2",
                 f'command 3 "save \\"{files["_col.bin"]}\\" 0 d800 dbff"',
                 "watch store cff3",
                 f'command 4 "save \\"{files["_vic.bin"]}\\" 0 d000 d03f"']
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, name + "_bas.prg"), png, "pal", "normal",
                  JOBS[name], extra=("-moncommands", mon))
    return png


def main(names):
    os.makedirs(SHOTS, exist_ok=True)
    for name in JOBS:
        if names and name not in names:
            continue
        print(take(name))


if __name__ == "__main__":
    main(sys.argv[1:])
