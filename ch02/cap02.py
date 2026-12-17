#!/usr/bin/env python3
"""cap02.py -- the photographs of chapter 2.

    python3 cap02.py            (after gen02.py and ACME)

steal.prg in VICE's debug borders, which show the whole frame. dots.prg
in the debug borders on all seven VIC-IIs VICE carries, and dots_sta.prg on the 8565. The rest in the normal borders, on
PAL. Every photograph is taken 250 frames after power-on.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V

FRAMES = 250
# the seven VIC-IIs, by the machine that carries each in VICE
CHIPS = [("pal", "6569R3"), ("palold", "6569R1"), ("palnew", "8565"), ("paln", "6572"),
         ("ntsc", "6567R8"), ("ntscold", "6567R56A"), ("ntscnew", "8562")]
# name, program, machine, borders
JOBS = [("steal_debug", "steal", "pal", "debug"),
        ("regs", "regs", "pal", "normal"),
        ("control", "control", "pal", "normal"),
        ("control_small", "control_small", "pal", "normal")]
JOBS += [(f"mode_{m}", f"mode_{m}", "pal", "normal")
         for m in ("text", "multi", "ecm", "bitmap", "mcbitmap", "sprites")]
JOBS += [(f"dots_{std}", "dots", std, "debug") for std, _chip in CHIPS]
JOBS += [("dots_sta_palnew", "dots_sta", "palnew", "debug"),
         ("dots_sta_pal", "dots_sta", "pal", "debug")]
JOBS += [(f"bank{n}", f"bank{n}", "pal", "normal") for n in range(4)]
JOBS += [("den", "den", "pal", "normal"), ("den_bad", "den_bad", "pal", "normal")]


def main(only=None):
    os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)
    for name, prog, std, borders in JOBS:
        if only and name not in only:
            continue
        V.capture(os.path.join(HERE, prog + ".prg"), os.path.join(HERE, "shots", name + ".png"),
                  std, borders, FRAMES)
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
