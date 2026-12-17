#!/usr/bin/env python3
"""cap07.py -- the photographs of chapter 7.

    python3 cap07.py            (after gen07.py and ACME)

Every photograph is taken 250 frames after power-on, in the normal borders.
Three kinds:

  * with the book's palette, pepto-pal, as every photograph of the book;
  * with other palettes VICE carries, to compare them (bars only);
  * with VICE's own model of each VIC-II (-VICIIintpal), in colour and with
    the saturation at 0: what a monochrome monitor shows.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V

FRAMES = 250
GREY = ["-VICIIsaturation", "0"]
# the six VIC-IIs, by the machine that carries each in VICE
CHIPS = [("palold", "6569R1"), ("pal", "6569"), ("palnew", "8565"),
         ("ntscold", "6567R56A"), ("ntsc", "6567"), ("ntscnew", "8562")]
OTHER_PALETTES = ["colodore", "community-colors", "frodo", "vice"]

# name, program, machine, palette (None: VICE's model of the chip), extra options
JOBS = [("bars", "bars", "pal", "pepto-pal", [])]
JOBS += [(f"bars_{p}", "bars", "pal", p, []) for p in OTHER_PALETTES]
for std, chip in CHIPS:
    JOBS += [(f"bars_int_{std}", "bars", std, None, []),
             (f"bars_int_{std}_grey", "bars", std, None, GREY)]
JOBS += [("bars_crt", "bars", "pal", "pepto-pal", ["-VICIIfilter", "1"])]
for prog in ("ramp", "ramp_bad", "mix", "text", "pic"):
    JOBS += [(prog, prog, "pal", "pepto-pal", []),
             (f"{prog}_grey", prog, "pal", None, GREY)]


def main(only=None):
    os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)
    for name, prog, std, pal, extra in JOBS:
        if only and name not in only:
            continue
        V.capture(os.path.join(HERE, prog + ".prg"), os.path.join(HERE, "shots", name + ".png"),
                  std, "normal", FRAMES, pal, extra)
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
