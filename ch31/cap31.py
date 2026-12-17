#!/usr/bin/env python3
"""cap31.py -- the photographs of chapter 31.

    python3 cap31.py [NAME...]

Chapter 29's way (ch29/cap29.py). Every program counts its frames in
`frames` ($02). A photograph is named by its program and a count n: it is
the frame after the one in which the count reaches n, the frame that the
interrupt of count n prepared. A first run of each program, the probe,
finds the frame in which the count reaches K0; the frame of n is K0's plus
n - K0, and meas31.py checks it from the log. In the run of the photograph
the monitor saves, each frame until the count reaches n, the RAM the VIC-II
sees ($0000-$3FFF: the screens, the shapes, the program, its lists), the
I/O ($D000-$DBFF) and the map ($4000-$47FF), so that the last saves are
those at n; and from n on it prints every store to the screens, the Color
RAM and the VIC-II's registers, and every start of a routine or an
interrupt the chapter times. meas31.py builds the photograph again from
those.

Then a trace of each program (shots/trace_NAME.log): from power-on to the
count TRACE_TO, the monitor prints every start of a piece of the main
program (the m_ labels) and of the frame's work, with its clock, and
(budget.prg) every store to the border's colour; meas31.py times the
pieces and counts the frames lost.

`gamejoy` is game.prg with a joystick held to the right from power-on
(tools/holdjoy.py): the program sees it in its first pass, and the
demonstration never starts.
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
import holdjoy as H              # noqa: E402
import cap22 as C22              # noqa: E402
import gen31 as G                # noqa: E402

FRAME = V.FRAME["pal"]
PROBE_FRAMES = 400               # the probe's run: K0 is reached well before
K0 = 128

# name: (program, n, geometry, joystick)
JOBS = {}
for prog, counts, geometry in [
        ("map", (128,), "normal"),
        ("player", (60, 112), "normal"),
        ("enemies", (128, 129), "normal"),
        ("game", (20, 70, 112, 200, 250), "normal"),
        ("budget", (128, 131), "debug"),
        ("more", (128, 131), "normal"),
        ("locked", (128, 185), "normal"),
        ("pixels", (20, 250), "normal"),
        ("sink", (70, 240), "normal")]:
    for n in counts:
        JOBS[f"{prog}{n}"] = (prog, n, geometry, ())
JOBS["gamejoy128"] = ("game", 128, "normal", ("right",))

WATCH = [("0400", "07ff"), ("3800", "3bff"), ("d800", "dbe7"), ("d000", "d02e")]
# the starts of the routines and interrupts the chapter times, and some ends
STEPS = ["irq", "group", "idle", "copy", "out", "mux", "one", "mdone", "mout", "cut",
         "black", "ys6", "ys7", "show", "shift", "shifted", "flip", "regs", "ahead",
         "copied", "done", "main", "pick", "blankx"]
STOP = re.compile(r"\(Stop on\s+exec ([0-9a-f]{4})\)\s+(\d+)/\$[0-9a-f]+,\s+(\d+)/\$[0-9a-f]+"
                  r"\s*\n(?:Monitor: )?\.C:[0-9a-f]{4}\s.*?(\d+)\s*$", re.M)


def labels(prog):
    old = C22.HERE
    C22.HERE = HERE
    try:
        return C22.labels(prog)
    finally:
        C22.HERE = old


def steps(prog):
    """the labels the monitor stops at: STEPS and the main program's pieces"""
    lab = labels(prog)
    names = [t for t in STEPS if t in lab]
    names += sorted((k for k in lab if k.startswith("m_")), key=lambda k: lab[k])
    return [(t, lab[t]) for t in names]


def run(prog, png, frames, lines, borders="normal", joy=()):
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        prg = os.path.join(HERE, prog + ".prg")
        if joy:
            H.capture(prg, png, list(joy), borders=borders, frames=frames,
                      more=("-moncommands", mon))
        else:
            V.capture(prg, png, "pal", borders, frames, extra=("-moncommands", mon))
    return open(os.path.splitext(png)[0] + ".log", encoding="latin-1").read()


@functools.lru_cache(None)
def probe(prog, joy=()):
    """the frame (from power-on) in which the count reaches K0"""
    lab = labels(prog)
    with tempfile.TemporaryDirectory() as td:
        log = run(prog, os.path.join(td, "probe.png"), PROBE_FRAMES,
                  ["bank ram", f"break exec {lab['dump0']:04x} if @ram:$02 >= ${K0:02x}"],
                  joy=joy)
    first = [m for m in STOP.finditer(log) if int(m.group(1), 16) == lab["dump0"]]
    assert first, f"{prog}: the count never reached {K0}"
    return int(first[0].group(4)) // FRAME


def frames_of(name):
    """the frame in which the count reaches n, the photograph's frame (from
    power-on) and the run's length in frames"""
    prog, n, _g, joy = JOBS[name]
    fn = probe(prog, joy) + n - K0
    return fn, fn + 1, fn + 2


def take(name, outdir):
    prog, n, geometry, joy = JOBS[name]
    assert n + 2 < 256, name
    lab = labels(prog)
    _fn, photo, frames = frames_of(name)
    png = os.path.join(outdir, name + ".png")
    files = {s: os.path.abspath(os.path.join(outdir, f"{name}_{s}.bin"))
             for s in ("ram", "io", "map")}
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
             f'command 4 "save \\"{files["io"]}\\" 0 d000 dbff"',
             f"break exec {lab['dump4']:04x} {upto}", 'command 5 "bank ram"',
             f"break exec {lab['dump5']:04x} {upto}",
             f'command 6 "save \\"{files["map"]}\\" 0 4000 47ff"']
    for a, b in WATCH:
        lines.append(f"watch store {a} {b} {on}")
    for _t, a in steps(prog):
        lines.append(f"break exec {a:04x} {on}")
    run(prog, png, frames, lines, geometry, joy)
    with open(os.path.join(outdir, name + ".frame"), "w") as f:
        f.write(f"{photo}\n")
    return png


TRACE_TO = 252                   # the count the traces run to
TRACE = ["map", "player", "enemies", "game", "budget", "more", "locked", "pixels", "sink"]
TRACE_STEPS = ["irq", "idle", "copy", "ahead", "copied", "out", "mux", "mout", "cut", "show"]


def trace_labels(prog):
    lab = labels(prog)
    names = [t for t in TRACE_STEPS if t in lab]
    names += sorted((k for k in lab if k.startswith("m_")), key=lambda k: lab[k])
    return [(t, lab[t]) for t in names]


def trace(prog, outdir):
    """the trace of a program from power-on to the count TRACE_TO"""
    frames = probe(prog) + TRACE_TO - K0 + 1
    log = os.path.join(outdir, f"trace_{prog}.log")
    png = os.path.join(outdir, f"trace_{prog}.png")
    text = run(prog, png, frames,
               ["bank ram"] + [f"break exec {a:04x}" for _t, a in trace_labels(prog)]
               + (["watch store d020 d020"] if G.PROGRAMS[prog]["budget"] else []))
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
    for prog in TRACE:
        if names and f"trace_{prog}" not in names:
            continue
        print(trace(prog, out))


if __name__ == "__main__":
    main(sys.argv[1:])
