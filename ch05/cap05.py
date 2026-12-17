#!/usr/bin/env python3
"""cap05.py -- the photographs of chapter 5, "The frame, measured".

    python3 cap05.py [JOB ...]      (after gen05.py and ACME)

Every photograph is taken by tools/vicecap.py. An instrument's photograph is
taken once it has printed its report: the number of frames each one needs
is below, counted from power-on, with room to spare (the report then stands
still on the screen). The three chips are the machines of vicecap.py:
"pal" (6569), "ntsc" (6567R8) and "ntscold" (6567R56A).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402
import gen05 as G              # noqa: E402

CHIPS = list(G.CHIPS)
# frames until each report is on the screen, by chip
RASTER_FRAMES = {"pal": 4000, "ntsc": 4700, "ntscold": 4800}
TOD_FRAMES = {"pal": 3300, "ntsc": 3900, "ntscold": 4000}
REPORT_FRAMES = 300                     # vernier, den_*: done within a second
LOCK_FRAMES = {"pal": 600, "ntsc": 700, "ntscold": 700}

# name, program, machine, borders, frames, options added
JOBS = []
for c in CHIPS:
    JOBS += [(f"raster_{c}", "raster", c, "normal", RASTER_FRAMES[c], ()),
             (f"vernier_{c}", "vernier", c, "normal", REPORT_FRAMES, ()),
             (f"tod_{c}", "tod", c, "normal", TOD_FRAMES[c], ())]
    JOBS += [(f"lock_{p}", f"lock_{p}", c, "normal", LOCK_FRAMES[c], ()) for p in G.LOCKS[c]]
    JOBS += [(f"{w}_{c}", w, c, "debug", V.START_FRAMES, ()) for w in G.WINDOWS]
JOBS += [(f"{w}", w, "pal", "normal", V.START_FRAMES, ()) for w in G.WINDOWS]
JOBS += [("covered", "covered", "pal", "normal", V.START_FRAMES, ()),
         ("covered_debug", "covered", "pal", "debug", V.START_FRAMES, ())]
JOBS += [(name, name, "pal", "normal", REPORT_FRAMES, ()) for name in G.INSTRUMENTS]
JOBS += [(name, name, "pal", "normal", V.START_FRAMES, ())
         for name in ("screen_cleared", "screen_set")]
JOBS += [(name, name, "pal", "normal", V.START_FRAMES, ()) for name in G.BOXES]
JOBS += [(f"{name}_debug", name, "pal", "debug", V.START_FRAMES, ()) for name in G.BOXES]
# what each view of VICE keeps of the same frame (5.5): box.prg three ways, twice
# (box and box_debug are the PAL normal and debug views)
JOBS += [(f"box_{b}_{c}", "box", c, b, V.START_FRAMES, ())
         for c in ("pal", "ntsc") for b in ("normal", "full", "debug")
         if (c, b) not in (("pal", "normal"), ("pal", "debug"))]


def main(names):
    os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)
    for name, prg, std, borders, frames, extra in JOBS:
        if names and name not in names:
            continue
        png = os.path.join(HERE, "shots", name + ".png")
        V.capture(os.path.join(HERE, prg + ".prg"), png, std, borders, frames, extra=extra)
        print(png)


if __name__ == "__main__":
    main(sys.argv[1:])
