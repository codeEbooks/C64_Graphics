#!/usr/bin/env python3
"""cap19.py -- the photographs of chapter 19, "The raster interrupt: one
line, one handler", the memory and the registers behind them, and the
clock of every interrupt.

    python3 cap19.py [JOB ...]      (after gen19.py and ACME)

The method of chapter 17 (ch17/cap17.py): the programs stop at `done`,
where the monitor saves the RAM, Color RAM at `done_col`, the VIC-II's
registers at `done_vic` and CIA 2's ports at `done_cia`; the photograph is
taken a few frames later. Here `done` comes before the interrupt is
switched on (after it, for wait and called), so the RAM is the program's
own and the photograph shows the handler at work. The monitor prints the
clock at every label a job names (`break exec`), and at every store to the
addresses it watches (`watch store`): the colour registers, the sprite and
the SID.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402

KERNAL_IN = 0xFF48             # the KERNAL's door for IRQ and BRK
KERNAL_OUT = 0xEA81            # its way out: Y, X and A back...
KERNAL_RTI = 0xEA86            # ...and RTI

# name: (program, frames, labels or addresses to stop at, stores to watch,
# standard, borders). Every program starts in frame 151; the photograph
# is the last frame VICE drew, frames - 1
JOBS = {"wait": ("wait", 200, ["start", "loop"], ["d020"], "pal", "normal"),
        "called": ("called", 200, ["start", KERNAL_IN, "irq", KERNAL_RTI], ["d020", "d019"],
                   "pal", "normal"),
        "kernal": ("kernal", 200, ["start", KERNAL_IN, "irq", "out", KERNAL_OUT,
                                   KERNAL_RTI], ["d021"], "pal", "normal"),
        "hardware": ("hardware", 200, ["start", "irq", "out", "back"], ["d021"], "pal",
                     "normal"),
        "chain": ("chain", 200, ["start", "irq", "out", "back"], ["d021"], "pal", "normal"),
        "ninth": ("ninth", 400, ["start", "irq"], ["d020"], "pal", "debug"),
        "ninth_ntsc": ("ninth", 400, ["start", "irq"], ["d020"], "ntsc", "debug"),
        "skeleton": ("skeleton", 300, ["start", "irq", "music", "work", "back"],
                     ["d020", "d000", "d010", "d400 d404"], "pal", "normal"),
        "skeleton_ntsc": ("skeleton", 300, ["start", "irq", "music", "work", "back"],
                          ["d020", "d000", "d010", "d400 d404"], "ntsc", "normal"),
        "noack": ("noack", 156, ["start"], ["d020", "0010"], "pal", "normal")}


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
