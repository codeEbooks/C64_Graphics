#!/usr/bin/env python3
"""cap06.py -- the photographs of chapter 6, "Where the VIC-II looks", and
the RAM behind them.

    python3 cap06.py [JOB ...]      (after gen06.py and ACME)

Every photograph is taken by tools/vicecap.py on the 6569, with normal
borders. A job with a label also saves the 64 KB of RAM: VICE's monitor
stops at the label (an instruction the program runs once, after which it
writes nothing more to the RAM), saves the RAM to shots/NAME.bin and lets
the program run on. In the sweeps, a breakpoint at `step` prints every stop,
with the clock, in the log.

screens.prg and fonts.prg change $D018 every STEP frames from the label `go`
on. The monitor found `go` in frame FIRST (counted from 0 at power-on); step
k is on the screen from frame FIRST + STEP * k (from line 0; step 0 from the
frame after) to FIRST + STEP * (k + 1) - 1, and its photograph is of the
frame in the middle. The job NAME_again goes once round and photographs step
0 again, with the monitor on: it saves the RAM, and its log has the clock
of every step, which meas06.py checks the frames against.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402
import gen06 as G              # noqa: E402

FIRST = {"screens": 166, "fonts": 171}         # the frame of `go`, from the log
# the sweeps: a breakpoint with no command at `step` prints, at every step,
# the clock of the cycle in which the program is about to change $D018
TRACE = {"screens": ["step"], "fonts": ["step"]}
REPORT_FRAMES = 250                            # the reports and the layouts: done by then


def sweep_frames(prog, k):
    """-limitcycles in frames for step k: the photograph is of frame N - 1"""
    return FIRST[prog] + G.STEP * k + G.STEP // 2 + 1


# name, program, frames, the label where the RAM is saved (or None)
JOBS = [("bank", "bank", REPORT_FRAMES, None)]
STEPS = {"screens": 16, "fonts": len(G.FONT_STEPS)}
for p, n in STEPS.items():
    JOBS += [(f"{p}_{k:02d}", p, sweep_frames(p, k), None) for k in range(n)]
    # once round, and step 0 again: with the monitor, the RAM and every step's clock
    JOBS += [(f"{p}_again", p, sweep_frames(p, n), "go")]
JOBS += [("port", "port", REPORT_FRAMES, None), ("colour", "colour", REPORT_FRAMES, None)]
JOBS += [(name, name, REPORT_FRAMES, "done") for name in G.SPRITE_AT]
JOBS += [(name, name, REPORT_FRAMES, "done") for name in G.MAPS]


def address(label, prog):
    """where a label of a program is, from ACME's list of symbols"""
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["acme", "-f", "cbm", "-l", os.path.join(td, "s"), "-o",
                        os.path.join(td, "p"), prog + ".asm"], cwd=HERE, check=True)
        for line in open(os.path.join(td, "s")):
            k, _, v = line.partition("=")
            if k.strip() == label:
                return v.split(";")[0].strip().lstrip("$").lower()
    raise SystemExit(f"{label}: not a label of {prog}.asm")


def take(name, prog, frames, label, outdir):
    """one job: the photograph outdir/NAME.png, and with a label the RAM,
    outdir/NAME.bin"""
    png = os.path.join(outdir, name + ".png")
    extra = ()
    with tempfile.TemporaryDirectory() as td:
        if label:
            dump = os.path.abspath(os.path.join(outdir, name + ".bin"))
            if os.path.exists(dump):
                os.remove(dump)
            at = address(label, prog)
            mon = os.path.join(td, "mon.txt")
            trace = "".join(f"break exec {address(t, prog)}\n" for t in TRACE.get(prog, ()))
            with open(mon, "w") as f:
                f.write(f"break exec {at}\nbank ram\n"
                        f'command 1 "save \\"{dump}\\" 0 0000 ffff"\n{trace}x\n')
            extra = ("-moncommands", mon)
        V.capture(os.path.join(HERE, prog + ".prg"), png, "pal", "normal", frames, extra=extra)
    return png


def main(names):
    out = os.path.join(HERE, "shots")
    os.makedirs(out, exist_ok=True)
    for name, prog, frames, label in JOBS:
        if names and name not in names:
            continue
        print(take(name, prog, frames, label, out))


if __name__ == "__main__":
    main(sys.argv[1:])
