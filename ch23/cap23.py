#!/usr/bin/env python3
"""cap23.py -- the photographs of chapter 23.

    python3 cap23.py            (after gen23.py and ACME)

Every photograph is taken 250 frames after power-on with the book's palette,
in the normal borders (what a television shows) or in VICE's debug borders,
which show the whole line, 8 pixels for each of its cycles, and the whole
frame, one row for each raster line. moving.prg is photographed twice, 25
frames apart, and bars.prg on the two NTSC machines too.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V

FRAMES = 250
MOVING_LATER = 25               # the second photograph of moving.prg

# name, program, machine, borders, frames
JOBS = []
for prog in ("bars", "bars_mid", "bars_bad", "naive", "behind", "full", "inline", "sky"):
    JOBS += [(prog, prog, "pal", "normal", FRAMES)]
for prog in ("bars", "bars_mid", "bars_bad", "naive", "behind", "full", "inline", "sky"):
    JOBS += [(f"{prog}_debug", prog, "pal", "debug", FRAMES)]
JOBS += [("moving", "moving", "pal", "normal", FRAMES),
         ("moving_later", "moving", "pal", "normal", FRAMES + MOVING_LATER),
         ("moving_debug", "moving", "pal", "debug", FRAMES)]
# On NTSC: the PAL program on both NTSC chips, and the program counted for NTSC
JOBS += [("bars_on_ntsc", "bars", "ntsc", "normal", FRAMES),
         ("bars_on_ntsc_debug", "bars", "ntsc", "debug", FRAMES),
         ("bars_on_ntscold", "bars", "ntscold", "normal", FRAMES),
         ("bars_on_ntscold_debug", "bars", "ntscold", "debug", FRAMES),
         ("bars_ntsc", "bars_ntsc", "ntsc", "normal", FRAMES),
         ("bars_ntsc_debug", "bars_ntsc", "ntsc", "debug", FRAMES)]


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
