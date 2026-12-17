#!/usr/bin/env python3
"""cap22.py -- the photographs of chapter 22, "A stable raster: jitter, the
double interrupt, and the timer", and the clock of every dash.

    python3 cap22.py [JOB ...]      (after gen22.py and ACME)

The monitor prints the clock at `start`, at the first instruction of every
handler (`irq`, and `irq2` where there is one), at `fixed` after the timer's
slide, and at every store to $D021: the dash's black and its white. The
photograph is the last frame VICE drew, in the debug geometry, where line 0
is the photograph's row 0 and every cycle of a line is eight pixels.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402

BREAKS = ["start", "irq", "irq2", "slide", "fixed"]

# name: (program, frames, standard). Every program starts in frame 151 or a
# little later; the photograph is the last frame VICE drew, frames - 1
JOBS = {"ragged": ("ragged", 200, "pal"),
        "double": ("double", 200, "pal"),
        "stable": ("stable", 200, "pal"),
        "timer": ("timer", 200, "pal"),
        "badline": ("badline", 200, "pal"),
        "counted": ("counted", 200, "pal"),
        "sprites": ("sprites", 200, "pal"),
        "tsprites": ("tsprites", 200, "pal"),
        "stable65": ("stable65", 230, "ntsc"),
        "timer65": ("timer65", 230, "ntsc"),
        "stable64": ("stable64", 230, "ntscold"),
        "timer64": ("timer64", 230, "ntscold"),
        "keep": ("keep", 200, "pal")}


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


def take(name, outdir, frames=None):
    prog, n, std = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(prog)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram"]
        lines += [f"break exec {lab[b]:04x}" for b in BREAKS if b in lab]
        lines += ["watch store d021", "watch store dc0e"]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, std, "debug",
                  frames or n, extra=("-moncommands", mon))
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
