#!/usr/bin/env python3
"""cap09.py -- the photographs of chapter 9, "Custom characters", the memory
behind them and the clock of every measured piece.

    python3 cap09.py [JOB ...]      (after gen09.py and ACME)

The same method as chapter 8 (ch08/cap08.py). Every photograph is taken by
tools/vicecap.py on the 6569. A program that reaches `done` has its memory
saved by VICE's monitor: the 64 KB of RAM at `done` (shots/NAME.bin), Color
RAM at `done_col` (shots/NAME_col.bin). A breakpoint with no command, at
`start` and at every label a job traces, prints the clock of the cycle in
which the processor is about to run it, in the log beside the photograph.
VICE prints a stop of the monitor late, with the next one: the loops are
traced at `frame` as well, the first instruction after `back`, so that the
stop at `back` is always printed.

anim and mover run for ever, once a frame: they are photographed at two
frames with the normal borders, and once with the borders of the debug
view, all 312 lines, so that the bands in the border show how long each
part takes. broken never reaches `done`: the monitor saves the RAM every
time the KERNAL's interrupt handler starts, at $FF48, so that the file left
at the end is the RAM at the last interrupt; and it is photographed a
second time a minute later, with no monitor at all.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402

FRAMES = 250                   # every program that ends has long finished by then
LOOP = 300                     # anim and mover: long after they began (RUN is near frame 153)
LATER = 12                     # their second photograph, 12 frames on
BROKEN = 220                   # broken: the copy started near frame 155
MINUTE = BROKEN + 3000         # and a minute later: 3,000 frames of 1/50 s
IRQ = 0xFF48                   # the KERNAL's interrupt handler

STEP = ["frame", "go", "back", "water", "water_end", "belt", "belt_end", "fall", "fall_end",
        "fire", "fire_end"]
MOVE = ["frame", "go_a", "go_b", "go_c", "back"]

# name: (program, borders, frames, save the memory?, labels traced)
JOBS = {"glyph": ("glyph", "normal", FRAMES, True, ["start"]),
        "copy": ("copy", "normal", FRAMES, True,
                 ["start", "copy1", "copy1_end", "copy2", "copy2_end"]),
        "partial": ("partial", "normal", FRAMES, True, ["start", "ours", "ours_end"]),
        "ours": ("ours", "normal", FRAMES, True, ["start"]),
        "room": ("room", "normal", FRAMES, True, ["start", "draw", "draw_end"]),
        "hall": ("hall", "normal", FRAMES, True, ["start", "draw", "draw_end"]),
        "anim": ("anim", "normal", LOOP, True, ["start"] + STEP),
        "anim_later": ("anim", "normal", LOOP + LATER, False, ["start", "frame", "go", "back"]),
        "anim_debug": ("anim", "debug", LOOP, False, ["start", "frame", "go", "back"]),
        "mover": ("mover", "normal", LOOP, True, ["start", "pre", "pre_end"] + MOVE),
        "mover_later": ("mover", "normal", LOOP + LATER, False, ["start"] + MOVE),
        "mover_debug": ("mover", "debug", LOOP, False, ["start"] + MOVE),
        "broken": ("broken", "normal", BROKEN, "irq", ["start", "copy", "copy_end", "done"]),
        "broken_minute": ("broken", "normal", MINUTE, False, [])}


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
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram"]
        ram = os.path.abspath(os.path.join(outdir, name + ".bin"))
        col = os.path.abspath(os.path.join(outdir, name + "_col.bin"))
        for f in (ram, col):
            if os.path.exists(f):
                os.remove(f)
        if save is True:
            lines += [f"break exec {lab['done']:04x}",
                      f'command 1 "save \\"{ram}\\" 0 0000 ffff"',
                      f"break exec {lab['done_io']:04x}", 'command 2 "bank io"',
                      f"break exec {lab['done_col']:04x}",
                      f'command 3 "save \\"{col}\\" 0 d800 dbff"']
        elif save == "irq":
            lines += [f"break exec {IRQ:04x}", f'command 1 "save \\"{ram}\\" 0 0000 ffff"']
        lines += [f"break exec {lab[t]:04x}" for t in trace]
        extra = ()
        if len(lines) > 1:
            with open(mon, "w") as f:
                f.write("\n".join(lines + ["x"]) + "\n")
            extra = ("-moncommands", mon)
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", borders, frames, extra=extra)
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
