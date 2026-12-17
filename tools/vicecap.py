#!/usr/bin/env python3
"""vicecap.py -- run a C64 program in VICE with no window, and photograph
the screen at an exact cycle.

    python3 vicecap.py PROGRAM.prg OUT.png [--ntsc] [--borders normal|full|debug]
                       [--frames N] [--palette NAME]

A joystick held from power-on is holdjoy.py's (chapter 16).

Every option that could make two runs differ is fixed here, and nowhere
else. It follows tools/c64cap.py of C64 SID Audio, with three changes for a
book about pictures:

  * no sound is emulated, so the run can go in warp: the photograph is taken
    when the emulated machine reaches a cycle count (-limitcycles), and the
    host's speed does not enter into it;
  * the border mode is a choice: "normal" is what a television shows,
    "full" and "debug" show more of the frame (chapter 24 needs them);
  * the palette is named, never left to VICE's default, and VICE's colour
    controls are set to neutral, so that a pixel of the photograph has
    exactly the RGB value of the palette file.

The cycle count starts at power-on. Autostart has typed RUN after about
three seconds of machine time, so a program is photographed FRAMES frames
after the machine started, not after the program did.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

CLOCK = {"pal": 985248, "ntsc": 1022727}          # cycles per second
FRAME = {"pal": 312 * 63, "ntsc": 263 * 65}        # cycles per frame
# the machines: "pal" is the C64 with a 6569, the book's reference; the others
# carry the other VIC-IIs (chapter 7 photographs six, chapter 2 all seven:
# "paln" is the Drean C64 of Argentina, with the 6572)
MODEL = {"pal": "c64", "ntsc": "c64ntsc", "palold": "c64old", "ntscold": "oldntsc",
         "palnew": "c64c", "ntscnew": "newntsc", "paln": "drean"}
FRAME.update({"palold": 312 * 63, "ntscold": 262 * 64,
              "palnew": 312 * 63, "ntscnew": 263 * 65, "paln": 312 * 65})
BORDERS = {"normal": 0, "full": 1, "debug": 2}
PALETTE = "pepto-pal"                              # the book's palette (day 0)
START_FRAMES = 200                                 # 3.99 s PAL: autostart is done


def vice():
    """the emulator: from the environment, then the PATH"""
    for cand in (os.environ.get("X64SC"), shutil.which("x64sc")):
        if cand and os.path.exists(cand):
            return cand
    sys.exit("x64sc not found: install VICE 3.10, or set X64SC")


def command(prg, png, standard="pal", borders="normal", frames=START_FRAMES,
            palette=PALETTE, extra=(), drop=()):
    """the VICE command line of a photograph: every option the book sets.
    drop: options to leave out, each with its value (chapter 3 breaks the
    rules one at a time, to show what each is for)"""
    opts = [("-default",), ("-seed", "1"),
            ("-model", MODEL[standard]),
            ("+sound",),                              # no sound: warp is safe
            ("-warp",),
            ("-VICIIborders", str(BORDERS[borders])),
            ("-VICIIfilter", "0"),                    # no CRT emulation
            # palette None: VICE's own colour model of the chip (chapter 7)
            *([("-VICIIintpal",)] if palette is None else
              [("-VICIIextpal",), ("-VICIIpalette", palette)]),
            # VICE's factory settings raise the saturation and the contrast of
            # every VIC-II palette by a quarter (1250); at 1000 the photograph
            # carries exactly the RGB values of the palette file (day 0)
            ("-VICIIsaturation", "1000"), ("-VICIIcontrast", "1000"),
            ("-VICIIbrightness", "1000"), ("-VICIIgamma", "1000"), ("-VICIItint", "1000"),
            ("+autostart-delay-random",),
            ("-autostartprgmode", "1"),               # inject into RAM, then RUN
            ("-limitcycles", str(frames * FRAME[standard])),
            ("-exitscreenshot", png)]
    cmd = [vice()]
    for o in opts:
        if o[0] not in drop:
            cmd += list(o)
    cmd += list(extra)
    if prg:
        cmd += ["-autostart", prg]
    return cmd


def capture(prg, png, standard="pal", borders="normal", frames=START_FRAMES,
            palette=PALETTE, extra=(), quiet=True, drop=()):
    home = tempfile.mkdtemp(prefix="vicecap-")    # no settings from a previous run
    if os.path.exists(png):
        os.remove(png)
    cmd = command(os.path.abspath(prg) if prg else None, os.path.abspath(png),
                  standard, borders, frames, palette, extra, drop)
    env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home,
               XDG_CACHE_HOME=home, XDG_STATE_HOME=home, SDL_VIDEODRIVER="dummy")
    done = subprocess.run(cmd, env=env, capture_output=True, timeout=300)
    log = (done.stdout + done.stderr).decode("latin-1")
    open(os.path.splitext(png)[0] + ".log", "w").write(log)
    shutil.rmtree(home, ignore_errors=True)
    if "cycle limit reached" not in log or not os.path.exists(png):
        sys.exit(f"{prg}: VICE stopped before the cycle limit, or wrote no photograph")
    return png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prg")
    ap.add_argument("png")
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--borders", default="normal", choices=tuple(BORDERS))
    ap.add_argument("--frames", type=int, default=START_FRAMES)
    ap.add_argument("--palette", default=PALETTE)
    a = ap.parse_args()
    capture(a.prg, a.png, "ntsc" if a.ntsc else "pal", a.borders, a.frames, a.palette)
    print(a.png)


if __name__ == "__main__":
    main()
