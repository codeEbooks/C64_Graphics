#!/usr/bin/env python3
"""cap13.py -- the photographs of chapter 13, "Pictures: conversion, formats,
compression, and loading", the memory and the registers behind them, and the
clock of every measured piece.

    python3 cap13.py [JOB ...]      (after gen13.py and ACME)

The method of chapter 11 (ch11/cap11.py): at `done` the monitor saves the
RAM, at `done_col` Color RAM, at `done_vic` the VIC-II's registers and at
`done_cia` CIA 2's ports. Some programs are photographed more than once, at
different frames: sunset.prg in the first two frames after the screen goes
off, fade.prg at each level of the fade, disk.prg while it loads its second
picture, broken.prg while it loads its only one and after. disk.prg
and broken.prg read pictures.d64 through VICE's emulation of the 1541,
the drive's own processor and all (-drive8truedrive), so that LOAD takes
the time it takes on the real machine; the drive's speed does not wobble.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402

FRAMES = 400                   # every program from memory has long finished by then
DRIVE = ("-8", os.path.join(HERE, "pictures.d64"), "-drive8truedrive",
         "-drive8wobblefrequency", "0", "-drive8wobbleamplitude", "0")
SHOW = ["copy", "copy_end", "shown"]
LOADS = ["load1", "load1_end", "load2", "load2_end", "unpack", "unpack_end"]
# the frames of the photographs taken during a fade or a load: each one in
# the middle of a level held on the screen, or of a load (meas13.py checks)
FADE_AT = {1: 192, 2: 218, 3: 244, 4: 270}
DISK_MID = 1700
BROKEN_MID = 900

# name: (program, frames, save the memory?, labels traced, disk?)
JOBS = {"flat": ("flat", FRAMES, True, ["start"] + SHOW, False),
        "sunset": ("sunset", FRAMES, True, ["start"] + SHOW, False),
        "sunset_off": ("sunset", 152, False, ["start", "copy", "shown"], False),
        "sunset_on": ("sunset", 153, False, ["start", "copy", "shown"], False),
        "fixed": ("fixed", FRAMES, True, ["start"] + SHOW, False),
        "rle": ("rle", FRAMES, True, ["start", "unpack", "unpack_end"] + SHOW, False),
        **{f"fade{k}": ("fade", f, False, ["start", "step", "stepped"], False)
           for k, f in FADE_AT.items()},
        "fade": ("fade", FRAMES, True, ["start", "step", "stepped"] + SHOW, False),
        "disk_mid": ("disk", DISK_MID, False, ["start"] + LOADS, True),
        "disk": ("disk", 2400, True, ["start"] + LOADS + SHOW, True),
        "broken": ("broken", BROKEN_MID, True, ["start", "load1"], True),
        "broken_end": ("broken", 2000, False, ["start", "load1", "load1_end", "shown"], True)}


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
    prog, frames, save, trace, disk = JOBS[name]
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
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", "normal", frames,
                  extra=("-moncommands", mon) + (DRIVE if disk else ()))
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
