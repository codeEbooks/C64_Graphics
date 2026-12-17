#!/usr/bin/env python3
"""gen25.py -- the sources of chapter 25, "One program, three chips: PAL,
NTSC, and how to tell".

    python3 gen25.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. It writes:

    detect.inc      the routine to keep: counts the lines of a frame and the
                    cycles from line 100 to line 200, and names the chip
    detect.asm      detect.inc's report on the screen, and the KERNAL's flag
    speed.asm       three balls for three seconds: one pixel a frame, the
                    chip's step a frame, one pixel a tick of a 50 Hz timer
    fetch.asm       when does each sprite take the bus? A read of the CIA's
                    timer, placed one cycle later each time, round the cycles
                    where the sprite's accesses should fall; the cycles it
                    landed in, printed. For the 6569
    fetch65, fetch64, fetchdrean
                    the same for the 6567R8, the 6567R56A and the 6572
    greydot.asm     black and white lines, the colour written in a different
                    cycle in each band: where an 8565's grey dots fall
    sidepal.asm     the side border open on lines 51-246, with a loop counted
                    for the 6569 only (Where it breaks)
    anyside.asm     the same on any of the four: detect.inc, then a table of
                    four kernels, one for each chip

The programs that must write in one cycle use chapter 23's sync (counted for
each chip) or chapter 22's stable.inc (a copy of each in this folder, and one
made here for the 6572). Their lines are placed by chapter 24's Kernel, which
asks sim6502.py (chapter 23) when each instruction lands.
"""
import os
import re
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch08", "ch22", "ch23", "ch24"):
    sys.path.insert(0, os.path.join(ROOT, d))
import gen08 as G8              # noqa: E402
import gen22 as G22             # noqa: E402
import gen23 as G23             # noqa: E402
import gen24 as G24             # noqa: E402

# the four timings. "paln" is VICE's name for the Drean C64 and its 6572
CHIPS = ["pal", "ntsc", "ntscold", "paln"]          # in detect.inc's order: code 0-3
CHIP = {"pal": "6569", "ntsc": "6567R8", "ntscold": "6567R56A", "paln": "6572"}
SYSTEM = {"pal": "PAL", "ntsc": "NTSC", "ntscold": "NTSC", "paln": "PAL-N"}
CYC = {"pal": 63, "ntsc": 65, "ntscold": 64, "paln": 65}
LINES = {"pal": 312, "ntsc": 263, "ntscold": 262, "paln": 312}
# the clocks of VICE's source (src/c64/c64.h), cycles a second
CLOCK = {"pal": 985248, "ntsc": 1022730, "ntscold": 1022730, "paln": 1023440}
SUFFIX = {"pal": "pal", "ntsc": "r8", "ntscold": "r56", "paln": "drean"}

STD = {s: G23.Std(SYSTEM[s], CYC[s], LINES[s]) for s in CHIPS}
G24.STD["paln"] = {"lines": LINES["paln"], "cycles": CYC["paln"]}   # for the Kernel

DETECT_FROM, DETECT_TO = 100, 200   # detect.inc counts the cycles between these lines
SPAN = DETECT_TO - DETECT_FROM
# cycles in SPAN lines, against these limits: below the first, none; then 63,
# 64, 65; from the last on, none
LIMITS = [SPAN * 63 - SPAN // 2, SPAN * 63 + SPAN // 2, SPAN * 64 + SPAN // 2,
          SPAN * 65 + SPAN // 2]
LENGTHS = [0, 63, 64, 65, 0]
UNKNOWN = 4

BORDER_COLOUR = 15              # light grey
PAPER, INK = 1, 0               # white, black
ROWS25, ROWS25_OFF = 0x1B, 0x0B

# speed.asm
SPEED = 50                      # pixels a second, the two balls that know the chip
TICK_HZ = 50                    # the timer's ticks a second
TICKS = 150                     # three seconds of ticks, then the report
BALL_X = 24                     # the balls start at the window's left edge
BALL_ROWS = (12, 15, 18)        # the text rows the three balls run along
BALL_BLOCK = 13                 # $0340

# fetch.asm
FETCH_FIRST = 40                # sprite n: Y = FETCH_FIRST + FETCH_STEP * n
FETCH_STEP = 24                 # 21 lines of accesses, then 3 free
SWEEP = 9                       # reads a sprite, one frame each
SWEEP_FROM = 52                 # sprite n: reads asked in cycles 2n + 52 ... 2n + 60
GOT = 0xc000                    # the timer's values, 72 bytes
TA_AT = G22.FIRST_AT + G22.TIMER_READ   # the timer reads CYC - 1 at this offset (from 0)

# greydot.asm: the cycle of the write, band by band
DOT_CYCLES = [4, 12, 13, 14, 15, 30, 60, 61, 62]
DOT_FIRST, DOT_LINES = 64, 16   # the first band's first line; lines a band
DOT_BACK = 6                    # blue, above and below the bands
DOT_COLOURS = (0, 1)            # the lines: black, white, black...

# sidepal.asm, anyside.asm
SIDE_FIRST, SIDE_LAST = 51, 246  # the loop opens these lines; sync waits from 248
SIDE_CYCLE = 56                  # chapter 24: 38 columns written in this cycle
DEN_ON_LINE = 50                 # DEN on here: line 51 opens the window...
DEN_OFF_LINE = G23.TOPLINE       # ...and off after sync: line 48 never sees it


L = G24.L


def head(name, what, std=None, incs=()):
    out = textwrap.wrap(f"{name}.asm -- chapter 25: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    if std:
        out += [f"; Counted for the {CHIP[std]}: {CYC[std]} cycles a line, "
                f"{LINES[std]} lines a frame."]
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    out += [L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey")]
    for inc, why in incs:
        out += [f'!source "{inc}"' + " " * max(1, 24 - len(inc)) + f"; {why}"]
    return out


def setup(screen_on=True, ints=True):
    """interrupts off, a white window in a light grey border, an empty screen
    with black ink, the ROM's capitals"""
    out = [L("start", "sei", "no interrupts from the processor's side..."),
           L("", "lda #$7f", "...nor from the CIAs"),
           L("", "sta CIA1ICR"), L("", "sta $dd0d"),
           L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
           L("", "lda #0", "no sprites"), L("", "sta SPENA"),
           L("", "lda #BORDER_COLOUR", "a light grey border round..."),
           L("", "sta BORDER"),
           L("", f"lda #{PAPER}", "...a white window"),
           L("", "sta BACKGROUND"),
           L("", "ldx #0", "the screen: spaces in black"),
           L("-", "lda #$20"),
           L("", "sta SCREEN,x"), L("", "sta SCREEN+$100,x"),
           L("", "sta SCREEN+$200,x"), L("", "sta SCREEN+$2e8,x"),
           L("", f"lda #{INK}"),
           L("", "sta COLRAM,x"), L("", "sta COLRAM+$100,x"),
           L("", "sta COLRAM+$200,x"), L("", "sta COLRAM+$2e8,x"),
           L("", "inx"), L("", "bne -"),
           L("", "lda #$15", "the screen at $0400, the ROM's capitals"),
           L("", "sta MEMPTR"),
           L("", f"lda #${ROWS25 if screen_on else ROWS25_OFF:02x}",
             "screen on, 25 rows, YSCROLL 3" if screen_on else
             "screen off: no bad lines"),
           L("", "sta CTRL1")]
    return out


def hold():
    return [L("hold", "jmp hold", "the end: nothing more")]


def say(label, row, col):
    return G8.A(("", f"lda #<{label}"), ("", "sta $fb"), ("", f"lda #>{label}"),
                ("", "sta $fc"), ("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", "jsr print"))


def number(src, row, col, wide=False):
    """the number at src (one byte, or two with wide) in five places"""
    out = G8.A(("", f"lda {src}"), ("", "sta $02"))
    out += G8.A(("", f"lda {src}+1"), ("", "sta $03")) if wide else \
        G8.A(("", "lda #0"), ("", "sta $03"))
    out += G8.A(("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", "jsr at"), ("", "jsr dec16"))
    return out


def text(label, t):
    return [G8.asm_line(label, f'!scr "{t}", 0')]


# the key of screen.py: every character the reports use, on row 24
KEY = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-,$ "
KEY_DIGITS = "0123456789 "


def key_row(key=KEY):
    return say("tkey", 24, 0)


def key_text(key=KEY):
    return text("tkey", key.lower())


# --------------------------------------------------------------------------- detect.inc

def detect_inc():
    lim = LIMITS
    return f"""\
; detect.inc -- chapter 25: which VIC-II is this? Kept for the chapters after
; it. It counts the lines of a frame, as chapter 16 did, and the cycles from
; line {DETECT_FROM} to line {DETECT_TO} with CIA 1's timer B, which counts every cycle,
; stolen or not; the two together name the chip.
;
;   !source "detect.inc"  at the end of a program: it holds code
;   jsr detect      with the interrupts off, from anywhere in a frame; back
;                   within three frames. Lines {DETECT_FROM} and {DETECT_TO} must not be bad
;                   lines (with YSCROLL 3, as after power-on, they are not),
;                   and no sprite may be on them or on the line before. Timer
;                   B is left stopped
;   A, dchip        0 the 6569 (PAL), 1 the 6567R8 (NTSC), 2 the 6567R56A (the
;                   first NTSC chip), 3 the 6572 (PAL-N: the Drean C64),
;                   {UNKNOWN} none of these
;   dlines          lines in a frame, two bytes
;   dcount          cycles from line {DETECT_FROM} to line {DETECT_TO}, two bytes: {SPAN} lines
;   dcyc            cycles in a line, 63, 64 or 65; 0 if none fits
TB_LO   = $dc06                 ; CIA 1, timer B
TB_HI   = $dc07
TB_CTRL = $dc0f
DETECT_FROM = {DETECT_FROM}
DETECT_TO = {DETECT_TO}

detect  lda #0
        sta dlast
-       bit CTRL1               ; wait until bit 8 of the line is 0...
        bmi -
-       bit CTRL1               ; ...then 1: line 256
        bpl -
dt1     lda CTRL1               ; bit 8 first...
        bpl dt2                 ; ...0: the frame is over
        ldx RASTER              ; then the low eight bits
        cpx dlast
        bcc dt1
        stx dlast               ; the highest so far
        bcs dt1                 ; (always)
dt2     lda dlast               ; lines = 256 + the highest + 1
        clc
        adc #1
        sta dlines
        lda #1
        adc #0
        sta dlines+1
        lda #$ff                ; timer B from $FFFF...
        sta TB_LO
        sta TB_HI
        lda #%00010000          ; ...loaded, and stopped
        sta TB_CTRL
        ldx #%00000001          ; X: go, counting cycles
        ldy #%00000000          ; Y: stop
        lda #DETECT_FROM - 1
-       cmp RASTER              ; the line before...
        bne -
        lda #DETECT_FROM
-       cmp RASTER              ; ...then the line: up to 6 cycles late
        bne -
        stx TB_CTRL             ; go
        lda #DETECT_TO - 1
-       cmp RASTER
        bne -
        lda #DETECT_TO
-       cmp RASTER              ; the same loop: as late, give or take 6
        bne -
        sty TB_CTRL             ; stop
        lda #$ff                ; the count: $FFFF less what is left
        sec
        sbc TB_LO
        sta dcount
        lda #$ff
        sbc TB_HI
        sta dcount+1
        ldx #3                  ; the length of a line: the highest limit
-       lda dcount              ; the count reaches
        cmp dlimlo,x
        lda dcount+1
        sbc dlimhi,x
        bcs +
        dex
        bpl -
+       inx                     ; -1 ... 3 -> 0 ... 4
        lda dlen,x
        sta dcyc
        ldx #3                  ; the chip: lines and length, in the table
-       lda dcyc
        cmp dtcyc,x
        bne +
        lda dlines
        cmp dtlo,x
        bne +
        lda dlines+1
        cmp dthi,x
        beq dt3
+       dex
        bpl -
        ldx #{UNKNOWN}                  ; none of the four
dt3     txa
        sta dchip
        rts

dlimlo  !byte {", ".join(f"<{v}" for v in lim)}   ; {", ".join(str(v) for v in lim)} cycles
dlimhi  !byte {", ".join(f">{v}" for v in lim)}
dlen    !byte {", ".join(str(v) for v in LENGTHS)}      ; below, between, above the limits
dtcyc   !byte {", ".join(str(CYC[s]) for s in CHIPS)}          ; 6569, 6567R8, 6567R56A, 6572
dtlo    !byte {", ".join(f"<{LINES[s]}" for s in CHIPS)}
dthi    !byte {", ".join(f">{LINES[s]}" for s in CHIPS)}
dlast   !byte 0
dlines  !word 0
dcount  !word 0
dcyc    !byte 0
dchip   !byte 0
"""


NAMES = {"pal": "6569 pal", "ntsc": "6567r8 ntsc", "ntscold": "6567r56a ntsc",
         "paln": "6572 pal-n"}


def names_table():
    """the chips' names, five strings of 14 bytes"""
    out = []
    for i, s in enumerate(CHIPS + ["none"]):
        t = NAMES.get(s, "none of these")
        out += [G8.asm_line("tname" if i == 0 else "", f'!scr "{t:<14}"')]
    return out


def say_chip(row, col):
    """the name of chip A at a row and a column"""
    return G8.A(("", "asl", "14 bytes a name: A x 14..."), ("", "sta $02"),
                ("", "asl"), ("", "asl"), ("", "asl"), ("", "sec"), ("", "sbc $02", "...is 16A - 2A"),
                ("", "clc"), ("", "adc #<tname"), ("", "sta $fb"),
                ("", "lda #>tname"), ("", "adc #0"), ("", "sta $fc"),
                ("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", "jsr at"),
                ("", "ldy #13"), ("-", "lda ($fb),y"), ("", "sta ($fd),y"), ("", "dey"),
                ("", "bpl -"))


def routines():
    return [G8.ROWS.strip("\n"), G8.PRINT.strip("\n")]


def prog_detect():
    out = head("detect", "which VIC-II is this? detect.inc's answer, and the KERNAL's")
    out += [L("kflag", "= $02a6", "the KERNAL's: 1 PAL, 0 NTSC (chapter 1)")]
    out += setup()
    out += [L("", "jsr detect", "A: the chip, 0-4")]
    out += [L("", "pha")]
    out += say("ttitle", 1, 0)
    out += say("tlines", 3, 0) + number("dlines", 3, 25, wide=True)
    out += say("tcount", 4, 0) + number("dcount", 4, 25, wide=True)
    out += say("tcyc", 5, 0) + number("dcyc", 5, 25)
    out += say("tchip", 7, 0)
    out += [L("", "pla")] + say_chip(7, 16)
    out += say("tkern", 9, 0) + number("kflag", 9, 25)
    out += say("tkern2", 10, 0)
    out += key_row()
    out += hold()
    out += ["", "; ---- the texts, in screen codes"]
    out += text("ttitle", "which vic-ii is this?")
    out += text("tlines", "lines in a frame")
    out += text("tcount", f"cycles, line {DETECT_FROM} to {DETECT_TO}")
    out += text("tcyc", "cycles in a line")
    out += text("tchip", "the chip")
    out += text("tkern", "the kernal's flag, $02a6")
    out += text("tkern2", "  1 pal, 0 ntsc")
    out += key_text()
    out += names_table()
    out += routines()
    out += ["", '!source "detect.inc"            ; the routine to keep: code']
    return out


# --------------------------------------------------------------------------- speed.asm

def fps(s):
    return CLOCK[s] / (CYC[s] * LINES[s])


def step(s):
    """SPEED pixels a second, as a step a frame in 1/256 of a pixel"""
    return round(SPEED * 256 / fps(s))


def latch(s):
    """the timer's latch for TICK_HZ ticks a second: it counts latch ... 0"""
    return round(CLOCK[s] / TICK_HZ) - 1


BALL = [  # 12 x 12, in a sprite's 24 x 21: a ball
    "....####....", "..########..", ".##########.", ".##########.",
    "############", "############", "############", "############",
    ".##########.", ".##########.", "..########..", "....####...."]


def ball_bytes():
    out = []
    for r in range(21):
        row = BALL[r] if r < len(BALL) else "." * 12
        bits = (row + "." * 12).replace(".", "0").replace("#", "1")
        v = int(bits, 2)
        out += [v >> 16 & 255, v >> 8 & 255, v & 255]
    return out + [0]


def prog_speed():
    out = head("speed", "three balls, three seconds: one pixel a frame, the chip's step "
               "a frame, one pixel a tick of a 50 Hz timer")
    out += [L("SPEED", f"= {SPEED}", "pixels a second"),
            L("TICKS", f"= {TICKS}", f"{TICKS} ticks of {TICK_HZ} a second: three seconds"),
            L("x0", "= $30", "ball 0: the chip's step; pixels..."),
            L("f0", "= $31", "...and 1/256 of a pixel"),
            L("x1", "= $32", "ball 1: a pixel a tick"),
            L("x2", "= $33", "ball 2: a pixel a frame"),
            L("ticks", "= $34"),
            L("frames", "= $35", "two bytes"),
            L("chip", "= $37"),
            L("stepf", "= $38", "the chip's step: fraction..."),
            L("stepi", "= $39", "...and pixels")]
    out += setup()
    out += [L("", "jsr detect", "A: the chip, 0-4"),
            L("", "sta chip"),
            L("", f"cmp #{UNKNOWN}", "one of the four?"),
            L("", "bcc known"),
            L("", "lda #2", "no: a red border, and the report"),
            L("", "sta BORDER"),
            L("", "jmp report"),
            L("known", "tax", "the chip's own numbers, from the tables"),
            L("", "lda tstepf,x"), L("", "sta stepf"),
            L("", "lda tstepi,x"), L("", "sta stepi"),
            L("", "lda tlatlo,x", "CIA 2's timer A: a tick every 1/50 s"),
            L("", "sta $dd04"),
            L("", "lda tlathi,x"), L("", "sta $dd05"),
            L("", f"lda #{BALL_X}", "the balls at the left edge"),
            L("", "sta x0"), L("", "sta x1"), L("", "sta x2"),
            L("", "lda #0"), L("", "sta f0"), L("", "sta ticks"),
            L("", "sta frames"), L("", "sta frames+1"),
            L("", "ldx #62", "the ball's shape, to $0340"),
            L("-", "lda ball,x"), L("", "sta $0340,x"), L("", "dex"), L("", "bpl -"),
            L("", "ldx #2", "three sprites, block 13, black")]
    out += [L("-", f"lda #{BALL_BLOCK}"), L("", "sta SCREEN+$3f8,x"),
            L("", f"lda #{INK}"), L("", "sta SP0COL,x"),
            L("", "dex"), L("", "bpl -")]
    for n, r in enumerate(BALL_ROWS):
        out += [L("", f"lda #{50 + 8 * r - 2}", f"ball {n} on text row {r}"),
                L("", f"sta SP0Y+{2 * n}")]
    out += [L("", "lda #%00000111"), L("", "sta SPENA"),
            L("", "lda #%00010001", "the timer: load, go, again and again"),
            L("", "sta $dd0e"),
            L("", "lda $dd0d", "no tick waiting")]
    out += say("tone", BALL_ROWS[2], 28) + say("tstep", BALL_ROWS[0], 28) + \
        say("ttick", BALL_ROWS[1], 28)
    out += ["; ---- once a frame, in line 251",
            L("frame", "lda #250"),
            L("-", "cmp RASTER", "line 250..."),
            L("", "bne -"),
            L("", "lda #251"),
            L("-", "cmp RASTER", "...then 251: once a frame"),
            L("", "bne -"),
            L("", "inc frames"),
            L("", "bne +"),
            L("", "inc frames+1"),
            L("+", "inc x2", "ball 2: a pixel a frame"),
            L("", "clc", "ball 0: the chip's step"),
            L("", "lda f0"), L("", "adc stepf"), L("", "sta f0"),
            L("", "lda x0"), L("", "adc stepi"), L("", "sta x0"),
            L("", "lda $dd0d", "a tick since the last frame?"),
            L("", "and #1", "(never two: a frame is shorter)"),
            L("", "beq +"),
            L("", "inc ticks"),
            L("", "inc x1", "ball 1: a pixel a tick"),
            L("+", "lda x0", "to the chip"),
            L("", "sta SP0X"),
            L("", "lda x1"), L("", "sta SP0X+2"),
            L("", "lda x2"), L("", "sta SP0X+4"),
            L("", "lda ticks"),
            L("", "cmp #TICKS", "three seconds?"),
            L("", "bne frame")]
    out += ["; ---- the report"]
    out += [L("report", "lda #0", "the timer stopped"), L("", "sta $dd0e")]
    out += say("ttitle", 1, 0)
    out += say("tchip", 3, 0) + [L("", "lda chip")] + say_chip(3, 16)
    out += say("tticks", 5, 0) + number("ticks", 5, 25)
    out += say("tframes", 6, 0) + number("frames", 6, 25, wide=True)
    out += say("tx0", 8, 0) + number("x0", 8, 25)
    out += say("tx1", 9, 0) + number("x1", 9, 25)
    out += say("tx2", 10, 0) + number("x2", 10, 25)
    out += key_row()
    out += hold()
    out += ["", "; ---- the tables: one entry a chip, in detect.inc's order"]
    out += [G8.asm_line("tstepf", "!byte " + ", ".join(f"${step(s) & 255:02x}" for s in CHIPS),
                        f"{SPEED} pixels a second: 256 x {SPEED} / frames a second")]
    out += [G8.asm_line("tstepi", "!byte " + ", ".join(str(step(s) >> 8) for s in CHIPS))]
    out += [G8.asm_line("tlatlo", "!byte " + ", ".join(f"<{latch(s)}" for s in CHIPS),
                        f"cycles a second / {TICK_HZ}, less 1")]
    out += [G8.asm_line("tlathi", "!byte " + ", ".join(f">{latch(s)}" for s in CHIPS))]
    out += ["; ---- the texts"]
    out += text("ttitle", "three seconds on")
    out += text("tchip", "the chip")
    out += text("tticks", "ticks, 50 a second")
    out += text("tframes", "frames")
    out += text("tx0", "x, the chip's step")
    out += text("tx1", "x, a pixel a tick")
    out += text("tx2", "x, a pixel a frame")
    out += text("tstep", "step")
    out += text("ttick", "tick")
    out += text("tone", "frame")
    out += key_text()
    out += names_table()
    b = ball_bytes()
    out += ["ball"] + ["        !byte " + ", ".join(f"${v:02x}" for v in b[i:i + 12])
                       for i in range(0, 63, 12)]
    out += routines()
    out += ["", '!source "detect.inc"            ; the routine to keep: code']
    return out


# --------------------------------------------------------------------------- fetch.asm

FETCH = {"pal": "fetch", "ntsc": "fetch65", "ntscold": "fetch64", "paln": "fetchdrean"}
STABLE = {"pal": "stable.inc", "ntsc": "stable65.inc", "ntscold": "stable64.inc",
          "paln": "stabledrean.inc"}


def stable_inc(std):
    """chapter 22's stable.inc for a chip; for the 6572 made here, the same way"""
    if std != "paln":
        return open(os.path.join(ROOT, "ch22", STABLE[std])).read()
    saved = G22.STD["ntsc"], G22.CHIP["ntsc"]
    G22.STD["ntsc"], G22.CHIP["ntsc"] = STD["paln"], CHIP["paln"]
    try:
        _name, text_ = G22.include("ntsc")
    finally:
        G22.STD["ntsc"], G22.CHIP["ntsc"] = saved
    return text_.replace("stable65.inc", STABLE["paln"])


def fetch_y(n):
    return FETCH_FIRST + FETCH_STEP * n


def asked(n, k):
    """the cycle (from 1, counted on past the line's end) of read k of sprite n"""
    return 2 * n + SWEEP_FROM + k


PROBES = {}     # std: [(sprite, k, t0, patterns, wanted time)]


def place_read(k, ins, t_want, comment=""):
    """pad, then a read instruction of four cycles whose read lands at t_want"""
    n = t_want - 3 - k.m.t
    assert n == 0 or n >= 2, n
    pats = G24.pad_patterns(n) + ["RRRD"]
    k.code += G24.pad(n)
    k.m.t += n + 4
    k.code.append(L("", ins, comment))
    return pats


def prog_fetch(std):
    name = FETCH[std]
    cyc, lines = CYC[std], LINES[std]
    out = head(name, f"when does each sprite take the bus on the {CHIP[std]}? A read of "
               "the timer, one cycle later each frame, round the sprite's accesses",
               std, [(STABLE[std], "chapter 22's routine: symbols and macros")])
    out += [L("vec", "= $32", "the next event's code"),
            L("done", "= $34", "1 when the reads are over"),
            L("za", "= $30", "the handler keeps A here..."),
            L("zx", "= $31", "...and X"),
            L("GOT", f"= ${GOT:04x}", f"the timer's values: {8 * SWEEP} bytes")]
    out += setup(screen_on=False)
    out += [L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
            L("", "sta $01"),
            L("", "lda #<nmi", "RESTORE: nothing"),
            L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb"),
            L("", "jsr stable_init", "timer A started, in step with the lines"),
            L("", "ldx #15", "sprite n at Y 40 + 24n: 21 lines each"),
            L("-", "lda places,x"), L("", "sta SP0X,x"), L("", "dex"), L("", "bpl -"),
            L("", "lda #0"), L("", "sta MSIGX"), L("", "sta done"),
            L("", "lda #$ff", "all eight on, and never off"),
            L("", "sta SPENA"),
            L("", "lda #<e0", "the first event"),
            L("", "sta vec"), L("", "lda #>e0"), L("", "sta vec+1")]
    out += G24.irq_on(fetch_y(0))
    out += [L("idle", "lda done", "the main program: wait..."),
            L("", "beq idle"),
            L("", "sei", "...then the report")]
    out += say("ttitle", 0, 0)
    out += [L("", "ldx #0", "X: the read, 0-71, sprite by sprite")]
    out += [L("row", "txa", "the row: 2 + 2n, for sprite n = X / 9"),
            L("", "ldy #0"),
            L("-", "cmp #9"), L("", "bcc +"), L("", "sbc #9"), L("", "iny"), L("", "bne -"),
            L("+", "sta $06", "the read within the sprite's nine"),
            L("", "sty $07", "the sprite"),
            L("", "tya"), L("", "asl"), L("", "adc #2"), L("", "sta $08", "its row"),
            L("", "lda $06", "the column: 9 + 3k"),
            L("", "sta $09"), L("", "asl"), L("", "adc $09"), L("", "adc #9"),
            L("", "sta $09"),
            L("", "lda $06", "first read of a sprite: its labels"),
            L("", "bne +"),
            L("", "stx $0a")]
    out += [L("", "lda #<tasked")] + G8.A(("", "sta $fb"), ("", "lda #>tasked"), ("", "sta $fc"),
                                           ("", "ldx $08"), ("", "ldy #0"), ("", "jsr print"))
    out += [L("", "lda #<tgot")] + G8.A(("", "sta $fb"), ("", "lda #>tgot"), ("", "sta $fc"),
                                         ("", "ldx $08"), ("", "inx"), ("", "ldy #0"),
                                         ("", "jsr print"))
    out += [L("", "ldx $08"), L("", "ldy #1"), L("", "jsr at"),
            L("", "lda $07", "the sprite's number"),
            L("", "ora #$30"), L("", "ldy #0"), L("", "sta ($fd),y"),
            L("", "ldx $0a"),
            L("+", "stx $0a", "X kept"),
            L("", "ldx $08", "asked: from the table"),
            L("", "ldy $09"), L("", "jsr at"),
            L("", "ldx $0a"),
            L("", "lda asked,x"), L("", "ldy #0"), L("", "jsr dec2"),
            L("", "ldx $08", "got: from the timer"),
            L("", "inx"), L("", "ldy $09"), L("", "jsr at"),
            L("", "ldx $0a"),
            L("", f"lda #{TA_AT} + CYC", "the cycle (from 1) of a read that saw this count"),
            L("", "sec"), L("", "sbc GOT,x"),
            L("", "cmp #CYC + 1"), L("", "bcc +"), L("", "sbc #CYC"),
            L("+", "ldy #0"), L("", "jsr dec2"),
            L("", "ldx $0a"), L("", "inx"),
            L("", f"cpx #{8 * SWEEP}"), L("", "beq +"), L("", "jmp row"), L("+", "")]
    out += [L("", "lda #<tkey")] + G8.A(("", "sta $fb"), ("", "lda #>tkey"), ("", "sta $fc"),
                                         ("", "ldx #24"), ("", "ldy #0"), ("", "jsr print"))
    out += [L("", "lda #0", "the sprites off..."), L("", "sta SPENA"),
            L("", f"lda #${ROWS25:02x}", "...and the screen on: the report shows"),
            L("", "sta CTRL1"),
            L("stop", "jmp stop")]
    # the events: frame k, sprite n; one block of code each
    k_events = []
    order = [(k, n) for k in range(SWEEP) for n in range(8)]
    fixed = G22.fixed_at(G22.SLIDE)                  # from 0: the instruction after +stable
    PROBES[std] = []
    blocks = []
    for i, (kk, n) in enumerate(order):
        e = fetch_y(n)
        t0 = e * cyc + fixed + 5                     # after JMP (vec): 5 cycles
        k = G24.Kernel(std, t0)
        want = e * cyc + asked(n, kk) - 1
        a = asked(n, kk)
        pats = place_read(k, "lda TA_LO", want,
                          f"sprite {n}: cycle {a} of line {e}"
                          + ("" if a <= cyc else f", or {a - cyc} of {e + 1}"))
        PROBES[std].append((n, kk, t0, pats, want))
        code = [f"; ---- event {i}: frame {kk} of the reads, sprite {n}, line {e}"]
        body = k.code
        body[0] = f"e{i:<7}" + body[0][8:]
        code += body
        code += [L("", f"sta GOT+{SWEEP * n + kk}", "kept for the report: sprite by sprite")]
        if i + 1 < len(order):
            nxt = order[i + 1]
            code += [L("", f"lda #<e{i + 1}", "the next event..."), L("", "sta vec"),
                     L("", f"lda #>e{i + 1}"), L("", "sta vec+1"),
                     L("", f"lda #{fetch_y(nxt[1])}", f"...in line {fetch_y(nxt[1])}"),
                     L("", "sta RASTER")]
        else:
            code += [L("", "lda #0", "the last: no more interrupts"), L("", "sta IMR"),
                     L("", "inc done", "and the report")]
        code += [L("", "jmp tail")]
        blocks += code
        k_events.append(k)
    out += ["", "; ---- the handler: the same cycle every time, then the event's own code",
            L("irq", "+stable za, zx", f"the next instruction in cycle {fixed + 1}"),
            L("", "jmp (vec)", "5 cycles")]
    out += blocks
    out += [L("tail", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldx zx"), L("", "lda za"), L("", "rti"),
            L("nmi", "rti", "RESTORE: back at once")]
    out += ["", "; ---- dec2: A (0-99) as two digits at ($fd/$fe) + Y, a space in front of one",
            L("dec2", "ldx #$2f", "the tens, as a screen code: '0' - 1..."),
            L("", "sec"),
            L("-", "inx", "...counted up"),
            L("", "sbc #10"), L("", "bcs -"),
            L("", "adc #$3a", "the units: back by 10, as a screen code"),
            L("", "cpx #$30"), L("", "bne +"),
            L("", "ldx #$20", "no tens: a space"),
            L("+", "pha"), L("", "txa"), L("", "sta ($fd),y"), L("", "iny"),
            L("", "pla"), L("", "sta ($fd),y"), L("", "rts")]
    out += ["; ---- the cycles asked, read by read (from 1, within the line)"]
    vals = [(asked(n, kk) - 1) % cyc + 1 for n in range(8) for kk in range(SWEEP)]
    out += [G8.asm_line("asked" if j == 0 else "", "!byte " + ", ".join(str(v) for v in
                                                                       vals[j:j + SWEEP]))
            for j in range(0, len(vals), SWEEP)]
    out += ["places  !byte " + ", ".join(f"{120 + 12 * n}, {fetch_y(n)}" for n in range(4)),
            "        !byte " + ", ".join(f"{120 + 12 * n}, {fetch_y(n)}" for n in range(4, 8))
            + "   ; X and Y"]
    out += text("ttitle", f"reads round the sprites, {CHIP[std].lower()}")
    out += text("tasked", "s  asked")
    out += text("tgot", "   got")
    out += text("tkey", KEY_DIGITS.lower())
    out += routines()
    out += ["", "+stable_code"]
    return out, k_events


# --------------------------------------------------------------------------- greydot.asm

KERNELS = {}


def prog_greydot():
    std = "pal"
    out = head("greydot", "black and white lines, written in a different cycle in "
               "each band: where an 8565's grey dots fall", std)
    out += setup(screen_on=False)
    out += [L("", f"lda #{DOT_BACK}", "blue above and below the bands"),
            L("", "sta BORDER"),
            L("frame", "jsr sync", f"line {G23.TOPLINE}, cycle {G23.SYNC_RETURNS}")]
    t0 = G23.TOPLINE * CYC[std] + G23.SYNC_RETURNS - 1
    k = G24.Kernel(std, t0)
    k.emit("ldx #0", "X: black")
    k.emit("ldy #1", "Y: white")
    k.emit(f"lda #{DOT_BACK}", "A: blue")
    for b, c in enumerate(DOT_CYCLES):
        k.code.append(f"; band {b}: the colour written in cycle {c}")
        for j in range(DOT_LINES):
            ln = DOT_FIRST + b * DOT_LINES + j
            reg = "stx" if j % 2 == 0 else "sty"
            k.at(f"{reg} BORDER", ln, c, f"line {ln}, cycle {c}",
                 what=DOT_COLOURS[j % 2])
    last = DOT_FIRST + len(DOT_CYCLES) * DOT_LINES
    k.at("sta BORDER", last, 10, "blue again, in cycle 10", what=DOT_BACK)
    out += k.code
    out += [L("", "jmp frame", "sync waits from line 248")]
    out += [G23.sync_piece(STD[std])]
    out += [L("SYNCLINE", f"= {G23.SYNCLINE}"), L("TOPLINE", f"= {G23.TOPLINE}")]
    KERNELS["greydot"] = k
    return out


# --------------------------------------------------------------------------- the sides

def sync_for(std):
    """chapter 23's sync, counted for a chip, its labels its own"""
    code = G23.sync_piece(STD[std])
    sfx = SUFFIX[std]
    for lab in ("sync", "fine", "found", "wait"):
        new = f"{lab}{sfx}"
        code = re.sub(rf"(?m)^{lab} +", f"{new:<8}" if len(new) < 8 else new + " ", code)
        code = re.sub(rf"(?m)^(\s+(?:bne|beq|jmp|jsr) ){lab}( *);",
                      lambda m_: f"{m_.group(1)}{new}"
                      f"{' ' * max(1, len(m_.group(2)) - len(sfx))};", code)
        code = re.sub(rf"(?m)^(\s+(?:bne|beq|jmp|jsr) ){lab}$", rf"\g<1>{new}", code)
    code = code.replace("; sync: the stable wait", f"; sync{sfx}: the stable wait")
    return code


def skip(k, t, margin=12):
    """a delay loop on X that brings the kernel to `margin` cycles before t"""
    n = t - k.m.t - margin
    if (n - (5 * ((n - 1) // 5) + 1)) % 2:
        n -= 1                          # an even rest: no JMP in the delay
    if n >= 13:
        k.code += G23.delay(n, "x", f"{n} cycles")
        k.m.t += n


def side_kernel(std):
    """jsr sync, DEN off, DEN on in line 50, then a loop of one line a turn
    that opens the side border on lines SIDE_FIRST to SIDE_LAST"""
    cyc = CYC[std]
    sfx = SUFFIX[std]
    t0 = G23.TOPLINE * cyc + G23.SYNC_RETURNS - 1
    k = G24.Kernel(std, t0)
    k.emit(f"lda #${ROWS25_OFF:02x}", "DEN off before line 48: no bad lines")
    k.emit("sta CTRL1", what="ctrl1")
    k.emit(f"lda #${ROWS25:02x}", "DEN on...")
    skip(k, DEN_ON_LINE * cyc + 30 - 1)
    k.at("sta CTRL1", DEN_ON_LINE, 30, f"...in line {DEN_ON_LINE}: line 51 opens the window",
         what="ctrl1")
    n = SIDE_LAST - SIDE_FIRST + 1
    k.emit(f"ldy #{n}", f"{n} lines")
    skip(k, SIDE_FIRST * cyc + SIDE_CYCLE - 1)
    k.at("dec CTRL2", SIDE_FIRST, SIDE_CYCLE, f"38 columns in cycle {SIDE_CYCLE}...",
         what="csel0")
    k.code[-1] = L(f"loop{sfx}", "dec CTRL2", f"38 columns in cycle {SIDE_CYCLE}...")
    k.emit("inc CTRL2", "...and 40 again", what="csel1")
    rest = cyc - 6 - 6 - 2 - 3
    k.code += G24.pad(rest, f"{rest} cycles: {cyc} a turn, one line")
    k.code += [L("", "dey"), L("", f"bne loop{sfx}"),
               f"!if >loop{sfx} != >* {{ !error \"the loop crosses a page\" }}",
               L("", f"jmp go{sfx}", "sync waits from line 248")]
    code = [L(f"go{sfx}", f"jsr sync{sfx}",
              f"line {G23.TOPLINE}, cycle {G23.SYNC_RETURNS}")] + k.code
    return code, k


def prog_side(name, which):
    if name == "sidepal":
        out = head(name, "the side border open on lines 51-246, with a loop counted for "
                   "the 6569: one line, 63 cycles, a turn", "pal")
    else:
        out = head(name, "the side border open on lines 51-246 on any of four chips: "
                   "detect.inc, then the chip's own kernel")
    out += setup()
    out += [L("", "lda #0", "the ghost byte: the open border shows white"),
            L("", "sta $3fff")]
    if name == "sidepal":
        out += [L("", "jmp gopal", "the 6569's kernel, whatever the chip")]
    else:
        out += [L("", "jsr detect", "A: the chip, 0-4"),
                L("", f"cmp #{UNKNOWN}", "one of the four?"),
                L("", "bcc +"),
                L("", "lda #2", "no: a red border, and nothing more"),
                L("", "sta BORDER"),
                L("hold", "jmp hold"),
                L("+", "asl", "two bytes an address"),
                L("", "tax"),
                L("", "lda kernels,x", "the chip's kernel..."),
                L("", "sta $fb"),
                L("", "lda kernels+1,x"),
                L("", "sta $fc"),
                L("", "jmp ($00fb)", "...and never back"),
                G8.asm_line("kernels", "!word " + ", ".join(f"go{SUFFIX[s]}" for s in CHIPS),
                            "6569, 6567R8, 6567R56A, 6572")]
    for std in which:
        code, k = side_kernel(std)
        KERNELS[(name, std)] = k
        out += ["", f"; ---- the {CHIP[std]}: {CYC[std]} cycles a line, {LINES[std]} lines",
                "!align 255, 0"]
        out += code
        out += [sync_for(std)]
    out += [L("SYNCLINE", f"= {G23.SYNCLINE}"), L("TOPLINE", f"= {G23.TOPLINE}")]
    if name != "sidepal":
        out += ["", '!source "detect.inc"            ; the routine to keep: code']
    return out


# --------------------------------------------------------------------------- all

PROGRAMS = ["detect", "speed", "fetch", "fetch65", "fetch64", "fetchdrean", "greydot",
            "sidepal", "anyside"]
FETCH_OF = {v: k for k, v in FETCH.items()}


def source(name):
    G23._n[0] = 0
    if name == "detect":
        out = prog_detect()
    elif name == "speed":
        out = prog_speed()
    elif name in FETCH_OF:
        out, _k = prog_fetch(FETCH_OF[name])
    elif name == "greydot":
        out = prog_greydot()
    elif name == "sidepal":
        out = prog_side(name, ["pal"])
    elif name == "anyside":
        out = prog_side(name, CHIPS)
    return "\n".join(out) + "\n"


def sources():
    out = {f"{n}.asm": source(n) for n in PROGRAMS}
    out["detect.inc"] = detect_inc()
    for std in CHIPS:
        out[STABLE[std]] = stable_inc(std)
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for f, text_ in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text_)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
