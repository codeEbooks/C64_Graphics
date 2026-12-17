#!/usr/bin/env python3
"""cap16.py -- the photographs of chapter 16, "Movement and animation:
frames, fixed point, and tables", the memory and the registers behind them,
and the clock of every step.

    python3 cap16.py [JOB ...]      (after gen16.py and ACME)

The method of chapter 14 (ch14/cap14.py): at `done`, before the first step,
the monitor saves the RAM, at `done_col` Color RAM, at `done_vic` the
VIC-II's registers and at `done_cia` CIA 2's ports; then it prints the clock
of every `step` and `stepped`, the start and the end of every frame's work.
None of these programs stops: the photograph shows the frame VICE drew last,
and the model makes in Python the steps the program made before it.

joy.prg is photographed with joystick 2 held from power-on, by
tools/holdjoy.py, with the same monitor commands; pace.prg on three chips.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402
import holdjoy as H            # noqa: E402
import gen16 as G              # noqa: E402

TRACE = ["start", "step", "stepped"]

# name: (program, standard, frames, joystick 2 held). On PAL every program
# makes its first step in frame 152 (155 for the two that clear the bitmap
# first), on NTSC in frame 182, on the old NTSC in frame 185; the photograph
# is the last frame VICE drew, frames - 1, after frames - 153 steps on PAL
JOBS = {"once": ("once", "pal", 213, ()),                   # 60 steps
        "again": ("again", "pal", 213, ()),
        "speeds": ("speeds", "pal", 353, ()),               # 200
        "gravity": ("gravity", "pal", 456, ()),             # 300
        "wave": ("wave", "pal", 353, ()),                   # 200
        "orbit": ("orbit", "pal", 356, ()),                 # 200
        "strip": ("strip", "pal", 353, ()),                 # 200
        "stroll": ("stroll", "pal", 475, ()),               # 322
        "joy_right": ("joy", "pal", 203, ("right",)),       # 50
        "joy_corner": ("joy", "pal", 303, ("down", "left", "fire")),   # 150
        "pace_pal": ("pace", "pal", 253, ()),               # 100: 1.995 s
        "pace_ntsc": ("pace", "ntsc", 303, ()),             # 120: 2.006 s
        "pace_ntscold": ("pace", "ntscold", 308, ()),       # 122: 2.000 s
        "torn": ("torn", "pal", 193, ()),                   # 40
        "whole": ("whole", "pal", 193, ())}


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


def take(name, outdir):
    prog, std, frames, joy = JOBS[name]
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
        lines += [f"break exec {lab[t]:04x}" for t in TRACE]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        prg = os.path.join(HERE, prog + ".prg")
        if joy:
            H.capture(prg, png, list(joy), standard=std, frames=frames,
                      more=("-moncommands", mon))
        else:
            V.capture(prg, png, std, "normal", frames, extra=("-moncommands", mon))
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
