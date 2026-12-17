#!/usr/bin/env python3
"""cap34.py -- the photographs of chapter 34.

    python3 cap34.py [NAME...]

Every program counts its frames in `frames` ($02). A photograph is named by
its program, and by a count n where there is more than one: it is the frame
after the one in which the count reaches n (128 when the name has none). A
first run of each program, the probe, finds the frame in which the count
reaches K0; the count goes up by one a frame, so the frame of n is K0's plus
n - K0. In the run of the photograph the monitor saves the RAM ($0000-$7FFF:
the program, the FLI file and the VIC-II's bank 1) and the I/O ($D000-$DBFF)
each frame until the count reaches n, so that the last save is the one at
n; and from n on it prints every store to the VIC-II's registers and the
Color RAM, and every start and end of the kernel. meas34.py builds the
photograph again from those.

Then a trace of unstable.asm (shots/trace_unstable.log): from the count
K0 to TRACE_TO, every store to $D011 and every start of the kernel's
interrupt, for the cycle each frame's kernel starts in and the cycle its
first store lands in.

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
import gen34 as G                # noqa: E402

PROBE_FRAMES = 400
K0 = 128
TRACE_TO = K0 + 64

# name: (program, n, geometry)
JOBS = {}
for prog in G.PROGRAMS:
    if prog != "unstable":
        JOBS[prog] = (prog, K0, "normal")
for n in (128, 129, 130, 131):
    JOBS[f"unstable{n}"] = ("unstable", n, "normal")

WATCH = [("d000", "d02e"), ("d800", "dbe7")]
STEPS = ["kirq", "kout", "birq", "bout"]
STOP = re.compile(r"\(Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+"
                  r"\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$", re.M)


@functools.lru_cache(None)
def labels(prog):
    old = C22.HERE
    C22.HERE = HERE
    try:
        return C22.labels(prog)
    finally:
        C22.HERE = old


def steps(prog):
    lab = labels(prog)
    return [(t, lab[t]) for t in STEPS if t in lab]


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
    return int(first[0].group(4)) // V.FRAME["pal"]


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
             f'command 2 "save \\"{files["ram"]}\\" 0 0000 7fff"',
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


def trace(prog, outdir):
    """unstable.asm from the count K0 to TRACE_TO: the $D011 stores and the
    kernel's starts"""
    lab = labels(prog)
    frames = probe(prog) + TRACE_TO - K0 + 1
    log = os.path.join(outdir, f"trace_{prog}.log")
    png = os.path.join(outdir, f"trace_{prog}.png")
    on = f"if @ram:$02 >= ${K0:02x}"
    run(prog, png, frames, ["bank ram", f"watch store d011 d011 {on}",
                            f"break exec {lab['kirq']:04x} {on}"])
    os.replace(os.path.splitext(png)[0] + ".log", log)
    os.remove(png)
    return log


def main(names):
    out = os.path.join(HERE, "shots")
    os.makedirs(out, exist_ok=True)
    for name in JOBS:
        if names and name not in names:
            continue
        print(take(name, out))
    if not names or "trace_unstable" in names:
        print(trace("unstable", out))


if __name__ == "__main__":
    main(sys.argv[1:])
