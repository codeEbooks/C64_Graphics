#!/usr/bin/env python3
"""cap30.py -- the photographs of chapter 30.

    python3 cap30.py [NAME...]

Every program counts its frames in `frames` ($02). A photograph is named by
its program and a count n: it is the frame after the one in which the count
reaches n. A first run of each program on each machine, the probe, finds
the frame in which the count reaches K0; the count goes up by one a frame,
so the frame of n is K0's plus n - K0. In the run of the photograph the
monitor saves the RAM the VIC-II sees ($0000-$3FFF) and the I/O
($D000-$DBFF) each frame until the count reaches n, so that the last save is
the one at n; and from n on it prints every store to the screen, the Color
RAM, the VIC-II's registers and the SID's, and every start of a routine or
an interrupt the chapter times. meas30.py builds the photograph again from
those.

onefile.prg unpacks intro.prg or intro65.prg where they belong, so its
photographs stop at their labels. unpack and unpack65 are runs of onefile.prg
on each machine with no photograph to take: the clocks of its start, of go,
of unpack and of the start of the program it unpacked, to time the machine's
detection and the unpacking. song is a longer run of intro.prg: every
store to the SID for 300 frames, and every start and end of the song's
tick, to set against the song played alone in sim6502.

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

PROBE_FRAMES = 400               # the probe's run: K0 is reached well before
K0 = 128
SONG_FROM, SONG_FRAMES = 2, 300  # the song's run: counts 2 to 301

# name: (program, n, geometry, machine)
JOBS = {"logo128": ("logo", 128, "normal", "pal")}
for prog, counts in [("bars", (128, 129)), ("scroll", (128, 129)), ("border", (128, 129)),
                     ("intro", (128, 129, 130, 131)), ("wavy", (128, 129)),
                     ("cycle", (128, 129))]:
    for n in counts:
        JOBS[f"{prog}{n}"] = (prog, n, "normal", "pal")
JOBS["budget128"] = ("budget", 128, "debug", "pal")
JOBS["twice128"] = ("twice", 128, "debug", "pal")
JOBS["introntsc128"] = ("intro", 128, "normal", "ntsc")       # the PAL intro on NTSC
for n in (128, 129):
    JOBS[f"intro65_{n}"] = ("intro65", n, "normal", "ntsc")
JOBS["onefile128"] = ("onefile", 128, "normal", "pal")
JOBS["onefilentsc128"] = ("onefile", 128, "normal", "ntsc")

# the program whose labels a photograph stops at: onefile's are the program
# it unpacks
UNPACKED = {"pal": "intro", "ntsc": "intro65"}

WATCH = [("0400", "07ff"), ("d800", "dbe7"), ("d000", "d02e"), ("d400", "d418")]
STEPS = ["kirq", "music", "played", "kout", "sirq", "eirq", "birq", "main", "scroll",
         "wave", "bars", "recolour", "waving", "setup", "go", "unpack"]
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


def labels_of(prog, std):
    """the labels the photograph stops at: onefile's own, and those of the
    program it unpacks"""
    if prog != "onefile":
        return labels(prog)
    out = dict(labels(UNPACKED[std]))
    own = labels("onefile")
    out.update({k: own[k] for k in ("go", "unpack")})
    return out


def steps(prog, std):
    lab = labels_of(prog, std)
    return [(t, lab[t]) for t in STEPS if t in lab]


def run(prog, png, frames, lines, borders="normal", std="pal"):
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, std, borders, frames,
                  extra=("-moncommands", mon))
    return open(os.path.splitext(png)[0] + ".log", encoding="latin-1").read()


@functools.lru_cache(None)
def probe(prog, std):
    """the frame (from power-on) in which the count reaches K0"""
    lab = labels_of(prog, std)
    with tempfile.TemporaryDirectory() as td:
        log = run(prog, os.path.join(td, "probe.png"), PROBE_FRAMES,
                  ["bank ram", f"break exec {lab['dump0']:04x} if @ram:$02 >= ${K0:02x}"],
                  std=std)
    first = [m for m in STOP.finditer(log) if int(m.group(1), 16) == lab["dump0"]]
    assert first, f"{prog}: the count never reached {K0}"
    return int(first[0].group(4)) // V.FRAME[std]


def frames_of(name):
    """the frame in which the count reaches n, the photograph's frame (from
    power-on) and the run's length in frames"""
    prog, n, _g, std = JOBS[name]
    fn = probe(prog, std) + n - K0
    return fn, fn + 1, fn + 2


def take(name, outdir):
    prog, n, geometry, std = JOBS[name]
    assert n + 2 < 256, name
    lab = labels_of(prog, std)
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
    for _t, a in steps(prog, std):
        lines.append(f"break exec {a:04x} {on}")
    run(prog, png, frames, lines, geometry, std)
    with open(os.path.join(outdir, name + ".frame"), "w") as f:
        f.write(f"{photo}\n")
    return png


def take_song(outdir):
    """intro.prg's SID stores and the song's ticks, counts SONG_FROM on"""
    lab = labels("intro")
    first = probe("intro", "pal") + SONG_FROM - K0
    png = os.path.join(outdir, "song.png")
    on = f"if @ram:$02 >= ${SONG_FROM:02x}"
    lines = ["bank ram", f"watch store d400 d418 {on}",
             f"break exec {lab['music']:04x} {on}", f"break exec {lab['played']:04x} {on}"]
    run("intro", png, first + SONG_FRAMES + 1, lines)
    with open(os.path.join(outdir, "song.frame"), "w") as f:
        f.write(f"{first}\n")
    return png


UNPACK_FRAMES = 400             # the unpacking is over well before


def take_unpack(std, outdir):
    """onefile.prg from its start to the unpacked program's setup"""
    own = labels("onefile")
    name = {"pal": "unpack", "ntsc": "unpack65"}[std]
    png = os.path.join(outdir, name + ".png")
    lines = ["bank ram"] + [f"break exec {a:04x}" for a in
                            (own["start"], own["go"], own["unpack"],
                             labels(UNPACKED[std])["setup"])]
    run("onefile", png, UNPACK_FRAMES, lines, std=std)
    return png


def main(names):
    out = os.path.join(HERE, "shots")
    os.makedirs(out, exist_ok=True)
    for name in JOBS:
        if names and name not in names:
            continue
        print(take(name, out))
    if not names or "song" in names:
        print(take_song(out))
    for std, name in (("pal", "unpack"), ("ntsc", "unpack65")):
        if not names or name in names:
            print(take_unpack(std, out))


if __name__ == "__main__":
    main(sys.argv[1:])
