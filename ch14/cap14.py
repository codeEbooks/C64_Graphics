#!/usr/bin/env python3
"""cap14.py -- the photographs of chapter 14, "Sprite fundamentals: shape,
pointer, position, colour", the memory and the registers behind them, and
the clock of every measured piece.

    python3 cap14.py [JOB ...]      (after gen14.py and ACME)

The method of chapter 11 (ch11/cap11.py): at `done` the monitor saves the
RAM, at `done_col` Color RAM, at `done_vic` the VIC-II's registers and at
`done_cia` CIA 2's ports. The programs that go on moving after `done`
(blocks, sixteen, move, broken) are photographed at chosen frames, and the
monitor prints the clock of every pass through their measured labels;
window.prg and parked.prg run on an NTSC machine as well.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402

FRAMES = 200                   # every program that stops has long stopped by then
FRAMES_NTSC = 300              # NTSC: RUN comes about 180 frames after power-on
BLOCKS_AT = (230, 238)         # two frames, one step of the wheels apart
MOVE_AT = (178, 203)           # X 250 and X 300 in move.prg and broken.prg

# name: (program, standard, frames, save the memory?, labels traced)
JOBS = {"viewer": ("viewer", "pal", FRAMES, True, ["start"]),
        **{f"blocks{k}": ("blocks", "pal", f, True, ["start", "step", "stepped"])
           for k, f in enumerate(BLOCKS_AT, start=1)},
        "window": ("window", "pal", FRAMES, True, ["start"]),
        "window_ntsc": ("window", "ntsc", FRAMES_NTSC, True, ["start"]),
        "parked": ("parked", "pal", FRAMES, True, ["start", "phase", "count"]),
        "parked_ntsc": ("parked", "ntsc", FRAMES_NTSC, True, ["start", "phase", "count"]),
        "sixteen": ("sixteen", "pal", FRAMES, True, ["start", "loop", "rowa", "rowb",
                                                     "rowb_end"]),
        "where": ("where", "pal", FRAMES, True, ["start"]),
        **{f"move{k}": ("move", "pal", f, True, ["start", "step", "stepped"])
           for k, f in enumerate(MOVE_AT, start=1)},
        **{f"broken{k}": ("broken", "pal", f, True, ["start", "step", "stepped"])
           for k, f in enumerate(MOVE_AT, start=1)}}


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
    prog, std, frames, save, trace = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(prog)
    files = {s: os.path.abspath(os.path.join(outdir, name + s))
             for s in (".bin", "_col.bin", "_vic.bin", "_cia.bin")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram"]
        if save:
            lines += [f"break exec {lab['done']:04x}",
                      f'command 1 "save \\"{files[".bin"]}\\" 0 0000 ffff"',
                      f"break exec {lab['done_io']:04x}", 'command 2 "bank io"',
                      f"break exec {lab['done_col']:04x}",
                      f'command 3 "save \\"{files["_col.bin"]}\\" 0 d800 dbff"',
                      f"break exec {lab['done_vic']:04x}",
                      f'command 4 "save \\"{files["_vic.bin"]}\\" 0 d000 d03f"',
                      f"break exec {lab['done_cia']:04x}",
                      f'command 5 "save \\"{files["_cia.bin"]}\\" 0 dd00 dd03"']
        lines += [f"break exec {lab[t]:04x}" for t in trace]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, std, "normal", frames,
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
