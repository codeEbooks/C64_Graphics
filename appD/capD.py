#!/usr/bin/env python3
"""capD.py -- the photographs of appendix D.

    python3 capD.py [NAME...]          (after genD.py and ACME)

grid.prg on the seven VIC-IIs of tools/vicecap.py: pal (6569), palold
(6569R1), palnew (8565), ntsc (6567R8), ntscold (6567R56A), ntscnew (8562)
and paln (6572). On each, two photographs with VICE's own model of the chip
(-VICIIintpal), as chapter 7 took them of bars.prg: in colour, and with the
saturation at 0, what a monochrome monitor shows. And one with the book's
palette, pepto-pal, on the 6569: the photograph of the gallery, and the
check that every cell holds the two colours the program gave it.

Every photograph is taken 250 frames after power-on, in the normal borders.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V

FRAMES = 250
GREY = ["-VICIIsaturation", "0"]
MACHINES = ["pal", "palold", "palnew", "ntsc", "ntscold", "ntscnew", "paln"]
CHIP = {"pal": "6569", "palold": "6569R1", "palnew": "8565", "ntsc": "6567R8",
        "ntscold": "6567R56A", "ntscnew": "8562", "paln": "6572"}

# name, machine, palette (None: VICE's model of the chip), extra options
JOBS = [("grid", "pal", "pepto-pal", [])]
for m in MACHINES:
    JOBS += [(f"grid_int_{m}", m, None, []), (f"grid_int_{m}_grey", m, None, GREY)]


def main(only=None):
    os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)
    for name, std, pal, extra in JOBS:
        if only and name not in only:
            continue
        V.capture(os.path.join(HERE, "grid.prg"), os.path.join(HERE, "shots", name + ".png"),
                  std, "normal", FRAMES, pal, extra)
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
