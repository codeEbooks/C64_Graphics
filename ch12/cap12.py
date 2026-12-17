#!/usr/bin/env python3
"""cap12.py -- the photographs of chapter 12, "Multicolour bitmap", the
memory and the registers behind them, and the clock of every measured piece.

    python3 cap12.py [JOB ...]      (after gen12.py and ACME)

The method of chapter 11 (ch11/cap11.py): at `done` the monitor saves the
RAM, at `done_col` Color RAM, at `done_vic` the VIC-II's registers and at
`done_cia` CIA 2's ports. panel.asm saves them before its loop, with the
picture's mode on; its loop is traced at `frame`, `text_on` and `pic_on`
in every frame, so the log holds the clock of every change of mode.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402

FRAMES = 400                   # every program has long finished by then (RUN is near 153)

# name: (program, borders, frames, save the memory?, labels traced)
JOBS = {"pairs": ("pairs", "normal", FRAMES, True, ["start", "done"]),
        "wide": ("wide", "normal", FRAMES, True, ["start", "diag", "axis", "curve", "wide_end"]),
        "slots": ("slots", "normal", FRAMES, True, ["start", "draw0", "draw_end"]),
        "landscape": ("landscape", "normal", FRAMES, True, ["start", "copy", "copy_end"]),
        "panel": ("panel", "normal", FRAMES, True, ["start", "frame", "text_on", "pic_on"]),
        "broken": ("broken", "normal", FRAMES, True, ["start", "copy", "copy_end"])}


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
    prog, borders, frames, save, trace = JOBS[name]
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
        lines += [f"break exec {lab[t]:04x}" for t in trace if not (save and t == "done")]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", borders, frames,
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
