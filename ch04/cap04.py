#!/usr/bin/env python3
"""cap04.py -- the photographs of chapter 4, "Hello, VIC".

    python3 cap04.py [JOB ...]      (after gen04.py, ACME and petcat)

Every photograph is taken by tools/vicecap.py, 200 frames after power-on
unless the job says otherwise. Three kinds of job are new here:

  * typed: nothing is loaded; VICE types the lines of gen04.TYPED at the
    READY prompt (-keybuf), as a person would;
  * frames: the same program photographed at several frames, one run each;
    every run is the same run, so the photographs are consecutive frames;
  * watch: the monitor stops the C64 at every write to the addresses of
    gen04.WATCH and prints the line, the cycle and the clock; the job keeps
    that in shots/NAME.log, for meas04.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402
import gen04 as G              # noqa: E402

FRAMES = V.START_FRAMES
TYPED_FRAMES = 400             # VICE types at READY: 3 lines take a while
KEYBUF = "".join(l + r"\n" for l in G.TYPED)
TYPE = ("-keybuf", KEYBUF)
SERIES = range(FRAMES, FRAMES + 20)        # 20 consecutive frames
SEEDS = range(1, 6)

# name, program (None: nothing loaded), machine, borders, frames, options added
JOBS = [("typed", None, "pal", "normal", TYPED_FRAMES, TYPE)]
JOBS += [(f"typed_rev{r}", None, "pal", "normal", TYPED_FRAMES, TYPE + ("-kernalrev", str(r)))
         for r in (1, 2, 3)]
JOBS += [(f"clear_rev{r}", None, "pal", "normal", TYPED_FRAMES,
          ("-keybuf", "".join(l + r"\n" for l in G.CLEARED), "-kernalrev", str(r))) for r in (1, 2, 3)]
JOBS += [("hello", "hello", "pal", "normal", FRAMES, ()),
         ("hello_bas", "hello_bas", "pal", "normal", FRAMES, ()),
         ("pokes_bas", "pokes_bas", "pal", "debug", FRAMES, ()),
         ("sprite", "sprite", "pal", "normal", FRAMES, ()),
         ("sprite_bas", "sprite_bas", "pal", "normal", FRAMES, ()),
         ("bar", "bar", "pal", "normal", FRAMES, ()),
         ("bar_debug", "bar", "pal", "debug", FRAMES, ()),
         ("bar_twice", "bar_twice", "pal", "normal", FRAMES, ()),
         ("bar_twice_debug", "bar_twice", "pal", "debug", FRAMES, ()),
         ("bar_twice_ntsc", "bar_twice", "ntsc", "normal", FRAMES, ()),
         ("bar_twice_ntsc_debug", "bar_twice", "ntsc", "debug", FRAMES, ()),
         ("bar_top", "bar_top", "pal", "normal", FRAMES, ()),
         ("bar_top_debug", "bar_top", "pal", "debug", FRAMES, ())]
JOBS += [(f"{p}_f{f}", p, "pal", "debug", f, ()) for p in ("bar", "bar_irq") for f in SERIES]
# two frames of bar_irq.prg that the watch found (meas04.py checks them): the
# 163rd, where an interrupt swallowed line 150, and the 255th, after one that
# swallowed line 170 of the frame before. A photograph at the cycle limit of
# N frames shows the frame N - 1, counted from 0: the Nth.
GONE, FLOOD = 163, 255
JOBS += [("bar_irq_gone", "bar_irq", "pal", "normal", GONE, ()),
         ("bar_irq_flood", "bar_irq", "pal", "normal", FLOOD, ())]
# five starts left to chance, as in chapter 3: no fixed seed of VICE's own,
# autostart's random delay on, and a seed of the job's own
RANDOM = ("+autostart-delay-random", "-seed")
JOBS += [(f"bar_seed{s}", "bar", "pal", "debug", FRAMES, ("-seed", str(s)), RANDOM) for s in SEEDS]
WATCH_FRAMES = {"bar": SERIES[-1], "bar_irq": 1250}
# the watches: the photograph is a by-product, the log is the measurement
for p in G.WATCH:
    for prog in ([p, p + "_bas"] if p in G.BASIC and p != "pokes" else
                 [p + "_bas"] if p == "pokes" else [p]):
        JOBS.append((f"watch_{prog}", prog, "pal", "debug", WATCH_FRAMES.get(p, FRAMES),
                     ("-moncommands", os.path.join(HERE, f"watch_{p}.txt"))))


def run(job):
    name, prog, std, borders, frames, extra, *drop = job
    drop = drop[0] if drop else ()
    png = os.path.join(HERE, "shots", name + ".png")
    V.capture(os.path.join(HERE, prog + ".prg") if prog else None, png, std, borders,
              frames, extra=extra, drop=drop)
    return name


def main(args):
    os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)
    for job in JOBS:
        if not args or job[0] in args or any(job[0].startswith(a.rstrip("*")) for a in args if a.endswith("*")):
            print(run(job), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
