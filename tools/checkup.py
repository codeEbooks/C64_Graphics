#!/usr/bin/env python3
"""checkup.py -- the checklist of day 0, as a program.

    python3 tools/checkup.py

From the root of the repository. It checks that the assembler is ACME 0.97
and that every day-0 source assembles to the bytes of its program file;
that VICE is 3.10; that every photograph of day 0 comes out the same twice
and the same as the one kept in day0/shots; that a joystick held from
power-on reaches the program; and that the geometry measured on day 0 is
what meas_day0.py measures today. Then the cycle instrument, every chapter
in the order it was written, and appendices A to H (chapter 36, written
last, comes before them, because appendices A, C, D and E count its
programs): sources, programs, photographs, measurements; and verify.py,
which reassembles every program and tokenizes every BASIC one.
"""
import glob, json, os, shutil, subprocess, sys, tempfile, filecmp
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vicecap, holdjoy

fails = []
def check(ok, what):
    print(("  ok   " if ok else " FAIL  ") + what)
    if not ok:
        fails.append(what)

DAY0 = os.path.join(ROOT, "day0")
os.chdir(DAY0)
v = subprocess.run(["acme", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
check("0.97" in v, f"assembler: {v}")
tmp = tempfile.mkdtemp(prefix="checkup-")
for asm in sorted(glob.glob("*.asm")):
    if asm == "cover.asm":
        out = os.path.join(tmp, "cover.bin")
        subprocess.run(["acme", "-f", "plain", "-o", out, asm], check=True)
        check(filecmp.cmp(out, "cover.bin", shallow=False), "cover.asm assembles to cover.bin")
        continue
    prg = asm[:-4] + ".prg"
    out = os.path.join(tmp, prg)
    subprocess.run(["acme", "-f", "cbm", "-o", out, asm], check=True)
    check(filecmp.cmp(out, prg, shallow=False),
          f"{asm} assembles to the bytes of {prg} ({os.path.getsize(prg)} bytes)")
check(open("cover.bin", "rb").read() == bytes.fromhex("A93B8D11D0A9188D16D0"),
      "the four instructions on the front cover are the assembler's bytes (cover.asm)")
ver = subprocess.run([vicecap.vice(), "-version"], capture_output=True, text=True)
check("VICE 3.10" in ver.stdout + ver.stderr, "emulator: x64sc, VICE 3.10")

KEPT = [("hello", "normal", "pal"), ("palette", "normal", "pal"),
        ("ruler", "normal", "pal"), ("ruler", "full", "pal"), ("ruler", "debug", "pal"),
        ("ruler", "normal", "ntsc"), ("lines", "debug", "pal"), ("lines", "debug", "ntsc")]
for prog, borders, std in KEPT:
    name = prog if prog in ("hello", "palette") else f"{prog}_{borders}" + ("_ntsc" if std == "ntsc" else "")
    a, b = os.path.join(tmp, "a.png"), os.path.join(tmp, "b.png")
    vicecap.capture(prog + ".prg", a, std, borders)
    vicecap.capture(prog + ".prg", b, std, borders)
    check(filecmp.cmp(a, b, shallow=False) and filecmp.cmp(a, f"shots/{name}.png", shallow=False),
          f"{prog}.prg, {borders} borders, {std.upper()}: photographed twice, identical, "
          f"and identical to shots/{name}.png")
a, b = os.path.join(tmp, "ja.png"), os.path.join(tmp, "jb.png")
holdjoy.capture("joy.prg", a, ["fire", "up"])
holdjoy.capture("joy.prg", b, ["fire", "up"])
check(filecmp.cmp(a, b, shallow=False) and filecmp.cmp(a, "shots/joy_fire_up.png", shallow=False),
      "joy.prg with fire and up held from power-on: twice identical, = shots/joy_fire_up.png")
kept = json.load(open("meas_day0.json"))
subprocess.run([sys.executable, "meas_day0.py"], capture_output=True, check=True)
check(json.load(open("meas_day0.json")) == kept, "meas_day0.py measures today what it measured on day 0")
g = kept["normal_pal"]
check((g["w"], g["h"], g["x0"], g["y0"]) == (384, 272, 32, 35),
      "geometry: normal borders 384 x 272, window at (32, 35), as in C64 SID Audio")
# the cycle instrument
INSTR = os.path.join(ROOT, "instr")
os.chdir(INSTR)
sys.path.insert(0, INSTR)
import gen_cycles
for name, mask in gen_cycles.VARIANTS.items():
    check(open(name + ".asm").read() == gen_cycles.source(name, mask),
          f"gen_cycles.py writes {name}.asm as it is")
    out = os.path.join(tmp, name + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, name + ".asm"], check=True)
    png = os.path.join(tmp, name + ".png")
    vicecap.capture(out, png, frames=260)
    check(filecmp.cmp(out, name + ".prg", shallow=False) and
          filecmp.cmp(png, f"shots/{name}.png", shallow=False),
          f"{name}: assembles to its .prg, and photographs as shots/{name}.png")
r = subprocess.run([sys.executable, "meas_cycles.py"], capture_output=True, text=True)
check(r.returncode == 0, "the model predicts every reading of all 7 variants, from one start "
                         "position, and Bauer's numbers are the only ones that do")
# chapter 1, what a picture is
CH01 = os.path.join(ROOT, "ch01")
os.chdir(CH01)
sys.path.insert(0, CH01)
import gen01, cap01
g01 = os.path.join(tmp, "g01", "ch01")
os.makedirs(g01)
shutil.copy("gen01.py", g01)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g01))
subprocess.run([sys.executable, os.path.join(g01, "gen01.py")], check=True)
names = [p + ".asm" for p in gen01.PROGRAMS] + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g01, n), n, shallow=False) for n in names),
      f"gen01.py writes the {len(gen01.PROGRAMS)} sources of chapter 1 as they are")
for prog in gen01.PROGRAMS:
    out = os.path.join(tmp, "c01_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch01/{prog}.asm assembles to {prog}.prg")
same = []
for name, prog, std, borders, frames in cap01.JOBS:
    png = os.path.join(tmp, "c01_" + name + ".png")
    vicecap.capture(prog + ".prg", png, std, borders, frames)
    same.append(filecmp.cmp(png, f"shots/{name}.png", shallow=False))
check(all(same), f"ch01: all {len(same)} photographs taken again, identical to shots/")
kept01 = open("meas01.json").read()
r = subprocess.run([sys.executable, "meas01.py"], capture_output=True, text=True)
check(r.returncode == 0 and open("meas01.json").read() == kept01,
      "ch01: 8 pixels a cycle on three chips, 312/263/262 lines, every test byte read "
      "back from its photograph, meas01.json unchanged")
# chapter 2, meet the VIC-II
CH02 = os.path.join(ROOT, "ch02")
os.chdir(CH02)
sys.path.insert(0, CH02)
import gen02, cap02
g02 = os.path.join(tmp, "g02", "ch02")
os.makedirs(g02)
for f in ("gen02.py", "scene02.py"):
    shutil.copy(f, g02)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g02))
subprocess.run([sys.executable, os.path.join(g02, "gen02.py")], check=True)
texts, binaries = gen02.sources()
names = list(texts) + list(binaries) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g02, n), n, shallow=False) for n in names),
      f"gen02.py writes the {len(gen02.PROGRAMS)} sources of chapter 2 and the "
      f"{len(binaries)} data files of its modes as they are")
for prog in gen02.PROGRAMS:
    out = os.path.join(tmp, "c02_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch02/{prog}.asm assembles to {prog}.prg")
same = []
for name, prog, std, borders in cap02.JOBS:
    png = os.path.join(tmp, "c02_" + name + ".png")
    vicecap.capture(prog + ".prg", png, std, borders, cap02.FRAMES)
    same.append(filecmp.cmp(png, f"shots/{name}.png", shallow=False))
check(all(same), f"ch02: all {len(same)} photographs taken again, identical to shots/")
kept02 = open("meas02.json").read()
r = subprocess.run([sys.executable, "meas02.py"], capture_output=True, text=True)
check(r.returncode == 0 and open("meas02.json").read() == kept02,
      "ch02: the model with bad lines and sprites paints steal.prg's frame, every pixel; "
      "the 64 registers, the windows, the five modes and the sprites, the seven chips "
      "and the four banks read back; meas02.json unchanged")
# chapter 3, the graphics lab
CH03 = os.path.join(ROOT, "ch03")
os.chdir(CH03)
sys.path.insert(0, CH03)
import gen03, cap03
g03 = os.path.join(tmp, "g03", "ch03")
os.makedirs(g03)
shutil.copy("gen03.py", g03)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g03))
subprocess.run([sys.executable, os.path.join(g03, "gen03.py")], check=True)
names = list(gen03.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g03, n), n, shallow=False) for n in names),
      f"gen03.py writes the {len(gen03.PROGRAMS)} sources of chapter 3 and its two "
      "files of monitor commands as they are")
for prog in gen03.PROGRAMS:
    out = os.path.join(tmp, "c03_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch03/{prog}.asm assembles to {prog}.prg")
same = []
for name, prog, std, borders, drop, extra in cap03.JOBS:
    png = os.path.join(tmp, "c03_" + name + ".png")
    extra = tuple(os.path.join(CH03, e[1:]) if e.startswith("@") else
                  cap03.address(e[1:], prog) if e.startswith("=") else e for e in extra)
    vicecap.capture(prog + ".prg", png, std, borders, cap03.FRAMES, extra=extra, drop=drop)
    ok = filecmp.cmp(png, f"shots/{name}.png", shallow=False)
    if "-moncommands" in extra:
        log = open(png[:-4] + ".log", encoding="latin-1").read()
        ok = ok and cap03.monitor_text(log) == open(f"shots/{name}.mon").read()
    same.append(ok)
check(all(same), f"ch03: all {len(same)} photographs at a fixed cycle taken again, identical "
                 "to shots/, and the monitor's two transcripts the same")
VOLATILE03 = ("versions", "unfixed")
kept03 = {k: v for k, v in json.load(open("meas03.json")).items() if k not in VOLATILE03}
r = subprocess.run([sys.executable, "meas03.py"], capture_output=True, text=True)
now03 = {k: v for k, v in json.load(open("meas03.json")).items() if k not in VOLATILE03}
check(r.returncode == 0 and now03 == kept03,
      "ch03: the rules broken one at a time, the geometry, the eight sprites, the monitor "
      "and its stopwatch (85 cycles, as on paper) read back; meas03.json unchanged but for "
      "the tools' versions and the ten photographs not taken at a fixed frame")
r = subprocess.run([sys.executable, os.path.join(ROOT, "verify.py")], capture_output=True, text=True)
check(r.returncode == 0, "verify.py: " + r.stdout.strip().splitlines()[-1])
# chapter 4, hello, VIC
CH04 = os.path.join(ROOT, "ch04")
os.chdir(CH04)
sys.path.insert(0, CH04)
import gen04, cap04, meas04
g04 = os.path.join(tmp, "g04", "ch04")
os.makedirs(g04)
shutil.copy("gen04.py", g04)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g04))
subprocess.run([sys.executable, os.path.join(g04, "gen04.py")], check=True)
names = list(gen04.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g04, n), n, shallow=False) for n in names),
      f"gen04.py writes the {len(gen04.PROGRAMS)} sources in assembly of chapter 4, the "
      f"{len(gen04.BASIC)} in BASIC and the files of monitor commands as they are")
for prog in gen04.PROGRAMS:
    out = os.path.join(tmp, "c04_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch04/{prog}.asm assembles to {prog}.prg")
for prog in gen04.BASIC:
    out = os.path.join(tmp, "c04_" + prog + "_bas.prg")
    subprocess.run(["petcat", "-w2", "-o", out, "--", prog + ".bas"], check=True, capture_output=True)
    check(filecmp.cmp(out, prog + "_bas.prg", shallow=False),
          f"ch04/{prog}.bas tokenizes to {prog}_bas.prg (petcat -w2)")
same = []
for name, prog, std, borders, frames, extra, *drop in cap04.JOBS:
    png = os.path.join(tmp, "c04_" + name + ".png")
    vicecap.capture(prog + ".prg" if prog else None, png, std, borders, frames,
                    extra=extra, drop=drop[0] if drop else ())
    ok = filecmp.cmp(png, f"shots/{name}.png", shallow=False)
    if "-moncommands" in extra:
        stops = lambda f: meas04.HIT.findall(open(f, encoding="latin-1").read())
        ok = ok and stops(png[:-4] + ".log") == stops(f"shots/{name}.log")
    same.append(ok)
check(all(same), f"ch04: all {len(same)} photographs taken again, identical to shots/, and "
                 "every stop of the monitor's watches the same")
kept04 = {k: v for k, v in json.load(open("meas04.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas04.py"], capture_output=True, text=True)
now04 = {k: v for k, v in json.load(open("meas04.json")).items() if k != "versions"}
check(r.returncode == 0 and now04 == kept04,
      "ch04: three KERNALs, the cost of a POKE, the sprite, the bar written by the model "
      "write for write, the interrupts and the twin bar read back; meas04.json unchanged "
      "but for the tools' versions")
# chapter 5, the frame, measured
CH05 = os.path.join(ROOT, "ch05")
os.chdir(CH05)
sys.path.insert(0, CH05)
import gen05, cap05
g05 = os.path.join(tmp, "g05", "ch05")
os.makedirs(g05)
shutil.copy("gen05.py", g05)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g05))
subprocess.run([sys.executable, os.path.join(g05, "gen05.py")], check=True)
names = list(gen05.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g05, n), n, shallow=False) for n in names),
      f"gen05.py writes the {len(gen05.PROGRAMS)} sources of chapter 5 as they are")
for prog in gen05.PROGRAMS:
    out = os.path.join(tmp, "c05_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch05/{prog}.asm assembles to {prog}.prg")
same = []
for name, prog, std, borders, frames, extra in cap05.JOBS:
    png = os.path.join(tmp, "c05_" + name + ".png")
    vicecap.capture(prog + ".prg", png, std, borders, frames, extra=extra)
    same.append(filecmp.cmp(png, f"shots/{name}.png", shallow=False))
check(all(same), f"ch05: all {len(same)} photographs taken again on the three chips, "
                 "identical to shots/")
kept05 = {k: v for k, v in json.load(open("meas05.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas05.py"], capture_output=True, text=True)
now05 = {k: v for k, v in json.load(open("meas05.json")).items() if k != "versions"}
check(r.returncode == 0 and now05 == kept05,
      "ch05: the nine bits of the line, the vernier, the timer locked to the frame, the "
      "clock of day, the window, the sprites under the border, DEN and the frame of Where "
      "it breaks read back, every model as fitted; meas05.json unchanged but for the "
      "tools' versions")
# chapter 6, where the VIC-II looks
CH06 = os.path.join(ROOT, "ch06")
os.chdir(CH06)
sys.path.insert(0, CH06)
import gen06, cap06
g06 = os.path.join(tmp, "g06", "ch06")
os.makedirs(g06)
shutil.copy("gen06.py", g06)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g06))
subprocess.run([sys.executable, os.path.join(g06, "gen06.py")], check=True)
names = list(gen06.sources()) + list(gen06.binaries()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g06, n), n, shallow=False) for n in names),
      f"gen06.py writes the {len(gen06.PROGRAMS)} sources of chapter 6 and the picture "
      "of its bitmaps as they are")
for prog in gen06.PROGRAMS:
    out = os.path.join(tmp, "c06_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch06/{prog}.asm assembles to {prog}.prg")
s06 = os.path.join(tmp, "s06")
os.makedirs(s06)
same = []
for name, prog, frames, label in cap06.JOBS:
    cap06.take(name, prog, frames, label, s06)
    ok = filecmp.cmp(os.path.join(s06, name + ".png"), f"shots/{name}.png", shallow=False)
    if label:
        ok = ok and filecmp.cmp(os.path.join(s06, name + ".bin"), f"shots/{name}.bin", shallow=False)
    same.append(ok)
check(all(same), f"ch06: all {len(same)} photographs taken again, identical to shots/, and "
                 f"the {sum(1 for j in cap06.JOBS if j[3])} copies of the RAM the same")
kept06 = {k: v for k, v in json.load(open("meas06.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas06.py"], capture_output=True, text=True)
now06 = {k: v for k, v in json.load(open("meas06.json")).items() if k != "versions"}
check(r.returncode == 0 and now06 == kept06,
      "ch06: the port $DD00, the sixteen screens and the ten sets and bitmaps drawn by "
      "tools/vicmem.py without a pixel wrong, $01 as the PLA's table, Color RAM, the "
      "sprite at $1000 and the three layouts; meas06.json unchanged but for the tools' "
      "versions")
# chapter 7, the sixteen colours
CH07 = os.path.join(ROOT, "ch07")
os.chdir(CH07)
sys.path.insert(0, CH07)
import gen07, cap07
written = {"bars.asm": gen07.bars(), "mix.asm": gen07.mix(), "text.asm": gen07.text(),
           "pic.asm": gen07.pic(),
           "ramp.asm": gen07.ramp(gen07.RAMP, "ramp", "the sixteen colours, from the darkest to the lightest."),
           "ramp_bad.asm": gen07.ramp(gen07.RAMP_BAD, "ramp_bad",
                                      "the same bands in the order of their numbers: Where it breaks.")}
bm, sc = gen07.picture_cells(gen07.picture())
check(all(open(k).read() == v for k, v in written.items())
      and open("pic_bitmap.bin", "rb").read() == bm and open("pic_screen.bin", "rb").read() == sc,
      "gen07.py writes the six sources of chapter 7 and the picture's data as they are")
for prog in gen07.PROGRAMS:
    out = os.path.join(tmp, prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch07/{prog}.asm assembles to {prog}.prg")
same = []
for name, prog, std, pal, extra in cap07.JOBS:
    png = os.path.join(tmp, "c7_" + name + ".png")
    vicecap.capture(prog + ".prg", png, std, "normal", cap07.FRAMES, pal, extra)
    same.append(filecmp.cmp(png, f"shots/{name}.png", shallow=False))
check(all(same), f"ch07: all {len(same)} photographs taken again, identical to shots/")
kept7 = open("meas07.json").read()
r = subprocess.run([sys.executable, "meas07.py"], capture_output=True, text=True)
check(r.returncode == 0 and open("meas07.json").read() == kept7,
      "ch07: six chips agree with Pepto's table, grey.py = VICE at saturation 0, "
      "meas07.json unchanged")
# chapter 8, standard character mode
CH08 = os.path.join(ROOT, "ch08")
os.chdir(CH08)
sys.path.insert(0, CH08)
import gen08, cap08
g08 = os.path.join(tmp, "g08", "ch08")
os.makedirs(g08)
shutil.copy("gen08.py", g08)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g08))
subprocess.run([sys.executable, os.path.join(g08, "gen08.py")], check=True)
names = list(gen08.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g08, n), n, shallow=False) for n in names),
      f"gen08.py writes the {len(gen08.PROGRAMS)} sources of chapter 8 as they are")
for prog in gen08.PROGRAMS:
    out = os.path.join(tmp, "c08_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch08/{prog}.asm assembles to {prog}.prg")
s08 = os.path.join(tmp, "s08")
os.makedirs(s08)
same = []
for name, (_b, _f, save, _t) in cap08.JOBS.items():
    cap08.take(name, s08)
    ok = filecmp.cmp(os.path.join(s08, name + ".png"), f"shots/{name}.png", shallow=False)
    if save:
        for suffix in (".bin", "_col.bin"):
            ok = ok and filecmp.cmp(os.path.join(s08, name + suffix), f"shots/{name}{suffix}",
                                    shallow=False)
    same.append(ok)
saved08 = sum(1 for j in cap08.JOBS.values() if j[2])
check(all(same), f"ch08: all {len(same)} photographs taken again, identical to shots/, and "
                 f"the {saved08} copies of the RAM and of Color RAM the same")
kept08 = {k: v for k, v in json.load(open("meas08.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas08.py"], capture_output=True, text=True)
now08 = {k: v for k, v in json.load(open("meas08.json")).items() if k != "versions"}
check(r.returncode == 0 and now08 == kept08,
      "ch08: the screen codes and CHROUT's conversion, the rows, print, dec16, the four "
      "clears and the fills, the two sets, the title and Where it breaks: every text "
      "photograph drawn by tools/vicmem.py without a pixel wrong, every border pixel of "
      "the clears from the clocks, every cycle of the book's routines from "
      "tools/sim6502.py; meas08.json unchanged but for the tools' versions")
# chapter 9, custom characters
CH09 = os.path.join(ROOT, "ch09")
os.chdir(CH09)
sys.path.insert(0, CH09)
import gen09, cap09
g09 = os.path.join(tmp, "g09")
for d in ("ch09", "ch08", "tools"):
    os.makedirs(os.path.join(g09, d))
for f in ("gen09.py", "digits.txt", "tiles.txt"):
    shutil.copy(f, os.path.join(g09, "ch09"))
shutil.copy(os.path.join(ROOT, "ch08", "gen08.py"), os.path.join(g09, "ch08"))
shutil.copy(os.path.join(ROOT, "tools", "glyphs.py"), os.path.join(g09, "tools"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g09)
subprocess.run([sys.executable, os.path.join(g09, "ch09", "gen09.py")], check=True)
names = list(gen09.sources()) + ["vic.inc", "stub.inc", "digits.bin", "tiles.bin"]
check(all(filecmp.cmp(os.path.join(g09, "ch09", n), n, shallow=False) for n in names),
      f"gen09.py writes the {len(gen09.PROGRAMS)} sources of chapter 9 and the two sets of "
      f"glyphs, from digits.txt and tiles.txt, as they are")
for prog in gen09.PROGRAMS:
    out = os.path.join(tmp, "c09_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch09/{prog}.asm assembles to {prog}.prg")
s09 = os.path.join(tmp, "s09")
os.makedirs(s09)
same = []
for name, (_p, _b, _f, save, _t) in cap09.JOBS.items():
    cap09.take(name, s09)
    ok = filecmp.cmp(os.path.join(s09, name + ".png"), f"shots/{name}.png", shallow=False)
    suffixes = (".bin", "_col.bin") if save is True else (".bin",) if save else ()
    for suffix in suffixes:
        ok = ok and filecmp.cmp(os.path.join(s09, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    same.append(ok)
saved09 = sum(1 for j in cap09.JOBS.values() if j[3])
check(all(same), f"ch09: all {len(same)} photographs taken again, identical to shots/, and "
                 f"the {saved09} copies of the RAM (and of Color RAM) the same")
kept09 = {k: v for k, v in json.load(open("meas09.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas09.py"], capture_output=True, text=True)
now09 = {k: v for k, v in json.load(open("meas09.json")).items() if k != "versions"}
check(r.returncode == 0 and now09 == kept09,
      "ch09: the ROM's glyphs, the two copies, tools/glyphs.py there and back and its error "
      "messages, the partial set, the room and the hall, the animation, the three movers and "
      "Where it breaks: every text photograph drawn by tools/vicmem.py without a pixel wrong, "
      "every cycle of the book's routines from tools/sim6502.py; meas09.json unchanged but "
      "for the tools' versions")
# chapter 10, multicolour and extended background
CH10 = os.path.join(ROOT, "ch10")
os.chdir(CH10)
sys.path.insert(0, CH10)
import gen10, cap10
g10 = os.path.join(tmp, "g10")
for d in ("ch10", "ch09", "ch08", "tools"):
    os.makedirs(os.path.join(g10, d))
shutil.copy("gen10.py", os.path.join(g10, "ch10"))
shutil.copy("mctiles.txt", os.path.join(g10, "ch10"))
for f in ("gen09.py", "digits.txt", "tiles.txt"):
    shutil.copy(os.path.join(ROOT, "ch09", f), os.path.join(g10, "ch09"))
shutil.copy(os.path.join(ROOT, "ch08", "gen08.py"), os.path.join(g10, "ch08"))
for f in ("glyphs.py", "meas.py"):
    shutil.copy(os.path.join(ROOT, "tools", f), os.path.join(g10, "tools"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g10)
subprocess.run([sys.executable, os.path.join(g10, "ch10", "gen10.py")], check=True)
names = list(gen10.sources()) + ["vic.inc", "stub.inc", "mctiles.bin"]
check(all(filecmp.cmp(os.path.join(g10, "ch10", n), n, shallow=False) for n in names),
      f"gen10.py writes the {len(gen10.PROGRAMS)} sources of chapter 10 and the multicolour "
      "glyphs, from mctiles.txt, as they are")
for prog in gen10.PROGRAMS:
    out = os.path.join(tmp, "c10_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch10/{prog}.asm assembles to {prog}.prg")
s10 = os.path.join(tmp, "s10")
os.makedirs(s10)
same = []
for name, (_p, _b, _f, save, _t) in cap10.JOBS.items():
    cap10.take(name, s10)
    ok = filecmp.cmp(os.path.join(s10, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in ((".bin", "_col.bin", "_vic.bin") if save else ()):
        ok = ok and filecmp.cmp(os.path.join(s10, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    same.append(ok)
saved10 = sum(1 for j in cap10.JOBS.values() if j[3])
check(all(same), f"ch10: all {len(same)} photographs taken again, identical to shots/, and "
                 f"the {saved10} copies of the RAM, Color RAM and the VIC-II's registers the same")
kept10 = {k: v for k, v in json.load(open("meas10.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas10.py"], capture_output=True, text=True)
now10 = {k: v for k, v in json.load(open("meas10.json")).items() if k != "versions"}
check(r.returncode == 0 and now10 == kept10,
      "ch10: the sixteen values of Color RAM, tools/glyphs.py's multicolour glyphs there and "
      "back and its error messages, the room in multicolour, the sprites behind it, the "
      "window in four backgrounds, the two bits on BASIC's screen, the invalid modes and the "
      "hidden rows, and Where it breaks: every photograph drawn by tools/vicmem.py without a "
      "pixel wrong, $D01F as the model says, every cycle from tools/sim6502.py; meas10.json "
      "unchanged but for the tools' versions")
# chapter 11, hires bitmap
CH11 = os.path.join(ROOT, "ch11")
os.chdir(CH11)
sys.path.insert(0, CH11)
import gen11, cap11
g11 = os.path.join(tmp, "g11")
for d in ("ch11", "ch08"):
    os.makedirs(os.path.join(g11, d))
shutil.copy("gen11.py", os.path.join(g11, "ch11"))
shutil.copy(os.path.join(ROOT, "ch08", "gen08.py"), os.path.join(g11, "ch08"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g11)
subprocess.run([sys.executable, os.path.join(g11, "ch11", "gen11.py")], check=True)
names = list(gen11.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g11, "ch11", n), n, shallow=False) for n in names),
      f"gen11.py writes the {len(gen11.PROGRAMS)} sources of chapter 11 as they are")
for prog in gen11.PROGRAMS:
    out = os.path.join(tmp, "c11_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch11/{prog}.asm assembles to {prog}.prg")
s11 = os.path.join(tmp, "s11")
os.makedirs(s11)
same = []
for name, (_p, _b, _f, save, _t) in cap11.JOBS.items():
    cap11.take(name, s11)
    ok = filecmp.cmp(os.path.join(s11, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in ((".bin", "_col.bin", "_vic.bin", "_cia.bin") if save else ()):
        ok = ok and filecmp.cmp(os.path.join(s11, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    same.append(ok)
saved11 = sum(1 for j in cap11.JOBS.values() if j[3])
check(all(same), f"ch11: all {len(same)} photographs taken again, identical to shots/, and "
                 f"the {saved11} copies of the RAM, Color RAM, the VIC-II's registers and "
                 "CIA 2's ports the same")
kept11 = {k: v for k, v in json.load(open("meas11.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas11.py"], capture_output=True, text=True)
now11 = {k: v for k, v in json.load(open("meas11.json")).items() if k != "versions"}
check(r.returncode == 0 and now11 == kept11,
      "ch11: the order of the bitmap, the ROM under it at $0000, the 256 colour bytes, the "
      "clash, plot, the lines, the box, fill, circle and disc, the two clears, the two "
      "bitmaps swapped on line 251, the text, and Where it breaks: every photograph drawn by "
      "tools/vicmem.py without a pixel wrong, every bit the routines set equal to gen11.py's "
      "Python, every cycle from tools/sim6502.py; meas11.json unchanged but for the tools' "
      "versions")
# chapter 12, multicolour bitmap
CH12 = os.path.join(ROOT, "ch12")
os.chdir(CH12)
sys.path.insert(0, CH12)
import gen12, cap12
g12 = os.path.join(tmp, "g12")
for d in ("ch12", "ch11", "ch08"):
    os.makedirs(os.path.join(g12, d))
shutil.copy("gen12.py", os.path.join(g12, "ch12"))
shutil.copy(os.path.join(ROOT, "ch11", "gen11.py"), os.path.join(g12, "ch11"))
shutil.copy(os.path.join(ROOT, "ch08", "gen08.py"), os.path.join(g12, "ch08"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g12)
subprocess.run([sys.executable, os.path.join(g12, "ch12", "gen12.py")], check=True)
names = list(gen12.sources()) + list(gen12.data()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g12, "ch12", n), n, shallow=False) for n in names),
      f"gen12.py writes the {len(gen12.PROGRAMS)} sources of chapter 12 and the six files of "
      "the picture's data as they are")
for prog in gen12.PROGRAMS:
    out = os.path.join(tmp, "c12_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch12/{prog}.asm assembles to {prog}.prg")
s12 = os.path.join(tmp, "s12")
os.makedirs(s12)
same = []
for name, (_p, _b, _f, save, _t) in cap12.JOBS.items():
    cap12.take(name, s12)
    ok = filecmp.cmp(os.path.join(s12, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in ((".bin", "_col.bin", "_vic.bin", "_cia.bin") if save else ()):
        ok = ok and filecmp.cmp(os.path.join(s12, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    same.append(ok)
saved12 = sum(1 for j in cap12.JOBS.values() if j[3])
check(all(same), f"ch12: all {len(same)} photographs taken again, identical to shots/, and "
                 f"the {saved12} copies of the RAM, Color RAM, the VIC-II's registers and "
                 "CIA 2's ports the same")
kept12 = {k: v for k, v in json.load(open("meas12.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas12.py"], capture_output=True, text=True)
now12 = {k: v for k, v in json.load(open("meas12.json")).items() if k != "versions"}
check(r.returncode == 0 and now12 == kept12,
      "ch12: the four pairs, mcplot's wide pixels, mcpen's five discs and their clash, the "
      "landscape inside the limits, the panel's two changes of mode in every frame, and "
      "Where it breaks: every photograph drawn by tools/vicmem.py without a pixel wrong, "
      "every pair and every colour byte equal to gen12.py's Python, every cycle from "
      "tools/sim6502.py; meas12.json unchanged but for the tools' versions")
# chapter 13, pictures
CH13 = os.path.join(ROOT, "ch13")
os.chdir(CH13)
sys.path.insert(0, CH13)
import gen13, cap13
g13 = os.path.join(tmp, "g13")
for d in ("ch13", "ch12", "ch11", "ch08", "tools"):
    os.makedirs(os.path.join(g13, d))
shutil.copy("gen13.py", os.path.join(g13, "ch13"))
for d, f in (("ch12", "gen12.py"), ("ch11", "gen11.py"), ("ch08", "gen08.py"),
             ("tools", "mcconv.py"), ("tools", "rle.py"), ("tools", "meas.py")):
    shutil.copy(os.path.join(ROOT, d, f), os.path.join(g13, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g13)
subprocess.run([sys.executable, os.path.join(g13, "ch13", "gen13.py")], check=True)
names = list(gen13.sources()) + list(gen13.data()) + ["sunset.png", "pictures.d64",
                                                       "vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g13, "ch13", n), n, shallow=False) for n in names),
      f"gen13.py draws sunset.png, converts it, packs two pictures, makes pictures.d64 "
      f"and writes the {len(gen13.PROGRAMS)} sources of chapter 13, all as they are")
for prog in gen13.PROGRAMS:
    out = os.path.join(tmp, "c13_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch13/{prog}.asm assembles to {prog}.prg")
conv = os.path.join(ROOT, "tools", "mcconv.py")
for extra, koa, rep in (([], "sunset_flat.koa", "sunset_flat_report.txt"),
                        (["--dither"], "sunset.koa", "sunset_report.txt"),
                        (["--dither", "--fixes", "sunset_fixes.txt"], "sunset_fixed.koa",
                         "sunset_fixed_report.txt")):
    out = os.path.join(tmp, "c13_" + koa)
    r = subprocess.run([sys.executable, conv, "sunset.png", out, "--report", out + ".txt"] + extra,
                       capture_output=True, text=True)
    check(r.returncode == 0 and filecmp.cmp(out, koa, shallow=False)
          and filecmp.cmp(out + ".txt", rep, shallow=False),
          " ".join(["tools/mcconv.py sunset.png"] + extra) + f": {koa} and {rep} as they are")
for src, load, packed in (("sunset_fixed.koa", "0x2000", "sunset_fixed.rle"),
                          ("landscape.koa", "0x8800", "landscape.rle")):
    out = os.path.join(tmp, "c13_" + packed)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "rle.py"), "pack", src, out,
                        "--skip", "2", "--load", load], capture_output=True, text=True)
    check(r.returncode == 0 and filecmp.cmp(out, packed, shallow=False),
          f"tools/rle.py packs {src} into {packed} as it is")
s13 = os.path.join(tmp, "s13")
os.makedirs(s13)
same = []
for name, (_p, _f, save, _t, _d) in cap13.JOBS.items():
    cap13.take(name, s13)
    ok = filecmp.cmp(os.path.join(s13, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in ((".bin", "_col.bin", "_vic.bin", "_cia.bin") if save else ()):
        ok = ok and filecmp.cmp(os.path.join(s13, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    same.append(ok)
saved13 = sum(1 for j in cap13.JOBS.values() if j[2])
drive13 = sum(1 for j in cap13.JOBS.values() if j[4])
check(all(same), f"ch13: all {len(same)} photographs taken again, identical to shots/, {drive13} "
                 f"of them through the emulated 1541, and the {saved13} copies of the RAM, Color "
                 "RAM, the VIC-II's registers and CIA 2's ports the same")
kept13 = {k: v for k, v in json.load(open("meas13.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas13.py"], capture_output=True, text=True)
now13 = {k: v for k, v in json.load(open("meas13.json")).items() if k != "versions"}
check(r.returncode == 0 and now13 == kept13,
      "ch13: the converter's three pictures, the fixes, show's dark frame, the packed "
      "pictures, the four levels of the fade, two pictures from the disk and Where it "
      "breaks: every photograph equal to tools/vicmem.py's and to the Koala file's own, "
      "every cycle outside LOAD from tools/sim6502.py; meas13.json unchanged but for the "
      "tools' versions")
# chapter 14, sprite fundamentals
CH14 = os.path.join(ROOT, "ch14")
os.chdir(CH14)
sys.path.insert(0, CH14)
import gen14, cap14
g14 = os.path.join(tmp, "g14")
for d in ("ch14", "ch11", "ch08", "tools"):
    os.makedirs(os.path.join(g14, d))
for f in ("gen14.py", "shapes.txt"):
    shutil.copy(f, os.path.join(g14, "ch14"))
for d, f in (("ch11", "gen11.py"), ("ch08", "gen08.py"), ("tools", "sprites.py")):
    shutil.copy(os.path.join(ROOT, d, f), os.path.join(g14, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g14)
subprocess.run([sys.executable, os.path.join(g14, "ch14", "gen14.py")], check=True)
names = list(gen14.sources()) + ["wheels.txt", "shapes.bin", "wheels.bin", "vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g14, "ch14", n), n, shallow=False) for n in names),
      f"gen14.py draws the wheel, makes the shapes' bytes with tools/sprites.py and writes "
      f"the {len(gen14.PROGRAMS)} sources of chapter 14, all as they are")
spr = os.path.join(ROOT, "tools", "sprites.py")
back = os.path.join(tmp, "c14_back.png")
r1 = subprocess.run([sys.executable, spr, "shapes.txt", "--png", back], capture_output=True)
r2 = subprocess.run([sys.executable, spr, back, "--first", "192", "-o", back + ".bin"],
                    capture_output=True)
check(r1.returncode == 0 and r2.returncode == 0
      and filecmp.cmp(back + ".bin", "shapes.bin", shallow=False),
      "tools/sprites.py: shapes.txt to a PNG and back gives shapes.bin byte for byte")
bad = os.path.join(tmp, "c14_bad.txt")
lines = open("shapes.txt").read().splitlines()
k = lines.index("sprite 192 balloon") + 3
open(bad, "w").write("\n".join(lines[:k] + [lines[k][:-1]] + lines[k + 1:]) + "\n")
r = subprocess.run([sys.executable, spr, bad, "-o", bad + ".bin"], capture_output=True, text=True)
check(r.returncode == 1 and f"c14_bad.txt:{k + 1}: a row of 23 characters" in r.stderr
      and not os.path.exists(bad + ".bin"),
      "tools/sprites.py: a row one character short is reported with its line, and nothing "
      "is written")
for prog in gen14.PROGRAMS:
    out = os.path.join(tmp, "c14_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch14/{prog}.asm assembles to {prog}.prg")
s14 = os.path.join(tmp, "s14")
os.makedirs(s14)
same = []
for name, (_p, _std, _f, save, _t) in cap14.JOBS.items():
    cap14.take(name, s14)
    ok = filecmp.cmp(os.path.join(s14, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in ((".bin", "_col.bin", "_vic.bin", "_cia.bin") if save else ()):
        ok = ok and filecmp.cmp(os.path.join(s14, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    same.append(ok)
ntsc14 = sum(1 for j in cap14.JOBS.values() if j[1] == "ntsc")
check(all(same), f"ch14: all {len(same)} photographs taken again, identical to shots/, "
                 f"{ntsc14} of them on an NTSC machine, and the copies of the RAM, Color "
                 "RAM, the VIC-II's registers and CIA 2's ports the same")
kept14 = {k: v for k, v in json.load(open("meas14.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas14.py"], capture_output=True, text=True)
now14 = {k: v for k, v in json.load(open("meas14.json")).items() if k != "versions"}
check(r.returncode == 0 and now14 == kept14,
      "ch14: the balloon's bytes as a grid and as a sprite, eight pointers turning eight "
      "wheels, the border in front of the sprites on PAL and NTSC, what parked sprites "
      "cost, sixteen objects of eight sprites, bank 3, and the ninth bit: every "
      "photograph drawn by tools/vicmem.py without a pixel wrong, the counts of parked.prg "
      "from tools/sim6502.py; meas14.json unchanged but for the tools' versions")
# chapter 15, multicolour, expansion and priority
CH15 = os.path.join(ROOT, "ch15")
os.chdir(CH15)
sys.path.insert(0, CH15)
import gen15, cap15
g15 = os.path.join(tmp, "g15")
for d in ("ch15", "ch14", "ch11", "ch08", "tools"):
    os.makedirs(os.path.join(g15, d))
for f in ("gen15.py", "shapes.txt"):
    shutil.copy(f, os.path.join(g15, "ch15"))
for d, f in (("ch14", "gen14.py"), ("ch11", "gen11.py"), ("ch08", "gen08.py"),
             ("tools", "sprites.py")):
    shutil.copy(os.path.join(ROOT, d, f), os.path.join(g15, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g15)
subprocess.run([sys.executable, os.path.join(g15, "ch15", "gen15.py")], check=True)
names = list(gen15.sources()) + ["made.txt", "shapes.bin", "made.bin", "vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g15, "ch15", n), n, shallow=False) for n in names),
      f"gen15.py draws the outline, the disc and the planet, makes the shapes' bytes with "
      f"tools/sprites.py and writes the {len(gen15.PROGRAMS)} sources of chapter 15, all as "
      "they are")
back = os.path.join(tmp, "c15_back.png")
mc_only = os.path.join(tmp, "c15_mc.txt")
open(mc_only, "w").write(open("shapes.txt").read())
r1 = subprocess.run([sys.executable, spr, mc_only, "--png", back, "-o", mc_only + ".bin"],
                    capture_output=True)
r2 = subprocess.run([sys.executable, spr, back, "--first", "192", "--shared", "0,1",
                     "-o", back + ".bin", "--text"], capture_output=True, text=True)
check(r1.returncode == 0 and r2.returncode == 0
      and filecmp.cmp(back + ".bin", "shapes.bin", shallow=False)
      and filecmp.cmp(mc_only + ".bin", "shapes.bin", shallow=False)
      and "sprite 193 colour 10" in r2.stdout,
      "tools/sprites.py, multicolour: shapes.txt to a PNG in the C64's colours and back, "
      "with the two shared colours named, gives shapes.bin byte for byte, and each "
      "sprite's own colour")
bad = os.path.join(tmp, "c15_bad.txt")
lines = open("shapes.txt").read().splitlines()
k = lines.index("sprite 192 fish colour 5") + 5
open(bad, "w").write("\n".join(lines[:k] + [lines[k] + "."] + lines[k + 1:]) + "\n")
r = subprocess.run([sys.executable, spr, bad, "-o", bad + ".bin"], capture_output=True, text=True)
check(r.returncode == 1
      and f"c15_bad.txt:{k + 1}: a row of 13 characters: 12 for a multicolour sprite" in r.stderr
      and not os.path.exists(bad + ".bin"),
      "tools/sprites.py: a multicolour row one character long is reported with its line, "
      "and nothing is written")
for prog in gen15.PROGRAMS:
    out = os.path.join(tmp, "c15_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch15/{prog}.asm assembles to {prog}.prg")
s15 = os.path.join(tmp, "s15")
os.makedirs(s15)
same = []
for name, (_p, _std, _f, save, _t) in cap15.JOBS.items():
    cap15.take(name, s15)
    ok = filecmp.cmp(os.path.join(s15, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in ((".bin", "_col.bin", "_vic.bin", "_cia.bin") if save else ()):
        ok = ok and filecmp.cmp(os.path.join(s15, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    same.append(ok)
check(all(same), f"ch15: all {len(same)} photographs taken again, identical to shots/, and "
                 "the copies of the RAM, Color RAM, the VIC-II's registers and CIA 2's "
                 "ports the same")
kept15 = {k: v for k, v in json.load(open("meas15.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas15.py"], capture_output=True, text=True)
now15 = {k: v for k, v in json.load(open("meas15.json")).items() if k != "versions"}
check(r.returncode == 0 and now15 == kept15,
      "ch15: multicolour sprites read in pairs, two shared colours, expansion and what it "
      "costs, the order of the eight, a figure of four sprites, priority in the five modes "
      "and the hole it makes, a hires outline over a multicolour body, and the pair 01 "
      "behind which no sprite hides: every photograph drawn by tools/vicmem.py without a "
      "pixel wrong, the counts of cost.prg from tools/sim6502.py; meas15.json unchanged "
      "but for the tools' versions")
# chapter 16, movement and animation
CH16 = os.path.join(ROOT, "ch16")
os.chdir(CH16)
sys.path.insert(0, CH16)
import gen16, cap16, meas16
g16 = os.path.join(tmp, "g16")
for d in ("ch16", "ch14", "ch11", "ch08", "tools"):
    os.makedirs(os.path.join(g16, d))
shutil.copy("gen16.py", os.path.join(g16, "ch16"))
for d, f in (("ch14", "gen14.py"), ("ch11", "gen11.py"), ("ch08", "gen08.py"),
             ("tools", "sprites.py")):
    shutil.copy(os.path.join(ROOT, d, f), os.path.join(g16, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g16)
subprocess.run([sys.executable, os.path.join(g16, "ch16", "gen16.py")], check=True)
names = list(gen16.sources()) + ["shapes.txt", "shapes.bin", "vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g16, "ch16", n), n, shallow=False) for n in names),
      f"gen16.py draws the ball, the block and the walker, computes the sine and the "
      f"path, makes the shapes' bytes with tools/sprites.py and writes the "
      f"{len(gen16.PROGRAMS)} sources of chapter 16, all as they are")
for prog in gen16.PROGRAMS:
    out = os.path.join(tmp, "c16_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch16/{prog}.asm assembles to {prog}.prg")
s16 = os.path.join(tmp, "s16")
os.makedirs(s16)
same = []
for name in cap16.JOBS:
    cap16.take(name, s16)
    ok = filecmp.cmp(os.path.join(s16, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in (".bin", "_col.bin", "_vic.bin", "_cia.bin"):
        ok = ok and filecmp.cmp(os.path.join(s16, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    stops = [meas16.STOP.findall(open(os.path.join(d, name + ".log"), encoding="latin-1").read())
             for d in (s16, "shots")]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
held = sum(1 for j in cap16.JOBS.values() if j[3])
ntsc16 = sum(1 for j in cap16.JOBS.values() if j[1] != "pal")
check(all(same), f"ch16: all {len(same)} photographs taken again, identical to shots/, "
                 f"{held} of them with the joystick held through tools/holdjoy.py and "
                 f"{ntsc16} on the two NTSC chips; the copies of the RAM, Color RAM, the VIC-II's "
                 "registers and CIA 2's ports the same, and every stop of the monitor at "
                 "the same clock")
kept16 = {k: v for k, v in json.load(open("meas16.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas16.py"], capture_output=True, text=True)
now16 = {k: v for k, v in json.load(open("meas16.json")).items() if k != "versions"}
check(r.returncode == 0 and now16 == kept16,
      "ch16: one step a frame and three, eight speeds in fixed point, a thrown ball and "
      "its bounces, a sine table and a path in three tables, sequences of shapes, the "
      "joystick, the same speed on three chips, and the block torn under the beam: every "
      "photograph drawn by tools/vicmem.py without a pixel wrong, after the steps the "
      "monitor saw; meas16.json unchanged but for the tools' versions")
# chapter 17, collisions
CH17 = os.path.join(ROOT, "ch17")
os.chdir(CH17)
sys.path.insert(0, CH17)
import gen17, cap17, meas17
g17 = os.path.join(tmp, "g17")
for d in ("ch17", "ch16", "ch14", "ch11", "ch09", "ch08", "tools"):
    os.makedirs(os.path.join(g17, d))
shutil.copy("gen17.py", os.path.join(g17, "ch17"))
for d, f in (("ch16", "gen16.py"), ("ch14", "gen14.py"), ("ch11", "gen11.py"),
             ("ch09", "gen09.py"), ("ch09", "digits.txt"), ("ch09", "tiles.txt"),
             ("ch08", "gen08.py"), ("tools", "sprites.py"), ("tools", "glyphs.py")):
    shutil.copy(os.path.join(ROOT, d, f), os.path.join(g17, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g17)
subprocess.run([sys.executable, os.path.join(g17, "ch17", "gen17.py")], check=True)
names = list(gen17.sources()) + ["shapes.txt", "shapes.bin", "vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g17, "ch17", n), n, shallow=False) for n in names),
      f"gen17.py draws the ball, makes its bytes with tools/sprites.py, checks every place "
      f"it gives a ball against the ball's pixels and writes the {len(gen17.PROGRAMS)} "
      "sources of chapter 17, all as they are")
for prog in gen17.PROGRAMS:
    out = os.path.join(tmp, "c17_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch17/{prog}.asm assembles to {prog}.prg")
s17 = os.path.join(tmp, "s17")
os.makedirs(s17)
same = []
for name in cap17.JOBS:
    cap17.take(name, s17)
    ok = filecmp.cmp(os.path.join(s17, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in (".bin", "_col.bin", "_vic.bin", "_cia.bin"):
        ok = ok and filecmp.cmp(os.path.join(s17, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s17, "shots")]
    stops = [meas17.STOP.findall(t) + meas17.M04.HIT.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
watched = sum(1 for j in cap17.JOBS.values() if j[2])
check(all(same), f"ch17: all {len(same)} photographs taken again, identical to shots/; "
                 "the copies of the RAM, Color RAM, the VIC-II's registers and CIA 2's "
                 "ports the same, and every stop of the monitor at the same clock, with "
                 f"every store to the border of the {['no', 'one', 'two', 'three'][watched]} interrupt programs")
kept17 = {k: v for k, v in json.load(open("meas17.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas17.py"], capture_output=True, text=True)
now17 = {k: v for k, v in json.load(open("meas17.json")).items() if k != "versions"}
check(r.returncode == 0 and now17 == kept17,
      "ch17: the line where a collision bit comes and what a read leaves, which sprites "
      "the register names, two floors stopped by $D01F, the collision interrupt read "
      "never, in the handler and once a frame, four pairs against two boxes, and a ball "
      "walking on cells: every photograph drawn by tools/vicmem.py without a pixel "
      "wrong, the borders painted from the stores the monitor saw; meas17.json unchanged "
      "but for the tools' versions")
# chapter 18, how far BASIC can go
CH18 = os.path.join(ROOT, "ch18")
os.chdir(CH18)
sys.path.insert(0, CH18)
import gen18, cap18, meas18
g18 = os.path.join(tmp, "g18")
for d in ("ch18", "ch11", "ch08"):
    os.makedirs(os.path.join(g18, d))
shutil.copy("gen18.py", os.path.join(g18, "ch18"))
for d, f in (("ch11", "gen11.py"), ("ch08", "gen08.py")):
    shutil.copy(os.path.join(ROOT, d, f), os.path.join(g18, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g18)
subprocess.run([sys.executable, os.path.join(g18, "ch18", "gen18.py")], check=True)
names = list(gen18.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g18, "ch18", n), n, shallow=False) for n in names),
      f"gen18.py writes the {len(gen18.BASIC)} BASIC programs of chapter 18 and "
      f"clear.asm, with the DATA lines from the bytes ACME makes of it, all as they are")
for prog in gen18.PROGRAMS:
    out = os.path.join(tmp, "c18_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch18/{prog}.asm assembles to {prog}.prg")
for prog in gen18.BASIC:
    out = os.path.join(tmp, "c18_" + prog + "_bas.prg")
    subprocess.run(["petcat", "-w2", "-o", out, "--", prog + ".bas"], check=True, capture_output=True)
    check(filecmp.cmp(out, prog + "_bas.prg", shallow=False),
          f"ch18/{prog}.bas tokenizes to {prog}_bas.prg (petcat -w2)")
s18 = os.path.join(tmp, "s18")
os.makedirs(s18)
same = []
for name in cap18.JOBS:
    cap18.take(name, s18)
    ok = filecmp.cmp(os.path.join(s18, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in (".bin", "_col.bin", "_vic.bin", "_cia.bin"):
        ok = ok and filecmp.cmp(os.path.join(s18, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s18, "shots")]
    stops = [meas18.M04.HIT.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch18: all {len(same)} photographs taken again, identical to shots/; "
                 "the copies of the RAM, Color RAM, the VIC-II's registers and CIA 2's "
                 "ports at the marks the same, and every stop of the monitor at the same "
                 "clock: each statement with its token, each jiffy, each store watched")
kept18 = {k: v for k, v in json.load(open("meas18.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas18.py"], capture_output=True, text=True)
now18 = {k: v for k, v in json.load(open("meas18.json")).items() if k != "versions"}
check(r.returncode == 0 and now18 == kept18,
      "ch18: a POKE in four forms, statement by statement, against TI; a sprite moved "
      "as fast as BASIC goes and once a frame; a ball that shows twice; chapter 11's "
      "bitmap from BASIC and with SYS; a bar after WAIT and a bar after PEEK: every "
      "photograph drawn by tools/vicmem.py without a pixel wrong, brought up to its "
      "frame with the stores the monitor saw; meas18.json unchanged but for the tools' "
      "versions")
# chapter 19, the raster interrupt
CH19 = os.path.join(ROOT, "ch19")
os.chdir(CH19)
sys.path.insert(0, CH19)
import gen19, cap19, meas19
g19 = os.path.join(tmp, "g19")
for d in ("ch19", "ch11", "ch08"):
    os.makedirs(os.path.join(g19, d))
shutil.copy("gen19.py", os.path.join(g19, "ch19"))
for d, f in (("ch11", "gen11.py"), ("ch08", "gen08.py")):
    shutil.copy(os.path.join(ROOT, d, f), os.path.join(g19, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g19)
subprocess.run([sys.executable, os.path.join(g19, "ch19", "gen19.py")], check=True)
names = list(gen19.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g19, "ch19", n), n, shallow=False) for n in names),
      f"gen19.py writes the {len(gen19.PROGRAMS)} sources of chapter 19 as they are")
for prog in gen19.PROGRAMS:
    out = os.path.join(tmp, "c19_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch19/{prog}.asm assembles to {prog}.prg")
s19 = os.path.join(tmp, "s19")
os.makedirs(s19)
same = []
for name in cap19.JOBS:
    cap19.take(name, s19)
    ok = filecmp.cmp(os.path.join(s19, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in (".bin", "_col.bin", "_vic.bin", "_cia.bin"):
        ok = ok and filecmp.cmp(os.path.join(s19, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s19, "shots")]
    stops = [meas19.M04.HIT.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch19: all {len(same)} photographs taken again, identical to shots/; "
                 "the copies of the RAM, Color RAM, the VIC-II's registers and CIA 2's "
                 "ports at done the same, and every stop of the monitor at the same "
                 "clock: each handler, the KERNAL's door and way out, each store watched")
kept19 = {k: v for k, v in json.load(open("meas19.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas19.py"], capture_output=True, text=True)
now19 = {k: v for k, v in json.load(open("meas19.json")).items() if k != "versions"}
check(r.returncode == 0 and now19 == kept19,
      "ch19: a bar waited for and a bar by interrupt, with the work done between; a "
      "split through the KERNAL and through $FFFE, step by step; a chain of eight; "
      "lines 0 and 280, PAL and NTSC; the frame skeleton, PAL and NTSC; the handler "
      "never acknowledged: every photograph drawn by tools/vicmem.py without a pixel "
      "wrong, brought up to its frame with the stores the monitor saw; meas19.json "
      "unchanged but for the tools' versions")
# chapter 20, split screens
CH20 = os.path.join(ROOT, "ch20")
os.chdir(CH20)
sys.path.insert(0, CH20)
import gen20, cap20, meas20
g20 = os.path.join(tmp, "g20")
for d in ("ch20", "ch19", "ch16", "ch14", "ch11", "ch10", "ch09", "ch08", "tools"):
    os.makedirs(os.path.join(g20, d))
shutil.copy("gen20.py", os.path.join(g20, "ch20"))
for d in ("ch19", "ch16", "ch14", "ch11", "ch10", "ch09", "ch08"):
    for f in glob.glob(os.path.join(ROOT, d, "*.py")) + glob.glob(os.path.join(ROOT, d, "*.txt")):
        shutil.copy(f, os.path.join(g20, d))
for f in ("sprites.py", "glyphs.py"):
    shutil.copy(os.path.join(ROOT, "tools", f), os.path.join(g20, "tools"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g20)
subprocess.run([sys.executable, os.path.join(g20, "ch20", "gen20.py")], check=True)
names = list(gen20.sources()) + ["vic.inc", "stub.inc", "shapes.txt", "shapes.bin",
                                 "mctiles.txt", "mctiles.bin"]
check(all(filecmp.cmp(os.path.join(g20, "ch20", n), n, shallow=False) for n in names),
      f"gen20.py writes the {len(gen20.PROGRAMS)} sources of chapter 20, the sprites and "
      "the tiles as they are")
for prog in gen20.PROGRAMS:
    out = os.path.join(tmp, "c20_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch20/{prog}.asm assembles to {prog}.prg")
s20 = os.path.join(tmp, "s20")
os.makedirs(s20)
same = []
for name in cap20.JOBS:
    cap20.take(name, s20)
    ok = filecmp.cmp(os.path.join(s20, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in (".bin", "_col.bin", "_vic.bin", "_cia.bin"):
        ok = ok and filecmp.cmp(os.path.join(s20, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s20, "shots")]
    stops = [meas20.HIT.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch20: all {len(same)} photographs taken again, identical to shots/; "
                 "the copies of the RAM, Color RAM, the VIC-II's registers and CIA 2's "
                 "ports at done the same, and every stop of the monitor at the same "
                 "clock, with the same A, X and Y: each handler, each store watched")
kept20 = {k: v for k, v in json.load(open("meas20.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas20.py"], capture_output=True, text=True)
now20 = {k: v for k, v in json.load(open("meas20.json")).items() if k != "versions"}
check(r.returncode == 0 and now20 == kept20,
      "ch20: a bitmap above text, PAL and NTSC; the cut in the border, in the window and "
      "on an empty line; two screens and two sets, cut at a row's edge, inside a row "
      "and on its bad line; 40 bars with two main programs; a status panel, PAL and "
      "NTSC; sprites on the cut, late and mended: every photograph drawn by meas20.py's "
      "model of the three clocks without a pixel wrong, its constants pinned by the "
      "photographs; meas20.json unchanged but for the tools' versions")
# chapter 21, counting cycles
CH21 = os.path.join(ROOT, "ch21")
os.chdir(CH21)
sys.path.insert(0, CH21)
import gen21, cap21
g21 = os.path.join(tmp, "g21")
for d in ("ch21", "ch11", "ch08"):
    os.makedirs(os.path.join(g21, d))
shutil.copy("gen21.py", os.path.join(g21, "ch21"))
for d in ("ch11", "ch08"):
    for f in glob.glob(os.path.join(ROOT, d, "*.py")):
        shutil.copy(f, os.path.join(g21, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g21)
subprocess.run([sys.executable, os.path.join(g21, "ch21", "gen21.py")], check=True)
names = [p + ".asm" for p in gen21.PROGRAMS] + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g21, "ch21", n), n, shallow=False) for n in names),
      f"gen21.py writes the {len(gen21.PROGRAMS)} sources of chapter 21 as they are")
for prog in gen21.PROGRAMS:
    out = os.path.join(tmp, "c21_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch21/{prog}.asm assembles to {prog}.prg")
s21 = os.path.join(tmp, "s21")
os.makedirs(s21)
same = []
for name in cap21.JOBS:
    cap21.take(name, s21)
    same.append(filecmp.cmp(os.path.join(s21, name + ".png"), f"shots/{name}.png", shallow=False))
check(all(same), f"ch21: all {len(same)} photographs taken again, identical to shots/")
kept21 = {k: v for k, v in json.load(open("meas21.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas21.py"], capture_output=True, text=True)
now21 = {k: v for k, v in json.load(open("meas21.json")).items() if k != "versions"}
check(r.returncode == 0 and now21 == kept21,
      "ch21: nineteen instructions' cycles read off the photograph, as the 6510's table "
      "has them; every bar of seventeen meters predicted by model21.py, Bauer's rules, "
      "from one start for the thirteen PAL meters that share their code, and no longer "
      "with any of Bauer's numbers moved by a cycle; the crooked and the level bands "
      "painted by sim6502.py without a pixel wrong; meas21.json unchanged but for the "
      "tools' versions")
# chapter 22, a stable raster
CH22 = os.path.join(ROOT, "ch22")
os.chdir(CH22)
sys.path.insert(0, CH22)
import gen22, cap22, meas22
g22 = os.path.join(tmp, "g22")
for d in ("ch22", "ch23"):
    os.makedirs(os.path.join(g22, d))
shutil.copy("gen22.py", os.path.join(g22, "ch22"))
shutil.copy(os.path.join(ROOT, "ch23", "gen23.py"), os.path.join(g22, "ch23"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g22)
subprocess.run([sys.executable, os.path.join(g22, "ch22", "gen22.py")], check=True,
               capture_output=True)
names = list(gen22.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g22, "ch22", n), n, shallow=False) for n in names),
      f"gen22.py writes the {len(gen22.PROGRAMS)} sources of chapter 22 and stable.inc, "
      "stable65.inc, stable64.inc as they are")
for prog in gen22.PROGRAMS:
    out = os.path.join(tmp, "c22_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch22/{prog}.asm assembles to {prog}.prg")
s22 = os.path.join(tmp, "s22")
os.makedirs(s22)
same = []
for name in cap22.JOBS:
    cap22.take(name, s22)
    ok = filecmp.cmp(os.path.join(s22, name + ".png"), f"shots/{name}.png", shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s22, "shots")]
    stops = [meas22.M04.HIT.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch22: all {len(same)} photographs taken again, identical to shots/, "
                 "and every stop of the monitor at the same clock: each handler, irq2, "
                 "the slide with the timer's reading, fixed, each store to $D021 and $DC0E")
kept22 = {k: v for k, v in json.load(open("meas22.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas22.py"], capture_output=True, text=True)
now22 = {k: v for k, v in json.load(open("meas22.json")).items() if k != "versions"}
check(r.returncode == 0 and now22 == kept22,
      "ch22: the jitter, the double interrupt, the timer method, under sprites, after "
      "a bad line, on the two NTSC chips and through stable.inc: model22.py, sim6502 "
      "with the raster interrupt and timer A, prints every stop the monitor printed in "
      "the same cycle and paints every photograph without a pixel wrong, and no longer "
      "with one of its rules moved by a cycle; meas22.json unchanged but for the tools' "
      "versions")
# chapter 23, raster bars
CH23 = os.path.join(ROOT, "ch23")
os.chdir(CH23)
sys.path.insert(0, CH23)
import gen23, cap23
g23 = os.path.join(tmp, "g23", "ch23")
os.makedirs(g23)
shutil.copy("gen23.py", g23)
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), os.path.dirname(g23))
subprocess.run([sys.executable, os.path.join(g23, "gen23.py")], check=True)
names = [p + ".asm" for p in gen23.PROGRAMS] + ["sky_chars.bin", "sky_screen.bin",
                                                "sky_colour.bin", "vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g23, n), n, shallow=False) for n in names),
      f"gen23.py writes the {len(gen23.PROGRAMS)} sources of chapter 23 and the landscape's data as they are")
for prog in gen23.PROGRAMS:
    out = os.path.join(tmp, "c23_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch23/{prog}.asm assembles to {prog}.prg")
same = []
for name, prog, std, borders, frames in cap23.JOBS:
    png = os.path.join(tmp, "c23_" + name + ".png")
    vicecap.capture(prog + ".prg", png, std, borders, frames)
    same.append(filecmp.cmp(png, f"shots/{name}.png", shallow=False))
check(all(same), f"ch23: all {len(same)} photographs taken again, identical to shots/")
kept23 = open("meas23.json").read()
r = subprocess.run([sys.executable, "meas23.py"], capture_output=True, text=True)
check(r.returncode == 0 and open("meas23.json").read() == kept23,
      "ch23: the model predicts every pixel, 15 starts give one photograph, "
      "meas23.json unchanged")
# chapter 24, opening the borders
CH24 = os.path.join(ROOT, "ch24")
os.chdir(CH24)
sys.path.insert(0, CH24)
import gen24, cap24, meas24
g24 = os.path.join(tmp, "g24")
os.makedirs(os.path.join(g24, "ch24"))
shutil.copy("gen24.py", os.path.join(g24, "ch24"))
for d in ("tools", "ch22", "ch23"):          # read only: the generator imports them
    os.symlink(os.path.join(ROOT, d), os.path.join(g24, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g24)
subprocess.run([sys.executable, os.path.join(g24, "ch24", "gen24.py")], check=True,
               capture_output=True)
names = list(gen24.sources()) + ["vic.inc", "stub.inc"] + list(gen24.INC.values())
check(all(filecmp.cmp(os.path.join(g24, "ch24", n), n, shallow=False) for n in names),
      f"gen24.py writes the {len(gen24.PROGRAMS)} sources of chapter 24, and copies "
      "chapter 22's three includes, as they are")
for prog in gen24.PROGRAMS:
    out = os.path.join(tmp, "c24_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch24/{prog}.asm assembles to {prog}.prg")
s24 = os.path.join(tmp, "s24")
os.makedirs(s24)
same = []
for name in cap24.JOBS:
    cap24.take(name, s24)
    ok = filecmp.cmp(os.path.join(s24, name + ".png"), f"shots/{name}.png", shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s24, "shots")]
    stops = [meas24.M04.HIT.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch24: all {len(same)} photographs taken again, identical to shots/, "
                 "and every stop of the monitor at the same clock: each handler, each "
                 "frame of open.prg, each store to $D011, $D016, $3FFF and $39FF")
kept24 = {k: v for k, v in json.load(open("meas24.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas24.py"], capture_output=True, text=True)
now24 = {k: v for k, v in json.load(open("meas24.json")).items() if k != "versions"}
check(r.returncode == 0 and now24 == kept24,
      "ch24: the top and bottom border open, the ghost byte, the side border in cycle 56 "
      "with bad lines and with sprites, every border on every line, on PAL and the two "
      "NTSC chips: model24.py prints every stop the monitor printed in the same cycle, "
      "Bauer's two flip-flops paint every photograph without a pixel wrong, and no "
      "longer with one of their rules moved; meas24.json unchanged but for the tools' "
      "versions")
# chapter 25, one program, three chips
CH25 = os.path.join(ROOT, "ch25")
os.chdir(CH25)
sys.path.insert(0, CH25)
import gen25, cap25, meas25
g25 = os.path.join(tmp, "g25")
os.makedirs(os.path.join(g25, "ch25"))
shutil.copy("gen25.py", os.path.join(g25, "ch25"))
for d in ("tools", "ch08", "ch22", "ch23", "ch24"):   # read only: the generator imports them
    os.symlink(os.path.join(ROOT, d), os.path.join(g25, d))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g25)
subprocess.run([sys.executable, os.path.join(g25, "ch25", "gen25.py")], check=True,
               capture_output=True)
names = list(gen25.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g25, "ch25", n), n, shallow=False) for n in names),
      f"gen25.py writes the {len(gen25.PROGRAMS)} sources of chapter 25, detect.inc and "
      "the four stable includes, one for each timing, as they are")
for prog in gen25.PROGRAMS:
    out = os.path.join(tmp, "c25_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch25/{prog}.asm assembles to {prog}.prg")
s25 = os.path.join(tmp, "s25")
os.makedirs(s25)
same = []
for name, job in cap25.JOBS.items():
    cap25.take(name, s25)
    ok = filecmp.cmp(os.path.join(s25, name + ".png"), f"shots/{name}.png", shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s25, "shots")]
    stops = [meas25.M04.HIT.findall(t) for t in logs]
    asked = bool(job[4] or job[5])
    same.append(ok and stops[0] == stops[1] and (len(stops[0]) > 0) == asked)
check(all(same), f"ch25: all {len(same)} photographs on the seven chips taken again, "
                 "identical to shots/, and every stop of the monitor at the same clock: "
                 "detect.inc's report, the KERNAL's handler and $02A6, the sprites' "
                 "reads, the speed's ticks, each store to $D011, $D016 and $D020")
kept25 = {k: v for k, v in json.load(open("meas25.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas25.py"], capture_output=True, text=True)
now25 = {k: v for k, v in json.load(open("meas25.json")).items() if k != "versions"}
check(r.returncode == 0 and now25 == kept25,
      "ch25: detect.inc names all seven chips, the KERNAL's interrupt and flag, the "
      "speed of three balls, the sprites' first cycles on the four timings (the model "
      "fits only s0 58 on the 6569 and 59 on the other three), the grey dots of the "
      "8565, and the side border on all seven chips painted by Bauer's flip-flops "
      "without a pixel wrong; meas25.json unchanged but for the tools' versions")
# chapter 26, smooth scrolling
CH26 = os.path.join(ROOT, "ch26")
os.chdir(CH26)
sys.path.insert(0, CH26)
import gen26, cap26, meas26
g26 = os.path.join(tmp, "g26")
os.makedirs(os.path.join(g26, "ch26"))
shutil.copy("gen26.py", os.path.join(g26, "ch26"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g26)
subprocess.run([sys.executable, os.path.join(g26, "ch26", "gen26.py")], check=True,
               capture_output=True)
names = list(gen26.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g26, "ch26", n), n, shallow=False) for n in names),
      f"gen26.py writes the {len(gen26.PROGRAMS)} sources of chapter 26 as they are")
for prog in gen26.PROGRAMS:
    out = os.path.join(tmp, "c26_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch26/{prog}.asm assembles to {prog}.prg")
s26 = os.path.join(tmp, "s26")
os.makedirs(s26)
same = []
for name in cap26.JOBS:
    cap26.take(name, s26)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s26, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s26, "shots")]
    stops = [meas26.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch26: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to the screen, the Color RAM, $D011, $D016 and "
                 "$D020, each start and end of a copy")
kept26 = {k: v for k, v in json.load(open("meas26.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas26.py"], capture_output=True, text=True)
now26 = {k: v for k, v in json.load(open("meas26.json")).items() if k != "versions"}
check(r.returncode == 0 and now26 == kept26,
      "ch26: XSCROLL in 38 and 40 columns, the scroller, eight copies of the screen "
      "against the beam (sim6502 gives each to the cycle), the colours, YSCROLL and "
      "the bad lines under the bar, every photograph painted again without a pixel "
      "wrong, and no longer with one of the rules moved; meas26.json unchanged but "
      "for the tools' versions")
# chapter 27, scrolling a map
CH27 = os.path.join(ROOT, "ch27")
os.chdir(CH27)
sys.path.insert(0, CH27)
import gen27, cap27, meas27
g27 = os.path.join(tmp, "g27")
os.makedirs(os.path.join(g27, "ch27"))
os.symlink(os.path.join(ROOT, "tools"), os.path.join(g27, "tools"))
for f in ("gen27.py", "tiles.txt", "mctiles.txt", "balloon.txt"):
    shutil.copy(f, os.path.join(g27, "ch27"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g27)
subprocess.run([sys.executable, os.path.join(g27, "ch27", "gen27.py")], check=True,
               capture_output=True)
names = list(gen27.sources()) + ["vic.inc", "stub.inc", "tiles.bin", "mctiles.bin",
                                 "balloon.bin"]
check(all(filecmp.cmp(os.path.join(g27, "ch27", n), n, shallow=False) for n in names),
      f"gen27.py writes the {len(gen27.PROGRAMS)} sources of chapter 27 as they are, "
      "and the tiles, the multicolour tiles and the balloon from their text files")
for prog in gen27.PROGRAMS:
    out = os.path.join(tmp, "c27_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch27/{prog}.asm assembles to {prog}.prg")
s27 = os.path.join(tmp, "s27")
os.makedirs(s27)
same = []
for name in cap27.JOBS:
    cap27.take(name, s27)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s27, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s27, "shots")]
    stops = [meas27.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch27: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to both screens, the Color RAM and the VIC-II, each "
                 "start and end of a step of the calendar")
kept27 = {k: v for k, v in json.load(open("meas27.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas27.py"], capture_output=True, text=True)
now27 = {k: v for k, v in json.load(open("meas27.json")).items() if k != "versions"}
check(r.returncode == 0 and now27 == kept27,
      "ch27: the map moved a pixel a frame across the swap, the calendar of eight "
      "steps (sim6502 gives each to the cycle), the Color RAM behind the beam, the "
      "fixed colours, the loops that miss line 251, the balloons from the camera, "
      "the early swap, every photograph painted again without a pixel wrong, and no "
      "longer with one of the rules moved; meas27.json unchanged but for the tools' "
      "versions")
# chapter 28, eight directions, a fixed panel, and parallax
CH28 = os.path.join(ROOT, "ch28")
os.chdir(CH28)
sys.path.insert(0, CH28)
import gen28, cap28, meas28
g28 = os.path.join(tmp, "g28")
os.makedirs(os.path.join(g28, "ch28"))
os.symlink(os.path.join(ROOT, "tools"), os.path.join(g28, "tools"))
TXT28 = ("mctiles.txt", "digits.txt", "panel.txt", "tiles.txt", "bands.txt", "wall.txt",
         "star.txt")
for f in ("gen28.py",) + TXT28:
    shutil.copy(f, os.path.join(g28, "ch28"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g28)
subprocess.run([sys.executable, os.path.join(g28, "ch28", "gen28.py")], check=True,
               capture_output=True)
BIN28 = ("mctiles.bin", "digits.bin", "panel.bin", "tiles.bin", "bands.bin", "wall.bin",
         "mine.bin", "wallmap.bin", "skyline.bin", "star.bin")
names = list(gen28.sources()) + ["vic.inc", "stub.inc"] + list(BIN28)
check(all(filecmp.cmp(os.path.join(g28, "ch28", n), n, shallow=False) for n in names),
      f"gen28.py writes the {len(gen28.PROGRAMS)} sources of chapter 28 as they are, "
      "and the glyphs, the three maps and the star sprite from their text files")
for prog in gen28.PROGRAMS:
    out = os.path.join(tmp, "c28_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch28/{prog}.asm assembles to {prog}.prg")
s28 = os.path.join(tmp, "s28")
os.makedirs(s28)
same = []
for name in cap28.JOBS:
    cap28.take(name, s28)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s28, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s28, "shots")]
    stops = [meas28.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch28: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to both screens, the glyphs, the Color RAM and the "
                 "VIC-II, each start and end of a copy, a cut and a split")
kept28 = {k: v for k, v in json.load(open("meas28.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas28.py"], capture_output=True, text=True)
now28 = {k: v for k, v in json.load(open("meas28.json")).items() if k != "versions"}
check(r.returncode == 0 and now28 == kept28,
      "ch28: the map in eight directions as gen28.py plans it, the mark and the cut "
      "of the panel to the cycle, the copies a frame ahead (sim6502 gives every "
      "handler to the cycle), the bands, the turned wall and the stars at their "
      "speeds, every photograph painted again without a pixel wrong, and no longer "
      "with one of the rules moved; meas28.json unchanged but for the tools' versions")

# chapter 29, more than eight sprites: multiplexing
CH29 = os.path.join(ROOT, "ch29")
os.chdir(CH29)
sys.path.insert(0, CH29)
import gen29, cap29, meas29
g29 = os.path.join(tmp, "g29")
for d in ("ch29", "ch28"):
    os.makedirs(os.path.join(g29, d))
os.symlink(os.path.join(ROOT, "tools"), os.path.join(g29, "tools"))
shutil.copy("gen29.py", os.path.join(g29, "ch29"))
FROM28 = ("mctiles.bin", "digits.bin", "panel.bin", "mine.bin", "mctiles.txt", "digits.txt",
          "panel.txt")
for f in ("gen28.py",) + TXT28 + FROM28:
    shutil.copy(os.path.join(CH28, f), os.path.join(g29, "ch28"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g29)
subprocess.run([sys.executable, os.path.join(g29, "ch29", "gen29.py")], check=True,
               capture_output=True)
names = (list(gen29.sources()) + ["vic.inc", "stub.inc", "shapes.txt", "shapes.bin"]
         + list(FROM28))
check(all(filecmp.cmp(os.path.join(g29, "ch29", n), n, shallow=False) for n in names),
      f"gen29.py writes the {len(gen29.PROGRAMS)} sources of chapter 29 as they are, "
      "the objects' shapes from circles and lines, and takes chapter 28's glyphs and mine")
for prog in gen29.PROGRAMS:
    out = os.path.join(tmp, "c29_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch29/{prog}.asm assembles to {prog}.prg")
s29 = os.path.join(tmp, "s29")
os.makedirs(s29)
same = []
for name in cap29.JOBS:
    cap29.take(name, s29)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s29, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s29, "shots")]
    stops = [meas29.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch29: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to the screens, the Color RAM and the VIC-II, each "
                 "routine of the main program and each interrupt")
kept29 = {k: v for k, v in json.load(open("meas29.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas29.py"], capture_output=True, text=True)
now29 = {k: v for k, v in json.load(open("meas29.json")).items() if k != "versions"}
check(r.returncode == 0 and now29 == kept29,
      "ch29: every photograph painted again with Bauer's sprites without a pixel wrong, "
      "and no longer with one of the rules moved; the main programs run in sim6502 "
      "leaving the RAM of every photograph whose pass had finished; the copies, the "
      "margins, the interrupts, the band, the zones, the game's copy and cut, the "
      "budget and the cut objects; meas29.json unchanged but for the tools' versions")
# chapter 30, a demo intro: logo, bars, scroller, and sprites in the border
CH30 = os.path.join(ROOT, "ch30")
os.chdir(CH30)
sys.path.insert(0, CH30)
import gen30, cap30, meas30
g30 = os.path.join(tmp, "g30")
os.makedirs(os.path.join(g30, "ch30"))
for d in ("tools", "ch22", "ch23", "ch24", "ch25"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g30, d))
for f in ("gen30.py", "font.txt", "song.sid"):
    shutil.copy(f, os.path.join(g30, "ch30"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g30)
subprocess.run([sys.executable, os.path.join(g30, "ch30", "gen30.py")], check=True,
               capture_output=True)
MADE30 = ("vic.inc", "stub.inc", "stable.inc", "stable65.inc", "detect.inc", "logo.png",
          "bitmap.bin", "letters.bin", "shapes.txt", "sprites.bin", "intro.pak",
          "intro65.pak", "onefile.asm")
names = list(gen30.sources()) + list(MADE30)
check(all(filecmp.cmp(os.path.join(g30, "ch30", n), n, shallow=False) for n in names),
      f"gen30.py writes the {len(gen30.PROGRAMS) + 1} sources of chapter 30 as they are, "
      "draws the logo and converts it, makes the letters and the sprites from font.txt, "
      "and packs the two intros as they are")
for prog in list(gen30.PROGRAMS) + ["onefile"]:
    out = os.path.join(tmp, "c30_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch30/{prog}.asm assembles to {prog}.prg")
s30 = os.path.join(tmp, "s30")
os.makedirs(s30)
same = []
for name in cap30.JOBS:
    cap30.take(name, s30)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s30, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s30, "shots")]
    stops = [meas30.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch30: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to the screen, the Color RAM, the VIC-II and the SID, "
                 "each routine of the main program and each interrupt")
cap30.take_song(s30)
cap30.take_unpack("pal", s30)
cap30.take_unpack("ntsc", s30)
same = []
for name in ("song", "unpack", "unpack65"):
    files = [name + ".png"] + ([name + ".frame"] if name == "song" else [])
    ok = all(filecmp.cmp(os.path.join(s30, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s30, "shots")]
    stops = [meas30.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), "ch30: the song's run of 300 frames and the two runs of onefile.prg taken "
                 "again, every store to the SID and every start and end of a tick, of the "
                 "detection and of the unpacking at the same clock")
kept30 = {k: v for k, v in json.load(open("meas30.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas30.py"], capture_output=True, text=True)
now30 = {k: v for k, v in json.load(open("meas30.json")).items() if k != "versions"}
check(r.returncode == 0 and now30 == kept30,
      "ch30: every photograph painted again without a pixel wrong on both chips, and no "
      "longer with one of the rules moved; the logo as converted, the kernel's stores "
      "where gen30.py planned them, the bars, the scroller and the sprites for each "
      "count, the main program in sim6502 leaving the RAM of the next photograph, the "
      "border's window, the song as played alone, the budget, the PAL kernel on the "
      "6567R8, the unpacking to the cycle in sim6502; meas30.json unchanged but for the "
      "tools' versions")
# chapter 31, a game screen: a scrolling map, sixteen sprites, and a panel
CH31 = os.path.join(ROOT, "ch31")
os.chdir(CH31)
sys.path.insert(0, CH31)
import gen31, cap31, meas31
g31 = os.path.join(tmp, "g31")
os.makedirs(os.path.join(g31, "ch31"))
for d in ("tools", "ch22", "ch28", "ch29", "ch30"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g31, d))
for f in ("gen31.py", "world31.py"):
    shutil.copy(f, os.path.join(g31, "ch31"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g31)
subprocess.run([sys.executable, os.path.join(g31, "ch31", "gen31.py")], check=True,
               capture_output=True)
MADE31 = ("vic.inc", "stub.inc", "shapes.txt", "shapes.bin", "letters.txt", "letters.bin",
          "bar.txt", "bar.bin", "mctiles.txt", "mctiles.bin", "digits.txt", "digits.bin",
          "mine31.bin")
names = list(gen31.sources()) + list(MADE31)
check(all(filecmp.cmp(os.path.join(g31, "ch31", n), n, shallow=False) for n in names),
      f"gen31.py writes the {len(gen31.PROGRAMS)} sources of chapter 31 as they are, the "
      "map from world31.py, the shapes, the letters and the bar")
for prog in gen31.PROGRAMS:
    out = os.path.join(tmp, "c31_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch31/{prog}.asm assembles to {prog}.prg")
s31 = os.path.join(tmp, "s31")
os.makedirs(s31)
same = []
for name in cap31.JOBS:
    cap31.take(name, s31)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + "_map.bin",
             name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s31, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s31, "shots")]
    stops = [meas31.M29.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch31: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory and map saved and every stop of the monitor at the "
                 "same clock: each store to the screens, the Color RAM and the VIC-II, each "
                 "piece of the main program and each interrupt")
same = []
for prog in cap31.TRACE:
    cap31.trace(prog, s31)
    logs = [open(os.path.join(d, f"trace_{prog}.log"), encoding="latin-1").read()
            for d in (s31, "shots")]
    stops = [meas31.TSTOP.findall(t) + meas31.M29.STOP.findall(t) for t in logs]
    same.append(stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch31: the {len(same)} traces of 252 frames taken again, every start of a "
                 "piece and every store to the border at the same clock")
kept31 = {k: v for k, v in json.load(open("meas31.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas31.py"], capture_output=True, text=True)
now31 = {k: v for k, v in json.load(open("meas31.json")).items() if k != "versions"}
check(r.returncode == 0 and now31 == kept31,
      "ch31: every photograph painted again with chapter 29's model without a pixel "
      "wrong; the RAM and the map of every photograph the same as world31.py's game "
      "after the passes the program counted; the frames lost, the passes' ends, the "
      "pieces, the copies and the border's budget from the traces; meas31.json "
      "unchanged but for the tools' versions")
# chapter 33, FLD, tech-tech, and DYCP: moving what should not move
CH33 = os.path.join(ROOT, "ch33")
os.chdir(CH33)
sys.path.insert(0, CH33)
import gen33, cap33, meas33
g33 = os.path.join(tmp, "g33")
os.makedirs(os.path.join(g33, "ch33"))
for d in ("tools", "ch22", "ch23", "ch24", "ch28", "ch30"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g33, d))
shutil.copy("gen33.py", os.path.join(g33, "ch33"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g33)
subprocess.run([sys.executable, os.path.join(g33, "ch33", "gen33.py")], check=True,
               capture_output=True)
MADE33 = ("vic.inc", "stub.inc", "stable.inc") + tuple(gen33.binaries())
names = list(gen33.sources()) + list(MADE33)
check(all(filecmp.cmp(os.path.join(g33, "ch33", n), n, shallow=False) for n in names),
      f"gen33.py writes the {len(gen33.PROGRAMS)} sources of chapter 33 as they are, and "
      "the character sets")
for prog in gen33.PROGRAMS:
    out = os.path.join(tmp, "c33_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch33/{prog}.asm assembles to {prog}.prg")
s33 = os.path.join(tmp, "s33")
os.makedirs(s33)
same = []
for name in cap33.JOBS:
    cap33.take(name, s33)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s33, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s33, "shots")]
    stops = [meas33.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch33: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to the screen, the Color RAM, the character set at "
                 "$3800 and the VIC-II, and each routine's start and end")
kept33 = {k: v for k, v in json.load(open("meas33.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas33.py"], capture_output=True, text=True)
now33 = {k: v for k, v in json.load(open("meas33.json")).items() if k != "versions"}
check(r.returncode == 0 and now33 == kept33,
      "ch33: every photograph painted again, Bauer's counters cycle by cycle, without a "
      "pixel wrong, and late.prg and edge.prg no longer with one of the two rules moved; "
      "every FLD store in the line meant for it (late.prg's in the next), the tech-tech's "
      "in cycles 8 and 12 with the wave's values, the DYCP's strips and the plasma's rows "
      "as gen33.py computes them; the costs; meas33.json unchanged but for the tools' "
      "versions")
# chapter 34, FLI: new colours on every line
CH34 = os.path.join(ROOT, "ch34")
os.chdir(CH34)
sys.path.insert(0, CH34)
import gen34, cap34, meas34
g34 = os.path.join(tmp, "g34")
os.makedirs(os.path.join(g34, "ch34"))
for d in ("tools", "ch22", "ch23", "ch24", "ch30"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g34, d))
shutil.copy("gen34.py", os.path.join(g34, "ch34"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g34)
subprocess.run([sys.executable, os.path.join(g34, "ch34", "gen34.py")], check=True,
               capture_output=True)
FLI34 = sorted({gen34.data_of(n) + ".fli" for n in gen34.PROGRAMS})
names = list(gen34.sources()) + ["vic.inc", "stub.inc", "stable.inc", "planet.png"] + FLI34
check(all(filecmp.cmp(os.path.join(g34, "ch34", n), n, shallow=False) for n in names),
      f"gen34.py writes the {len(gen34.PROGRAMS)} sources of chapter 34 as they are, the "
      f"planet and the {len(FLI34)} FLI files")
same = []
for flags, fli in (([], "fli.fli"), (["--no-cover"], "flibug.fli"), (["--hires"], "afli.fli")):
    out = os.path.join(tmp, "c34_" + fli)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "fliconv.py")] + flags
                       + ["planet.png", out], capture_output=True)
    same.append(r.returncode == 0 and filecmp.cmp(out, fli, shallow=False))
check(all(same), "ch34: tools/fliconv.py, run on planet.png as the chapter prints it, "
                 "makes fli.fli, flibug.fli (--no-cover) and afli.fli (--hires) again")
for prog in gen34.PROGRAMS:
    out = os.path.join(tmp, "c34_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch34/{prog}.asm assembles to {prog}.prg")
s34 = os.path.join(tmp, "s34")
os.makedirs(s34)
same = []
for name in cap34.JOBS:
    cap34.take(name, s34)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s34, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s34, "shots")]
    stops = [meas34.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch34: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to the VIC-II and the Color RAM, and each interrupt's "
                 "start and end")
cap34.trace("unstable", s34)
logs = [open(os.path.join(d, "trace_unstable.log"), encoding="latin-1").read()
        for d in (s34, "shots")]
stops = [meas34.STOP.findall(t) for t in logs]
check(stops[0] == stops[1] and len(stops[0]) > 0,
      f"ch34: the trace of unstable.prg, {cap34.TRACE_TO - cap34.K0} frames, taken again: "
      "every start of the kernel and every store to $D011 at the same clock")
kept34 = {k: v for k, v in json.load(open("meas34.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas34.py"], capture_output=True, text=True)
now34 = {k: v for k, v in json.load(open("meas34.json")).items() if k != "versions"}
check(r.returncode == 0 and now34 == kept34,
      "ch34: every photograph painted again, Bauer's counters cycle by cycle, without a "
      "pixel wrong, and with pixels wrong as soon as any of the four rules moves; every "
      "kernel store in the cycle planned for it; the bus's byte under the bug; the "
      "entries and the landings of the trace; the conversions, the counters and the "
      "price; meas34.json unchanged but for the tools' versions")
# chapter 35, More colours: sprite overlays, interlace, and mixed modes
CH35 = os.path.join(ROOT, "ch35")
os.chdir(CH35)
sys.path.insert(0, CH35)
import gen35, cap35, meas35
g35 = os.path.join(tmp, "g35")
os.makedirs(os.path.join(g35, "ch35"))
for d in ("tools", "ch22", "ch23", "ch24", "ch30", "ch34"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g35, d))
shutil.copy("gen35.py", os.path.join(g35, "ch35"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g35)
subprocess.run([sys.executable, os.path.join(g35, "ch35", "gen35.py")], check=True,
               capture_output=True)
BIN35 = sorted(gen35.binaries())
names = list(gen35.sources()) + ["vic.inc", "stub.inc"] + BIN35
check(all(filecmp.cmp(os.path.join(g35, "ch35", n), n, shallow=False) for n in names),
      f"gen35.py writes the {len(gen35.PROGRAMS)} sources of chapter 35 as they are, and "
      f"the {len(BIN35)} files of pictures and shapes")
for prog in gen35.PROGRAMS:
    out = os.path.join(tmp, "c35_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch35/{prog}.asm assembles to {prog}.prg")
s35 = os.path.join(tmp, "s35")
os.makedirs(s35)
same = []
for name in cap35.JOBS:
    cap35.take(name, s35)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s35, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s35, "shots")]
    stops = [meas35.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch35: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to the VIC-II, the Color RAM and $DD00, and each "
                 "interrupt's start and end")
kept35 = {k: v for k, v in json.load(open("meas35.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas35.py"], capture_output=True, text=True)
now35 = {k: v for k, v in json.load(open("meas35.json")).items() if k != "versions"}
check(r.returncode == 0 and now35 == kept35,
      "ch35: every photograph painted again, banks, modes and sprites cycle by cycle, "
      "without a pixel wrong, and with pixels wrong as soon as the pointers are read with "
      "the screen's bytes; the swaps, the moves and the mode stores where the chapter "
      "prints them; the bands, the dither's steps and the costs; meas35.json unchanged "
      "but for the tools' versions")
# chapter 37, Inside the VIC-II: one raster line, rebuilt
CH37 = os.path.join(ROOT, "ch37")
os.chdir(CH37)
sys.path.insert(0, CH37)
import gen37, cap37, meas37
g37 = os.path.join(tmp, "g37")
os.makedirs(os.path.join(g37, "ch37"))
for d in ("tools", "ch22", "ch23", "ch24", "ch30", "ch34"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g37, d))
shutil.copy("gen37.py", os.path.join(g37, "ch37"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g37)
subprocess.run([sys.executable, os.path.join(g37, "ch37", "gen37.py")], check=True,
               capture_output=True)
names = list(gen37.sources()) + ["vic.inc", "stub.inc", "stable.inc"]
check(all(filecmp.cmp(os.path.join(g37, "ch37", n), n, shallow=False) for n in names),
      f"gen37.py writes the {len(gen37.PROGRAMS)} sources of chapter 37 as they are")
for prog in gen37.PROGRAMS:
    out = os.path.join(tmp, "c37_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch37/{prog}.asm assembles to {prog}.prg")
s37 = os.path.join(tmp, "s37")
os.makedirs(s37)
same = []
for name in cap37.JOBS:
    cap37.take(name, s37)
    files = [name + ".png", name + "_ram.bin", name + "_io.bin", name + ".frame"]
    ok = all(filecmp.cmp(os.path.join(s37, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s37, "shots")]
    stops = [meas37.STOP.findall(t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) > 0)
check(all(same), f"ch37: all {len(same)} photographs taken again, identical to shots/, "
                 "with the same memory saved and every stop of the monitor at the same "
                 "clock: each store to $D011 and $3FFF, and each edge stored to $DC01, on "
                 "the 6569 and on the 8565")
kept37 = {k: v for k, v in json.load(open("meas37.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas37.py"], capture_output=True, text=True)
now37 = {k: v for k, v in json.load(open("meas37.json")).items() if k != "versions"}
check(r.returncode == 0 and now37 == kept37 and now37["ghost"]["wrong"] == 0
      and now37["lightpen"]["wrong"] == 0 and now37["lightpen8565"]["wrong"] == 0
      and all(x["same"] for x in now37["compare"])
      and now37["broken"]["irq0_without"] != now37["broken"]["measured"],
      f"ch37: tools/vicline.py, the model of the line, paints ghost.prg's stair and "
      f"reads lightpen.prg's 64 latches without a value wrong, and wrong as soon as a "
      f"rule is moved by a cycle; it agrees with all {len(now37['compare'])} measurements "
      f"the chapter compares it with, and without line 0's special case it misses one; "
      f"meas37.json unchanged but for the tools' versions")
# chapter 32, A sprite editor on the C64
CH32 = os.path.join(ROOT, "ch32")
os.chdir(CH32)
sys.path.insert(0, CH32)
import gen32, cap32, meas32
g32 = os.path.join(tmp, "g32")
os.makedirs(os.path.join(g32, "ch32"))
for d in ("tools", "ch14", "ch15", "ch16"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g32, d))
shutil.copy("gen32.py", os.path.join(g32, "ch32"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g32)
subprocess.run([sys.executable, os.path.join(g32, "ch32", "gen32.py")], check=True,
               capture_output=True)
names = list(gen32.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(g32, "ch32", n), n, shallow=False) for n in names),
      f"gen32.py writes the {len(gen32.PROGRAMS)} sources of chapter 32 as they are")
for prog in gen32.PROGRAMS:
    out = os.path.join(tmp, "c32_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch32/{prog}.asm assembles to {prog}.prg")
s32 = os.path.join(tmp, "s32")
os.makedirs(s32)
cap32.SHOTS = s32
for name in cap32.JOBS:
    cap32.run_job(name)
kept = sorted(f for f in os.listdir("shots") if not f.endswith(".log.gz"))
again = sorted(f for f in os.listdir(s32) if not f.endswith(".log.gz"))
photos = [f for f in kept if f.endswith(".png")]
check(kept == again and all(filecmp.cmp(os.path.join(s32, f), os.path.join("shots", f),
                                        shallow=False) for f in kept),
      f"ch32: all {len(cap32.JOBS)} performances played again with tools/perform.py, the "
      f"{len(photos)} photographs identical to shots/, and with them the screen, Color RAM, "
      "registers and frames at the start of every pass, the clock of every pass and of "
      "every routine it calls, the memory saved at every mark and the disks the editor "
      "wrote (VICE's own log aside)")
kept32 = json.load(open("meas32.json"))
r = subprocess.run([sys.executable, "meas32.py"], capture_output=True, text=True)
now32 = json.load(open("meas32.json"))
jobs32 = now32["jobs"].values()
check(r.returncode == 0 and now32 == kept32
      and all(j["differ"] == 0 and not any(j["photographs"].values()) for j in jobs32)
      and now32["balloon_is_ch14"] and now32["fish_is_ch15"]
      and now32["balloon_file"]["same"] and now32["source_file"]["same"]
      and now32["source_file"]["equal"],
      f"ch32: editor32.py, the model of the editor, does at every one of the "
      f"{sum(j['held'] for j in jobs32)} passes what VICE did, screen, Color RAM, registers "
      f"and frames, and paints every photograph again without a pixel wrong; the files on "
      f"the disks are the model's, and the source that W wrote assembles to the poses it "
      f"was written from; meas32.json unchanged")
# chapter 36, Dangerous tricks: VSP, line crunch, and sprite stretching
CH36 = os.path.join(ROOT, "ch36")
os.chdir(CH36)
sys.path.insert(0, CH36)
import gen36, cap36, meas36
g36 = os.path.join(tmp, "g36")
os.makedirs(os.path.join(g36, "ch36"))
for d in ("tools", "ch22", "ch23", "ch24", "ch30", "ch33"):
    os.symlink(os.path.join(ROOT, d), os.path.join(g36, d))
shutil.copy("gen36.py", os.path.join(g36, "ch36"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), g36)
subprocess.run([sys.executable, os.path.join(g36, "ch36", "gen36.py")], check=True,
               capture_output=True)
BIN36 = sorted(gen36.binaries())
names = list(gen36.sources()) + ["vic.inc", "stub.inc", "stable.inc"] + BIN36
check(all(filecmp.cmp(os.path.join(g36, "ch36", n), n, shallow=False) for n in names),
      f"gen36.py writes the {len(gen36.PROGRAMS)} sources of chapter 36 as they are, and "
      f"the {len(BIN36)} files of letters and shapes")
for prog in gen36.PROGRAMS:
    out = os.path.join(tmp, "c36_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"ch36/{prog}.asm assembles to {prog}.prg")
s36 = os.path.join(tmp, "s36")
os.makedirs(s36)
def same36(name, files):
    ok = all(filecmp.cmp(os.path.join(s36, f), os.path.join("shots", f), shallow=False)
             for f in files)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (s36, "shots")]
    stops = [meas36.STOP.findall(t) for t in logs]
    return ok and stops[0] == stops[1] and len(stops[0]) > 0
same = []
for name in cap36.JOBS:
    cap36.take(name, s36)
    same.append(same36(name, [name + ".png", name + "_ram.bin", name + "_io.bin",
                              name + ".frame"]))
cap36.sweep(s36)
same.append(same36("vspsweep", ["vspsweep.png"]))
check(all(same), f"ch36: all {len(cap36.JOBS)} photographs and the sweep of vsp.prg taken "
                 "again, identical to shots/, with the same memory saved and every stop of "
                 "the monitor at the same clock: each store to the VIC-II, the screen and "
                 "the Color RAM, and each step of the programs")
same = []
for name in cap36.BUGJOBS:
    cap36.take_bug(name, s36)
    files = [f for f in (name + ".png", name + "_ram.bin")
             if os.path.exists(os.path.join("shots", f))]
    same.append(same36(name, files)
                and os.path.exists(os.path.join(s36, name + "_ram.bin"))
                == os.path.exists(os.path.join("shots", name + "_ram.bin")))
check(all(same), f"ch36: all {len(cap36.BUGJOBS)} runs of vspsafe.prg and vspbug.prg with "
                 f"{len(cap36.SEEDS)} seeds, VICE's VSP damage on and off, run again: the "
                 "same photographs, the same RAM at the end, the handler's starts at the "
                 "same clock")
kept36 = {k: v for k, v in json.load(open("meas36.json")).items() if k != "versions"}
r = subprocess.run([sys.executable, "meas36.py"], capture_output=True, text=True)
now36 = {k: v for k, v in json.load(open("meas36.json")).items() if k != "versions"}
bug36 = now36["bug"].values()
check(r.returncode == 0 and now36 == kept36 and not any(now36["wrong"].values())
      and all(any(v.values()) for v in now36["moved"].values()) and now36["sweep"]["rule"]
      and all(b["vspsafe"]["survived"] and b["vspsafe"]["all_fragile"]
              and b["vspsafe"]["safe"] == 0 for b in bug36)
      and all(b["vspbug"]["survived"] == b["channel7_safe"] for b in bug36),
      "ch36: every photograph painted again, Bauer's counters cycle by cycle over two "
      "frames, without a pixel wrong, and with pixels wrong as soon as any of the four "
      "rules moves; the late store in cycle 14 + d for all 40 d; the rows crunched and the "
      "sprites' rows as planned; vspsafe.prg alive with every seed and only fragile bytes "
      "changed, vspbug.prg dead with every seed whose channel 7 is unsafe; meas36.json "
      "unchanged but for the tools' versions")
# appendix A, The VIC-II registers, bit by bit
APPA = os.path.join(ROOT, "appA")
os.chdir(APPA)
sys.path.insert(0, APPA)
import genA, capA, measA
gA = os.path.join(tmp, "gA")
os.makedirs(os.path.join(gA, "appA"))
os.symlink(os.path.join(ROOT, "tools"), os.path.join(gA, "tools"))
shutil.copy("genA.py", os.path.join(gA, "appA"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), gA)
subprocess.run([sys.executable, os.path.join(gA, "appA", "genA.py")], check=True,
               capture_output=True)
names = list(genA.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(gA, "appA", n), n, shallow=False) for n in names),
      f"genA.py writes the source of appendix A as it is")
for prog in genA.PROGRAMS:
    out = os.path.join(tmp, "cA_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"appA/{prog}.asm assembles to {prog}.prg")
keptA = json.load(open(os.path.join("shots", "readback.json")))
againA = {m: capA.run(m) for m in capA.MACHINES}
check(againA == keptA,
      f"appA: readback.prg run again on all {len(capA.MACHINES)} C64s of VICE gives back, "
      "byte for byte and at the same clock, what shots/readback.json holds")
keptmA = json.load(open("measA.json"))
r = subprocess.run([sys.executable, "measA.py"], capture_output=True, text=True)
nowmA = json.load(open("measA.json"))
check(r.returncode == 0 and nowmA == keptmA,
      "appA: the map's dashes are the bits that read 1 whatever is written; every "
      "register that keeps what is written held the KERNAL's byte at start, on all "
      "seven chips, which differ only where the beam is; 16 copies; the Color RAM's "
      "upper nybble is $3FFF's; measA.json unchanged")
# appendix B, Timing tables for PAL and NTSC
APPB = os.path.join(ROOT, "appB")
os.chdir(APPB)
sys.path.insert(0, APPB)
import genB, capB
gB = os.path.join(tmp, "gB")
os.makedirs(os.path.join(gB, "appB"))
for d in ("tools", "ch25"):
    os.symlink(os.path.join(ROOT, d), os.path.join(gB, d))
for f in ("genB.py", "measB.json"):
    shutil.copy(f, os.path.join(gB, "appB"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), gB)
subprocess.run([sys.executable, os.path.join(gB, "appB", "genB.py")], check=True,
               capture_output=True)
names = list(genB.sources()) + ["vic.inc", "stub.inc", "detect.inc"]
check(all(filecmp.cmp(os.path.join(gB, "appB", n), n, shallow=False) for n in names),
      "genB.py writes the sources of appendix B as they are, and timing.inc from "
      "measB.json")
for prog in list(genB.PROGRAMS) + ["tables"]:
    out = os.path.join(tmp, "cB_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"appB/{prog}.asm assembles to {prog}.prg")
keptB = json.load(open(os.path.join("shots", "sled.json")))
againB = {m: dict(model=vicecap.MODEL[m],
                  **{n: capB.run(m, n) for n in capB.PROGRAMS},
                  tables=capB.tables(m)) for m in capB.MACHINES}
check(againB == keptB,
      f"appB: the {len(capB.PROGRAMS)} sleds and tables.prg run again on all "
      f"{len(capB.MACHINES)} C64s of VICE give back, clock for clock and byte for byte, "
      "what shots/sled.json holds")
keptmB = json.load(open("measB.json"))
r = subprocess.run([sys.executable, "measB.py"], capture_output=True, text=True)
nowmB = json.load(open("measB.json"))
check(r.returncode == 0 and nowmB == keptmB,
      "appB: every halt of every sled settled, and the same as chapter 37's model on "
      "every line; the machines of a timing agree; the numbers of chapters 5, 21 and 25 "
      "found again; tables.prg read its chip's entries of timing.inc on all seven; "
      "measB.json unchanged")
# appendix C, Memory maps and $D018 values
APPC = os.path.join(ROOT, "appC")
os.chdir(APPC)
sys.path.insert(0, APPC)
import genC, capC
gC = os.path.join(tmp, "gC")
os.makedirs(os.path.join(gC, "appC"))
os.symlink(os.path.join(ROOT, "tools"), os.path.join(gC, "tools"))
shutil.copy("genC.py", os.path.join(gC, "appC"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), gC)
subprocess.run([sys.executable, os.path.join(gC, "appC", "genC.py")], check=True,
               capture_output=True)
names = list(genC.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(gC, "appC", n), n, shallow=False) for n in names),
      "genC.py writes the source of appendix C as it is")
for prog in genC.PROGRAMS:
    out = os.path.join(tmp, "cC_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"appC/{prog}.asm assembles to {prog}.prg")
keptC = json.load(open(os.path.join("shots", "looks.json")))
againC = json.loads(json.dumps({m: capC.run(m) for m in capC.MACHINES}))
check(againC == keptC,
      f"appC: looks.prg run again on all {len(capC.MACHINES)} C64s of VICE: every one of "
      f"the {len(capC.MACHINES) * capC.PASSES:,} pictures set against vicmem's gives back "
      "what shots/looks.json holds")
keptmC = json.load(open("measC.json"))
r = subprocess.run([sys.executable, "measC.py"], capture_output=True, text=True)
nowmC = json.load(open("measC.json"))
check(r.returncode == 0 and nowmC == keptmC,
      "appC: every picture is vicmem's for its own value of $D018; in text mode no other "
      "value draws it, in bitmap mode the four that differ in bits 1-2; the character ROM "
      "exactly where banks 0 and 2 take $1000-$1FFF; measC.json unchanged")
# appendix D, Colour tables
APPD = os.path.join(ROOT, "appD")
os.chdir(APPD)
sys.path.insert(0, APPD)
import genD, capD
gD = os.path.join(tmp, "gD")
os.makedirs(os.path.join(gD, "appD"))
shutil.copy("genD.py", os.path.join(gD, "appD"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), gD)
subprocess.run([sys.executable, os.path.join(gD, "appD", "genD.py")], check=True,
               capture_output=True)
names = list(genD.sources()) + ["vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(gD, "appD", n), n, shallow=False) for n in names),
      "genD.py writes the source of appendix D as it is")
for prog in genD.PROGRAMS:
    out = os.path.join(tmp, "cD_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"appD/{prog}.asm assembles to {prog}.prg")
same = []
for name, std, pal, extra in capD.JOBS:
    png = os.path.join(tmp, "cD_" + name + ".png")
    vicecap.capture("grid.prg", png, std, "normal", capD.FRAMES, pal, extra)
    same.append(filecmp.cmp(png, f"shots/{name}.png", shallow=False))
check(all(same), f"appD: all {len(same)} photographs of grid.prg, on the "
                 f"{len(capD.MACHINES)} chips, taken again, identical to shots/")
keptmD = json.load(open("measD.json"))
r = subprocess.run([sys.executable, "measD.py"], capture_output=True, text=True)
nowmD = json.load(open("measD.json"))
check(r.returncode == 0 and nowmD == keptmD,
      "appD: every cell holds its two colours; a cell is flat exactly where its two greys "
      "are equal, 7 pairs on the later chips and 27 on the first; the colours and greys "
      "of chapter 7 found again, and the 6572's; every grey is VICE's fraction times "
      "256, and the voltages in VICE's source make the same groups; the printed figures "
      "of the chapters counted; measD.json unchanged")
keptfD = {f: open(f, "rb").read() for f in sorted(glob.glob(os.path.join("figures", "*.png")))}
r = subprocess.run([sys.executable, "figD.py"], capture_output=True, text=True)
nowfD = {f: open(f, "rb").read() for f in sorted(glob.glob(os.path.join("figures", "*.png")))}
check(r.returncode == 0 and nowfD == keptfD and len(keptfD) == 2,
      "appD: grey.py's photograph of the grid is VICE's at saturation 0; the two "
      "figures printed again, identical")
# appendix E, The 6510 in brief, with cycle counts
APPE = os.path.join(ROOT, "appE")
os.chdir(APPE)
sys.path.insert(0, APPE)
import genE, capE
gE = os.path.join(tmp, "gE")
os.makedirs(os.path.join(gE, "appE"))
os.symlink(os.path.join(ROOT, "ch25"), os.path.join(gE, "ch25"))
for f in ("genE.py", "ops.py"):
    shutil.copy(f, os.path.join(gE, "appE"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), gE)
subprocess.run([sys.executable, os.path.join(gE, "appE", "genE.py")], check=True,
               capture_output=True)
names = ["tests.inc", "irq.asm"] + [f"{p}.asm" for p in genE.PROGRAMS] + \
    ["vic.inc", "stub.inc", "detect.inc"]
check(all(filecmp.cmp(os.path.join(gE, "appE", n), n, shallow=False) for n in names),
      f"genE.py writes the sources of appendix E as they are: {len(genE.tests())} tests, "
      f"{len(genE.irq_tests())} for the interrupt")
for prog in list(genE.PROGRAMS) + ["irq"]:
    out = os.path.join(tmp, "cE_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"appE/{prog}.asm assembles to {prog}.prg")
for f, progs in capE.RUNS.items():
    keptE = json.load(open(os.path.join("shots", f)))
    againE = json.loads(json.dumps({m: dict(model=vicecap.MODEL[m],
                                            **{n: capE.run(m, n) for n in progs})
                                     for m in capE.MACHINES}))
    check(againE == keptE,
          f"appE: {', '.join(p + '.prg' for p in progs)} run again on all "
          f"{len(capE.MACHINES)} C64s of VICE: the CPU history gives back, clock for clock, "
          f"what shots/{f} holds")
keptmE = json.load(open("measE.json"))
r = subprocess.run([sys.executable, "measE.py"], capture_output=True, text=True)
nowmE = json.load(open("measE.json"))
check(r.returncode == 0 and nowmE == keptmE,
      "appE: every instruction took the manual's cycles with the screen off, and with "
      "the screen on stopped where the manual's reads and writes say; the reads and "
      "writes found from the measurement alone are the manual's; every interrupt came "
      "after the instruction the rule names, its sequence 7 cycles; sim6502's table is "
      "the manual's; chapter 8's clears counted again; the book's sources inventoried; "
      "measE.json unchanged")
# appendix F, VIC-II graphics from BASIC
APPF = os.path.join(ROOT, "appF")
os.chdir(APPF)
sys.path.insert(0, APPF)
import re
import genF, capF
gF = os.path.join(tmp, "gF")
os.makedirs(os.path.join(gF, "appF"))
shutil.copy("genF.py", os.path.join(gF, "appF"))
subprocess.run([sys.executable, os.path.join(gF, "appF", "genF.py")], check=True,
               capture_output=True)
names = list(genF.sources())
check(all(filecmp.cmp(os.path.join(gF, "appF", n), n, shallow=False) for n in names),
      f"genF.py writes the {len(names)} BASIC programs of appendix F as they are, "
      f"{len(genF.RECIPES)} recipes among them")
for prog in genF.PROGRAMS:
    out = os.path.join(tmp, "cF_" + prog + "_bas.prg")
    subprocess.run(["petcat", "-w2", "-o", out, "--", prog + ".bas"], check=True,
                   capture_output=True)
    check(filecmp.cmp(out, prog + "_bas.prg", shallow=False),
          f"appF/{prog}.bas tokenizes to {prog}_bas.prg (petcat -w2)")
sF = os.path.join(tmp, "sF")
os.makedirs(sF)
same = []
for name in capF.JOBS:
    capF.take(name, sF)
    ok = filecmp.cmp(os.path.join(sF, name + ".png"), f"shots/{name}.png", shallow=False)
    for suffix in (".bin", "_col.bin", "_vic.bin"):
        ok = ok and filecmp.cmp(os.path.join(sF, name + suffix), f"shots/{name}{suffix}",
                                shallow=False)
    logs = [open(os.path.join(d, name + ".log"), encoding="latin-1").read() for d in (sF, "shots")]
    stops = [re.findall(r"\(Stop on store (cff[0-3])\)[^\n]*\n(\.C:[^\n]*)", t) for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) == 4)
check(all(same), f"appF: all {len(same)} programs run again: photographs, RAM, Color RAM "
                 "and the VIC-II's registers at the marks identical to shots/, and the "
                 "monitor stopped at the four marks at the same clocks")
keptmF = json.load(open("measF.json"))
r = subprocess.run([sys.executable, "measF.py"], capture_output=True, text=True)
nowmF = json.load(open("measF.json"))
check(r.returncode == 0 and nowmF == keptmF,
      "appF: after RUN every register that keeps what is written holds the KERNAL's byte "
      "of appendix A; every recipe changed its bits and no other; each of the 64 control "
      "codes, from two states, in one kind only, the colours in COLTAB's order; the keys "
      "of the KERNAL's tables agree with what PRINT did; the 192 other codes are chapter "
      "8's, reversed 128 more; the formulas are vicmem.py's; measF.json unchanged")
keptfF = {f: open(f, "rb").read() for f in sorted(glob.glob(os.path.join("figures", "*.png")))}
r = subprocess.run([sys.executable, "figF.py"], capture_output=True, text=True)
nowfF = {f: open(f, "rb").read() for f in sorted(glob.glob(os.path.join("figures", "*.png")))}
check(r.returncode == 0 and nowfF == keptfF and len(keptfF) == 2,
      "appF: the two figures of the screen codes printed again, identical")
# appendix G, File formats and the book's tools
APPG = os.path.join(ROOT, "appG")
os.chdir(APPG)
sys.path.insert(0, APPG)
import genG, capG
gG = os.path.join(tmp, "gG")
os.makedirs(os.path.join(gG, "appG"))
for d in ("ch11", "ch13", "ch34", "tools"):
    os.symlink(os.path.join(ROOT, d), os.path.join(gG, d))
shutil.copy("genG.py", os.path.join(gG, "appG"))
for inc in ("vic.inc", "stub.inc"):
    shutil.copy(os.path.join(ROOT, inc), gG)
subprocess.run([sys.executable, os.path.join(gG, "appG", "genG.py")], check=True,
               capture_output=True)
names = list(genG.sources()) + list(genG.FILES) + ["pictures.d64", "vic.inc", "stub.inc"]
check(all(filecmp.cmp(os.path.join(gG, "appG", n), n, shallow=False) for n in names),
      f"genG.py writes, with tools/formats.py, the {len(genG.FILES)} picture files, "
      f"pictures.d64 and the {len(genG.PROGRAMS)} viewers of appendix G as they are")
for prog in genG.PROGRAMS:
    out = os.path.join(tmp, "cG_" + prog + ".prg")
    subprocess.run(["acme", "-f", "cbm", "-o", out, prog + ".asm"], check=True)
    check(filecmp.cmp(out, prog + ".prg", shallow=False), f"appG/{prog}.asm assembles to {prog}.prg")
sG = os.path.join(tmp, "sG")
os.makedirs(sG)
same = []
capG.SHOTS = sG
for prog in genG.PROGRAMS:
    capG.take(prog)
    ok = all(filecmp.cmp(os.path.join(sG, prog + s), os.path.join("shots", prog + s),
                         shallow=False)
             for s in (".png", ".bin", "_col.bin", "_vic.bin", "_cia.bin"))
    logs = [open(os.path.join(d, prog + ".log"), encoding="latin-1").read() for d in (sG, "shots")]
    stops = [re.findall(r"Stop on\s+exec ([0-9a-f]{4})\)[^\n]*\n\.C:[^\n]*?(\d+)\s*\n", t)
             for t in logs]
    same.append(ok and stops[0] == stops[1] and len(stops[0]) >= 3)
capG.SHOTS = os.path.join(APPG, "shots")
check(all(same), f"appG: the {len(same)} viewers load their files from pictures.d64 again, "
                 "the 1541 emulated: photographs, RAM, Color RAM, the VIC-II's registers "
                 "and CIA 2 identical to shots/, and the monitor stopped at the same clocks")
keptmG = json.load(open("measG.json"))
r = subprocess.run([sys.executable, "measG.py"], capture_output=True, text=True)
nowmG = json.load(open("measG.json"))
check(r.returncode == 0 and nowmG == keptmG,
      "appG: RECOIL draws every file formats.py wrote as formats.py's model does, and the "
      "same with the bytes between the parts at $FF; the Koala files of chapters 13 and "
      "35 as mcconv.py decodes them; chapter 34's FLI files against its photographs; the "
      "viewers' photographs against the memory saved and against the files; Codebase64, "
      "the C64-Wiki and VICE's two writers against formats.py; formats.py from the shell "
      "back to the book's files; every tool's options named in its description; "
      "measG.json unchanged")
# appendix H, Workshop solutions, every chapter
ANS = os.path.join(ROOT, "answers")
os.chdir(ANS)
sys.path.insert(0, ANS)
import solutions
counts = {n: len(solutions.worked(n)) for n in solutions.chapters()}
check(len(counts) > 0 and all(counts.values()),
      f"appendix H: the {sum(counts.values())} answers of {len(counts)} chapters worked out "
      "again from each chapter's measurements, as many as its questions and numbered as "
      "they are")
txtH = os.path.join(tmp, "answers.txt")
subprocess.run([sys.executable, "solutions.py", txtH], check=True, capture_output=True)
check(filecmp.cmp(txtH, "answers.txt", shallow=False),
      "answers/solutions.py writes answers/answers.txt as it is")
# the one number measured again for appendix H: torn.asm's store to $d000
CH16 = os.path.join(ROOT, "ch16")
os.chdir(CH16)
sys.path.insert(0, CH16)
import cap16, meas16, a16
labels16, trace16, shots16 = cap16.labels, cap16.TRACE, meas16.SHOTS
def labelsH(prog):
    lab = labels16(prog)
    lab["store"] = lab["setx"] + 2              # after LDA xlo: STA SP0X
    return lab
cap16.labels, cap16.TRACE = labelsH, ["step", "store"]
sH = os.path.join(tmp, "sH")
os.makedirs(sH)
try:
    cap16.take("torn", sH)
    meas16.SHOTS = sH
    k = meas16.clocks("torn")
finally:
    cap16.labels, cap16.TRACE, meas16.SHOTS = labels16, trace16, shots16
f16 = meas16.frame_of("torn")
t0 = [t for t in k["step"] if meas16.where(t)[0] == f16][0]
t1 = min(t for t in k["store"] if t > t0)
step16, store16 = meas16.where(t0), meas16.where(t1)
torn16 = json.load(open("meas16.json"))["torn"]
check(step16[1:] == (torn16["step_line"], torn16["step_cycle"])
      and store16[1] == step16[1] and store16[2] - step16[2] == a16.TO_STORE,
      f"appendix H: torn.asm's store to $D000 starts in cycle {store16[2]} of line "
      f"{store16[1]}, {a16.TO_STORE} cycles after its step, and writes in cycle "
      f"{store16[2] + 3}, as chapter 16's answer 12 says")
print(f"\n{len(fails)} failed")
sys.exit(1 if fails else 0)
