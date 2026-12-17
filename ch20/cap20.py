#!/usr/bin/env python3
"""cap20.py -- the photographs of chapter 20, "Split screens: two modes, two
character sets, one frame", the memory and the registers behind them, and
the clock of every store that cuts the frame.

    python3 cap20.py [JOB ...]      (after gen20.py and ACME)

The method of chapter 17 (ch17/cap17.py): the programs stop at `done`,
where the monitor saves the RAM, Color RAM at `done_col`, the VIC-II's
registers at `done_vic` and CIA 2's ports at `done_cia`; the photograph is
taken a few frames later. `done` comes before the interrupts are switched
on, so the RAM is the program's own and the photograph shows the handlers
at work. The monitor prints the clock at every label a job names (`break
exec`), and at every store to the registers it watches (`watch store`):
the mode, the screen and the set, the colours, the sprites.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402

CUT = ["d011", "d016", "d018", "d021"]          # the registers a cut may store
PANEL = CUT + ["d000", "d010", "07c8 07cc"]     # and the ball, and the count in the panel

# name: (program, frames, labels or addresses to stop at, stores to watch,
# standard, borders). Every program starts in frame 151 or a little later;
# the photograph is the last frame VICE drew, frames - 1
JOBS = {"split": ("split", 200, ["start", "irq", "out", "back"], CUT, "pal", "normal"),
        "split_ntsc": ("split", 230, ["start", "irq", "out", "back"], CUT, "ntsc", "normal"),
        "dirty": ("dirty", 200, ["start", "irq", "out", "back"], CUT, "pal", "normal"),
        "gap": ("gap", 200, ["start", "irq", "out", "back"], CUT, "pal", "normal"),
        "sets": ("sets", 200, ["start", "irq", "out", "back"], CUT, "pal", "normal"),
        "midrow": ("midrow", 200, ["start", "irq", "out", "back"], CUT, "pal", "normal"),
        "badcut": ("badcut", 200, ["start", "irq", "out", "back"], CUT, "pal", "normal"),
        "short": ("short", 170, ["start", "irq"], ["d021"], "pal", "normal"),
        "long": ("long", 170, ["start", "irq"], ["d021"], "pal", "normal"),
        "panel": ("panel", 250, ["start", "irq", "out", "back", "frame"], PANEL, "pal",
                  "normal"),
        "panel_ntsc": ("panel", 250, ["start", "irq", "out", "back", "frame"], PANEL, "ntsc",
                       "normal"),
        "cross": ("cross", 200, ["start", "irq", "out", "back"], ["d021", "d025", "d026"],
                  "pal", "normal"),
        "cross2": ("cross2", 200, ["start", "irq", "out", "back"], ["d021", "d025", "d026"],
                   "pal", "normal")}


def labels(prog):
    """every label of a program, from ACME's list of symbols: {name: address}"""
    out = {}
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["acme", "-f", "cbm", "-l", os.path.join(td, "s"), "-o",
                        os.path.join(td, "p"), prog + ".asm"], cwd=HERE, check=True)
        for line in open(os.path.join(td, "s")):
            k, _, v = line.partition("=")
            if v:
                out[k.strip()] = int(v.split(";")[0].strip().lstrip("$"), 16)
    return out


def take(name, outdir, frames=None):
    prog, n, breaks, stores, std, borders = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(prog)
    files = {s: os.path.abspath(os.path.join(outdir, name + s))
             for s in (".bin", "_col.bin", "_vic.bin", "_cia.bin")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram",
                 f"break exec {lab['done']:04x}",
                 f'command 1 "save \\"{files[".bin"]}\\" 0 0000 ffff"',
                 f"break exec {lab['done_io']:04x}", 'command 2 "bank io"',
                 f"break exec {lab['done_col']:04x}",
                 f'command 3 "save \\"{files["_col.bin"]}\\" 0 d800 dbff"',
                 f"break exec {lab['done_vic']:04x}",
                 f'command 4 "save \\"{files["_vic.bin"]}\\" 0 d000 d03f"',
                 f"break exec {lab['done_cia']:04x}",
                 f'command 5 "save \\"{files["_cia.bin"]}\\" 0 dd00 dd03"']
        lines += [f"break exec {(lab[b] if isinstance(b, str) else b):04x}"
                  for b in breaks]
        lines += [f"watch store {s}" for s in stores]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, std, borders,
                  frames or n, extra=("-moncommands", mon))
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
