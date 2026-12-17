#!/usr/bin/env python3
"""cap26.py -- the photographs of chapter 26.

    python3 cap26.py [NAME...]

Every program counts its frames in `frames` ($02). A photograph is named by
its program, a count K and a number of frames e after it: the monitor finds
the frame in which the count reaches K (a first run, the probe), then the
photograph is the frame e + 1 frames later. In that second run the monitor
saves the zero page, the screen, the Color RAM and the VIC-II's
registers each frame until the count reaches K, so that the last save is the
one at K; and from K on it prints every store to the screen, the Color RAM,
$D011, $D016, $D020 and $D021, and every start and end of a copy. meas26.py builds the photograph
again from those.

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
import gen26 as G                # noqa: E402

FRAME = V.FRAME["pal"]
PROBE_FRAMES = 450               # the probe's run: K is reached well before

# name: (program, K, e)
JOBS = {"bands": ("bands", 20, 0), "bands40": ("bands40", 20, 0)}
SCROLL_K = 200
for e in range(9):
    JOBS[f"scroller{e}"] = ("scroller", SCROLL_K, e)
COARSE_K = 96
for p in ("coarse", "unrolled", "columns", "colours", "stuck", "wrongway", "rightway"):
    JOBS[p] = (p, COARSE_K, 0)
JOBS["wrongway0"] = ("wrongway", 7, 0)        # before the first copy
VSCROLL_K = 96
for e in range(8):
    JOBS[f"vscroll{e}"] = ("vscroll", VSCROLL_K, e)

WATCH = [("0400", "07e7"), ("d800", "dbe7"), ("d011", None), ("d016", None),
         ("d020", None), ("d021", None)]
STOP = re.compile(r"\(Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+"
                  r"\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$", re.M)


def labels(prog):
    old = C22.HERE
    C22.HERE = HERE
    try:
        return C22.labels(prog)
    finally:
        C22.HERE = old


def run(prog, png, frames, lines):
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", "normal", frames,
                  extra=("-moncommands", mon))
    return open(os.path.splitext(png)[0] + ".log", encoding="latin-1").read()


@functools.lru_cache(None)
def probe(prog, k):
    """the frame (from power-on) in which the count reaches k"""
    lab = labels(prog)
    with tempfile.TemporaryDirectory() as td:
        log = run(prog, os.path.join(td, "probe.png"), PROBE_FRAMES,
                  ["bank ram", f"break exec {lab['dump0']:04x} if @ram:$02 >= ${k:02x}"])
    first = [m for m in STOP.finditer(log) if int(m.group(1), 16) == lab["dump0"]]
    assert first, f"{prog}: the count never reached {k}"
    return int(first[0].group(4)) // FRAME


def frames_of(name):
    """the photograph's frame from power-on, and the run's length in frames"""
    prog, k, e = JOBS[name]
    fk = probe(prog, k)
    return fk + 1 + e, fk + 2 + e


def take(name, outdir):
    prog, k, e = JOBS[name]
    lab = labels(prog)
    photo, frames = frames_of(name)
    png = os.path.join(outdir, name + ".png")
    files = {s: os.path.abspath(os.path.join(outdir, f"{name}_{s}.bin")) for s in ("ram", "io")}
    for f in files.values():
        if os.path.exists(f):
            os.remove(f)
    upto = f"if @ram:$02 < ${k + 1:02x}"      # the last save: the count at k
    on = f"if @ram:$02 >= ${k:02x}"
    lines = ["bank ram",
             f"break exec {lab['dump0']:04x} {upto}", 'command 1 "bank ram"',
             f"break exec {lab['dump1']:04x} {upto}",
             f'command 2 "save \\"{files["ram"]}\\" 0 0000 07ff"',
             f"break exec {lab['dump2']:04x} {upto}", 'command 3 "bank io"',
             f"break exec {lab['dump3']:04x} {upto}",
             f'command 4 "save \\"{files["io"]}\\" 0 d000 dbff"']
    for a, b in WATCH:
        lines.append(f"watch store {a} {b} {on}" if b else f"watch store {a} {on}")
    for t in ("copy", "copied"):
        if t in lab:
            lines.append(f"break exec {lab[t]:04x} {on}")
    run(prog, png, frames, lines)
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
