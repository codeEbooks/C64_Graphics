#!/usr/bin/env python3
"""cap17.py -- the photographs of chapter 17, "Collisions: two registers,
and what games do instead", the memory and the registers behind them, and
the clock of every step and every interrupt.

    python3 cap17.py [JOB ...]      (after gen17.py and ACME)

The method of chapter 15 (ch15/cap15.py): the programs run their frames,
print what they found, and stop at `done`, where the monitor saves the RAM,
Color RAM at `done_col`, the VIC-II's registers at `done_vic` and CIA 2's
ports at `done_cia`; the photograph is taken a few frames later. The
monitor also prints the clock at `start`, at every `step` and `stepped`,
the start and the end of a frame's work, and at the labels each job names.
The three irq programs go on after `done`: their photographs show where the
interrupts changed the border, and the monitor prints every store to
$D020 (`watch store`), with its clock.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import vicecap as V            # noqa: E402

TRACE = ["start", "step", "stepped"]

# name: (frames, more labels to trace, watch the border). Every program
# starts in frame 151; the photograph is the last frame VICE drew, frames - 1
JOBS = {"when": (196, ["read", "read2"], False),
        "whom1": (158, [], False),
        "whom2": (158, [], False),
        "floor": (190, [], False),
        "irq_once": (260, ["irq", "grey"], True),
        "irq_lines": (260, ["irq", "grey"], True),
        "irq": (260, ["irq", "grey"], True),
        "boxes": (208, ["box", "half", "boxed"], False),
        "tiles": (608, [], False),
        "twice": (176, [], False),
        "kept": (176, [], False)}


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
    frames, more, watch = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    lab = labels(name)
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
        lines += [f"break exec {lab[t]:04x}" for t in TRACE + more if t in lab]
        if watch:
            lines.append("watch store d020")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, name + ".prg"), png, "pal", "normal", frames,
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
