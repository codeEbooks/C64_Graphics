#!/usr/bin/env python3
"""cap01.py -- the photographs of chapter 1.

    python3 cap01.py            (after gen01.py and ACME)

beam.prg and beam_slow.prg are photographed in VICE's debug borders, which
show the whole frame, at two frames in a row: the second tells whether the
picture stands still. lines.prg on the three machines whose frames differ.
The rest in the normal borders, on PAL.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V

FRAMES = 250
# name, program, machine, borders, frames
JOBS = [("beam", "beam", "pal", "normal", FRAMES),
        ("beam_debug", "beam", "pal", "debug", FRAMES),
        ("beam_debug_next", "beam", "pal", "debug", FRAMES + 1),
        ("beam_ntsc_debug", "beam", "ntsc", "debug", FRAMES),
        ("beam_ntsc_debug_next", "beam", "ntsc", "debug", FRAMES + 1),
        ("beam_ntscold_debug", "beam", "ntscold", "debug", FRAMES),
        ("beam_slow_debug", "beam_slow", "pal", "debug", FRAMES),
        ("beam_slow_debug_next", "beam_slow", "pal", "debug", FRAMES + 1),
        ("lines_pal", "lines", "pal", "normal", FRAMES),
        ("lines_ntsc", "lines", "ntsc", "normal", FRAMES),
        ("lines_ntscold", "lines", "ntscold", "normal", FRAMES)]
JOBS += [(p, p, "pal", "normal", FRAMES) for p in ("bits", "pairs", "cells", "erase", "erase_bad")]


def main(only=None):
    os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)
    for name, prog, std, borders, frames in JOBS:
        if only and name not in only:
            continue
        V.capture(os.path.join(HERE, prog + ".prg"), os.path.join(HERE, "shots", name + ".png"),
                  std, borders, frames)
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
