#!/usr/bin/env python3
"""cap18.py -- the photographs of chapter 18, "How far BASIC can go".

    python3 cap18.py [JOB ...]      (after gen18.py, petcat and ACME)

Every job loads a program BASIC tokenized by petcat, NAME_bas.prg, and lets
VICE type RUN. The monitor watches the five marks every program stores
after its work ($CFF0-$CFF4; gen18.py) and saves at them what the done
labels of the machine-code chapters save: the RAM, Color RAM, the VIC-II's
registers and CIA 2's ports. Each job adds what it times:

    a7ed    the BASIC interpreter's statement loop: the clock at the start
            of every statement, with its token in A (JSR $0073 at $A7E4
            reads it, JSR $A7ED does the statement, JMP $A7AE finds the next)
    ea31    the KERNAL's interrupt routine: the clock of every jiffy
    stores  every store into the addresses given, with its value

Every photograph is the frame before the job's frame count, as in every
chapter: frames N photographs frame N - 1.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402

STATEMENT = 0xA7ED              # the interpreter: a statement starts, its token in A
KERNAL_IRQ = 0xEA31             # the KERNAL's interrupt routine

# the first and the last byte each line of bitmap.bas stores into, which
# are the first and the last of the clear too: $2000 and $3F3F, $3E07 and
# $2138. The KERNAL stores into them as well when it tests the RAM at
# power-on; meas18.py keeps the stores of the program alone.
ENDS = ["2000", "3f3f", "3e07", "2138"]
ML = 0xC000                     # mixed.bas: the clear, POKEd from DATA
ML_END = 0xC067                 # its RTS

# name: (program, frames, breaks at, stores watched, borders)
JOBS = {"forms": ("forms", 290, [STATEMENT, KERNAL_IRQ], [], "normal"),
        "glide": ("glide", 228, [], ["d000"], "normal"),             # torn
        "synced": ("synced", 300, [], ["d000"], "normal"),
        "chars": ("chars", 201, [], ["0590 05b7"], "normal"),       # two balls
        "bitmap": ("bitmap", 4060, [], ENDS, "normal"),
        "mixed": ("mixed", 2690, [ML, ML_END], ENDS + ["c000", "c067"], "normal"),
        "frame": ("frame", 200, [STATEMENT], ["d020"], "normal"),
        "bar": ("bar", 1200, [], ["d020"], "normal"),
        "caught": ("bar", 216, [STATEMENT], ["d020"], "normal")}   # a bar


def take(name, outdir, frames=None):
    prog, n, breaks, stores, borders = JOBS[name]
    png = os.path.join(outdir, name + ".png")
    files = {s: os.path.abspath(os.path.join(outdir, name + s))
             for s in (".bin", "_col.bin", "_vic.bin", "_cia.bin")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        lines = ["bank ram",
                 "watch store cff0",
                 f'command 1 "save \\"{files[".bin"]}\\" 0 0000 ffff"',
                 "watch store cff1", 'command 2 "bank io"',
                 "watch store cff2",
                 f'command 3 "save \\"{files["_col.bin"]}\\" 0 d800 dbff"',
                 "watch store cff3",
                 f'command 4 "save \\"{files["_vic.bin"]}\\" 0 d000 d03f"',
                 "watch store cff4",
                 f'command 5 "save \\"{files["_cia.bin"]}\\" 0 dd00 dd03"']
        lines += [f"break exec {a:04x}" for a in breaks]
        lines += [f"watch store {s}" for s in stores]
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + "_bas.prg"), png, "pal", borders,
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
