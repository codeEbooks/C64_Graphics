#!/usr/bin/env python3
"""cap25.py -- the photographs of chapter 25, "One program, three chips:
PAL, NTSC, and how to tell", on the seven VIC-IIs VICE carries.

    python3 cap25.py [JOB ...]      (after gen25.py and ACME)

The monitor prints the clock at `start` and at every store the job watches:
detect.inc's answers, the timer values of fetch.asm, the writes of the
kernels. The KERNAL jobs run no program at all: the machine sits at READY.,
and the monitor stops at $EA31, where the KERNAL's interrupt handler begins,
every time the KERNAL's timer runs out. The photograph is the last frame
VICE drew, in the normal geometry (what a television shows) or the debug one
(the whole frame: line 0 is row 0, every cycle is eight pixels).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch22"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402
import cap22 as C22            # noqa: E402

ALL = ["pal", "palold", "palnew", "ntsc", "ntscold", "ntscnew", "paln"]
FOUR = ["pal", "ntsc", "ntscold", "paln"]
FETCH = {"pal": "fetch", "ntsc": "fetch65", "ntscold": "fetch64", "paln": "fetchdrean"}
# the programs start about frame 151 on PAL and 182 on NTSC (chapter 16);
# FRAMES gives them time to finish what they report
FRAMES = {"detect": 240, "speed": 440, "fetch": 260, "greydot": 240, "sides": 240,
          "kernal": 240}
DETECT_WATCH = ["dlines", "dlines+1", "dcount", "dcount+1", "dcyc", "dchip"]

# name: (program, frames, standard, geometry, breaks, watches). A program
# with a slash is another chapter's, from the repository's root
JOBS = {}
# sidepal.prg off the 6569 opens nothing in every other frame: its photograph
# is taken in a frame where it does what it can
SIDEPAL_FRAMES = {"ntsc": 239, "ntscnew": 239}
for _s in ALL:
    JOBS[f"detect{_s}"] = ("detect", FRAMES["detect"], _s, "normal", ["start"], DETECT_WATCH)
    JOBS[f"anyside{_s}"] = ("anyside", FRAMES["sides"], _s, "debug", ["start"],
                            DETECT_WATCH + ["d011", "d016"])
    JOBS[f"sidepal{_s}"] = ("sidepal", SIDEPAL_FRAMES.get(_s, FRAMES["sides"]), _s, "debug",
                            ["start"], ["d011", "d016"])
    JOBS[f"speed{_s}"] = ("speed", FRAMES["speed"], _s, "normal", ["start", "report"],
                          DETECT_WATCH)
    JOBS[f"kernal{_s}"] = (None, FRAMES["kernal"], _s, "normal", ["ea31"], ["02a6"])
    JOBS[f"open24{_s}"] = ("ch24/open", FRAMES["sides"], _s, "debug", [], ["d011", "d016"])
for _s in FOUR:
    JOBS[f"fetch{_s}"] = (FETCH[_s], FRAMES["fetch"], _s, "normal", ["start"],
                          ["GOT:GOT+71"])
for _s in ("pal", "palold", "palnew"):
    JOBS[f"greydot{_s}"] = ("greydot", FRAMES["greydot"], _s, "debug", ["start"], ["d020"])
    JOBS[f"greydot{_s}normal"] = ("greydot", FRAMES["greydot"], _s, "normal", ["start"], [])
    JOBS[f"bars23{_s}"] = ("ch23/bars", FRAMES["greydot"], _s, "debug", [], [])
    JOBS[f"bars23{_s}normal"] = ("ch23/bars", FRAMES["greydot"], _s, "normal", [], [])
JOBS["anysidepalnormal"] = ("anyside", FRAMES["sides"], "pal", "normal", ["start"], [])
JOBS["anysidentscnormal"] = ("anyside", FRAMES["sides"], "ntsc", "normal", ["start"], [])
JOBS["sidepalntscnormal"] = ("sidepal", SIDEPAL_FRAMES["ntsc"], "ntsc", "normal", ["start"], [])


def labels(prog):
    old = C22.HERE
    C22.HERE = HERE
    try:
        return C22.labels(prog)
    finally:
        C22.HERE = old


def address(lab, what):
    """a label, a label+n, or a hexadecimal address"""
    if "+" in what:
        a, n = what.split("+")
        return address(lab, a) + int(n)
    if what in lab:
        return lab[what]
    return int(what, 16)


def take(name, outdir):
    import tempfile
    prog, n, std, geometry, breaks, watches = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(prog) if prog and "/" not in prog else {}
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram"]
        lines += [f"break exec {address(lab, b):04x}" for b in breaks]
        for w in watches:
            if ":" in w:
                a, b = w.split(":")
                lines.append(f"watch store {address(lab, a):04x} {address(lab, b):04x}")
            else:
                lines.append(f"watch store {address(lab, w):04x}")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        path = None if prog is None else os.path.join(
            os.path.dirname(HERE) if "/" in prog else HERE, prog + ".prg")
        V.capture(path, png, std, geometry, n,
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
