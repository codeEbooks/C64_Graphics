#!/usr/bin/env python3
"""gen17.py -- the shapes and the sources of chapter 17, "Collisions: two
registers, and what games do instead".

    python3 gen17.py

No source of this chapter is written by hand. The ball is chapter 16's,
drawn again here into shapes.txt; tools/sprites.py turns it into shapes.bin.
Every place the programs put a ball is chosen here, and checked here against
the ball's pixels: which balls touch, on which lines. The programs:

    when.asm      17.1: two balls that touch on a few lines; $D01E read at
                  line 120 + n in frame n, then again at line 252, for 40
                  frames: the line where the bit comes, and that a read
                  empties the register
    whom1.asm     17.1: four balls, 0 touching 1 and 2 touching 3
    whom2.asm     the same register from another four: 0 touching 1, 2 and 3
    floor.asm     17.2: two balls falling onto two floors, each stopped by
                  its bit in $D01F: a hires floor, and a multicolour one
                  whose top three rows are the pair 01
    irq_once.asm  17.3: the collision interrupt, and $D01E never read: one
                  interrupt, and then none
    irq_lines.asm the handler reads $D01E: an interrupt on line after line
    irq.asm       the main loop reads $D01E once a frame: one interrupt a
                  frame, on the first line the balls share
    boxes.asm     17.4: four pairs of balls, $D01E against two sizes of box
    tiles.asm     17.5: a ball that walks on platforms of characters, falls
                  off their ends, lands on the next and turns at walls: the
                  cell under its foot and the cell ahead of it, from X and Y
    twice.asm     Where it breaks: $D01E read once for each ball; the second
                  read finds the register empty
    kept.asm      the same, read once a frame and kept

Every photograph is drawn by tools/vicmem.py from the memory and the
registers the monitor saves; meas17.py holds the photographs to it, and the
numbers the programs print to the ball's pixels.
"""
import os
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "ch09"))
sys.path.insert(0, os.path.join(ROOT, "ch11"))
sys.path.insert(0, os.path.join(ROOT, "ch14"))
sys.path.insert(0, os.path.join(ROOT, "ch16"))
import sprites as SP            # noqa: E402
import gen08 as G8              # noqa: E402
import gen09 as G9              # noqa: E402
import gen11 as G11             # noqa: E402
import gen14 as G14             # noqa: E402
import gen16 as G16             # noqa: E402

A, asm_line, HEAD, quiet, text, say = G8.A, G8.asm_line, G8.HEAD, G8.quiet, G8.text, G8.say
done17 = G11.done11
CLS, DEC3 = G14.CLS, G14.DEC3
FRAME = G16.FRAME

# --- the shapes: bank 0 ---------------------------------------------------------------
SHAPES = 0x3000                 # block 192: the ball
BALL = 192
POINTERS = 0x07F8
CHARS = 0x2000                  # floor.asm: the ROM's glyphs, copied, and one of its own
GREY = 12                       # the border of every program
RED, YELLOW, WHITE = 2, 7, 1

# --- the ball, as the chip sees it -------------------------------------------------------
def ball_pixels():
    """the ball's pixels in the sprite: {(row, column)}"""
    return {(y, x) for y, r in enumerate(G16.ball_rows()) for x, c in enumerate(r) if c == "#"}


def on_screen(x, y):
    """a ball at X, Y -> its pixels as (raster line, X): row r is on line Y + 1 + r"""
    return {(y + 1 + r, x + c) for r, c in ball_pixels()}


def shared(a, b):
    """the pixels two balls share, as (line, X)"""
    return on_screen(*a) & on_screen(*b)


def sscoll(places):
    """$D01E for balls at these places: a bit for each ball that shares a
    pixel with another"""
    out = 0
    for n, p in enumerate(places):
        if any(shared(p, q) for m, q in enumerate(places) if m != n):
            out |= 1 << n
    return out


def bad_line(line):
    """with YSCROLL 3, the power-on value, every eighth line of the window"""
    return 48 <= line <= 247 and line & 7 == 3


# --- 17.1 --------------------------------------------------------------------------------
WHEN_A, WHEN_B = (160, 128), (171, 139)     # the second ball 11 right and 11 down
WHEN_FIRST = 120                # frame n reads at line 120 + n
WHEN_N = 40

WHOM = {"whom1": [(40, 110), (50, 110), (200, 110), (210, 110)],
        "whom2": [(120, 110), (106, 110), (134, 110), (120, 124)]}
WHOM_PAIRS = {"whom1": "0 and 1, 2 and 3", "whom2": "0 with 1, 2 and 3"}

# --- 17.2 --------------------------------------------------------------------------------
FLOOR_ROW = 18                  # both floors: lines 195-202 and down
FLOOR_HIRES = (2, 12)           # columns of the hires floor: reversed spaces
FLOOR_MC = (16, 26)             # columns of the multicolour ground
FLOOR_X = [60, 180]
FLOOR_Y0 = 110                  # below the text: text is foreground too
FALL = 4                        # pixels a frame
GROUND, EARTH_CODE = 64, 65     # the codes of the ground's two glyphs
GROUND_ROWS = [0x55] * 3 + [0xAA] * 5     # three rows of 01, grass; five of 10, earth
EARTH_ROWS = [0xAA] * 8
GRASS, EARTH, ROCK = 5, 9, 3    # $D022, $D023, and the hires floor (below 8: hires)
FLOOR_INK = [WHITE, YELLOW]

# --- 17.3 --------------------------------------------------------------------------------
IRQ_A, IRQ_B = (150, 140), (160, 146)
IRQ_FRAMES = 100                # the main loop prints for this many frames
KERNAL_END = 0xEA81             # the KERNAL's interrupt routine, from its last lines

# --- 17.4 --------------------------------------------------------------------------------
BOX_Y = 100
BOX_X = [36, 100, 164, 228]
BOX_PAIRS = [("deep", 8, 0), ("edge", 16, 0), ("corner", 13, 13), ("apart", 0, 19)]
BOX_BIG = (24, 21)              # the sprite's own box
BOX_SMALL = (12, 12)            # a smaller one
BOX_FRAMES = 50
BOX_COLS = [1, 9, 17, 25]       # the columns of the four pairs' labels
BOX_ROWS = (17, 18, 19)         # $D01E, the big box, the small one

# --- 17.5 --------------------------------------------------------------------------------
TILE = 160                      # a reversed space: what the ball cannot pass
TILE_INK = 12
PLATFORMS = [(9, 3, 14), (15, 7, 28), (21, 1, 29)]          # row, first and last column
WALLS = [(28, 11, 14), (1, 17, 20), (29, 17, 20)]           # column, first and last row
TILE_X0, TILE_ROW0 = 48, 9
TILE_FALL = 2
RIGHT_EDGE, LEFT_EDGE, FOOT_X, FOOT_Y, MIDDLE = 19, 3, 11, 18, 10   # the ball's pixels
TILE_FRAMES = 450


def tile_y(row):
    """the Y that puts the ball's lowest row on the line above `row`"""
    return 51 + 8 * row - 1 - FOOT_Y - 1


# --- Where it breaks ---------------------------------------------------------------------
TWICE = [(80, 110), (200, 110), (92, 118), (212, 118)]     # 0 on 2, 1 on 3
TWICE_FRAMES = 20


# --- the sources -------------------------------------------------------------------------
ZP = """
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
ink     = $0b                   ; cls: the colour of every cell
rest    = $0d                   ; dec3: what is left of the number
hits    = $10                   ; $D01E or $D01F, read once
second  = $11                   ; twice: the second read
left    = $12                   ; frames left to run, 16 bits
k       = $14                   ; when: the frame, 0-39
bx      = $15                   ; tiles: the ball's X...
by      = $16                   ; ...its Y...
dir     = $17                   ; ...and its way: 1 right, $ff left
row     = $18                   ; tiles: a cell's row...
col     = $19                   ; ...and its column
ypos    = $1a                   ; floor: the two balls' Y, $1a-$1b
moving  = $1c                   ; floor: 1 while ball n falls, $1c-$1d
nirq    = $20                   ; irq: the interrupts in this frame
count   = $21                   ; irq: all the interrupts, 16 bits
lines   = $28                   ; irq: the line of each, $28-$2d
wide    = $30                   ; boxes: the box's width...
high    = $31                   ; ...and height
found   = $32                   ; boxes: a bit for each pair that met
chip    = $33                   ; boxes: $D01E
big     = $34                   ; boxes: the sprite's own boxes
small   = $35                   ; boxes: the smaller ones
"""

EQU = f"""
SHAPES  = ${SHAPES:04x}                 ; block {BALL}: the ball
POINTERS = SCREEN + $3f8        ; ${POINTERS:04x}: the screen kilobyte's last eight bytes
"""


def head(name, what):
    words = " ".join(w.strip() for w in what)
    L = textwrap.wrap(f"{name}.asm -- chapter 17: {words}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    return L + [HEAD.rstrip("\n"), EQU.strip("\n"), ZP.strip("\n")]


def program(L, parts):
    L = L + [G8.routines(*parts).rstrip("\n")]
    L += ["", "; ---- the ball, made by tools/sprites.py from shapes.txt",
          "        * = SHAPES", '        !binary "shapes.bin"']
    return "\n".join(L) + "\n"


def scene(background=0, border=GREY, ink=1):
    """the colours, the screen cleared, the screen at $0400 with the ROM's
    first set of glyphs (chapter 16)"""
    return G16.scene(background, border, ink)


def balls(places, colours=None):
    """sprites 0 to n - 1: the ball, at these places, in these colours"""
    colours = colours or [WHITE] * len(places)
    L = []
    for n, ((x, y), c) in enumerate(zip(places, colours)):
        assert 0 < x < 256 and 0 < y < 256
        L += A(("", f"lda #{BALL}", f"ball {n}: X {x}, Y {y}"), ("", f"sta POINTERS+{n}"),
               ("", f"lda #{x}"), ("", f"sta SP0X+{2 * n}"),
               ("", f"lda #{y}"), ("", f"sta SP0Y+{2 * n}"),
               ("", f"lda #{c}"), ("", f"sta SP0COL+{n}"))
    L += A(("", "lda #0"), ("", "sta MSIGX", "no ninth bits"),
           ("", f"lda #%{(1 << len(places)) - 1:08b}"), ("", "sta SPENA"))
    return L


def emptied(what="SSCOLL"):
    """a frame, and the register read and thrown away: whatever the setting
    up left in it"""
    return A(("", "jsr frame"), ("", f"lda {what}", "emptied: what came before"))


def run_for(frames, loop, far=False):
    """the frame counter, 16 bits: count down, and back to `loop` until 0;
    far: the loop is too long for a branch"""
    if far:
        return A(("", "dec left"), ("", "bne rf1"),
                 ("", "dec left+1"), ("", "bmi rf2"),
                 ("rf1", "jmp " + loop), ("rf2", "nop"))
    return A(("", "dec left"), ("", "bne " + loop),
             ("", "dec left+1"), ("", "bpl " + loop))


def set_left(frames):
    """left/left+1 so that run_for() runs the loop `frames` times"""
    lo, hi = frames & 255, frames >> 8
    if lo == 0:
        lo, hi = 256, hi - 1
    return A(("", f"lda #{lo & 255}", f"{frames} frames"), ("", "sta left"),
             ("", f"lda #{hi}"), ("", "sta left+1"))


BIN8 = """
; ---- bin8: A as eight digits, bit 7 first, at ($fd/$fe) + Y; Y moves on
bin8    ldx #8
bn1     asl                     ; the next bit into the carry...
        pha
        lda #$30
        adc #0                  ; ...and "0" + the carry
        sta ($fd),y
        pla
        iny
        dex
        bne bn1
        rts
"""


def show_bin(row, col, what):
    """print `what` (a zero-page byte) in binary at a row and a column"""
    return A(("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", "jsr at"),
             ("", "ldy #0"), ("", f"lda {what}"), ("", "jsr bin8"))


# --- 17.1: when ---------------------------------------------------------------------------
def when_lines():
    s = shared(WHEN_A, WHEN_B)
    lines = sorted({ln for ln, _x in s})
    return lines[0], lines[-1]


WHEN_LABELS = [("title", 1, 1, "when the bit comes: 40 frames"),
               ("lfirst", 3, 0, f"$d01e read at line {WHEN_FIRST} + n, frame n:"),
               ("lruler", 4, 0, "0123456789" * 4),
               ("lthen", 7, 0, "then read again at line 252:")]
WHEN_ROWS = (5, 8)              # the two rows of digits


def when_asm():
    f, e = when_lines()
    assert not bad_line(f) and not bad_line(e)
    assert WHEN_FIRST < f and e < WHEN_FIRST + WHEN_N - 1
    L = head("when", [f"two balls that share pixels on lines {f}-{e}. In frame n, n from",
                      f"0 to {WHEN_N - 1}, $D01E is read at line {WHEN_FIRST} + n and kept,",
                      "then read again at line 252, after the frame routine, and kept. Each read empties the",
                      "register; the bit comes back only when the beam draws a pixel the",
                      "two share. The two rows of results are printed, a digit a frame."])
    L += quiet()
    L += scene()
    for lab, r, c, _t in WHEN_LABELS:
        L += say(lab, r, c)
    L += balls([WHEN_A, WHEN_B])
    L += emptied()
    L += A(("", "ldx #0"),
           ("scan", "stx k"),
           ("", "txa"),
           ("", "clc"),
           ("", f"adc #{WHEN_FIRST}", f"line {WHEN_FIRST} + n"),
           ("wait", "cmp RASTER"),
           ("", "bne wait"),
           ("read", "lda SSCOLL", "the first read, early in the line"),
           ("", "ldx k"),
           ("", "sta atline,x"),
           ("", "jsr frame", "line 251, and its end"),
           ("read2", "lda SSCOLL", "the second"),
           ("", "ldx k"),
           ("", "sta at252,x"),
           ("", "inx"),
           ("", f"cpx #{WHEN_N}"),
           ("", "bne scan"))
    for r, table in zip(WHEN_ROWS, ("atline", "at252")):
        L += A(("", f"ldx #{r}"), ("", "ldy #0"), ("", "jsr at"),
               ("", "ldy #0"),
               (f"{table[:3]}p", f"lda {table},y", "the low four bits, as a digit"),
               ("", "and #$0f"), ("", "tax"), ("", "lda hexdig,x"), ("", "sta ($fd),y"),
               ("", "iny"), ("", f"cpy #{WHEN_N}"), ("", f"bne {table[:3]}p"))
    L += done17()
    L += [""]
    for lab, _r, _c, t in WHEN_LABELS:
        L += text(lab, t)
    L += [asm_line("atline", f"!fill {WHEN_N}, 0", "the first read of each frame"),
          asm_line("at252", f"!fill {WHEN_N}, 0", "the second")]
    return program(L, [CLS, FRAME, G8.ROWS, G8.PRINT])


# --- 17.1: whom ---------------------------------------------------------------------------
def whom_asm(name):
    places = WHOM[name]
    value = sscoll(places)
    assert value == 0x0F
    L = head(name, [f"four balls, {WHOM_PAIRS[name]} touching. After a whole frame",
                    "$D01E is read once and printed in binary: a bit for each ball that",
                    "touched another, and nothing about which."])
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += say("lreg", 3, 1)
    L += balls(places)
    L += emptied()
    L += A(("", "jsr frame", "a whole frame..."),
           ("", "lda SSCOLL", "...and its collisions"), ("", "sta hits"))
    L += show_bin(3, 10, "hits")
    L += done17()
    L += ["", *text("title", f"{name}: {WHOM_PAIRS[name]} touch"),
          *text("lreg", "$d01e:  %")]
    return program(L, [CLS, FRAME, BIN8, G8.ROWS, G8.PRINT])


# --- 17.2: floor --------------------------------------------------------------------------
FLOOR_LABELS = [("title", 1, 1, "two floors, stopped by $d01f"),
                ("lrock", 3, 1, "ball 0 on rock:   y"),
                ("lgrass", 4, 1, "ball 1 on grass:  y"),
                ("lframes", 6, 1, "frames: ")]


def floor_asm():
    L = head("floor", [f"two balls fall {FALL} pixels a frame. Ball 0 falls onto a floor of",
                       "reversed spaces, ball 1 onto a multicolour ground whose glyph has",
                       "three rows of the pair 01, grass, over five of 10, earth. Once a",
                       "frame $D01F is read; a ball whose bit is set stops where it is.",
                       "When both have stopped, their Y and the frames are printed."])
    L += quiet()
    L += A(("", f"lda #<${CHARS:04x}", "the ROM's glyphs to the RAM (chapter 9)..."),
           ("", "sta $fd"), ("", f"lda #>${CHARS:04x}"), ("", "sta $fe"), ("", "jsr copyrom"),
           ("", "ldx #15", f"...and glyphs {GROUND} and {EARTH_CODE}, ground and earth, of our own"),
           ("gr1", "lda ground,x"), ("", f"sta ${CHARS + 8 * GROUND:04x},x"),
           ("", "dex"), ("", "bpl gr1"))
    L += scene()
    L += A(("", "lda #$18", f"the screen at $0400, the glyphs at ${CHARS:04x}"),
           ("", "sta MEMPTR"),
           ("", "lda #%00011000", "multicolour, 40 columns"), ("", "sta CTRL2"),
           ("", f"lda #{GRASS}", "the pair 01"), ("", "sta BG1"),
           ("", f"lda #{EARTH}", "the pair 10"), ("", "sta BG2"))
    for lab, r, c, _t in FLOOR_LABELS:
        L += say(lab, r, c)
    rk0, rk1 = FLOOR_HIRES
    mc0, mc1 = FLOOR_MC
    L += A(("", f"ldx #{rk1 - rk0}", f"row {FLOOR_ROW} and the rows under it: rock..."),
           ("fl0", "lda #160"),
           ("", f"sta SCREEN+{40 * FLOOR_ROW + rk0},x"),
           ("", f"sta SCREEN+{40 * (FLOOR_ROW + 1) + rk0},x"),
           ("", f"lda #{ROCK}"),
           ("", f"sta COLRAM+{40 * FLOOR_ROW + rk0},x"),
           ("", f"sta COLRAM+{40 * (FLOOR_ROW + 1) + rk0},x"),
           ("", "dex"), ("", "bpl fl0"),
           ("", f"ldx #{mc1 - mc0}", "...and ground, in multicolour"),
           ("fl1", f"lda #{GROUND}"),
           ("", f"sta SCREEN+{40 * FLOOR_ROW + mc0},x"),
           ("", f"lda #{EARTH_CODE}", "under it, earth"),
           ("", f"sta SCREEN+{40 * (FLOOR_ROW + 1) + mc0},x"),
           ("", "lda #8", "multicolour"),
           ("", f"sta COLRAM+{40 * FLOOR_ROW + mc0},x"),
           ("", f"sta COLRAM+{40 * (FLOOR_ROW + 1) + mc0},x"),
           ("", "dex"), ("", "bpl fl1"))
    L += balls([(x, FLOOR_Y0) for x in FLOOR_X], FLOOR_INK)
    L += A(("", f"lda #{FLOOR_Y0}"), ("", "sta ypos"), ("", "sta ypos+1"),
           ("", "lda #1"), ("", "sta moving"), ("", "sta moving+1"),
           ("", "lda #0"), ("", "sta k", "the frames"))
    L += emptied("SBCOLL")
    L += A(("loop", "jsr frame"),
           ("step", "lda SBCOLL", "once a frame, and kept"),
           ("", "sta hits"),
           ("", "ldx #1", "ball 1, then ball 0"),
           ("fa1", "lda moving,x"),
           ("", "beq fa3", "stopped already"),
           ("", "lda hits"),
           ("", "and ballbit,x"),
           ("", "beq fa2"),
           ("", "lda #0", "its bit: it met the floor, and stops"),
           ("", "sta moving,x"),
           ("", "beq fa3"),
           ("fa2", "lda ypos,x", f"no bit: {FALL} pixels further down"),
           ("", "clc"),
           ("", f"adc #{FALL}"),
           ("", "sta ypos,x"),
           ("", "txa"),
           ("", "asl"),
           ("", "tay", "2 n: its Y register"),
           ("", "lda ypos,x"),
           ("", "sta SP0Y,y"),
           ("fa3", "dex"),
           ("", "bpl fa1"),
           ("", "inc k"),
           ("stepped", "lda moving"),
           ("", "ora moving+1"),
           ("", "bne loop", "until both have stopped"))
    for n, (lab, r) in enumerate((("lrock", 3), ("lgrass", 4))):
        L += A(("", f"ldx #{r}"), ("", "ldy #21"), ("", "jsr at"), ("", "ldy #0"),
               ("", f"lda ypos+{n}"), ("", "jsr dec3"))
    L += A(("", "ldx #6"), ("", "ldy #9"), ("", "jsr at"), ("", "ldy #0"),
           ("", "lda k"), ("", "jsr dec3"))
    L += done17()
    L += [""]
    for lab, _r, _c, t in FLOOR_LABELS:
        L += text(lab, t)
    L += [asm_line("ballbit", "!byte %00000001, %00000010", "ball 0's bit, ball 1's"),
          asm_line("ground", "!byte " + ", ".join(f"${b:02x}" for b in GROUND_ROWS),
                   "grass in 01, earth in 10"),
          asm_line("", "!byte " + ", ".join(f"${b:02x}" for b in EARTH_ROWS), "earth")]
    return program(L, [CLS, FRAME, DEC3, G9.COPYROM, G8.ROWS, G8.PRINT])


# --- 17.3: the interrupt -----------------------------------------------------------------
IRQ_TITLES = {"irq_once": "the interrupt, and $d01e never read",
              "irq_lines": "the interrupt, $d01e read in it",
              "irq": "the interrupt, $d01e read at line 252"}
IRQ_LABELS = [("lcount", 3, 1, "interrupts so far:"),
              ("lthis", 5, 1, "this frame, on lines:")]
IRQ_ROW = 6
IRQ_MAX = 6
IRQ_INK = (WHITE, 6)            # white, blue


def irq_asm(name):
    in_handler, in_main = name == "irq_lines", name == "irq"
    what = {"irq_once": ["the collision interrupt, $D01E never read: the register",
                         "is never empty again, and only its first collision interrupts."],
            "irq_lines": ["the collision interrupt, and the handler reads $D01E: the",
                          "register is empty again at once, and the next line the balls",
                          "share interrupts again."],
            "irq": ["the collision interrupt, and the main loop reads $D01E at line",
                    "252: one interrupt a frame, on the first line the balls share."]}[name]
    L = head(name, ["two balls that touch;"] + what +
             ["Each interrupt turns the border white, or blue after a white one,",
              "from where the beam is, and keeps its line; at line 252 the border",
              "is grey again.",
              f"For {IRQ_FRAMES} frames the count and the lines are printed."])
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    for lab, r, c, _t in IRQ_LABELS:
        L += say(lab, r, c)
    L += balls([IRQ_A, IRQ_B])
    L += A(("", "lda #<irq", "the KERNAL jumps through $0314 (chapter 19)"),
           ("", "sta $0314"), ("", "lda #>irq"), ("", "sta $0315"),
           ("", "lda #0"), ("", "sta nirq"), ("", "sta count"), ("", "sta count+1"))
    L += emptied()
    L += A(("", "lda #%00000100", "bit 2: the sprite-sprite interrupt..."),
           ("", "sta IMR", "...on"),
           ("", "lda #$ff"), ("", "sta IRR", "nothing waiting"),
           ("", "cli"))
    L += set_left(IRQ_FRAMES)
    def main(label):
        m = A((label, f"lda #{GREY}"), ("", "sta BORDER", "the border grey again"))
        if in_main:
            m += A(("", "lda SSCOLL", "empty: the next collision interrupts"))
        return m
    L += [asm_line("loop", "jsr frame", "line 251, and its end")] + main("grey")
    L += A(("", "jsr show"),
           ("", "lda #0"), ("", "sta nirq"))
    L += run_for(IRQ_FRAMES, "loop")
    L += done17(hang=False)
    L += [asm_line("loop2", "jsr frame", "the same, without printing")] + main("")
    L += A(("", "lda #0"), ("", "sta nirq"), ("", "jmp loop2"))
    L += ["", "; ---- the handler: the KERNAL has saved A, X and Y",
          *A(("irq", "lda nirq", "the border white, blue, white...: from here"),
             ("", "and #1"),
             ("", "tax"),
             ("", "lda irqink,x"),
             ("", "sta BORDER"),
             ("", "ldx nirq"),
             ("", f"cpx #{IRQ_MAX}"),
             ("", "bcs ir1", f"room for {IRQ_MAX} lines"),
             ("", "lda RASTER"),
             ("", "sta lines,x", "the line, in this frame"),
             ("", "inc nirq"),
             ("ir1", "inc count"),
             ("", "bne ir2"),
             ("", "inc count+1"))]
    if in_handler:
        L += A(("ir2", "lda SSCOLL", "empty: the next collision interrupts"),
               ("", "lda #%00000100"))
    else:
        L += A(("ir2", "lda #%00000100"))
    L += A(("", "sta IRR", "bit 2 acknowledged"),
           ("", f"jmp ${KERNAL_END:04x}", "the KERNAL: Y, X, A back, and RTI"))
    L += ["", f"; ---- show: the count, and this frame's lines, on rows 3 and {IRQ_ROW}",
          *A(("show", "lda count"), ("", "sta $02"), ("", "lda count+1"), ("", "sta $03"),
             ("", "ldx #3"), ("", "ldy #20"), ("", "jsr at"), ("", "jsr dec16"),
             ("", f"ldx #{IRQ_ROW}"), ("", "ldy #0"), ("", "jsr at"),
             ("", "ldy #39"), ("", "lda #$20", "the row emptied..."),
             ("sh1", "sta ($fd),y"), ("", "dey"), ("", "bpl sh1"),
             ("", "ldy #1", "...and a line every five cells"),
             ("", "ldx #0"),
             ("sh2", "cpx nirq"),
             ("", "beq sh3"),
             ("", "lda lines,x"),
             ("", "stx k"),
             ("", "jsr dec3"),
             ("", "iny"), ("", "iny"),
             ("", "ldx k"),
             ("", "inx"),
             ("", "bne sh2"),
             ("sh3", "rts"))]
    L += ["", *text("title", IRQ_TITLES[name])]
    for lab, _r, _c, t in IRQ_LABELS:
        L += text(lab, t)
    L += [asm_line("irqink", f"!byte {IRQ_INK[0]}, {IRQ_INK[1]}",
                   "the border after an even interrupt, an odd one")]
    return program(L, [CLS, FRAME, DEC3, G8.ROWS, G8.PRINT])


# --- 17.4: boxes --------------------------------------------------------------------------
def box_places():
    out = []
    for x, (_n, dx, dy) in zip(BOX_X, BOX_PAIRS):
        out += [(x, BOX_Y), (x + dx, BOX_Y + dy)]
    return out


def box_meets(dx, dy, size):
    return abs(dx) < size[0] and abs(dy) < size[1]


BOX_LABELS = ([("title", 1, 1, "four pairs: $d01e, and two boxes")]
              + [(f"lpair{k}", 15, c, n) for k, (c, (n, _x, _y)) in
                 enumerate(zip(BOX_COLS, BOX_PAIRS))]
              + [("lchip", BOX_ROWS[0], 33, "$d01e"),
                 ("lbig", BOX_ROWS[1], 33, "24 x 21"),
                 ("lsmall", BOX_ROWS[2], 33, "12 x 12")])

BOXES = f"""
; ---- boxes: for each pair, sprites 2k and 2k + 1, do their boxes meet?
; ---- They do if X differs by less than `wide` and Y by less than `high`.
; ---- A: a bit for each pair that met, pair 0 in bit 0
boxes   lda #0
        sta found
        ldx #3                  ; pair 3 first
bx1     txa
        asl
        asl
        tay                     ; 4 k: sprite 2k's X register, from $d000
        lda SP0X,y
        sec
        sbc SP0X+2,y            ; X of one less X of the other...
        bcs bx2
        eor #$ff                ; ...and if that went below 0, 0 less it
        adc #1
bx2     cmp wide
        bcs bx4                 ; too far apart across
        lda SP0Y,y
        sec
        sbc SP0Y+2,y            ; the same with Y
        bcs bx3
        eor #$ff
        adc #1
bx3     cmp high
        bcs bx4                 ; too far apart up and down
        lda found
        ora pairbit,x           ; the boxes meet
        sta found
bx4     dex
        bpl bx1
        lda found
        rts
pairbit !byte %0001, %0010, %0100, %1000
"""


def box_answers():
    """(the chip, the big boxes, the small ones): a bit for each pair"""
    chip = sscoll(box_places())
    pairs = [(chip >> (2 * k)) & 3 == 3 for k in range(4)]
    assert all((chip >> (2 * k)) & 3 in (0, 3) for k in range(4))
    return ([int(p) for p in pairs],
            [int(box_meets(dx, dy, BOX_BIG)) for _n, dx, dy in BOX_PAIRS],
            [int(box_meets(dx, dy, BOX_SMALL)) for _n, dx, dy in BOX_PAIRS])


def boxes_asm():
    chip, big_, small_ = box_answers()
    assert chip == [1, 1, 0, 0] and big_ == [1, 1, 1, 1] and small_ == [1, 0, 0, 0]
    L = head("boxes", ["four pairs of balls: deep in each other, edge to edge, corner to",
                       "corner, and one above the other with a gap. Every frame $D01E is",
                       "read once, and two box tests run on the four pairs: the sprite's",
                       f"own box, {BOX_BIG[0]} x {BOX_BIG[1]}, and a smaller one, "
                       f"{BOX_SMALL[0]} x {BOX_SMALL[1]}.",
                       "Under each pair, yes or no for each of the three."])
    L += quiet()
    L += scene()
    for lab, r, c, _t in BOX_LABELS:
        L += say(lab, r, c)
    L += balls(box_places())
    L += emptied()
    L += set_left(BOX_FRAMES)
    L += A(("loop", "jsr frame"),
           ("step", "lda SSCOLL", "the chip: once a frame"),
           ("", "sta chip"),
           ("box", f"lda #{BOX_BIG[0]}", "the sprite's own box"), ("", "sta wide"),
           ("", f"lda #{BOX_BIG[1]}"), ("", "sta high"),
           ("", "jsr boxes"), ("", "sta big"),
           ("half", f"lda #{BOX_SMALL[0]}", "a smaller box"), ("", "sta wide"),
           ("", f"lda #{BOX_SMALL[1]}"), ("", "sta high"),
           ("", "jsr boxes"), ("", "sta small"),
           ("boxed", "nop"))
    L += run_for(BOX_FRAMES, "loop")
    L += ["; ---- the answers: yes or no under each pair, three rows",
          *A(("", "ldx #3"),
             ("an1", "stx k"),
             ("", "lda chip", "the chip: both bits of the pair"),
             ("", "and chipbits,x"),
             ("", "cmp chipbits,x"),
             ("", "jsr yesno"),
             ("", f"ldx #{BOX_ROWS[0]}"), ("", "jsr answer"),
             ("", "ldx k"),
             ("", "lda big"), ("", "and pairbit,x"), ("", "cmp pairbit,x"),
             ("", "jsr yesno"),
             ("", f"ldx #{BOX_ROWS[1]}"), ("", "jsr answer"),
             ("", "ldx k"),
             ("", "lda small"), ("", "and pairbit,x"), ("", "cmp pairbit,x"),
             ("", "jsr yesno"),
             ("", f"ldx #{BOX_ROWS[2]}"), ("", "jsr answer"),
             ("", "ldx k"),
             ("", "dex"),
             ("", "bpl an1"))]
    L += done17()
    L += ["", "; ---- yesno: Z set (equal) -> the text yes, else no, in $fb/$fc",
          *A(("yesno", "beq yn1"),
             ("", "lda #<no"), ("", "sta $fb"), ("", "lda #>no"), ("", "sta $fc"), ("", "rts"),
             ("yn1", "lda #<yes"), ("", "sta $fb"), ("", "lda #>yes"), ("", "sta $fc"),
             ("", "rts")),
          "", "; ---- answer: the text at $fb/$fc on row X, under pair k",
          *A(("answer", "ldy k"), ("", "lda pcol,y"), ("", "tay"), ("", "jmp print"))]
    L += [""]
    for lab, _r, _c, t in BOX_LABELS:
        L += text(lab, t)
    L += [*text("yes", "yes"), *text("no", "no "),
          asm_line("chipbits", "!byte %00000011, %00001100, %00110000, %11000000",
                   "the pair's two sprites"),
          asm_line("pcol", "!byte " + ", ".join(str(c) for c in BOX_COLS),
                   "each pair's column")]
    return program(L, [CLS, FRAME, BOXES, G8.ROWS, G8.PRINT])


# --- 17.5: tiles --------------------------------------------------------------------------
def level():
    """{(row, column)} of every reversed space"""
    cells = set()
    for r, c0, c1 in PLATFORMS:
        cells |= {(r, c) for c in range(c0, c1 + 1)}
    for c, r0, r1 in WALLS:
        cells |= {(r, c) for r in range(r0, r1 + 1)}
    return cells


def tiles_walk(frames):
    """the ball's walk in Python, with the program's own arithmetic: (X, Y,
    way) after each frame, and the cells it stood on and turned at"""
    cells = level()
    x, y, d = TILE_X0, tile_y(TILE_ROW0), 1
    stood, turned, path = [], [], []
    for _ in range(frames):
        edge = x + d + (RIGHT_EDGE if d > 0 else LEFT_EDGE)
        cell = ((y + 1 + MIDDLE - 51) >> 3, (edge - 24) >> 3)
        if cell in cells:
            d = -d
            turned.append(cell)
        else:
            x += d
        cell = ((y + TILE_FALL + 1 + FOOT_Y - 51) >> 3, (x + FOOT_X - 24) >> 3)
        if cell in cells:
            y = tile_y(cell[0])
            stood.append(cell)
        else:
            y += TILE_FALL
        path.append((x, y, d))
    return path, stood, turned


TILE_LABELS = [("title", 1, 1, "the cell under the foot, the cell ahead")]


def tiles_asm():
    path, stood, turned = tiles_walk(TILE_FRAMES)
    assert all(24 <= x and x + 24 < 256 for x, _y, _d in path)
    L = head("tiles", ["a ball walks one pixel a frame on platforms of reversed spaces.",
                       "Every frame it looks at the cell ahead of it, level with its",
                       "middle: a reversed space there is a wall, and it turns. Then at",
                       f"the cell under its foot, {TILE_FALL} pixels further down: a reversed",
                       "space there is a floor, and the ball stands on its top line;",
                       f"anything else, and it falls {TILE_FALL} pixels. The cells it stood on",
                       "turn yellow, the cells it turned at red."])
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += A(("", "ldx #0", "the level: runs of reversed spaces"),
           ("lv1", "lda runs,x", "the row..."),
           ("", "bmi lv3", "($ff: the end)"),
           ("", "sta row"),
           ("", "lda runs+1,x", "...the first column..."),
           ("", "sta col"),
           ("", "lda runs+2,x", "...and how many"),
           ("", "sta k"),
           ("", "stx rest"),
           ("lv2", "ldx row"),
           ("", "ldy col"),
           ("", "jsr at"),
           ("", "ldy #0"),
           ("", f"lda #{TILE}"),
           ("", "sta ($fd),y"),
           ("", "ldx row"),
           ("", "ldy col"),
           ("", "jsr atcol"),
           ("", "ldy #0"),
           ("", f"lda #{TILE_INK}"),
           ("", "sta ($fd),y"),
           ("", "inc col"),
           ("", "dec k"),
           ("", "bne lv2"),
           ("", "ldx rest"),
           ("", "inx"), ("", "inx"), ("", "inx"),
           ("", "bne lv1"))
    L += [asm_line("lv3", "nop")]
    L += balls([(TILE_X0, tile_y(TILE_ROW0))])
    L += A(("", f"lda #{TILE_X0}"), ("", "sta bx"),
           ("", f"lda #{tile_y(TILE_ROW0)}"), ("", "sta by"),
           ("", "lda #1", "to the right"), ("", "sta dir"))
    L += set_left(TILE_FRAMES)
    L += A(("loop", "jsr frame"),
           ("step", "lda by", "across: the cell ahead, level with the middle"),
           ("", "sec"),
           ("", f"sbc #{51 - 1 - MIDDLE}", f"Y + 1 + {MIDDLE} - 51: the middle's line, in the window"),
           ("", "lsr"), ("", "lsr"), ("", "lsr"),
           ("", "sta row"),
           ("", "lda dir"),
           ("", "bmi tl1"),
           ("", "lda bx", "right: the next X, + the right edge"),
           ("", "clc"),
           ("", f"adc #1+{RIGHT_EDGE}"),
           ("", "jmp tl2"),
           ("tl1", "lda bx", "left: the next X, + the left edge"),
           ("", "clc"),
           ("", f"adc #{LEFT_EDGE}-1"),
           ("tl2", "sec"),
           ("", "sbc #24", "the window's first column is X 24"),
           ("", "lsr"), ("", "lsr"), ("", "lsr"),
           ("", "sta col"),
           ("", "jsr look"),
           ("", "bne tl3"),
           ("", "lda dir", "a wall: the other way..."),
           ("", "eor #$ff"),
           ("", "clc"),
           ("", "adc #1"),
           ("", "sta dir"),
           ("", f"lda #{RED}", "...and the wall red"),
           ("", "jsr paint"),
           ("", "jmp tl4"),
           ("tl3", "lda bx", "no wall: one pixel on"),
           ("", "clc"),
           ("", "adc dir"),
           ("", "sta bx"),
           ("tl4", "lda by", "down: the cell under the foot, if it fell"),
           ("", "clc"),
           ("", f"adc #{TILE_FALL}+1+{FOOT_Y}-51"),
           ("", "lsr"), ("", "lsr"), ("", "lsr"),
           ("", "sta row"),
           ("", "lda bx"),
           ("", "sec"),
           ("", f"sbc #24-{FOOT_X}", f"X + {FOOT_X} - 24: the foot's column"),
           ("", "lsr"), ("", "lsr"), ("", "lsr"),
           ("", "sta col"),
           ("", "jsr look"),
           ("", "bne tl5"),
           ("", "lda row", "a floor: stand on its top line"),
           ("", "asl"), ("", "asl"), ("", "asl"),
           ("", "clc"),
           ("", f"adc #51-1-{FOOT_Y}-1"),
           ("", "sta by"),
           ("", f"lda #{YELLOW}", "and the cell yellow"),
           ("", "jsr paint"),
           ("", "jmp tl6"),
           ("tl5", "lda by", "no floor: fall"),
           ("", "clc"),
           ("", f"adc #{TILE_FALL}"),
           ("", "sta by"),
           ("tl6", "lda bx", "to the chip"),
           ("", "sta SP0X"),
           ("", "lda by"),
           ("", "sta SP0Y"),
           ("stepped", "nop"))
    L += run_for(TILE_FRAMES, "loop", far=True)
    L += done17()
    L += ["", "; ---- look: Z set if the cell at row, col is a reversed space",
          *A(("look", "ldx row"), ("", "ldy col"), ("", "jsr at"),
             ("", "ldy #0"), ("", "lda ($fd),y"), ("", f"cmp #{TILE}"), ("", "rts")),
          "", "; ---- paint: the cell at row, col in the colour in A",
          *A(("paint", "pha"), ("", "ldx row"), ("", "ldy col"), ("", "jsr atcol"),
             ("", "ldy #0"), ("", "pla"), ("", "sta ($fd),y"), ("", "rts")),
          "", "; ---- atcol: the Color RAM cell at row X, column Y -> ($fd/$fe)",
          *A(("atcol", "tya"), ("", "clc"), ("", "adc rowlo,x"), ("", "sta $fd"),
             ("", "lda colhi,x"), ("", "adc #0"), ("", "sta $fe"), ("", "rts"))]
    runs = []
    for r, c0, c1 in PLATFORMS:
        runs.append((r, c0, c1 - c0 + 1, f"row {r}, columns {c0}-{c1}"))
    for c, r0, r1 in WALLS:
        for r in range(r0, r1 + 1):
            runs.append((r, c, 1, f"a wall at column {c}" if r == r0 else ""))
    L += ["", *text("title", TILE_LABELS[0][3])]
    for k, (r, c, n, note) in enumerate(runs):
        L += [asm_line("runs" if k == 0 else "", f"!byte {r}, {c}, {n}", note)]
    L += [asm_line("", "!byte $ff")]
    return program(L, [CLS, FRAME, G8.ROWS, G8.PRINT])


# --- Where it breaks -----------------------------------------------------------------------
def collide_asm(name):
    kept_ = name == "kept"
    assert sscoll(TWICE) == 0x0F
    L = head(name, ["four balls, 0 on 2 and 1 on 3. Every frame the program asks",
                    "whether ball 0 was hit, and turns it red, then whether ball 1 was",
                    "hit, and turns it red."] +
             (["$D01E is read once, kept, and both bits are tested in the copy."]
              if kept_ else
              ["It reads $D01E for each question: the first read empties the",
               "register, and the second finds nothing."]))
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += say("lfirst", 3, 1)
    if not kept_:
        L += say("lsecond", 4, 1)
    L += balls(TWICE)
    L += emptied()
    L += set_left(TWICE_FRAMES)
    if kept_:
        L += A(("loop", "jsr frame"),
               ("step", "lda SSCOLL", "once a frame..."),
               ("", "sta hits", "...and kept"),
               ("", "and #%00000001", "ball 0?"),
               ("", "beq kp1"),
               ("", f"lda #{RED}"),
               ("", "sta SP0COL"),
               ("kp1", "lda hits", "ball 1? the copy again"),
               ("", "and #%00000010"),
               ("", "beq stepped"),
               ("", f"lda #{RED}"),
               ("", "sta SP0COL+1"),
               ("stepped", "nop"))
    else:
        L += A(("loop", "jsr frame"),
               ("step", "lda SSCOLL", "ball 0? read..."),
               ("", "sta hits"),
               ("", "and #%00000001"),
               ("", "beq tw1"),
               ("", f"lda #{RED}"),
               ("", "sta SP0COL"),
               ("tw1", "lda SSCOLL", "ball 1? read again: empty"),
               ("", "sta second"),
               ("", "and #%00000010"),
               ("", "beq stepped"),
               ("", f"lda #{RED}"),
               ("", "sta SP0COL+1"),
               ("stepped", "nop"))
    L += run_for(TWICE_FRAMES, "loop")
    L += show_bin(3, 16, "hits")
    if not kept_:
        L += show_bin(4, 16, "second")
    L += done17()
    L += ["", *text("title", f"{name}: is ball 0 hit? is ball 1?"),
          *text("lfirst", "first read:   %" if not kept_ else "the one read: %")]
    if not kept_:
        L += text("lsecond", "second read:  %")
    return program(L, [CLS, FRAME, BIN8, G8.ROWS, G8.PRINT])


PROGRAMS = ["when", "whom1", "whom2", "floor", "irq_once", "irq_lines", "irq", "boxes",
            "tiles", "twice", "kept"]


def sources():
    return {"when.asm": when_asm(), "whom1.asm": whom_asm("whom1"),
            "whom2.asm": whom_asm("whom2"), "floor.asm": floor_asm(),
            "irq_once.asm": irq_asm("irq_once"), "irq_lines.asm": irq_asm("irq_lines"),
            "irq.asm": irq_asm("irq"), "boxes.asm": boxes_asm(), "tiles.asm": tiles_asm(),
            "twice.asm": collide_asm("twice"), "kept.asm": collide_asm("kept")}


def shapes_text():
    out = ["; shapes.txt -- chapter 17: the ball of chapter 16, block "
           f"{BALL}, ${SHAPES:04x}-${SHAPES + 63:04x}",
           "; in bank 0. Drawn by gen17.py, not by hand; tools/sprites.py turns it",
           "; into shapes.bin.", "", f"sprite {BALL} ball", *G16.ball_rows(), ""]
    return "\n".join(out)


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    with open(os.path.join(HERE, "shapes.txt"), "w") as f:
        f.write(shapes_text())
    tool = os.path.join(ROOT, "tools", "sprites.py")
    subprocess.run([sys.executable, tool, "shapes.txt", "-o", "shapes.bin"], cwd=HERE, check=True)
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
