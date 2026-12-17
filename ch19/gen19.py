#!/usr/bin/env python3
"""gen19.py -- the sources of chapter 19, "The raster interrupt: one line,
one handler".

    python3 gen19.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The programs:

    wait.asm      19.1: a white bar in the border, lines 100-109, made by
                  waiting for its two lines; one unit of work a frame, for
                  40 frames, and the count printed
    called.asm    19.1 and 19.2: the same bar made by the raster interrupt,
                  through the KERNAL's vector at $0314; the main program
                  does units of work all the time, and prints the count
    kernal.asm    19.3: the background white from line 140, black again
                  from line 20: two interrupts a frame, through $0314
    hardware.asm  the same split through the processor's own vector at
                  $FFFE, with the KERNAL switched out
    chain.asm     19.4: eight interrupts a frame, eight bands of grey, one
                  handler and a table
    ninth.asm     19.5: an interrupt on line 0 and one on line 280, which
                  needs the ninth bit, bit 7 of $D011
    skeleton.asm  19.6: the frame skeleton: one interrupt on line 251, the
                  music first, then the work, then nothing until the next
                  frame; the border shows each part
    noack.asm     Where it breaks: a handler that never acknowledges the
                  interrupt in $D019

Every program ends its setting up at `done`, where the monitor saves the
RAM, Color RAM, the VIC-II's registers and CIA 2's ports (chapter 11's
done11); the interrupt programs turn the interrupt on after it, and change
nothing after it but the colours, the sprite and the SID (wait and called
stop there after their 40 frames). No line a handler starts on, or the line
after it, is a bad line: the assertions below refuse one.
"""
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "ch11"))
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402

A, HEAD, quiet, text, say = G8.A, G8.HEAD, G8.quiet, G8.text, G8.say
done19 = G11.done11

BLACK, WHITE, DGREY, GREY, LGREY = 0, 1, 11, 12, 15
INK = LGREY
KERNAL_EXIT = 0xEA81            # the KERNAL's interrupt routine, from its last lines

# --- 19.1 and 19.2 ------------------------------------------------------------------------
BAR = (100, 110)                # the bar: white from line 100, grey again from 110
WORK_FRAMES = 40
UNIT_CYCLES = 5 + 3 + 3 + 3     # called's unit: inc zp, bne, lda zp, bne (6510 table)
COUNT_AT = (3, 30)              # where the count is printed: row, column

# --- 19.3 and 19.4 ------------------------------------------------------------------------
SPLIT = 140                     # the background white from here...
TOP = 20                        # ...and black again from here, in the upper border
CHAIN = [(40, BLACK), (80, DGREY), (100, GREY), (120, LGREY), (140, WHITE),
         (160, LGREY), (180, GREY), (200, DGREY)]

# --- 19.5 -----------------------------------------------------------------------------------
NINTH = [(0, GREY), (280, WHITE)]

# --- 19.6 -----------------------------------------------------------------------------------
SKELETON_LINE = 251             # the first line of the lower border (chapter 16)
MUSIC_BAND, WORK_BAND = WHITE, LGREY
TICKS = 8                       # frames a note
NOTES = [("C4", 261.63), ("D4", 293.66), ("E4", 329.63), ("F4", 349.23),
         ("G4", 392.00), ("A4", 440.00), ("B4", 493.88), ("C5", 523.25)]
CLOCK_PAL = 985248
SPRITE_Y = 140
SHAPES = 0x3000                 # block 192
BLOCK = 192
SQUARE = 16                     # the sprite: a square of 16 x 16
X_START, X_END = 24, 343        # the sprite's X: the window's left edge, its right

# --- Where it breaks ------------------------------------------------------------------------
NOACK_LINE = 100


def bad_line(line):
    """a bad line of the text screen: YSCROLL 3, lines 51-250 (chapter 5)"""
    return 51 <= line <= 250 and line & 7 == 3


for _line, _c in CHAIN:
    assert not bad_line(_line) and not bad_line(_line + 1)
for _line in (SPLIT, TOP, *BAR, NOACK_LINE):     # the handler and its way out
    assert not bad_line(_line) and not bad_line(_line + 1)


def sid_value(hz):
    """the SID's 16-bit frequency for a note, PAL clock"""
    return round(hz * 16777216 / CLOCK_PAL)


ZP_ADDR = {"ink": 0x0B, "count": 0x10, "left": 0x12, "phase": 0x13, "k": 0x14,
           "tick": 0x15, "note": 0x16, "xpos": 0x17}

ZP = """
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
ink     = $0b                   ; cls: the colour of every cell
count   = $10                   ; units of work, 16 bits
left    = $12                   ; frames left to count
phase   = $13                   ; which of the handler's lines comes next
k       = $14                   ; chain: the next entry of the table
tick    = $15                   ; skeleton: frames left of this note
note    = $16                   ; skeleton: the next note
xpos    = $17                   ; skeleton: the sprite's X, 16 bits
"""

for _name, _addr in ZP_ADDR.items():               # the table and the listing agree
    assert f"{_name:<8}= ${_addr:02x}" in ZP, _name

EQU = f"""
SHAPES  = ${SHAPES:04x}                 ; block {BLOCK}: the sprite
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
SID     = $d400                 ; voice 1: frequency $d400-$d401, control $d404
"""

CLS = """
; ---- cls: a space in every cell, in the colour in ink (chapter 14)
cls     ldx #0
cls1    lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x       ; $2e8 + 255 = 999: never $3f8
        lda ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne cls1
        rts
"""


def head(name, what):
    L = textwrap.wrap(f"{name}.asm -- chapter 19: {' '.join(what)}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    return L + [HEAD.rstrip("\n"), EQU.strip("\n"), ZP.strip("\n")]


def scene(background=BLACK, border=GREY):
    return A(("", f"lda #{background}"), ("", "sta BACKGROUND"),
             ("", f"lda #{border}"), ("", "sta BORDER"),
             ("", f"lda #{INK}"), ("", "sta ink"), ("", "jsr cls"),
             ("", "lda #$1b", "the screen on: 25 rows, YSCROLL 3"), ("", "sta CTRL1"),
             ("", "lda #$15", "$0400, ROM set 1"), ("", "sta MEMPTR"))


def titles(rows):
    """(label, row, text): printed at column 1"""
    L = []
    for label, row, t in rows:
        assert 1 + len(t) <= 40, t                  # one row of the screen
        L += say(label, row, 1)
    return L


def texts(rows):
    L = []
    for label, _row, t in rows:
        L += text(label, t)
    return L


def program(L, parts, data=()):
    L = L + list(data) + [G8.routines(*parts).rstrip("\n")]
    return "\n".join(L) + "\n"


def kernal_hook(label="irq"):
    """the KERNAL's vector: the processor jumps through $FFFE into the
    KERNAL, which saves A, X and Y and jumps through $0314"""
    return A(("", f"lda #<{label}", "the KERNAL jumps through $0314"), ("", "sta $0314"),
             ("", f"lda #>{label}"), ("", "sta $0315"))


def hardware_hook(label="irq"):
    """the processor's own vector, $FFFE, in the RAM under the KERNAL"""
    return A(("", "lda #$35", "the KERNAL and BASIC out, the I/O in"), ("", "sta $01"),
             ("", f"lda #<{label}", "the processor jumps through $FFFE"), ("", "sta $fffe"),
             ("", f"lda #>{label}"), ("", "sta $ffff"),
             ("", "lda #<nmi", "and through $FFFA for RESTORE: nothing"), ("", "sta $fffa"),
             ("", "lda #>nmi"), ("", "sta $fffb"))


def raster_on(line):
    """the compare line, bit 8 in bit 7 of $D011, and the raster interrupt
    on, nothing waiting"""
    L = A(("", f"lda #{line & 255}", f"line {line}: the low eight bits..."),
          ("", "sta RASTER"),
          ("", "lda CTRL1"),
          ("", "and #$7f" if line < 256 else "ora #$80",
           "...and the ninth, bit 7 of $D011"),
          ("", "sta CTRL1"),
          ("", "lda #1", "bit 0: the raster interrupt..."),
          ("", "sta IMR", "...on"),
          ("", "sta IRR", "nothing waiting: a 1 written clears it"))
    return L


def two_lines_handler(reg, lines, colours, exit_, save_x=True, count=False):
    """one handler for two lines: the colour of this one, then the other
    line set for next time"""
    L = A(("irq", "lda #1", "acknowledged: bit 0 of $D019"), ("", "sta IRR"),
          ("", "ldx phase", "0: the first line, 1: the second"),
          ("", "lda colours,x"), ("", f"sta {reg}"),
          ("", "lda lines,x", "the other line, for next time"),
          ("", "sta RASTER"),
          ("", "txa"), ("", "eor #1"), ("", "sta phase"))
    if count:
        L += A(("", "bne out", "phase 1: the first line, no more..."),
               ("", "lda left"), ("", "beq out"),
               ("", "dec left", "...after the second, a frame less to count"))
    L += exit_
    L += [G8.asm_line("lines", f"!byte {lines[1]}, {lines[0]}", "the line after each"),
          G8.asm_line("colours", f"!byte {colours[0]}, {colours[1]}")]
    return L


def kernal_exit():
    return A(("out", f"jmp ${KERNAL_EXIT:04x}", "the KERNAL: Y, X and A back, and RTI"))


def hardware_entry(x=True, y=False):
    regs = "A" + (", X and Y" if x and y else " and X" if x else " and Y" if y else "")
    L = A(("irq", "pha", f"the handler saves what it uses: {regs}"))
    if x:
        L += A(("", "txa"), ("", "pha"))
    if y:
        L += A(("", "tya"), ("", "pha"))
    return L


def hardware_exit(x=True, y=False, label="out"):
    L = []
    if y:
        L += A((label, "pla"), ("", "tay"))
        label = ""
    if x:
        L += A((label, "pla"), ("", "tax"))
        label = ""
    L += A((label, "pla"), ("back", "rti", "the flags and the address: back to work"))
    return L


# --- 19.1: wait.asm -----------------------------------------------------------------------
def show_count(row, col):
    """count, 16 bits, printed with dec16 at a row and a column"""
    return A(("", "lda count"), ("", "sta $02"), ("", "lda count+1"), ("", "sta $03"),
             ("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", "jsr at"), ("", "jsr dec16"))


def work_unit():
    return A(("", "inc count", "a unit of work: count it"), ("", "bne +"),
             ("", "inc count+1"))


WAIT_ROWS = [("t1", 1, "wait.prg: the bar waited for"),
             ("t2", 3, f"units of work in {WORK_FRAMES} frames:")]
CALLED_ROWS = [("t1", 1, "called.prg: the bar by interrupt"),
               ("t2", 3, f"units of work in {WORK_FRAMES} frames:")]


def wait_asm():
    L = head("wait", [f"a white bar in the border, lines {BAR[0]}-{BAR[1] - 1}, made by",
                      "waiting for line", str(BAR[0]), "and then for line", f"{BAR[1]}.",
                      "Between bars the program does one unit of work a frame; after",
                      f"{WORK_FRAMES} frames it prints how many units it did, and goes on",
                      "making the bar."])
    L += quiet() + scene() + titles(WAIT_ROWS)
    L += A(("", "lda #0"), ("", "sta count"), ("", "sta count+1"),
           ("", f"lda #{WORK_FRAMES}"), ("", "sta left"))
    L += A(("loop", "jsr bar", "a frame: the bar..."))
    L += work_unit()
    L += A(("+", "dec left", "...and the next frame"), ("", "bne loop"))
    L += show_count(*COUNT_AT)
    L += done19(hang=False)
    L += A(("hold", "jsr bar", "the bar, from now on, and nothing else"), ("", "jmp hold"))
    L += ["", f"; ---- bar: wait for line {BAR[0]}, white; wait for line {BAR[1]}, grey"]
    L += A(("bar", f"lda #{BAR[0]}"), ("bw1", "cmp RASTER"), ("", "bne bw1"),
           ("", f"lda #{WHITE}"), ("", "sta BORDER"),
           ("", f"lda #{BAR[1]}"), ("bw2", "cmp RASTER"), ("", "bne bw2"),
           ("", f"lda #{GREY}"), ("", "sta BORDER"), ("", "rts"))
    L += texts(WAIT_ROWS)
    return program(L, (CLS, G8.ROWS, G8.PRINT))


# --- 19.1 and 19.2: called.asm --------------------------------------------------------------
def called_asm():
    L = head("called", [f"the bar of wait.asm, lines {BAR[0]}-{BAR[1] - 1}, made by the",
                        "raster interrupt: the handler is reached through the KERNAL's",
                        "vector at $0314, and sets the border and the line for next time.",
                        "The main program does units of work all the time; after",
                        f"{WORK_FRAMES} frames it prints how many."])
    L += quiet() + scene() + titles(CALLED_ROWS)
    L += A(("", "lda #0"), ("", "sta count"), ("", "sta count+1"), ("", "sta phase"),
           ("", f"lda #{WORK_FRAMES}"), ("", "sta left"))
    L += kernal_hook() + raster_on(BAR[0])
    L += A(("", "cli", "the processor listens"))
    L += A(("work", "inc count", "a unit of work: count it"), ("", "bne +"),
           ("", "inc count+1"),
           ("+", "lda left", "until the handler has counted the frames"),
           ("", "bne work"))
    L += show_count(*COUNT_AT)
    L += done19(hang=True)
    L += ["", "; ---- the handler: the KERNAL has saved A, X and Y"]
    L += two_lines_handler("BORDER", BAR, (WHITE, GREY), kernal_exit(), count=True)
    L += texts(CALLED_ROWS)
    return program(L, (CLS, G8.ROWS, G8.PRINT))


# --- 19.3: kernal.asm, hardware.asm ---------------------------------------------------------
def split_asm(name):
    kernal = name == "kernal"
    way = ("through the KERNAL's vector at $0314" if kernal else
           "through the processor's own vector at $FFFE, the KERNAL switched out")
    rows = [("t1", 1, f"{name}.prg: a split at line {SPLIT}")]
    L = head(name, [f"the background black above line {SPLIT} and white from it: two",
                    f"interrupts a frame, on line {SPLIT} and on line {TOP}, one handler",
                    f"reached {way}."])
    L += quiet() + scene() + titles(rows)
    L += A(("", "lda #0"), ("", "sta phase"))
    L += kernal_hook() if kernal else hardware_hook()
    L += done19(hang=False)
    L += raster_on(SPLIT)
    L += A(("", "cli", "the processor listens"), ("hold", "jmp hold", "and does nothing else"))
    if kernal:
        L += ["", "; ---- the handler: the KERNAL has saved A, X and Y"]
        L += two_lines_handler("BACKGROUND", (SPLIT, TOP), (WHITE, BLACK), kernal_exit())
    else:
        L += ["", "; ---- the handler: it saves what it uses"]
        body = two_lines_handler("BACKGROUND", (SPLIT, TOP), (WHITE, BLACK), hardware_exit())
        L += hardware_entry() + [b.replace("irq     ", "        ", 1) for b in body[:1]] + body[1:]
        L += A(("nmi", "rti", "RESTORE: back at once"))
    L += texts(rows)
    return program(L, (CLS, G8.ROWS, G8.PRINT))


# --- 19.4: chain.asm ------------------------------------------------------------------------
def chain_asm():
    rows = [("t1", 1, f"chain.prg: {len(CHAIN)} interrupts a frame")]
    L = head("chain", [f"{len(CHAIN)} interrupts a frame, one handler: each sets the",
                       "background from a table, and the next entry's line, so that",
                       "the frame is cut into bands of grey."])
    L += quiet() + scene() + titles(rows)
    L += A(("", "lda #0"), ("", "sta k"))
    L += hardware_hook()
    L += done19(hang=False)
    L += raster_on(CHAIN[0][0])
    L += A(("", "cli", "the processor listens"), ("hold", "jmp hold", "and does nothing else"))
    L += ["", "; ---- the handler: a colour and the next line from the table"]
    L += hardware_entry()
    L += A(("", "lda #1", "acknowledged"), ("", "sta IRR"),
           ("", "ldx k"), ("", "lda bands,x", "this line's colour"),
           ("", "sta BACKGROUND"),
           ("", "inx", "the next entry..."), ("", f"cpx #{len(CHAIN)}"), ("", "bne +"),
           ("", "ldx #0", "...after the last, the first"),
           ("+", "stx k"), ("", "lda starts,x", "its line"), ("", "sta RASTER"))
    L += hardware_exit()
    L += A(("nmi", "rti", "RESTORE: back at once"))
    L += [G8.asm_line("starts", "!byte " + ", ".join(str(ln) for ln, _c in CHAIN),
                      "the lines, all below 256"),
          G8.asm_line("bands", "!byte " + ", ".join(str(c) for _l, c in CHAIN),
                      "and their colours")]
    L += texts(rows)
    return program(L, (CLS, G8.ROWS, G8.PRINT))


# --- 19.5: ninth.asm ------------------------------------------------------------------------
def ninth_asm():
    rows = [("t1", 1, "ninth.prg: lines 0 and 280")]
    (l0, c0), (l1, c1) = NINTH
    L = head("ninth", [f"two interrupts a frame: line {l0}, where the border turns grey,",
                       f"and line {l1}, where it turns white. Line {l1} needs the ninth",
                       "bit of the compare line, bit 7 of $D011; the handler sets it with",
                       "the low eight bits for the next line."])
    L += quiet() + scene() + titles(rows)
    L += A(("", "lda #0"), ("", "sta phase"))
    L += hardware_hook()
    L += done19(hang=False)
    L += raster_on(l0)
    L += A(("", "cli", "the processor listens"), ("hold", "inc count", "work: instructions of 5, 2, 3 cycles"),
           ("", "bne hold", "(so the interrupts land on every cycle)"),
           ("", "inc count+1"), ("", "jmp hold"))
    L += ["", "; ---- the handler: the colour, then the other line, all nine bits"]
    L += hardware_entry()
    L += A(("", "lda #1", "acknowledged"), ("", "sta IRR"),
           ("", "ldx phase"), ("", "lda edges,x"), ("", "sta BORDER"),
           ("", "txa"), ("", "eor #1", "the other line"), ("", "sta phase"), ("", "tax"),
           ("", "lda lows,x", "its low eight bits..."), ("", "sta RASTER"),
           ("", "lda CTRL1", "...and its ninth: bit 7 of $D011, the other"),
           ("", "and #$7f", "bits as they are (on reading, bit 7 is the"),
           ("", "ora highs,x", "beam's own ninth bit)"), ("", "sta CTRL1"))
    L += hardware_exit()
    L += A(("nmi", "rti", "RESTORE: back at once"))
    L += [G8.asm_line("lows", f"!byte {l0 & 255}, {l1 & 255}", f"lines {l0} and {l1}"),
          G8.asm_line("highs", f"!byte {(l0 >> 8) << 7}, {(l1 >> 8) << 7}",
                      "the ninth bit, as bit 7"),
          G8.asm_line("edges", f"!byte {c0}, {c1}", "the border from each")]
    L += texts(rows)
    return program(L, (CLS, G8.ROWS, G8.PRINT))


# --- 19.6: skeleton.asm ---------------------------------------------------------------------
def square_rows():
    return [[0xFF, 0xFF, 0x00] if r < SQUARE else [0, 0, 0] for r in range(21)]


def skeleton_asm():
    rows = [("t1", 1, f"skeleton.prg: one interrupt, line {SKELETON_LINE}"),
            ("t2", 3, "border: white music, light grey work")]
    L = head("skeleton", [f"the frame skeleton: one interrupt, on line {SKELETON_LINE}, the",
                          "first of the lower border. The handler plays the music first, so",
                          "that it starts in the same cycle every frame, then does the",
                          "frame's work, here a sprite moved one pixel; the border is white",
                          "during the music and light grey during the work. The main",
                          "program is free."])
    L += quiet() + scene() + titles(rows)
    L += A(("", "lda #15", "the SID: full volume..."), ("", "sta SID+$18"),
           ("", "lda #$09", "...voice 1: attack 0, decay 9..."), ("", "sta SID+5"),
           ("", "lda #$00", "...sustain 0, release 0"), ("", "sta SID+6"),
           ("", "lda #1", "the first note in the first frame"), ("", "sta tick"),
           ("", "lda #0"), ("", "sta note"), ("", "sta xpos+1"),
           ("", f"lda #{X_START}"), ("", "sta xpos"), ("", "sta SP0X"),
           ("", f"lda #{SPRITE_Y}"), ("", "sta SP0Y"),
           ("", f"lda #{BLOCK}"), ("", "sta POINTERS"),
           ("", f"lda #{WHITE}"), ("", "sta SP0COL"),
           ("", "lda #0"), ("", "sta MSIGX"), ("", "lda #1"), ("", "sta SPENA"))
    L += hardware_hook()
    L += done19(hang=False)
    L += raster_on(SKELETON_LINE)
    L += A(("", "cli", "the processor listens"), ("hold", "jmp hold", "free: nothing to do"))
    L += ["", "; ---- the handler: music, work, done"]
    L += hardware_entry(y=True)
    L += A(("", "lda #1", "acknowledged"), ("", "sta IRR"),
           ("", f"lda #{MUSIC_BAND}"), ("", "sta BORDER"),
           ("", "jsr music", "first: the same cycle every frame"),
           ("", f"lda #{WORK_BAND}"), ("", "sta BORDER"),
           ("", "jsr work", "then whatever the frame needs"),
           ("", f"lda #{GREY}"), ("", "sta BORDER"))
    L += hardware_exit(y=True)
    L += A(("nmi", "rti", "RESTORE: back at once"))
    L += ["", f"; ---- music: a note every {TICKS} frames, the eight of a scale, again and again"]
    L += A(("music", "dec tick"), ("", "bne mu1", "not yet"),
           ("", f"lda #{TICKS}"), ("", "sta tick"),
           ("", "ldx note"),
           ("", "lda #$20", "sawtooth, the gate closed..."), ("", "sta SID+4"),
           ("", "lda freqlo,x"), ("", "sta SID+0"),
           ("", "lda freqhi,x"), ("", "sta SID+1"),
           ("", "lda #$21", "...and open: the note starts"), ("", "sta SID+4"),
           ("", "inx"), ("", "txa"), ("", f"and #{len(NOTES) - 1}"), ("", "sta note"),
           ("mu1", "rts"))
    L += ["", f"; ---- work: the sprite one pixel right, X {X_START} to {X_END}, then {X_START} again"]
    L += A(("work", "inc xpos"), ("", "bne +"), ("", "inc xpos+1"),
           ("+", "lda xpos+1"), ("", "beq wk1", "below 256: no wrap"),
           ("", "lda xpos"), ("", f"cmp #<{X_END + 1}"), ("", "bcc wk1"),
           ("", f"lda #{X_START}", f"past {X_END}: back to {X_START}"), ("", "sta xpos"),
           ("", "lda #0"), ("", "sta xpos+1"),
           ("wk1", "lda xpos"), ("", "sta SP0X"),
           ("", "lda MSIGX", "the ninth bit of X"), ("", "and #$fe"),
           ("", "ora xpos+1"), ("", "sta MSIGX"), ("", "rts"))
    vals = [sid_value(hz) for _n, hz in NOTES]
    L += [G8.asm_line("freqlo", "!byte " + ", ".join(f"${v & 255:02x}" for v in vals),
                      " ".join(n for n, _h in NOTES)),
          G8.asm_line("freqhi", "!byte " + ", ".join(f"${v >> 8:02x}" for v in vals))]
    L += texts(rows)
    data = ["", f"; ---- the sprite: a square of {SQUARE} x {SQUARE}, block {BLOCK}",
            "        * = SHAPES"]
    for r in square_rows():
        data.append(G8.asm_line("", "!byte " + ", ".join(f"${b:02x}" for b in r)))
    data.append(G8.asm_line("", "!byte 0", "the 64th byte"))
    return program(L, (CLS, G8.ROWS, G8.PRINT)).rstrip("\n") + "\n" + "\n".join(data) + "\n"


# --- Where it breaks: noack.asm -------------------------------------------------------------
def noack_asm():
    rows = [("t1", 1, "noack.prg: $d019 never acknowledged")]
    L = head("noack", [f"an interrupt on line {NOACK_LINE} whose handler changes the border",
                       "and returns without writing to $D019: the request is still there,",
                       "and the processor takes it again at once. The main program counts."])
    L += quiet() + scene() + titles(rows)
    L += A(("", "lda #0"), ("", "sta count"), ("", "sta count+1"))
    L += hardware_hook()
    L += done19(hang=False)
    L += raster_on(NOACK_LINE)
    L += A(("", "cli", "the processor listens"),
           ("main", "inc count", "the main program: it counts"), ("", "jmp main"))
    L += ["", "; ---- the handler: the border, and nothing for $D019"]
    L += A(("irq", "inc BORDER", "the next colour; A, X and Y untouched"),
           ("out", "rti"))
    L += A(("nmi", "rti", "RESTORE: back at once"))
    L += texts(rows)
    return program(L, (CLS, G8.ROWS, G8.PRINT))


PROGRAMS = ["wait", "called", "kernal", "hardware", "chain", "ninth", "skeleton", "noack"]


def sources():
    return {"wait.asm": wait_asm(), "called.asm": called_asm(),
            "kernal.asm": split_asm("kernal"), "hardware.asm": split_asm("hardware"),
            "chain.asm": chain_asm(), "ninth.asm": ninth_asm(),
            "skeleton.asm": skeleton_asm(), "noack.asm": noack_asm()}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
