#!/usr/bin/env python3
"""cap24.py -- the photographs of chapter 24, "Opening the borders: top,
bottom, and sides", and the clock of every write that opens one.

    python3 cap24.py [JOB ...]      (after gen24.py and ACME)

The monitor prints the clock at `start`, at the first instruction of every
handler (`irq`, `irq2`) and at `frame` (open.asm's loop), and at every store
to $D011, $D016, $3FFF and $39FF. The photograph is the last frame VICE
drew: in the debug geometry, where line 0 is row 0 and every cycle of a line
is eight pixels, and for two programs also in the normal one, the part of
the frame VICE shows as a monitor would.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch22"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402
import cap22 as C22            # noqa: E402

BREAKS = ["start", "irq", "irq2", "frame"]
WATCH = ["d011", "d016", "3fff", "39ff"]

# name: (program, frames, standard, geometry). Every program starts in frame
# 151 or a little later; the photograph is the last frame VICE drew, frames - 1
JOBS = {"closed": ("closed", 170, "pal", "debug"),
        "topbottom": ("topbottom", 170, "pal", "debug"),
        "early": ("early", 170, "pal", "debug"),
        "late": ("late", 170, "pal", "debug"),
        "ghost": ("ghost", 170, "pal", "debug"),
        "ghostecm": ("ghostecm", 170, "pal", "debug"),
        "sidecycle": ("sidecycle", 170, "pal", "debug"),
        "sidetext": ("sidetext", 170, "pal", "debug"),
        "sides": ("sides", 170, "pal", "debug"),
        "sidesta": ("sidesta", 170, "pal", "debug"),
        "open": ("open", 170, "pal", "debug"),
        "opennormal": ("open", 170, "pal", "normal"),
        "xedge": ("xedge", 170, "pal", "debug"),
        "sidecycle65": ("sidecycle65", 200, "ntsc", "debug"),
        "sidecycle64": ("sidecycle64", 200, "ntscold", "debug"),
        "open65": ("open65", 200, "ntsc", "debug"),
        "open64": ("open64", 200, "ntscold", "debug"),
        "open65normal": ("open65", 200, "ntsc", "normal")}


def labels(prog):
    old = C22.HERE
    C22.HERE = HERE
    try:
        return C22.labels(prog)
    finally:
        C22.HERE = old


def take(name, outdir):
    import tempfile
    prog, n, std, geometry = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(prog)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram"]
        lines += [f"break exec {lab[b]:04x}" for b in BREAKS if b in lab]
        lines += [f"watch store {a}" for a in WATCH]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, std, geometry, n,
                  extra=("-moncommands", mon))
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
