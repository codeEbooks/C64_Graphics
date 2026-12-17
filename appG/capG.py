#!/usr/bin/env python3
"""capG.py -- the photographs of appendix G: the four viewers, each loading
its file from pictures.d64 and showing it.

    python3 capG.py [VIEWER ...]     (after genG.py and ACME)

The method of chapter 13 (ch13/cap13.py): the disk goes into VICE's 1541,
emulated with its own processor (-drive8truedrive), so that LOAD reads the
file as the real drive sends it; at `done` the monitor saves the RAM, at
`done_col` Color RAM, at `done_vic` the VIC-II's registers and at `done_cia`
CIA 2's ports. A photograph is taken FRAMES frames after power-on, long
after the picture is shown; a viewer that never reached `done` saves
nothing, and capG.py stops.
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402
import genG as G               # noqa: E402

FRAMES = 1800                  # the slowest, view_ocp, is done near frame 1,510
DRIVE = ("-8", os.path.join(HERE, "pictures.d64"), "-drive8truedrive",
         "-drive8wobblefrequency", "0", "-drive8wobbleamplitude", "0")
SHOTS = os.path.join(HERE, "shots")


def labels(prog):
    out = {}
    for line in open(os.path.join(HERE, prog + ".lbl")):
        m = re.match(r"\s*(\w+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def take(prog):
    lab = labels(prog)
    png = os.path.join(SHOTS, prog + ".png")
    files = {s: os.path.abspath(os.path.join(SHOTS, prog + s))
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
                 f'command 5 "save \\"{files["_cia.bin"]}\\" 0 dd00 dd03"',
                 f"break exec {lab['load']:04x}", f"break exec {lab['load_end']:04x}", "x"]
        with open(mon, "w") as f:
            f.write("\n".join(lines) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", "normal", FRAMES,
                  extra=("-moncommands", mon) + DRIVE)
    missing = [f for f in files.values() if not os.path.exists(f)]
    if missing:
        sys.exit(f"{prog}: never reached done ({len(missing)} files not saved)")
    return png


def main(names):
    os.makedirs(SHOTS, exist_ok=True)
    for prog in G.PROGRAMS:
        if names and prog not in names:
            continue
        print(take(prog))


if __name__ == "__main__":
    main(sys.argv[1:])
