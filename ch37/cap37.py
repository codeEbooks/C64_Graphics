#!/usr/bin/env python3
"""cap37.py -- the photographs of chapter 37.

    python3 cap37.py [NAME...]

Every program counts its frames in `frames` ($02). A photograph is the frame
after the one in which the count reaches K0 (128). A first run of each
program, the probe, finds that frame; the count goes up by one a frame. In
the run of the photograph the monitor saves the RAM ($0000-$BFFF) and the
I/O ($D000-$DBFF) each frame until the count reaches K0, so that the last
save is the one at K0, and prints the stores the chapter measures:

    ghost       every store to $D011 and $3FFF from count K0 - 1 on: the
                frame before the photograph (its interrupt opens the border
                the photograph's top lines show) and the photograph's own
    lightpen    every store to CIA 1's port B ($DC01) from count K0 - 64 on:
                the 64 delays whose $D013 and $D014 the tables hold when the
                RAM is saved
    lightpen8565  lightpen.prg on a C64C, whose VIC-II is the 8565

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
import gen37 as G                # noqa: E402

PROBE_FRAMES = 400
K0 = 128

# name: (program, standard, the stores watched, from which count)
JOBS = {"ghost": ("ghost", "pal", [("d011", "d011"), ("3fff", "3fff")], K0 - 1),
        "lightpen": ("lightpen", "pal", [("dc01", "dc01")], K0 - G.DELAYS),
        "lightpen8565": ("lightpen", "palnew", [("dc01", "dc01")], K0 - G.DELAYS)}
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


def run(prog, std, png, frames, lines):
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, std, "normal", frames,
                  extra=("-moncommands", mon))
    return open(os.path.splitext(png)[0] + ".log", encoding="latin-1").read()


@functools.lru_cache(None)
def probe(name):
    """the frame (from power-on) in which the count reaches K0"""
    prog, std, _w, _f = JOBS[name]
    lab = labels(prog)
    with tempfile.TemporaryDirectory() as td:
        log = run(prog, std, os.path.join(td, "probe.png"), PROBE_FRAMES,
                  ["bank ram", f"break exec {lab['dump0']:04x} if @ram:$02 >= ${K0:02x}"])
    first = [m for m in STOP.finditer(log) if int(m.group(1), 16) == lab["dump0"]]
    assert first, f"{name}: the count never reached {K0}"
    return int(first[0].group(4)) // V.FRAME[std]


def take(name, outdir):
    prog, std, watch, since = JOBS[name]
    lab = labels(prog)
    fn = probe(name)
    photo, frames = fn + 1, fn + 2
    png = os.path.join(outdir, name + ".png")
    files = {s: os.path.abspath(os.path.join(outdir, f"{name}_{s}.bin")) for s in ("ram", "io")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    upto = f"if @ram:$02 < ${K0 + 1:02x}"     # the last save: the count at K0
    lines = ["bank ram",
             f"break exec {lab['dump0']:04x} {upto}", 'command 1 "bank ram"',
             f"break exec {lab['dump1']:04x} {upto}",
             f'command 2 "save \\"{files["ram"]}\\" 0 0000 bfff"',
             f"break exec {lab['dump2']:04x} {upto}", 'command 3 "bank io"',
             f"break exec {lab['dump3']:04x} {upto}",
             f'command 4 "save \\"{files["io"]}\\" 0 d000 dbff"']
    for a, b in watch:
        lines.append(f"watch store {a} {b} if @ram:$02 >= ${since:02x}")
    run(prog, std, png, frames, lines)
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
