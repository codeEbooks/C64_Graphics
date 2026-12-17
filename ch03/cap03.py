#!/usr/bin/env python3
"""cap03.py -- the photographs of chapter 3, "The graphics lab".

    python3 cap03.py            (after gen03.py and ACME)
    python3 cap03.py unfixed    the ten photographs not taken at a fixed frame

Most of them break one of the book's rules on purpose, to show what the rule
is for: each job says which options of tools/vicecap.py it drops and which it
adds. Every photograph is taken 200 frames after power-on, except ten. Five
are taken the same way with VICE's own random start: no fixed seed, and
autostart's random delay before RUN. Five are taken when four seconds have
passed on the computer's own clock, through VICE's remote monitor, the way a
person would press a key to save the screen. Those ten are the only
photographs of the book that need not come out the same twice, and
checkup.py does not take them again.

The jobs with the monitor keep what it printed in shots/NAME.mon.
"""
import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import vicecap as V            # noqa: E402

FRAMES = V.START_FRAMES
COLOUR = ("-VICIIsaturation", "-VICIIcontrast", "-VICIIbrightness", "-VICIIgamma", "-VICIItint")
RANDOM = ("+autostart-delay-random", "-seed")
# name, program, machine, borders, options dropped, options added
JOBS = [("lab", "lab", "pal", "normal", (), ()),
        ("lab_again", "lab", "pal", "normal", (), ()),
        ("lab_nowarp", "lab", "pal", "normal", ("-warp",), ()),
        ("lab_crt", "lab", "pal", "normal", ("-VICIIfilter",), ("-VICIIfilter", "1")),
        ("lab_colours", "lab", "pal", "normal", COLOUR, ())]
JOBS += [(f"lab_random{s}", "lab", "pal", "normal", RANDOM, ("-seed", str(s))) for s in (1, 2, 3)]
# the border modes, PAL and NTSC; and the other five machines
JOBS += [("lab_full", "lab", "pal", "full", (), ()),
         ("lab_debug", "lab", "pal", "debug", (), ()),
         ("lab_ntsc", "lab", "ntsc", "normal", (), ()),
         ("lab_ntsc_full", "lab", "ntsc", "full", (), ()),
         ("lab_ntsc_debug", "lab", "ntsc", "debug", (), ())]
JOBS += [(f"lab_{m}", "lab", m, "normal", (), ())
         for m in ("palold", "palnew", "paln", "ntscold", "ntscnew")]
JOBS += [("lab_text", "lab_text", "pal", "normal", (), ())]
JOBS += [(f"where_{b}", "where", "pal", b, (), ()) for b in ("normal", "full", "debug")]
JOBS += [(f"where_ntsc_{b}", "where", "ntsc", b, (), ()) for b in ("normal", "debug")]
# the monitor: it stops lab.prg at the label count, the first time it gets there
JOBS += [("lab_monitor", "lab", "pal", "normal", (), ("-moncommands", "@monitor.txt",
                                                     "-initbreak", "=count")),
         ("lab_stopwatch", "lab", "pal", "normal", (), ("-moncommands", "@stopwatch.txt",
                                                       "-initbreak", "=count"))]
# the photographs that are not taken at a fixed frame: five with VICE's own
# random start (no -seed, and the random delay of autostart), five by the clock
RUNS = 5
VICE_OWN = [(f"lab_vice{k}", "lab", "pal", "normal", RANDOM, ()) for k in range(1, RUNS + 1)]
CLOCK = [(f"lab_clock{k}", 4.0) for k in range(1, RUNS + 1)]
PORT = 6511                    # the remote monitor of the clock photographs


def address(label, prog="lab"):
    """where a label of a program is, from ACME's list of symbols"""
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["acme", "-f", "cbm", "-l", os.path.join(td, "s"), "-o",
                        os.path.join(td, "p"), prog + ".asm"], cwd=HERE, check=True)
        for line in open(os.path.join(td, "s")):
            k, _, v = line.partition("=")
            if k.strip() == label:
                return "0x" + v.split(";")[0].strip().lstrip("$")
    raise SystemExit(f"{label}: not a label of {prog}.asm")


def monitor_text(log):
    """what the monitor printed for the commands of the file, from VICE's
    log, up to the command x: every piece it prints is a line of the log of
    its own, after "Monitor: ", and a piece that ended a line is followed by
    an empty line. The characters the monitor shows beside a dump ("Monitor
    (PETSCII): ") are left out. After x the C64 runs on, and the breakpoint
    stops it again at every frame: the log keeps those stops, the
    transcript does not."""
    a = log.index("Monitor playback command:")
    b = log.rindex("Exiting...") if "Exiting..." in log else len(log)
    text = ""
    for line in log[a:b].split("\n"):
        if line.startswith("Monitor (PETSCII): "):
            continue
        if line.startswith("Monitor playback command: "):
            command = line[len("Monitor playback command: "):]
            text += "\n(C:) " + command + "\n"
            if command == "x":
                break
        elif line.startswith("Monitor: "):
            text += line[len("Monitor: "):]
        elif line == "":
            text += "\n"
        else:
            text += "\n" + line
    # VICE's own message "VSync: Sync reset" can fall into the middle of it
    rows = [l.rstrip() for l in text.replace("VSync: Sync reset", "").strip("\n").split("\n")]
    out = [l for k, l in enumerate(rows) if l or (k and rows[k - 1])]
    return "\n".join(out) + "\n"


def run(job):
    name, prog, std, borders, drop, extra = job
    extra = tuple(os.path.join(HERE, e[1:]) if e.startswith("@") else
                  address(e[1:], prog) if e.startswith("=") else e for e in extra)
    png = os.path.join(HERE, "shots", name + ".png")
    V.capture(os.path.join(HERE, prog + ".prg"), png, std, borders, FRAMES,
              extra=extra, drop=drop)
    if "-moncommands" in extra:
        log = open(os.path.join(HERE, "shots", name + ".log"), encoding="latin-1").read()
        open(os.path.join(HERE, "shots", name + ".mon"), "w").write(monitor_text(log))
    return name


def clock(name, seconds, prog="lab"):
    """a photograph taken by the computer's clock: VICE runs at the speed of a
    real C64, with no cycle limit, and when `seconds` have passed the remote
    monitor is told to save the screen, and then to quit"""
    png = os.path.join(HERE, "shots", name + ".png")
    if os.path.exists(png):
        os.remove(png)
    home = tempfile.mkdtemp(prefix="vicecap-")
    cmd = V.command(os.path.join(HERE, prog + ".prg"), png,
                    drop=("-warp", "-limitcycles", "-exitscreenshot"),
                    extra=("-remotemonitor", "-remotemonitoraddress", f"ip4://127.0.0.1:{PORT}"))
    env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home, XDG_CACHE_HOME=home,
               XDG_STATE_HOME=home, SDL_VIDEODRIVER="dummy")
    t0 = time.time()
    vice = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(seconds - (time.time() - t0))
    with socket.create_connection(("127.0.0.1", PORT), timeout=10) as s:
        s.sendall(f'screenshot "{png}" 2\n'.encode())
        time.sleep(0.5)
        s.sendall(b"quit\n")
    log = vice.communicate(timeout=30)[0].decode("latin-1")
    open(os.path.join(HERE, "shots", name + ".log"), "w").write(log)
    if not os.path.exists(png):
        sys.exit(f"{name}: the remote monitor saved no photograph")
    return name


def main(args):
    os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)
    if args == ["unfixed"]:
        for job in VICE_OWN:
            print(run(job))
        for name, seconds in CLOCK:
            print(clock(name, seconds))
        return
    for job in JOBS:
        if not args or job[0] in args:
            print(run(job))


if __name__ == "__main__":
    main(sys.argv[1:])
