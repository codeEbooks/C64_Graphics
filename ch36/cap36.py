#!/usr/bin/env python3
"""cap36.py -- the photographs of chapter 36.

    python3 cap36.py [NAME...]

vsp.asm, crunch.asm and stretch.asm are photographed as chapter 33's
programs are (cap33.py): a photograph is named by its program and a count
n, and it is the frame after the one in which the count reaches n. A first
run of each program, the probe, finds the frame in which the count reaches
K0. In the run of the photograph the monitor saves the RAM the VIC-II sees
($0000-$3FFF) and the I/O ($D000-$DBFF) each frame until the count reaches
n, and from n - 1 on prints every store to the screen, the Color RAM and
the VIC-II's registers: meas36.py builds the photograph again from those,
after the frame before it, whose last bad line leaves the 40 codes that a
late bad line does not read again.

vspsafe.asm and vspbug.asm are run with VICE's emulation of the VSP crash
on (-VICIIvspbug) and a seed for VICE's random numbers (-seed): a seed is a
machine, the same at every run. Their photograph is the last frame of a run
of BUG_FRAMES frames; the monitor stops at the handler whenever it starts
in line 54, so that the log says until when the program ran, and saves all
64 KB of RAM in every frame from the count BUG_N on: the last save is the
run's last frame. The same seed with the emulation off gives the
memory to compare with.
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

PROBE_FRAMES = 400
K0 = 128

# name: (program, n, geometry)
JOBS = {}
for prog, counts in [("vsp", (48, 133, 200)), ("crunch", (140, 196, 200)),
                     ("stretch", (128, 136))]:
    for n in counts:
        JOBS[f"{prog}{n}"] = (prog, n, "normal")
JOBS["vspdebug"] = ("vsp", 48, "debug")
JOBS["crunchdebug"] = ("crunch", 140, "debug")

# the machines of vspsafe.asm and vspbug.asm: VICE's seeds
SEEDS = list(range(1, 9))
BUG_FRAMES = 400                # from power-on: the program starts at frame 155, so the
                                # count, a byte, stays under 256
BUG_N = 200                     # the count at which the whole RAM is saved
BUG_PHOTO_SEED = 1
BUGJOBS = {}
for prog in ("vspsafe", "vspbug"):
    for s in SEEDS:
        for on in (True, False):
            BUGJOBS[f"{prog}_s{s}{'' if on else '_off'}"] = (prog, s, on)

WATCH = [("0400", "07ff"), ("d800", "dbe7"), ("d000", "d02e")]
STEPS = ["kirq", "kout", "birq", "main", "aimv", "aimed", "aimc", "fldirq", "fldout",
         "prep", "prepped", "vstore", "vsped", "cstore", "cdone", "sclear", "sset"]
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


def run(prog, png, frames, lines, borders="normal", extra=()):
    with tempfile.TemporaryDirectory() as td:
        mon = os.path.join(td, "mon.txt")
        with open(mon, "w") as f:
            f.write("\n".join(lines + ["x"]) + "\n")
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", borders, frames,
                  extra=tuple(extra) + ("-moncommands", mon))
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
    early = f"if @ram:$02 >= ${n - 1:02x}"   # the stores: from a frame earlier
    lines = ["bank ram",
             f"break exec {lab['dump0']:04x} {upto}", 'command 1 "bank ram"',
             f"break exec {lab['dump1']:04x} {upto}",
             f'command 2 "save \\"{files["ram"]}\\" 0 0000 3fff"',
             f"break exec {lab['dump2']:04x} {upto}", 'command 3 "bank io"',
             f"break exec {lab['dump3']:04x} {upto}",
             f'command 4 "save \\"{files["io"]}\\" 0 d000 dbff"']
    for a, b in WATCH:
        lines.append(f"watch store {a} {b} {early}")
    for _t, a in steps(prog):
        lines.append(f"break exec {a:04x} {on}")
    run(prog, png, frames, lines, geometry)
    with open(os.path.join(outdir, name + ".frame"), "w") as f:
        f.write(f"{photo}\n")
    return png


def take_bug(name, outdir):
    """a run of BUG_FRAMES frames with the seed; RAM saved at count BUG_N"""
    prog, seed, on = BUGJOBS[name]
    lab = labels(prog)
    png = os.path.join(outdir, name + ".png")
    ram = os.path.abspath(os.path.join(outdir, f"{name}_ram.bin"))
    if os.path.exists(ram):
        os.remove(ram)
    lines = ["bank ram",
             f"break exec {lab['virq']:04x} if RL == ${54:02x}",
             f"break exec {lab['dump0']:04x} if @ram:$02 >= ${BUG_N:02x}",
             'command 2 "bank ram"',
             f"break exec {lab['dump1']:04x} if @ram:$02 >= ${BUG_N:02x}",
             f'command 3 "save \\"{ram}\\" 0 0000 ffff"']
    # the power-on pattern without its random bits: the emulation of the bug
    # draws its channels from the same generator, so with the bits the two
    # runs of a seed would start from different memory
    extra = ("-seed", str(seed), "-raminitrandomchance", "0") + \
        (("-VICIIvspbug",) if on else ())
    run(prog, png, BUG_FRAMES, lines, "normal", extra)
    return png


def sweep(outdir):
    """vsp.asm for 330 frames from the count 0: every store to $D011 in line
    55, one a frame, d from 0 to 39 and back"""
    lab = labels("vsp")
    png = os.path.join(outdir, "vspsweep.png")
    frames = probe("vsp") - K0 + 330
    lines = ["bank ram", f"watch store d011 d011 if RL == ${55:02x}",
             f"break exec {lab['aimed']:04x}"]
    run("vsp", png, frames, lines)
    return png


def main(names):
    out = os.path.join(HERE, "shots")
    os.makedirs(out, exist_ok=True)
    for name in JOBS:
        if names and name not in names:
            continue
        print(take(name, out))
    for name in BUGJOBS:
        if names and name not in names:
            continue
        print(take_bug(name, out))
    if not names or "vspsweep" in names:
        print(sweep(out))


if __name__ == "__main__":
    main(sys.argv[1:])
