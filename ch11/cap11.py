#!/usr/bin/env python3
"""cap11.py -- the photographs of chapter 11, "Hires bitmap", the memory and
the registers behind them, and the clock of every measured piece.

    python3 cap11.py [JOB ...]      (after gen11.py and ACME)

The method of chapter 10 (ch10/cap10.py), with one thing more: at
`done_cia` the monitor saves CIA 2's first four registers, $DD00-$DD03, in
shots/NAME_cia.bin, because bits 0-1 of $DD00 choose the VIC-II's bank and
swap.asm shows its pictures from two banks. The traced labels are printed
by the monitor with the stop that follows them; the stops at `done` and
after carry the last ones out.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402
import gen11 as G              # noqa: E402

FRAMES = 400                   # every program has long finished by then (RUN is near 153)

# name: (program, borders, frames, save the memory?, labels traced)
JOBS = {"order": ("order", "normal", FRAMES, True, ["start", "fill"]),
        "rom": ("rom", "normal", FRAMES, True, ["start"]),
        "colours": ("colours", "normal", FRAMES, True, ["start"]),
        "clash": ("clash", "normal", FRAMES, True,
                  ["start"] + [f"line{k}" for k in range(len(G.CLASH_LINES))] + ["lines_end"]),
        "plot": ("plot", "normal", FRAMES, True, ["start", "curve", "curve_end"]),
        "lines": ("lines", "normal", FRAMES, True,
                  ["start"] + [f"fan{k}" for k in range(len(G.FAN))] + ["fan_end"]),
        "shapes": ("shapes", "normal", FRAMES, True,
                   ["start", "box", "fbox", "circ", "disk", "shapes_end"]),
        "clear": ("clear", "normal", FRAMES, True, ["start", "c1", "c1_end", "c2", "c2_end"]),
        "swap": ("swap", "normal", FRAMES, True, ["start", "picture", "drawn", "swap"]),
        "text": ("text", "normal", FRAMES, True,
                 ["start"] + [f"tline{k}" for k in range(len(G.TEXT_LINES))] + ["text_end"]),
        "broken": ("broken", "normal", FRAMES, True, ["start", "curve", "curve_end"])}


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
        lines += [f"break exec {lab[t]:04x}" for t in trace]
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
