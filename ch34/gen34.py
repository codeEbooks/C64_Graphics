#!/usr/bin/env python3
"""gen34.py -- the sources of chapter 34, "FLI: new colours on every line".

    python3 gen34.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand, and neither is its picture:
planet.png is drawn here, a pixel at a time, and converted three ways, by
chapter 13's mcconv.py and by this chapter's fliconv.py. Every picture is
kept in the book's FLI file (fliconv.py's): loaded at $3C00, the Color RAM's
copy at $3C00, the eight screens at $4000-$5FFF, the bitmap at $6000, the
background at $7F40. The programs:

    lines.asm       the test: eight screens, each of one pair of colours, and
                    one bitmap byte everywhere, $1B; a kernel after chapter
                    22's stable raster at line 44 makes each line from 52 to
                    247 a bad line: $D018 (the screen) in cycle 8, $D011 (the
                    YSCROLL of the line) in cycle 14
    lines13.asm     lines.asm with the $D011 stores in cycle 13 (and $D018's
                    in 7)
    lines15.asm     in cycle 15 (and 9)
    lines16.asm     in cycle 16 (and 10)
    koala.asm       the planet as chapter 12's multicolour bitmap, from
                    mcconv.py: no kernel
    fli.asm         the planet in FLI, from fliconv.py, with columns 0-2
                    covered; lines.asm's kernel
    flibug.asm      fli.asm with the picture converted without the cover
    afli.asm        the planet in FLI with the hires bitmap: fliconv.py --hires
    early.asm       fli.asm with each $D011 store one cycle early: cycle 13
    unstable.asm    lines.asm without the stable raster, and a main program
                    whose instructions take from 2 to 7 cycles (Where it breaks)

Every program counts its frames in `frames` ($02).
"""
import math
import os
import shutil
import sys
import textwrap

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch22", "ch23", "ch24", "ch30"):
    sys.path.insert(0, os.path.join(ROOT, d))
import fliconv as F             # noqa: E402
import gen22 as G22             # noqa: E402
import gen24 as G24             # noqa: E402
import gen30 as G30             # noqa: E402
import mcconv as MC             # noqa: E402

L = G30.L
WIDTH = G30.WIDTH
byte_rows = G30.byte_rows

# --------------------------------------------------------------------------- the memory

BANK = 0x4000                   # the VIC-II's bank 1: $4000-$7FFF
BANK_BITS = 0x02                # $DD00's two low bits for bank 1: %10, inverted
LOAD = F.LOAD                   # the FLI file: $3C00
COLOURS = LOAD + F.COLOUR       # the Color RAM's copy: $3C00
SCREENS = [LOAD + F.SCREENS + 0x400 * k for k in range(8)]     # $4000-$5C00
BITMAP = LOAD + F.BITMAP        # $6000
BACK = LOAD + F.BACK            # the background: $7F40
IDLE = BANK + 0x3FFF            # what the chip shows where it shows no row
CODE = 0x1000
assert SCREENS[0] == BANK and BITMAP == BANK + 0x2000 and BACK < IDLE


def memptr(k):
    """$D018 for screen k and the bitmap at $6000"""
    return ((SCREENS[k] - BANK) // 0x400) << 4 | ((BITMAP - BANK) // 0x400)


assert [memptr(k) for k in range(8)] == [0x08 + 0x10 * k for k in range(8)]

CTRL_OFF = 0x2B                 # the bitmap, the screen off: while it is set up
CTRL_ON = 0x3B                  # the bitmap, the screen on, 25 rows, YSCROLL 3
ROWS_ON = 0x38                  # the same without YSCROLL: each line adds its own
CTRL2_MC, CTRL2_HIRES = 0x18, 0x08      # multicolour or not; 40 columns, XSCROLL 0
BORDER_COLOUR = 11              # dark grey: the window shows in the photographs

TOP = 51                        # row 0's first line with YSCROLL 3: screen 0's line
FIRST, LAST = 52, 247           # the kernel's lines: every one a bad line
KLINE = 44                      # the kernel's interrupt
FRAME_LINE = 251                # the frame's interrupt
CYCLE = 14                      # the $D011 store; $D018's six cycles before it
GAP = 6                         # STA $D018's write, LDA #, STA $D011's write

ZP = dict(frames=0x02, za=0x08, zx=0x09, spin=0x0A)
ZP_NOTES = dict(frames="one more each frame",
                za="the stable handler keeps A here...", zx="...and X here",
                spin="unstable.asm: the main program counts")

# --------------------------------------------------------------------------- the picture

W, H = 160, 200                 # wide pixels
RAMP = [9, 8, 10, 7, 1, 7, 15, 12, 11, 9, 8, 2, 9, 8, 10, 7, 13, 5, 11, 12, 15, 7, 8, 10,
        2, 4, 11, 9]           # the planet's bands, top to bottom, and again
DARK = {1: 15, 15: 12, 12: 11, 11: 0, 7: 8, 8: 9, 9: 11, 10: 2, 2: 9, 13: 5, 5: 11,
        14: 6, 6: 11, 3: 14, 4: 11, 0: 0}       # each colour's shade nearer the edge
PLANET = (84, 100, 33, 66)      # centre x, y and radii, in wide pixels and lines
RING = (66, 15)                 # the ring's radii, round the planet's centre
MOON = (10, 46, 9, 18)          # a moon at the left edge, under the bug's columns
STARS = 80
SEED = 1983


def bands():
    """(two colours, lines): each step of the ramp a line of its own colour,
    then two lines of it mixed with the next, pixel by pixel"""
    out = []
    for a, b in zip(RAMP, RAMP[1:]):
        out += [((a, a), 1), ((a, b), 2)]
    return out


def band_colour(y, x):
    cx, cy, rx, ry = PLANET
    yy = (y - (cy - ry)) + math.sin(2 * math.pi * x / 37 + y / 11.0)
    bs = bands()
    yy %= sum(h for _c, h in bs)
    for c, h in bs:
        if yy < h:
            return c[(x + y) & 1]
        yy -= h
    return bs[-1][0][0]


def lcg(seed):
    while True:
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        yield seed >> 8


def ring_colour(y, x):
    cx, cy, _rx, _ry = PLANET
    rx, ry = RING
    r = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    for lo, hi, c in ((0.70, 0.80, 12), (0.80, 0.89, 15), (0.93, 1.0, 12)):
        if lo <= r < hi or (hi == 1.0 and r == 1.0):
            return c
    return None


def planet_indices():
    """the picture, 200 x 160 colour numbers: stars, a moon, a planet with
    bands and a ring"""
    img = np.zeros((H, W), np.uint8)
    g = lcg(SEED)
    for _ in range(STARS):
        x, y = next(g) % W, next(g) % H
        img[y, x] = [1, 15, 12, 11][next(g) % 4]
    mx, my, mrx, mry = MOON
    cx, cy, rx, ry = PLANET
    for y in range(H):
        for x in range(W):
            r = ((x - mx) / mrx) ** 2 + ((y - my) / mry) ** 2
            if r <= 1:
                lit = (x - mx) / mrx * 0.6 - (y - my) / mry * 0.6
                img[y, x] = 3 if lit > 0.45 else 14 if lit > -0.2 else \
                    6 if r < 0.85 or lit > -0.5 else 11
    for y in range(H):
        for x in range(W):
            r = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            rc = ring_colour(y, x)
            if rc is not None and y < cy and r > 1:
                img[y, x] = rc          # the ring's far half, behind the planet
            if r <= 1:
                c = band_colour(y, x)
                if r > 0.93:
                    c = DARK[DARK[c]]
                elif r > 0.8:
                    c = DARK[c]
                img[y, x] = c
            if rc is not None and y >= cy:
                img[y, x] = rc          # the near half, in front
    return img


def planet_rgb():
    """planet.png: 320 x 200, each wide pixel twice, in the photographs' palette"""
    rgb = MC.PALETTE.astype(np.uint8)[planet_indices()]
    return np.repeat(rgb, 2, axis=1)


def conversions():
    """{name: (the converter's result, the FLI file)}"""
    rgb = Image.fromarray(planet_rgb())
    out = {}
    k = MC.convert(rgb)
    out["koala"] = (k, koala_fli(k["koala"]))
    for name, kw in (("fli", {}), ("flibug", {"cover": False}), ("afli", {"hires": True})):
        r = F.convert(rgb, **kw)
        out[name] = (r, r["fli"])
    return out


def koala_fli(koala):
    """a Koala file in the book's FLI file: its screen eight times over"""
    b = koala[2:]
    body = bytearray(F.SIZE - 2)
    body[F.COLOUR:F.COLOUR + 1000] = b[MC.COLOUR:MC.COLOUR + 1000]
    for s in range(8):
        body[F.SCREENS + 0x400 * s:F.SCREENS + 0x400 * s + 1000] = b[MC.SCREEN:MC.SCREEN + 1000]
    body[F.BITMAP:F.BITMAP + 8000] = b[MC.BITMAP:MC.BITMAP + 8000]
    body[F.BACK] = b[MC.BACK]
    return bytes([LOAD & 255, LOAD >> 8]) + bytes(body)


def pair_colours(s):
    """lines.asm: screen s, pairs 01 and 10"""
    return (2 * s + 1) & 15, (2 * s + 2) & 15


TEST_BYTE = 0x1B                # 00 01 10 11: the background, the screen's two, Color RAM


def lines_fli():
    """lines.asm's file: screen s all of one pair, Color RAM a colour a column"""
    body = bytearray(F.SIZE - 2)
    for n in range(1000):
        body[F.COLOUR + n] = (n % 40) & 15
    for s in range(8):
        hi, lo = pair_colours(s)
        for n in range(1000):
            body[F.SCREENS + 0x400 * s + n] = hi << 4 | lo
    for i in range(8000):
        body[F.BITMAP + i] = TEST_BYTE
    body[F.BACK] = 0
    return bytes([LOAD & 255, LOAD >> 8]) + bytes(body)


# --------------------------------------------------------------------------- the programs

STD = {"lines": 312, "cycles": 63, "chip": "6569"}

PROGRAMS = {
    "lines": "the test: eight screens, each of one pair of colours, and the bitmap "
             "byte $1B everywhere; a kernel after the stable raster at line 44 makes "
             "every line from 52 to 247 a bad line: $D018 in cycle 8, $D011 in cycle 14",
    "lines13": "lines.asm with the $D011 stores in cycle 13, and $D018's in 7",
    "lines15": "lines.asm with the $D011 stores in cycle 15, and $D018's in 9",
    "lines16": "lines.asm with the $D011 stores in cycle 16, and $D018's in 10",
    "koala": "the planet as a multicolour bitmap, converted by chapter 13's "
             "mcconv.py: no kernel",
    "fli": "the planet in FLI, converted by fliconv.py with columns 0-2 covered; "
           "lines.asm's kernel",
    "flibug": "fli.asm with the planet converted without the cover: fliconv.py "
              "--no-cover",
    "afli": "the planet in FLI with the hires bitmap: fliconv.py --hires",
    "early": "fli.asm with each $D011 store one cycle early: in cycle 13",
    "unstable": "lines.asm without the stable raster, and a main program whose "
                "instructions take from 2 to 7 cycles",
}
# name: (the FLI file, $D011's cycle, the stable raster, hires)
SETUP = {"lines": ("lines", 14, True, False), "lines13": ("lines", 13, True, False),
         "lines15": ("lines", 15, True, False), "lines16": ("lines", 16, True, False),
         "koala": ("koala", None, None, False), "fli": ("fli", 14, True, False),
         "flibug": ("flibug", 14, True, False), "afli": ("afli", 14, True, True),
         "early": ("fli", 13, True, False), "unstable": ("lines", 14, False, False)}
assert set(SETUP) == set(PROGRAMS)


def data_of(name):
    return SETUP[name][0]


def store_cycle(name):
    return SETUP[name][1]


def stable(name):
    return SETUP[name][2]


def hires(name):
    return SETUP[name][3]


def has_kernel(name):
    return store_cycle(name) is not None


def head(name):
    out = textwrap.wrap(f"{name}.asm -- chapter 34: {PROGRAMS[name]}", 78,
                        initial_indent="; ", subsequent_indent="; ")
    out += [f"; Counted for the {STD['chip']}: {STD['cycles']} cycles a line, "
            f"{STD['lines']} lines a frame.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    if stable(name):
        out += ['!source "stable.inc"' + " " * 14 + "; chapter 22's routine: symbols and macros"]
    out += [L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "dark grey"),
            L("COLOURS", f"= ${COLOURS:04x}", "the FLI file: the Color RAM's copy..."),
            L("SCREEN0", f"= ${SCREENS[0]:04x}", "...the eight screens, $400 apart..."),
            L("BITMAP", f"= ${BITMAP:04x}", "...the bitmap..."),
            L("BACK", f"= ${BACK:04x}", "...and the background")]
    for k in ZP:
        if k == "spin" and name != "unstable":
            continue
        if k in ("za", "zx") and not has_kernel(name):
            continue
        out.append(L(k, f"= ${ZP[k]:02x}", ZP_NOTES[k]))
    return out


def arm(label, line, comment=""):
    return G30.arm(label, line, comment)


def count():
    return [L("", "inc frames", "one frame more"),
            L("dump0", "nop", "the monitor takes the RAM..."),
            L("dump1", "nop", "...saves $0000-$7FFF..."),
            L("dump2", "nop", "...takes the I/O..."),
            L("dump3", "nop", "...and saves $D000-$DBFF")]


def first_irq(name):
    return ("kirq", KLINE) if has_kernel(name) else ("birq", FRAME_LINE)


def setup(name):
    ctrl2 = CTRL2_HIRES if hires(name) else CTRL2_MC
    out = [L("", "* = $0810"),
           L("start", "jmp setup", f"the program is at ${CODE:04x}"),
           "", f"* = ${CODE:04x}",
           L("setup", "sei", "no interrupts from the processor's side..."),
           L("", "lda #$7f", "...nor from the CIAs"),
           L("", "sta CIA1ICR"), L("", "sta $dd0d"),
           L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
           L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
           L("", "sta $01"),
           L("", "lda #<nmi", "RESTORE: nothing"),
           L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb"),
           L("", f"lda #${CTRL_OFF:02x}", "the screen off while it is set up"),
           L("", "sta CTRL1"),
           L("", "lda #BORDER_COLOUR"), L("", "sta BORDER"),
           L("", "lda BACK", "the picture's background"), L("", "sta BACKGROUND"),
           L("", "lda #0", "no sprites"), L("", "sta SPENA"),
           L("", f"sta ${IDLE:04x}", "what the chip shows where it shows no row"),
           L("", "ldx #0", "Color RAM, from its copy"),
           L("-", "lda COLOURS,x"), L("", "sta COLRAM,x"),
           L("", "lda COLOURS+$100,x"), L("", "sta COLRAM+$100,x"),
           L("", "lda COLOURS+$200,x"), L("", "sta COLRAM+$200,x"),
           L("", "lda COLOURS+$2e8,x"), L("", "sta COLRAM+$2e8,x"),
           L("", "inx"), L("", "bne -"),
           L("", "lda CIA2PRA", "the VIC-II's bank..."),
           L("", "and #%11111100"), L("", f"ora #%{BANK_BITS:08b}", "...1: $4000-$7FFF"),
           L("", "sta CIA2PRA"),
           L("", f"lda #${memptr(0):02x}", "screen 0 at $4000, the bitmap at $6000"),
           L("", "sta MEMPTR"),
           L("", f"lda #${ctrl2:02x}",
             ("no " if hires(name) else "") + "multicolour, 40 columns, XSCROLL 0"),
           L("", "sta CTRL2"),
           L("", "lda #0"), L("", "sta frames")]
    if stable(name):
        out += [L("", "jsr stable_init", "timer A in step with the lines (screen off)")]
    out += [L("", f"lda #${CTRL_ON:02x}", "the bitmap on: 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    lab, line = first_irq(name)
    out += arm(lab, line, "the first interrupt")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens")]
    return out


def main_loop(name):
    if name != "unstable":
        return ["", "; ---- the main program: nothing; the picture stands still",
                L("main", "jmp main")]
    return ["", "; ---- the main program: instructions of 5, 3, 4, 7, 2 and 3 cycles,",
            "; so that the interrupt finds the processor anywhere in one of them",
            L("main", "inc spin", "5 cycles"),
            L("", "ldx spin", "3"),
            L("", "lda junk,x", "4: junk is page-aligned"),
            L("", "inc junk,x", "7"),
            L("", "nop", "2"),
            L("", "jmp main", "3")]


def kernel(name):
    G24.STD["pal"] = {"lines": STD["lines"], "cycles": STD["cycles"]}
    if stable(name):
        t0 = KLINE * STD["cycles"] + G22.fixed_at(G22.SLIDE)
    else:
        t0 = KLINE * STD["cycles"] + G22.FIRST_AT + 3 + 3     # the earliest handler
    k = G30.Kernel("pal", t0, bad_lines=True)
    k.m.vic[0x11] = CTRL_ON
    w = store_cycle(name)
    for ln in range(FIRST, LAST + 1):
        s = (ln - TOP) & 7
        v = ROWS_ON | (ln & 7)
        k.code.append(f"; line {ln}: screen {s}, YSCROLL {ln & 7}")
        k.emit(f"lda #${memptr(s):02x}")
        k.at("sta MEMPTR", ln, w - GAP, f"cycle {w - GAP}", what="d018")
        k.emit(f"lda #${v:02x}")
        k.at("sta CTRL1", ln, w, f"cycle {w}: a bad line from here", what="d011")
        k.m.vic[0x11] = v
    return k


def kirq(name):
    k = kernel(name)
    out = ["", f"; ---- the kernel's interrupt: line {KLINE}"]
    if stable(name):
        out += ["!align 255, 0",
                L("kirq", "+stable za, zx", f"the handler's first instructions: cycle "
                  f"{G22.fixed_at(G22.SLIDE) + 1}")]
    else:
        out += [L("kirq", "sta za", "no stable raster: A kept..."),
                L("", "stx zx", "...and X, and the kernel at once")]
    out += k.code
    out += arm("birq", FRAME_LINE, "the frame's interrupt next")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldx zx"), L("", "lda za"), L("kout", "rti")]
    return out, k


def birq(name):
    nxt, line = first_irq(name)
    out = ["", f"; ---- the frame's interrupt, line {FRAME_LINE}",
           L("birq", "pha")]
    if has_kernel(name):
        out += [L("", f"lda #${CTRL_ON:02x}", "YSCROLL 3 again, for line 51..."),
                L("", "sta CTRL1"),
                L("", f"lda #${memptr(0):02x}", "...and screen 0"),
                L("", "sta MEMPTR")]
    out += count()
    out += arm(nxt, line, "the next interrupt")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "pla"), L("bout", "rti")]
    return out


def data(name):
    out = ["", f"; ---- the picture: the book's FLI file, {F.SIZE} bytes, in place",
           f"* = ${LOAD:04x}",
           L("", f'!binary "{data_of(name)}.fli",,2', "without its load address")]
    return out


def source(name):
    out = head(name)
    out += setup(name)
    out += main_loop(name)
    k = None
    if has_kernel(name):
        kc, k = kirq(name)
        out += kc
    out += birq(name)
    out += [L("nmi", "rti", "RESTORE: back at once")]
    if name == "unstable":
        out += ["", "!align 255, 0", L("junk", "!fill 256, 0", "what the main program counts")]
    if stable(name):
        out += ["", "!align 255, 0" + " " * 18 + "; stable_init's loop must not cross a page",
                "+stable_code"]
    out += data(name)
    return "\n".join(out) + "\n", k


KERNELS = {}


def sources():
    out = {}
    for n in PROGRAMS:
        text, k = source(n)
        long = [x for x in text.splitlines() if len(x) > WIDTH]
        assert not long, (n, long[:3])
        out[f"{n}.asm"] = text
        if k is not None:
            KERNELS[n] = k
    return out


def binaries():
    conv = conversions()
    out = {f"{n}.fli": conv[n][1] for n in conv}
    out["lines.fli"] = lines_fli()
    for n, b in out.items():
        assert LOAD + len(b) - 2 <= IDLE, n
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    shutil.copy(os.path.join(ROOT, "ch22", "stable.inc"), os.path.join(HERE, "stable.inc"))
    Image.fromarray(planet_rgb()).save(os.path.join(HERE, "planet.png"))
    for f, b in binaries().items():
        open(os.path.join(HERE, f), "wb").write(b)
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
