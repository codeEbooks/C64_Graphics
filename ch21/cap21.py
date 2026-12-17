#!/usr/bin/env python3
"""cap21.py -- the photographs of chapter 21.

    python3 cap21.py [NAME ...]     (after gen21.py and ACME)

The meters and cost.prg in the normal borders: their report is on the
screen. crooked.prg and level.prg in VICE's debug borders, which show the
whole frame: the bands are in the border and the hidden cycles as well as
in the window. ntsc and ntsc8 on the NTSC machine, everything else on PAL.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V
import gen21 as G

# name: (program, machine, borders, frames)
JOBS = {"cost": ("cost", "pal", "normal", 230)}
for _n, (_std, *_rest) in G.METERS.items():
    JOBS[_n] = (_n, _std, "normal", 260 if _std == "pal" else 300)
JOBS.update({"crooked": ("crooked", "pal", "debug", 220),
             "level": ("level", "pal", "debug", 220)})


def take(name, outdir):
    prog, std, borders, frames = JOBS[name]
    return V.capture(os.path.join(HERE, prog + ".prg"), os.path.join(outdir, name + ".png"),
                     std, borders, frames)


def main(only=None):
    out = os.path.join(HERE, "shots")
    os.makedirs(out, exist_ok=True)
    for name in JOBS:
        if not only or name in only:
            take(name, out)
            print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
