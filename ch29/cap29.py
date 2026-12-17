#!/usr/bin/env python3
"""cap29.py -- the photographs of chapter 29.

    python3 cap29.py [NAME...]

Every program counts its frames in `frames` ($02). A photograph is named by
its program and a count n: it is the frame after the one in which the count
reaches n, the frame that the interrupt of count n prepared. A first run of
each program, the probe, finds the frame in which the count reaches K0; the
count goes up by one a frame, so the frame of n is K0's plus n - K0, and
meas29.py checks it from the log. In the run of the photograph the monitor
saves the RAM the VIC-II sees ($0000-$3FFF: the screens, the sprites' shapes
and the programs' lists) and the I/O ($D000-$DBFF) each frame until the
count reaches n, so that the last save is the one at n; and from n on it
prints every store to the screens (the sprites' pointers among them), the
Color RAM and the VIC-II's registers, and every start of a routine or an
interrupt the chapter times. meas29.py builds the photograph again from
those.

Two of the monitor's conditions are not used, because in VICE 3.10 they
never hold: a byte of memory compared with == (< and >= work), and two
comparisons joined by &&.
"""
import functools
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch22"))
sys.path.insert(0, HERE)
import vicecap as V              # noqa: E402
import cap22 as C22              # noqa: E402

FRAME = V.FRAME["pal"]
PROBE_FRAMES = 400               # the probe's run: K0 is reached well before
K0 = 128

# name: (program, n, geometry)
JOBS = {}
for n in range(128, 136):                   # sprite 3's wait: 11-4 cycles, all eight
    JOBS[f"reuse{n}"] = ("reuse", n, "normal")
for prog, counts in [("mux16", (128, 129)), ("mux24", (128, 129)),
                     ("mux32", (128, 129, 130, 131)), ("lean32", (128, 129, 130, 131)),
                     ("single24", (128, 129)),
                     ("crowd", (128, 129, 130, 131)), ("zones", (128, 129)),
                     ("game", (134, 135, 136, 137)), ("hasty", (128, 129))]:
    for n in counts:
        JOBS[f"{prog}{n}"] = (prog, n, "normal")

WATCH = [("0400", "07ff"), ("3800", "3bff"), ("d800", "dbe7"), ("d000", "d02e")]
# the starts of the routines and interrupts the chapter times, and some ends
STEPS = ["irq", "out", "idle", "copy", "mux", "one", "mdone", "mout", "cut", "black",
         "ys6", "ys7", "show", "ahead", "copied", "done", "move", "moved", "isort",
         "isorted", "rsort", "rsorted", "check", "checked", "chooseup", "chosen",
         "choosedn", "chosendn", "build", "built"]
STOP = re.compile(r"\(Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+"
                  r"\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$", re.M)
HANDLER = re.compile(r"^(h\d+|late\d+|z\d+x?)$")


def labels(prog):
    old = C22.HERE
    C22.HERE = HERE
    try:
        return C22.labels(prog)
    finally:
        C22.HERE = old


def steps(prog):
    """the labels the monitor stops at: STEPS, and reuse.asm's and zones.asm's
    handlers"""
    lab = labels(prog)
    names = [t for t in STEPS if t in lab]
    names += sorted((k for k in lab if HANDLER.match(k) and lab[k] >= 0x0810),
                    key=lambda k: lab[k])
    return [(t, lab[t]) for t in names]


def run(prog, png, frames, lines, borders="normal"):
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", borders, frames,
                  extra=("-moncommands", mon))
    return open(os.path.splitext(png)[0] + ".log", encoding="latin-1").read()


@functools.lru_cache(None)
def probe(prog):
    """the frame (from power-on) in which the count reaches K0"""
    lab = labels(prog)
    with tempfile.TemporaryDirectory() as td:
        log = run(prog, os.path.join(td, "probe.png"), PROBE_FRAMES,
                  ["bank ram", f"break exec {lab['dump0']:04x} if @ram:$02 >= ${K0:02x}"])
    first = [m for m in STOP.finditer(log) if int(m.group(1), 16) == lab["dump0"]]
    assert first, f"{prog}: the count never reached {K0}"
    return int(first[0].group(4)) // FRAME


def frames_of(name):
    """the frame in which the count reaches n, the photograph's frame (from
    power-on) and the run's length in frames"""
    prog, n, _g = JOBS[name]
    fn = probe(prog) + n - K0
    return fn, fn + 1, fn + 2


def take(name, outdir):
    prog, n, geometry = JOBS[name]
    assert n + 2 < 256, name
    lab = labels(prog)
    _fn, photo, frames = frames_of(name)
    png = os.path.join(outdir, name + ".png")
    files = {s: os.path.abspath(os.path.join(outdir, f"{name}_{s}.bin")) for s in ("ram", "io")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    upto = f"if @ram:$02 < ${n + 1:02x}"      # the last save: the count at n
    on = f"if @ram:$02 >= ${n:02x}"
    lines = ["bank ram",
             f"break exec {lab['dump0']:04x} {upto}", 'command 1 "bank ram"',
             f"break exec {lab['dump1']:04x} {upto}",
             f'command 2 "save \\"{files["ram"]}\\" 0 0000 3fff"',
             f"break exec {lab['dump2']:04x} {upto}", 'command 3 "bank io"',
             f"break exec {lab['dump3']:04x} {upto}",
             f'command 4 "save \\"{files["io"]}\\" 0 d000 dbff"']
    for a, b in WATCH:
        lines.append(f"watch store {a} {b} {on}")
    for _t, a in steps(prog):
        lines.append(f"break exec {a:04x} {on}")
    run(prog, png, frames, lines, geometry)
    with open(os.path.join(outdir, name + ".frame"), "w") as f:
        f.write(f"{photo}\n")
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
