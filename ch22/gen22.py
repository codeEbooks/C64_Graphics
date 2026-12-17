#!/usr/bin/env python3
"""gen22.py -- the sources of chapter 22, "A stable raster: jitter, the
double interrupt, and the timer".

    python3 gen22.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. Every program draws the same
picture: a raster interrupt every eight lines, and in each a dash, the
background black for six cycles, 48 pixels. The screen is on and empty, so
the window is white, and the dashes are on free lines (chapter 21): no bad
line, no sprite, unless the program says otherwise. Where the dashes land is
the measurement: one column if the handler is stable, a ragged one if not.

    ragged.asm    one interrupt, the dash at once: the jitter
    double.asm    the double interrupt: a second interrupt caught in NOPs
    stable.asm    the same, with the last cycle corrected: one column
    timer.asm     the timer method: CIA 1's timer A, one line long, read in
                  the handler, and a slide of LDA #$A9 that takes it back
    badline.asm   stable.asm with every event's next line a bad line
                  (Where it breaks)
    counted.asm   badline.asm with a wait that counts the bad line's cycles
    sprites.asm, tsprites.asm
                  stable.asm and timer.asm with eight sprites over some events
    stable65, timer65, stable64, timer64
                  stable.asm and timer.asm counted for the 6567R8 (65 cycles a
                  line) and the 6567R56A (64)

All of them run the same main program, a loop of 23 cycles whose longest
instruction takes seven; 23 shares no factor with any frame, so the main
program meets each interrupt at a new place.
"""
import os
import re
import shutil
import textwrap
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch23"))
import gen23 as G23             # noqa: E402

delay = G23.delay               # one counter of labels for all the delays

STD = {"pal": G23.Std("PAL", 63, 312), "ntsc": G23.Std("NTSC", 65, 263),
       "ntscold": G23.Std("NTSC", 64, 262)}
CHIP = {"pal": "6569", "ntsc": "6567R8", "ntscold": "6567R56A"}

STEP = 8                        # an event every eight lines
FIRST, LAST = 56, 240           # free lines: low three bits 0, YSCROLL 3 (chapter 21);
                                # LAST + STEP must stay below 256: the tail adds in 8 bits
BAD_FIRST, BAD_LAST = 50, 242   # badline.asm: 2 mod 8, so that the next line is a bad line
BAD_STOLEN = 40 + 3              # a bad line takes cycles 12-54 from the processor (chapter 21)
DASH = 40                       # the dash's first cycle, in the window (17-56)
DASH_CYCLES = 6                 # STX, LDA #, STA: the store of black to the store of white
BORDER_COLOUR = 15              # light grey: the window shows in the photographs
SPRITE_Y = 100                  # sprites.asm: eight sprites, lines 100-120
SPRITE_X = 24                   # at the window's left edge, away from the dashes
MAIN_CYCLES = 5 + 3 + 7 + 5 + 3
SLIDE = 8                       # LDA #$A9 bytes in the slide: corrects 0-9 cycles
SLIDE_SPRITES = 16              # tsprites.asm: 0-17
IRQ_CYCLES = 7                  # the processor's own interrupt sequence
# the 6510 sees an interrupt in an instruction's last-but-one cycle; the
# raster interrupt comes in cycle 1 of its line, and $D012 changes in cycle 1
# (chapter 19, chapter 23). A read of the CIA's timer TIMER_START cycles after
# the store that starts it gives CYC - 1, and one less every cycle after that,
# CYC - 1 again after 0: measured, meas22.py pins it
TIMER_START = 3
SYNC_RETURNS = G23.SYNC_RETURNS  # chapter 23's sync: the next instruction, cycle 19
TOPLINE = G23.TOPLINE

for _s in STD.values():
    assert G23.gcd(MAIN_CYCLES, _s.cyc * _s.lines) == 1 if hasattr(G23, "gcd") else True


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def events(name):
    if name in ("badline", "counted"):
        return list(range(BAD_FIRST, BAD_LAST + 1, STEP))
    return list(range(FIRST, LAST + 1, STEP))


def head(name, what, std, keep=False):
    s = STD[std]
    out = textwrap.wrap(f"{name}.asm -- chapter 22: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += [
           f"; Counted for the {CHIP[std]}: {s.cyc} cycles a line, {s.lines} lines a frame.",
           "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    if keep:
        out += ['!source "stable.inc"             ; the routine to keep: symbols and macros']
    out += [L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            "; ---- zero page: the chapter's own, from $30",
            L("za", "= $30", "the handler keeps A here..."),
            L("zx", "= $31", "...and X"),
            L("next", "= $32", "the line of the next event"),
            L("count", "= $33", "the main program's counter"),
            L("ptr", "= $fb", "the main program reads through it: $c000")]
    if not keep:
        out += [L("TA_LO", "= $dc04", "CIA 1, timer A"),
                L("TA_HI", "= $dc05"),
                L("TA_CTRL", "= $dc0e"),
                L("CYC", f"= {s.cyc}", "cycles in a line")]
    out += [L("STEP", f"= {STEP}", "an event every STEP lines"),
            L("FIRST", f"= {events(name)[0]}", "the first event's line..."),
            L("LAST", f"= {events(name)[-1]}", "...and the last")]
    if not keep:
        out += [L("TOPLINE", f"= {TOPLINE}", "sync returns in this line..."),
                L("SYNCLINE", f"= {G23.SYNCLINE}", "...after waiting from this one")]
    return out


def setup(name, sprites, timer, std, keep=False):
    out = [L("start", "sei", "no interrupts from the processor's side..."),
           L("", "lda #$7f", "...nor from the CIAs"),
           L("", "sta CIA1ICR"), L("", "sta $dd0d"),
           L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
           L("", "lda #0", "no sprites, for now"), L("", "sta SPENA"),
           L("", "lda #BORDER_COLOUR", "a light grey border round..."),
           L("", "sta BORDER"),
           L("", "lda #1", "...a white background"),
           L("", "sta BACKGROUND"),
           L("", "lda #$20", "an empty screen: spaces"),
           L("", "ldx #0"),
           L("-", "sta SCREEN,x"), L("", "sta SCREEN+$100,x"),
           L("", "sta SCREEN+$200,x"), L("", "sta SCREEN+$2e8,x"),
           L("", "inx"), L("", "bne -"),
           L("", "lda #$1b", "screen on, YSCROLL 3: bad lines 51 ... 243"),
           L("", "sta CTRL1"),
           L("", "lda #$15", "the screen at $0400, the ROM's set"),
           L("", "sta MEMPTR"),
           L("", "lda #<$c000", "the main program's pointer"),
           L("", "sta ptr"), L("", "lda #>$c000"), L("", "sta ptr+1"),
           L("", "ldy #0", "and its Y: 0 for good")]
    if sprites:
        out += [L("", "ldx #14", "eight sprites, one on top of the other"),
                L("-", f"lda #{SPRITE_Y}"), L("", "sta SP0Y,x"),
                L("", f"lda #{SPRITE_X}"), L("", "sta SP0X,x"),
                L("", "dex"), L("", "dex"), L("", "bpl -"),
                L("", "ldx #7", "all of them from block 13, $0340..."),
                L("-", "lda #13"), L("", "sta SCREEN+$3f8,x"),
                L("", "lda #12", "...in grey"), L("", "sta SP0COL,x"),
                L("", "dex"), L("", "bpl -"),
                L("", "lda #$ff", "and block 13 solid"),
                L("", "ldx #62"),
                L("-", "sta $0340,x"), L("", "dex"), L("", "bpl -")]
    out += [L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
            L("", "sta $01"),
            L("", "lda #<irq", "the processor jumps through $FFFE"),
            L("", "sta $fffe"), L("", "lda #>irq"), L("", "sta $ffff"),
            L("", "lda #<nmi", "and through $FFFA for RESTORE: nothing"),
            L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb")]
    if keep:
        out += [L("", "jsr stable_init", "timer A started, in step with the lines")]
    elif timer:
        out += timer_start(std)
    if sprites:
        out += [L("", "lda #$ff", "the sprites on: after sync, which wants none"),
                L("", "sta SPENA")]
    out += [L("", "lda #FIRST", "the first event: the low eight bits..."),
            L("", "sta next"), L("", "sta RASTER"),
            L("", "lda CTRL1"), L("", "and #$7f", "...and the ninth, bit 7 of $D011"),
            L("", "sta CTRL1"),
            L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting: a 1 written clears it"),
            L("", "cli", "the processor listens")]
    out += main_program()
    return out


def main_program():
    return [L("hold", "inc count", "the main program: 5 cycles..."),
            L("", "ldx count", "3"),
            L("", "inc $c000,x", "7"),
            L("", "lda (ptr),y", "5"),
            L("", "jmp hold", f"3: {MAIN_CYCLES} cycles a turn")]


# --------------------------------------------------------------------------- the timer

def timer_start(std):
    """sync, then start timer A at the cycle that puts its count where the
    handler wants it: the reading of the earliest handler gives CYC - 1"""
    s = STD[std]
    # sync returns: next instruction in cycle SYNC_RETURNS of TOPLINE (offset - 1).
    # lda #, sta TA_LO, lda #, sta TA_HI, lda # = 14 cycles, then the delay,
    # then STA TA_CTRL writes in its 4th cycle
    store = SYNC_RETURNS - 1 + 2 + 4 + 2 + 4 + 2
    # the handler's earliest start, offset 9 of the event's line; it reads the
    # timer READ cycles later. That reading must be CYC - 1: the count started
    # (READ + 9) cycles before, modulo CYC
    want = (9 + TIMER_READ - TIMER_START) % s.cyc
    d = (want - (store + 3)) % s.cyc
    if d == 1:
        d += s.cyc
    out = [L("", "jsr sync", f"line TOPLINE, cycle {SYNC_RETURNS}: the same every time"),
           L("", f"lda #CYC-1", "timer A counts CYC - 1 ... 0: one line"),
           L("", "sta TA_LO"), L("", "lda #0"), L("", "sta TA_HI"),
           L("", "lda #%00010001", "load the latch, start, continuous, count cycles")]
    out += delay(d, "x", f"{d} cycles: the count in step with the line")
    out += [L("", "sta TA_CTRL", "the timer starts: never stopped again")]
    return out


TIMER_READ = 3 + 3 + 2 + 2 + 3   # handler start to the SBC's read of the timer
FIRST_AT = 9                     # the earliest handler's first cycle, from 0 (ragged.asm)


def fixed_at(m=SLIDE):
    """the cycle, from 0, in which the instruction after the slide starts:
    the earliest handler, through the whole slide"""
    return FIRST_AT + 3 + 3 + 2 + 2 + 4 + 4 + 3 + m + 3


def slide_code(m=SLIDE):
    return ([L("", "lda #CYC-1", "the timer's count for the earliest handler..."),
             L("", "sec"),
             L("", "sbc TA_LO", f"...less the count now: the cycles late, 0-{m + 1}"),
             L("", "sta slide+1", "the branch's offset"),
             L("slide", "bpl slide+2", "3 cycles, into the slide...")] +
            [L("", "!byte " + ", ".join(["$a9"] * min(8, m - i)), "LDA #$A9..." if i == 0 else "")
             for i in range(0, m, 8)] +
            [L("", "!byte $a5, $ea", f"LDA $EA, or NOP: {m + 3} to 2 cycles"),
             L("fixed", "", "the same cycle, every time")],
            ["!if >slide != >fixed { !error \"the slide crosses a page\" }"])


# --------------------------------------------------------------------------- handlers

def dash():
    return [L("", "ldx #0", "black..."),
            L("dash", "stx BACKGROUND", "...from here..."),
            L("", "lda #1"),
            L("", "sta BACKGROUND", f"...to here: {DASH_CYCLES} cycles, {8 * DASH_CYCLES} pixels")]


def tail(vector_back=False):
    out = []
    if vector_back:
        out += [L("", "lda #<irq", "the next event starts at irq again"),
                L("", "sta $fffe")]
    out += [L("", "lda #1", "acknowledged"),
            L("", "sta IRR"),
            L("", "lda next", "the next event, STEP lines on"),
            L("", "clc"), L("", "adc #STEP"),
            L("", "cmp #LAST+1", "past the last..."),
            L("", "bcc +"),
            L("", "lda #FIRST", "...back to the first"),
            L("+", "sta next"), L("", "sta RASTER"),
            L("", "ldx zx"),
            L("out", "lda za"),
            L("back", "rti"),
            L("nmi", "rti", "RESTORE: back at once")]
    return out


def handler_ragged():
    return ([L("irq", "sta za", "3: the handler keeps A..."),
             L("", "stx zx", "3: ...and X")] + dash() + tail(), [])


def handler_double(fix, std, counted=False):
    s = STD[std]
    # irq starts at the earliest in cycle 10 of line E (counted from 1), the
    # latest in 16; 31 cycles take it to the end of CLI. The NOPs must still be
    # running when the second interrupt comes, at the start of line E+1
    nops = (s.cyc - 9 - 31) // 2 + 3
    # irq2 starts in cycle 10 or 11 of line E+1. Late case: TXS, the wait, LDA
    # RASTER (reads in its 4th cycle), CMP RASTER (the same): the CMP's read must
    # fall in the first cycle of line E+2
    wait = s.cyc - 10 - 2 - 7
    lines = 2
    if counted:
        # line E+1 is a bad line: it takes BAD_STOLEN cycles from the wait. Too
        # many to take away from it: the CMP looks at the start of E+3 instead
        wait += s.cyc - BAD_STOLEN
        lines = 3
    # after BEQ the late case is in cycle 4 of the line; the dash's store in DASH
    after = DASH - 4 - 2 - 3
    out = [L("irq", "sta za", "3: the handler keeps A..."),
           L("", "stx zx", "3: ...and X"),
           L("", "lda #<irq2", "2: the second interrupt goes to irq2"),
           L("", "sta $fffe", "4"),
           L("", "ldx next", "3: on the next line"),
           L("", "inx", "2"),
           L("", "stx RASTER", "4"),
           L("", "lda #1", "2: this one acknowledged"),
           L("", "sta IRR", "4"),
           L("", "tsx", "2: the stack as it is now"),
           L("", "cli", "2: the processor listens again...")]
    out += [L("", "nop", "...and the interrupt comes in here: a NOP")] + \
        [L("", "nop")] * (nops - 1)
    out += [L("irq2", "txs", "the second interrupt's three bytes forgotten")]
    if fix:
        what = (f"{wait} cycles of ours and {BAD_STOLEN} of the bad line" if counted
                else f"{wait} cycles, to the end of line + 1")
        out += delay(wait, "x", what)
        out += [L("", "lda RASTER", "still the same line..."),
                L("", "cmp RASTER", "...four cycles later?"),
                L("", "beq +", "yes: one cycle early, and the branch takes 3"),
                L("+", "", "here in the same cycle every time")]
        out += delay(after, "x", f"to cycle {DASH} of line + {lines}")
    out += dash() + tail(vector_back=True)
    checks = ["!if >irq != >irq2 { !error \"irq and irq2 must share $FFFF\" }"]
    return out, checks


def handler_timer(std, m=SLIDE):
    s = STD[std]
    code, checks = slide_code(m)
    # at `fixed`: offset 9 + TIMER_READ + 4 + 3 + (m + 3) of the event's line;
    # the dash's store in cycle DASH of the next line
    at = fixed_at(m)
    wait = (s.cyc + DASH - 1) - at - 2 - 3
    out = [L("irq", "sta za", "3: the handler keeps A..."),
           L("", "stx zx", "3: ...and X")] + code
    out += delay(wait, "x", f"to cycle {DASH} of the next line")
    out += dash() + tail()
    return out, checks


# --------------------------------------------------------------------------- programs

PROGRAMS = {
    # name: (what, method, standard, sprites, slide)
    "ragged": ("one raster interrupt every eight lines, and a dash at once", "ragged",
               "pal", False, 0),
    "double": ("the double interrupt: a second one, caught in NOPs", "double", "pal", False, 0),
    "stable": ("the double interrupt, and its last cycle corrected", "stable", "pal", False, 0),
    "timer": ("the timer method: timer A, one line long, and a slide", "timer", "pal", False,
              SLIDE),
    "badline": ("stable.asm, each event's next line a bad line", "stable",
                "pal", False, 0),
    "counted": ("badline.asm, with a wait that counts the bad line", "counted",
                "pal", False, 0),
    "sprites": ("stable.asm with eight sprites over lines 101-121", "stable", "pal", True, 0),
    "tsprites": ("timer.asm with eight sprites over lines 101-121, and a longer slide",
                 "timer", "pal", True, SLIDE_SPRITES),
    "stable65": ("stable.asm for the 6567R8", "stable", "ntsc", False, 0),
    "timer65": ("timer.asm for the 6567R8", "timer", "ntsc", False, SLIDE),
    "stable64": ("stable.asm for the 6567R56A", "stable", "ntscold", False, 0),
    "timer64": ("timer.asm for the 6567R56A", "timer", "ntscold", False, SLIDE),
    "keep": ("timer.asm again, written with the routine to keep, stable.inc", "keep",
             "pal", False, SLIDE),
}


def source(name):
    what, method, std, sprites, m = PROGRAMS[name]
    G23._n[0] = 0                   # every program numbers its delays from d1
    timer = method in ("timer", "keep")
    out = head(name, what, std, keep=method == "keep")
    out += setup(name, sprites, timer, std, keep=method == "keep")
    if method == "ragged":
        h, checks = handler_ragged()
    elif method in ("double", "stable", "counted"):
        h, checks = handler_double(method != "double", std, counted=method == "counted")
    elif method == "timer":
        h, checks = handler_timer(std, m)
    else:
        h, checks = handler_keep(std)
    out += ["", "!align 255, 0, $ea               ; the handlers in one page",
            "; ---- the handler"] + h + checks
    if method == "timer":
        out += ["", G23.sync_piece(STD[std])]
    if method == "keep":
        out += ["", "+stable_code                    ; stable_init and sync, from stable.inc"]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- the routine to keep

def include(std="pal"):
    """stable.inc: the timer method as a macro for the handler's first
    instructions, and stable_init, which starts the timer after sync"""
    s = STD[std]
    G23._n[0] = 0
    init = timer_start(std)
    sync = G23.sync_piece(s)
    body = "\n".join(init)
    code = body + "\n        rts\n\n" + sync
    code = re.sub(r"(?m)^d(\d+) ", r"sd\1", code)        # its own labels: sd1, sd2...
    code = re.sub(r"\bbne d(\d+)\b", r"bne sd\1", code)
    name = {"pal": "stable.inc", "ntsc": "stable65.inc", "ntscold": "stable64.inc"}[std]
    return name, f"""\
; {name} -- chapter 22: the stable raster, the timer method, kept for the
; chapters after it. Counted for the {CHIP[std]}:
; {s.cyc} cycles a line, {s.lines} lines a frame.
;
;   !source "{name}"    near the top: it holds only symbols and macros
;   jsr stable_init     once, with the interrupts off, no sprites and no bad
;                       line in lines SYNCLINE to the end of the frame and 0 to
;                       TOPLINE (sync's rules): starts CIA 1's timer A, one line
;                       long, in step with the lines. Never stop it again.
;   +stable za, zx      the first thing a raster handler does. It keeps A in za
;                       and X in zx (two zero-page bytes), and the instruction
;                       after it starts in cycle STABLE_CYCLE of the handler's
;                       line, every time, as long as the handler began no more
;                       than STABLE_SLIDE + 1 cycles after the earliest
;   +stable_code        once, anywhere after start: stable_init and sync
;   STABLE_SLIDE        {SLIDE} unless set before the !source: one cycle more of
;                       lateness for every byte more, and one cycle later
TA_LO   = $dc04                 ; CIA 1, timer A
TA_HI   = $dc05
TA_CTRL = $dc0e
CYC     = {s.cyc}                    ; cycles in a line
TOPLINE = {TOPLINE}                    ; sync returns in this line...
SYNCLINE = {G23.SYNCLINE}                  ; ...after waiting from this one
!ifndef STABLE_SLIDE {{ STABLE_SLIDE = {SLIDE} }}
STABLE_CYCLE = {FIRST_AT + 3 + 3 + 2 + 2 + 4 + 4 + 3 + 3 + 1} + STABLE_SLIDE   ; from 1, as chapter 21 counts

!macro stable .za, .zx {{
        sta .za                 ; 3: A kept...
        stx .zx                 ; 3: ...and X
        lda #CYC-1              ; the timer's count for the earliest handler...
        sec
        sbc TA_LO               ; ...less the count now: the cycles late
        sta .slide+1            ; the branch's offset
.slide  bpl .slide+2            ; 3 cycles, into the slide...
        !fill STABLE_SLIDE, $a9 ; LDA #$A9...
        !byte $a5, $ea          ; LDA $EA, or NOP
.fixed                          ; the same cycle, every time
        !if >.slide != >.fixed {{ !error "the slide crosses a page" }}
}}

!macro stable_code {{
stable_init
{code}
}}
"""


def handler_keep(std):
    s = STD[std]
    at = fixed_at(SLIDE)
    wait = (s.cyc + DASH - 1) - at - 2 - 3
    out = [L("irq", "+stable za, zx", "the handler's first instructions")]
    out += delay(wait, "x", f"to cycle {DASH} of the next line")
    out += dash() + tail()
    return out, []


def sources():
    out = {f"{n}.asm": source(n) for n in PROGRAMS}
    for std in STD:
        name, text = include(std)
        out[name] = text
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
