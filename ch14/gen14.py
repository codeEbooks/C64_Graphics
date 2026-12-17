#!/usr/bin/env python3
"""gen14.py -- the shapes and the sources of chapter 14, "Sprite
fundamentals: shape, pointer, position, colour".

    python3 gen14.py

No source of this chapter is written by hand. Two shapes are drawn by hand,
in shapes.txt, the balloon and a solid block; the eight frames of a wheel
are drawn here, into wheels.txt. tools/sprites.py turns both into the bytes
the programs take in, shapes.bin and wheels.bin. The programs:

    viewer.asm   14.1: the balloon's 63 bytes as a grid of cells, a cell a
                 bit, with each row's three bytes in hexadecimal, and the
                 sprite itself beside them
    blocks.asm   14.2, 14.3: eight sprites, eight pointers, eight blocks: the
                 wheel's eight frames, turning, because every eighth frame
                 each pointer moves on one block; eight colours on black
    window.asm   14.4: eight solid sprites half out of the window: the
                 border is in front of them
    parked.asm   14.3, 14.4: eight sprites at seven heights, and off; for
                 each, a loop counts how many times it runs in a frame
    sixteen.asm  14.5: eight sprites, sixteen objects: the eight go down
                 the screen once they have been drawn
    where.asm    14.6: bank 3, and sprites from the places the processor
                 reaches with difficulty: under the I/O chips, under the
                 KERNAL ROM, the last block of memory, and the screen's own
                 last block, where the pointers are
    move.asm     14.4: a sprite moving right, X kept in nine bits
    broken.asm   Where it breaks: the same, with the ninth bit forgotten

Every picture a program shows is drawn by tools/vicmem.py from the memory
and the registers the monitor saves; meas14.py holds the photographs to it.
"""
import math
import os
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "ch11"))
import sprites as SP            # noqa: E402
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402

A, asm_line, HEAD, quiet, text, say = G8.A, G8.asm_line, G8.HEAD, G8.quiet, G8.text, G8.say
done14 = G11.done11
FRAME = """
; ---- frame: waits for line 251, the lower border, and for its end (chapter 13)
frame   lda #251
frw1    cmp RASTER
        bne frw1
frw2    cmp RASTER
        beq frw2
        rts
"""

# --- where the shapes are: bank 0, after the programs -------------------------
SHAPES = 0x3000                 # block 192: shapes.bin
BALLOON, SOLID = 192, 193
WHEEL = 200                     # blocks 200-207, $3200-$33ff: wheels.bin
WHEELS = 64 * WHEEL
POINTERS = 0x07F8               # the screen at $0400: its last eight bytes
assert WHEEL & 7 == 0           # the frames are 200 + n: n in the low three bits

# 14.1: the grid
GRID_ROW, GRID_COL = 2, 1       # the grid's first cell
HEX_COL = 31                    # the three bytes of each row
VIEW_X = 24 + 8 * 27            # the sprite beside the grid: column 27...
VIEW_Y = 50 + 8 * GRID_ROW      # ...and its top row on the grid's first line
CELL_ONE, CELL_ZERO = 160, 46   # a reversed space and a full stop

# 14.2, 14.3: eight wheels on black, from the brightest to the darkest
BLOCK_X = [32 + 40 * n for n in range(8)]
BLOCK_Y = 100
BLOCK_COLOURS = [1, 7, 3, 5, 14, 4, 2, 9]
BLOCK_ROW = 10                  # the pointers, printed under the wheels
BLOCK_COLS = [(x - 24) // 8 for x in BLOCK_X]
EVERY = 8                       # frames between two steps of the wheels

# 14.4: half out of the window
WINDOW = [(12, 40), (172, 40), (332, 40), (12, 140), (332, 140),
          (12, 240), (172, 240), (332, 240)]
WINDOW_COLOURS = [0, 2, 6, 5, 9, 11, 4, 8]

# 14.3, 14.4: the phases of parked.asm: None is $D015 = 0
PARKED = [None, 100, 56, 55, 50, 0, 250]
PARKED_X = [24 + 32 * n for n in range(8)]
COUNT_LINE = 240                # a frame is counted from line 241 to line 240

# 14.5: two rows of eight
ROW_A, ROW_B = 70, 150
SIXTEEN_X = BLOCK_X
COLOURS_A = [1, 7, 3, 5, 15, 13, 10, 12]
COLOURS_B = [7, 1, 13, 3, 10, 15, 5, 14]
SWITCH_LINE = ROW_A + 22        # the first line after the top row's last

# 14.6: bank 3
BANK3 = 0b00                    # $DD00 bits 0-1, inverted: $c000-$ffff
VSCREEN = 0xC000                # the screen at $0000 of the bank...
VFONT = 0xC800                  # ...the glyphs at $0800: a copy of the ROM's set 1
MEMPTR_BANK3 = 0x02
WHERE = [(0xC400, "c400", "free RAM"), (0xD000, "d000", "under the I/O chips"),
         (0xE000, "e000", "under the KERNAL ROM"), (0xFFC0, "ffc0", "the last block"),
         (0xC3C0, "c3c0", "the screen's last block")]
WHERE_X = [40 + 56 * n for n in range(5)]
WHERE_Y = 110
WHERE_COLOURS = [1, 7, 3, 13, 10]
WHERE_ROW = 12                  # the addresses, under the sprites

# 14.4 and Where it breaks
MOVE_START = 200
MOVE_STEP = 2
MOVE_END = 344                  # back to 0 from here: X 344 is out of the window
MOVE_Y = 120
MOVE_COLOUR = 7


def wheel_frames():
    """the wheel's eight frames, 45 degrees apart: a rim, four spokes, a hub,
    and a dot on the rim by spoke 0, so that the eight are all different"""
    cx, cy = 11.5, 10.0
    frames = []
    for k in range(8):
        a = math.radians(45 * k)
        rows = []
        for y in range(SP.H):
            row = ""
            for x in range(SP.W):
                dx, dy = x - cx, y - cy
                r = math.hypot(dx, dy)
                on = 8.4 <= r <= 10.3 or r <= 2.2
                for s in range(4):
                    b = a + math.radians(90 * s)
                    along = dx * math.cos(b) + dy * math.sin(b)
                    across = -dx * math.sin(b) + dy * math.cos(b)
                    if 0 <= along <= 9 and abs(across) <= 0.75:
                        on = True
                mx, my = cx + 6.2 * math.cos(a), cy + 6.2 * math.sin(a)
                if math.hypot(x - mx, y - my) <= 1.6:
                    on = True
                row += "#" if on else "."
            rows.append(row)
        frames.append(rows)
    return frames


def wheels_text():
    out = ["; wheels.txt -- chapter 14: the eight frames of a wheel, 45 degrees apart,",
           "; for blocks 200-207, $3200-$33ff in bank 0. Drawn by gen14.py, not by",
           "; hand; tools/sprites.py turns it into wheels.bin.", ""]
    for k, rows in enumerate(wheel_frames()):
        out.append(f"sprite {WHEEL + k} wheel {45 * k}")
        out += rows
        out.append("")
    return "\n".join(out)


def shapes():
    """{block: 63 bytes} of both files"""
    out = {}
    for name in ("shapes.txt", "wheels.txt"):
        _first, sp = SP.parse_text(open(os.path.join(HERE, name)).read(), name)
        out.update({b: d for b, _l, d in sp})
    return out


# --- the sources -------------------------------------------------------------
ZP = """
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; viewer: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
n       = $0c                   ; the sprite being printed
rest    = $0d                   ; dec3: what is left of the number
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; parked: the phase
cnt     = $10                   ; parked: passes of the loop, $10/$11
xlo     = $12                   ; move: X, nine bits, $12/$13
xhi     = $13
"""

EQU = f"""
SHAPES  = ${SHAPES:04x}                 ; block {BALLOON}: the balloon, then the solid block
WHEELS  = ${WHEELS:04x}                 ; blocks {WHEEL}-{WHEEL + 7}: the wheel's eight frames
POINTERS = SCREEN + $3f8        ; ${POINTERS:04x}: the screen kilobyte's last eight bytes
"""


def head(name, what):
    """the comment at the top, rewrapped to the book's 82 columns"""
    words = " ".join(w.strip() for w in what)
    L = textwrap.wrap(f"{name}.asm -- chapter 14: {words}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    return L + [HEAD.rstrip("\n"), EQU.strip("\n"), ZP.strip("\n")]


def shape_data():
    return ["", "; ---- the shapes, made by tools/sprites.py from shapes.txt and wheels.txt",
            "        * = SHAPES", '        !binary "shapes.bin"',
            "        * = WHEELS", '        !binary "wheels.bin"']


CLS = """
; ---- cls: a space in every cell, in the colour in ink. 1,000 cells: the
; ---- pointers, the screen's last eight bytes, are left alone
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

DEC3 = """
; ---- dec3: A, 0-255, as three digits at ($fd/$fe) + Y; Y moves on three
dec3    ldx #$2f                ; the screen code of "0", less one
d3h     inx                     ; hundreds: subtract until it goes below 0...
        sec
        sbc #100
        bcs d3h
        adc #100                ; ...and add back the one too many
        sta rest
        txa
        sta ($fd),y
        iny
        lda rest
        ldx #$2f
d3t     inx                     ; tens, the same way
        sec
        sbc #10
        bcs d3t
        adc #10
        sta rest
        txa
        sta ($fd),y
        iny
        lda rest                ; units
        ora #$30
        sta ($fd),y
        iny
        rts
"""


def colours_table(label, colours):
    return [asm_line(label, "!byte " + ", ".join(str(c) for c in colours))]


def xy_table(label, xs, ys):
    """X (low eight bits) and Y of eight sprites, as $d000-$d00f holds them"""
    pairs = []
    for x, y in zip(xs, ys):
        pairs += [f"<{x}", str(y)]
    return [asm_line(label, "!byte " + ", ".join(pairs[:8])),
            asm_line("", "!byte " + ", ".join(pairs[8:]))]


def msb(xs):
    return sum(1 << n for n, x in enumerate(xs) if x > 255)


def setup(table, colours, pointers, msb_bits, enable, comment):
    """the registers of eight sprites, from two tables"""
    if isinstance(pointers, str):
        pointers = [(pointers, "the pointer: which block")]
    rows = [("setp" if i == 0 else "", ins, c) for i, (ins, c) in enumerate(pointers)]
    L = A(("", "ldx #7", comment),
          *rows,
          ("", "sta POINTERS,x"),
          ("", f"lda {colours},x", "the colour: $d027 + n"),
          ("", "sta SP0COL,x"),
          ("", "dex"),
          ("", "bpl setp"),
          ("", "ldx #15", "X and Y: $d000 + 2n and $d001 + 2n"),
          ("setxy", f"lda {table},x"),
          ("", "sta SP0X,x"),
          ("", "dex"),
          ("", "bpl setxy"),
          ("", f"lda #%{msb_bits:08b}", "the ninth bits of X"),
          ("", "sta MSIGX"),
          ("", f"lda #%{enable:08b}", "on"),
          ("", "sta SPENA"))
    return L


def scene(background, border, ink):
    return A(("", f"lda #{background}"), ("", "sta BACKGROUND"),
             ("", f"lda #{border}"), ("", "sta BORDER"),
             ("", f"lda #{ink}"), ("", "sta ink"), ("", "jsr cls"))


# --- 14.1 --------------------------------------------------------------------
VIEW_TITLE = f"block {BALLOON} at ${SHAPES:04x}: 21 rows of 3 bytes"


def viewer_asm():
    L = head("viewer", [f"the balloon's 63 bytes, block {BALLOON}, as a grid: a cell a",
                        "bit, a reversed space for a 1 and a full stop for a 0, row by row,",
                        "with each row's three bytes in hexadecimal beside it; and the",
                        "sprite itself, from the same bytes, at the grid's right."])
    L += quiet()
    L += A(("", "jsr page", "black on white, a grey border (chapter 8)"))
    L += say("title", 0, GRID_COL)
    L += A(("", "lda #0"), ("", "sta row"), ("", "sta off"),
           ("vrow", "ldx row", f"the screen row: {GRID_ROW} + the sprite's row"),
           *[("", "inx")] * GRID_ROW,
           ("", f"ldy #{GRID_COL}"),
           ("", "jsr at", "($fd/$fe): the row's first cell"),
           ("", "ldy #0"),
           ("", "lda #3", "three bytes a row"),
           ("", "sta nbyte"),
           ("vbyte", "ldx off"),
           ("", "lda SHAPES,x", "the next byte of the shape..."),
           ("", "sta bits"),
           ("", "ldx #8", "...bit 7 first: the leftmost pixel"),
           ("vbit", "asl bits", "the bit into the carry"),
           ("", f"lda #{CELL_ZERO}", "a 0: a full stop"),
           ("", "bcc vput"),
           ("", f"lda #{CELL_ONE}", "a 1: a reversed space"),
           ("vput", "sta ($fd),y"),
           ("", "iny"),
           ("", "dex"),
           ("", "bne vbit"),
           ("", "inc off"),
           ("", "dec nbyte"),
           ("", "bne vbyte"),
           ("", f"ldy #{HEX_COL - GRID_COL}", f"column {HEX_COL}: the row's bytes"),
           ("", "lda off"),
           ("", "sec"),
           ("", "sbc #3"),
           ("", "sta k"),
           ("vhex", "ldx k"),
           ("", "lda SHAPES,x"),
           ("", "jsr hex8", "two digits; X is lost, Y moves on two"),
           ("", "iny", "a space"),
           ("", "inc k"),
           ("", "lda k"),
           ("", "cmp off"),
           ("", "bne vhex"),
           ("", "inc row"),
           ("", "lda row"),
           ("", "cmp #21"),
           ("", "bne vrow"),
           ("sprite", f"lda #{BALLOON}", "the same bytes as a sprite: sprite 0's pointer"),
           ("", "sta POINTERS"),
           ("", "lda #0", "black"),
           ("", "sta SP0COL"),
           ("", f"lda #{VIEW_X}", "X: column 27"),
           ("", "sta SP0X"),
           ("", "lda #0", "the ninth bit of X: 0"),
           ("", "sta MSIGX"),
           ("", f"lda #{VIEW_Y}", "Y: the top row on the grid's first line"),
           ("", "sta SP0Y"),
           ("", "lda #%00000001", "sprite 0 on"),
           ("", "sta SPENA"))
    L += done14()
    L += ["", *text("title", VIEW_TITLE)]
    L += [G8.routines(G8.PAGE, G8.ROWS, G8.PRINT).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 14.2, 14.3 --------------------------------------------------------------
BLOCKS_TITLE = "eight sprites, eight pointers"


def numbers_routine(rowno, cols_label, source):
    return A(("numbers", "ldx #0", f"the eight values at {source}, under the sprites"),
             ("num1", "stx n"),
             ("", f"ldy {cols_label},x"),
             ("", f"ldx #{rowno}"),
             ("", "jsr at"),
             ("", "ldx n"),
             ("", f"lda {source},x"),
             ("", "ldy #0"),
             ("", "jsr dec3"),
             ("", "ldx n"),
             ("", "inx"),
             ("", "cpx #8"),
             ("", "bne num1"),
             ("", "rts"))


def blocks_asm():
    L = head("blocks", ["eight sprites, each with its own pointer, showing the eight frames",
                        f"of a wheel, blocks {WHEEL}-{WHEEL + 7}; every {EVERY}th frame each "
                        f"pointer moves on one block, {WHEEL + 7} back to {WHEEL},",
                        "and the wheels turn. Under each wheel, its pointer. Eight colours",
                        "on black, from the brightest to the darkest."])
    L += quiet()
    L += scene(0, 12, 1)
    L += say("title", 2, 1)
    L += setup("places", "colours", [("txa", "the pointer: which block,"),
                                      (f"ora #{WHEEL}", f"{WHEEL} + n")],
               msb(BLOCK_X), 0xFF, f"sprite n: block {WHEEL} + n, its colour, its place")
    L += A(("", "jsr numbers"))
    L += done14(hang=False)
    L += A(("loop", f"lda #{EVERY}", f"{EVERY} frames..."),
           ("", "sta wait"),
           ("lwait", "jsr frame"),
           ("", "dec wait"),
           ("", "bne lwait"),
           ("step", "ldx #7", "...then every pointer one block on"),
           ("stp1", "lda POINTERS,x"),
           ("", "clc"),
           ("", "adc #1"),
           ("", "and #%00000111", f"{WHEEL + 7} + 1 = {WHEEL + 8}: back to {WHEEL}"),
           ("", f"ora #{WHEEL}"),
           ("", "sta POINTERS,x"),
           ("", "dex"),
           ("", "bpl stp1"),
           ("", "jsr numbers"),
           ("stepped", "jmp loop"))
    L += ["", *text("title", BLOCKS_TITLE)]
    L += xy_table("places", BLOCK_X, [BLOCK_Y] * 8)
    L += colours_table("colours", BLOCK_COLOURS)
    L += [asm_line("cols", "!byte " + ", ".join(str(c) for c in BLOCK_COLS))]
    L += [""] + numbers_routine(BLOCK_ROW, "cols", "POINTERS")
    L += [G8.routines(CLS, DEC3, FRAME, G8.ROWS, G8.PRINT).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 14.4 --------------------------------------------------------------------
def window_asm():
    xs, ys = [p[0] for p in WINDOW], [p[1] for p in WINDOW]
    L = head("window", ["eight solid sprites placed half out of the window, at its",
                        "four corners and in the middle of its four sides: the border",
                        "is drawn in front of them."])
    L += quiet()
    L += scene(1, 12, 1)
    L += setup("places", "colours", f"lda #{SOLID}", msb(xs), 0xFF,
               "eight solid sprites, eight colours")
    L += done14()
    L += [""] + xy_table("places", xs, ys) + colours_table("colours", WINDOW_COLOURS)
    L += [G8.routines(CLS).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


def parked_asm():
    n = len(PARKED)
    L = head("parked", [f"eight sprites at {n - 1} heights, and switched off: for each, a loop",
                        "of 17 cycles counts how many times it runs between line",
                        f"{COUNT_LINE + 1} and line {COUNT_LINE} of the next frame. What "
                        "the sprites take from the processor, the count loses."])
    L += quiet()
    L += setup("places", "colours", f"lda #{SOLID}", msb(PARKED_X), 0x00,
               "eight solid sprites, still off")
    L += A(("", "ldx #0", "phase 0"),
           ("phase", "stx ph"),
           ("", "lda heights,x", "every sprite at this height..."),
           ("", "ldy #14"),
           ("pset", "sta SP0Y,y"),
           ("", "dey"),
           ("", "dey"),
           ("", "bpl pset"),
           ("", "lda enable,x", "...and on, or off"),
           ("", "sta SPENA"),
           ("", "jsr frame", "two whole frames like this..."),
           ("", "jsr frame"),
           ("", "jsr count", "...then one counted"),
           ("", "lda ph"),
           ("", "asl"),
           ("", "tax"),
           ("", "lda cnt"),
           ("", "sta counts,x"),
           ("", "lda cnt+1"),
           ("", "sta counts+1,x"),
           ("", "ldx ph"),
           ("", "inx"),
           ("", f"cpx #{n}"),
           ("", "bne phase"))
    L += done14()
    L += ["", "; ---- count: passes of a 17-cycle loop from the start of line "
          f"{COUNT_LINE + 1} to the",
          f"; ---- start of line {COUNT_LINE} of the next frame, in cnt/cnt+1",
          *A(("count", "lda #0"),
             ("", "sta cnt"),
             ("", "sta cnt+1"),
             ("", f"lda #{COUNT_LINE}"),
             ("cw1", "cmp RASTER", f"wait for line {COUNT_LINE}..."),
             ("", "bne cw1"),
             ("cw2", "cmp RASTER", "...and for its end"),
             ("", "beq cw2"),
             ("cloop", "inc cnt", "5 cycles"),
             ("", "bne cnext", "3 (2, and 5 more once in 256 passes)"),
             ("", "inc cnt+1"),
             ("cnext", "lda RASTER", "4"),
             ("", f"cmp #{COUNT_LINE}", "2"),
             ("", "bne cloop", "3: 17 cycles a pass"),
             ("", "rts"))]
    heights = [0 if y is None else y for y in PARKED]
    enable = [0 if y is None else 0xFF for y in PARKED]
    L += ["", asm_line("heights", "!byte " + ", ".join(str(y) for y in heights),
                       "Y of all eight, phase by phase"),
          asm_line("enable", "!byte " + ", ".join(f"${e:02x}" for e in enable),
                   "$d015: phase 0 has them off"),
          asm_line("counts", f"!fill {2 * n}, 0", "the counts, two bytes each")]
    L += xy_table("places", PARKED_X, [100] * 8) + colours_table("colours", [1] * 8)
    L += [G8.routines(FRAME).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 14.5 --------------------------------------------------------------------
def sixteen_asm():
    L = head("sixteen", ["eight sprites, sixteen objects. In the lower border every frame",
                         f"the eight become balloons at Y {ROW_A}; once the chip has drawn "
                         f"them, from line {SWITCH_LINE},",
                         f"they become the wheel's frames at Y {ROW_B}, lower down. No "
                         "interrupts: the program waits for the lines itself."])
    L += quiet()
    L += scene(0, 12, 1)
    L += setup("places", "cola", f"lda #{BALLOON}", msb(SIXTEEN_X), 0xFF,
               "the eight sprites: their X stays")
    L += done14(hang=False)
    L += A(("loop", "jsr frame", "line 252, the lower border"),
           ("rowa", "ldx #7", f"the top row: balloons at Y {ROW_A}"),
           ("ra1", f"lda #{BALLOON}"),
           ("", "sta POINTERS,x"),
           ("", "lda cola,x"),
           ("", "sta SP0COL,x"),
           ("", "dex"),
           ("", "bpl ra1"),
           ("", f"lda #{ROW_A}"),
           ("", "ldx #14"),
           ("ra2", "sta SP0Y,x"),
           ("", "dex"),
           ("", "dex"),
           ("", "bpl ra2"),
           ("", f"lda #{SWITCH_LINE}", f"the top row's last line is {ROW_A + 21}: wait "
                                        f"for line {SWITCH_LINE}"),
           ("w2", "cmp RASTER"),
           ("", "bne w2"),
           ("rowb", "ldx #7", f"the same eight, the bottom row: wheels at Y {ROW_B}"),
           ("rb1", "txa"),
           ("", f"ora #{WHEEL}"),
           ("", "sta POINTERS,x"),
           ("", "lda colb,x"),
           ("", "sta SP0COL,x"),
           ("", "dex"),
           ("", "bpl rb1"),
           ("", f"lda #{ROW_B}"),
           ("", "ldx #14"),
           ("rb2", "sta SP0Y,x"),
           ("", "dex"),
           ("", "dex"),
           ("", "bpl rb2"),
           ("rowb_end", "jmp loop"))
    L += [""] + xy_table("places", SIXTEEN_X, [ROW_A] * 8)
    L += colours_table("cola", COLOURS_A) + colours_table("colb", COLOURS_B)
    L += [G8.routines(CLS, FRAME).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 14.6 --------------------------------------------------------------------
def where_asm():
    L = head("where", ["bank 3, and five sprites from five places of it: free RAM",
                       "at $c400; under the I/O chips at $d000, written with the I/O",
                       "switched out; under the KERNAL ROM at $e000, written straight",
                       "through it; the last block of memory, $ffc0, where the",
                       "processor's vectors are; and the screen's own last block, $c3c0,",
                       "whose last eight bytes are the pointers."])
    L += [f"VSCREEN = ${VSCREEN:04x}                 ; the screen the VIC-II reads, in bank 3",
          f"VFONT   = ${VFONT:04x}                 ; the glyphs: the ROM's set 1, copied"]
    L += quiet()
    L += A(("", "ldx #63", "the balloon, 64 bytes, to three places"),
           ("cp1", "lda SHAPES,x"),
           ("", "sta $c400,x", "free RAM"),
           ("", "sta $e000,x", "under the KERNAL ROM: a write goes to the RAM"),
           ("", "sta $ffc0,x", "the last block, the vectors' RAM included"),
           ("", "dex"),
           ("", "bpl cp1"),
           ("", "lda #$34", "all RAM: no I/O, no ROM; the interrupts are off"),
           ("", "sta $01"),
           ("", "ldx #63"),
           ("cp2", "lda SHAPES,x"),
           ("", "sta $d000,x", "the RAM under the VIC-II's own registers"),
           ("", "dex"),
           ("", "bpl cp2"),
           ("", "lda #$33", "the character ROM where the I/O was..."),
           ("", "sta $01"),
           ("", "ldy #8", "...and its set 1, 2 KB, copied for the screen"),
           ("", "ldx #0"),
           ("cp3", "lda $d000,x"),
           ("cp3d", "sta VFONT,x"),
           ("", "inx"),
           ("", "bne cp3"),
           ("", "inc cp3+2", "the next page, of both"),
           ("", "inc cp3d+2"),
           ("", "dey"),
           ("", "bne cp3"),
           ("", "lda #$37", "the I/O back"),
           ("", "sta $01"),
           ("", "ldx #0", "the screen: spaces..."),
           ("cls3", "lda #$20"),
           ("", "sta VSCREEN,x"),
           ("", "sta VSCREEN+$100,x"),
           ("", "sta VSCREEN+$200,x"),
           ("", "sta VSCREEN+$2e8,x"),
           ("", "lda #1", "...in white"),
           ("", "sta COLRAM,x"),
           ("", "sta COLRAM+$100,x"),
           ("", "sta COLRAM+$200,x"),
           ("", "sta COLRAM+$2e8,x"),
           ("", "inx"),
           ("", "bne cls3"))
    for k, (_a, label, _w) in enumerate(WHERE):
        col = (WHERE_X[k] - 24) // 8
        L += A(("", "ldx #3"),
               (f"lab{k}", f"lda addr{k},x", f"${label} under sprite {k}"),
               ("", f"sta VSCREEN+{40 * WHERE_ROW + col},x"),
               ("", "dex"),
               ("", f"bpl lab{k}"))
    L += A(("", "ldx #4", "five sprites: pointer, colour"),
           ("wp", "lda blocks,x"),
           ("", "sta VSCREEN+$3f8,x", "the pointers follow the screen"),
           ("", "lda colours,x"),
           ("", "sta SP0COL,x"),
           ("", "dex"),
           ("", "bpl wp"),
           ("", "ldx #9"),
           ("wxy", "lda places,x"),
           ("", "sta SP0X,x"),
           ("", "dex"),
           ("", "bpl wxy"),
           ("", f"lda #%{msb(WHERE_X):08b}", "the ninth bits of X"),
           ("", "sta MSIGX"),
           ("", "lda #0", "black"),
           ("", "sta BACKGROUND"),
           ("", "lda #12"),
           ("", "sta BORDER"),
           ("", "lda CIA2PRA"),
           ("", "and #%11111100"),
           ("", f"ora #%{BANK3:08b}", "bank 3: $c000-$ffff"),
           ("", "sta CIA2PRA"),
           ("", f"lda #${MEMPTR_BANK3:02x}", "the screen at $c000, the glyphs at $c800"),
           ("", "sta MEMPTR"),
           ("", "lda #%00011111", "five sprites on"),
           ("", "sta SPENA"))
    L += done14()
    L += [""]
    for k, (_a, label, _w) in enumerate(WHERE):
        L += [asm_line(f"addr{k}", f'!scr "{label}"')]
    blocks = [(a - 0xC000) // 64 for a, _l, _w in WHERE]
    L += [asm_line("blocks", "!byte " + ", ".join(str(b) for b in blocks),
                   "blocks of bank 3: $c000 + 64 x block")]
    L += colours_table("colours", WHERE_COLOURS)
    pairs = []
    for x in WHERE_X:
        pairs += [f"<{x}", str(WHERE_Y)]
    L += [asm_line("places", "!byte " + ", ".join(pairs))]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 14.4, Where it breaks ---------------------------------------------------
SETX = """
; ---- setx: sprite 0's X, nine bits, from xlo/xhi: the low eight to $d000,
; ---- the ninth to bit 0 of $d010, leaving the other seven sprites' bits alone
setx    lda xlo
        sta SP0X
        lda MSIGX
        and #%11111110          ; bit 0 cleared...
        ldy xhi
        beq setx0
        ora #%00000001          ; ...and set from X 256 on
setx0   sta MSIGX
        rts
"""

SHOWX = """
; ---- showx: the program's X, from xlo/xhi, and the chip's, read back from
; ---- $d000 and bit 0 of $d010, as numbers on rows 2 and 3
showx   lda xlo
        sta $02
        lda xhi
        sta $03
        ldx #2
        ldy #19
        jsr at
        jsr dec16
        lda SP0X
        sta $02
        lda MSIGX
        and #%00000001
        sta $03
        ldx #3
        ldy #19
        jsr at
        jmp dec16
"""

MOVE_LABELS = ("x in the program:", "x in the chip:")


def mover(name, what, broken):
    L = head(name, what)
    L += quiet()
    L += scene(0, 12, 1)
    L += say("lprog", 2, 1) + say("lchip", 3, 1)
    L += A(("", f"lda #{BALLOON}"), ("", "sta POINTERS"),
           ("", f"lda #{MOVE_COLOUR}"), ("", "sta SP0COL"),
           ("", f"lda #{MOVE_Y}"), ("", "sta SP0Y"),
           ("", f"lda #<{MOVE_START}", f"X starts at {MOVE_START}"), ("", "sta xlo"),
           ("", f"lda #>{MOVE_START}"), ("", "sta xhi"),
           ("", "lda #0"), ("", "sta MSIGX"))
    if broken:
        L += A(("", "lda xlo"), ("", "sta SP0X"))
    else:
        L += A(("", "jsr setx"))
    L += A(("", "jsr showx"), ("", "lda #%00000001"), ("", "sta SPENA"))
    L += done14(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "lda xlo", f"X + {MOVE_STEP}, in two bytes"),
           ("", "clc"),
           ("", f"adc #{MOVE_STEP}"),
           ("", "sta xlo"),
           ("", "lda xhi"),
           ("", "adc #0"),
           ("", "sta xhi"),
           ("", "beq inside", "below 256: still inside"),
           ("", "lda xlo"),
           ("", f"cmp #<{MOVE_END}", f"from {MOVE_END} on, out of the window:"),
           ("", "bcc inside"),
           ("", "lda #0", "start again from 0"),
           ("", "sta xlo"),
           ("", "sta xhi"))
    if broken:
        L += A(("inside", "lda xlo", "the low eight bits to the chip..."),
               ("", "sta SP0X", "...and $d010 is never written"))
    else:
        L += A(("inside", "jsr setx", "all nine bits to the chip"))
    L += A(("", "jsr showx"), ("stepped", "jmp loop"))
    L += ["", *text("lprog", MOVE_LABELS[0]), *text("lchip", MOVE_LABELS[1])]
    parts = [CLS, FRAME] + ([] if broken else [SETX]) + [SHOWX, G8.ROWS, G8.PRINT]
    L += [G8.routines(*parts).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


def move_asm():
    return mover("move", [f"a balloon moving right, {MOVE_STEP} pixels a frame, from X "
                          f"{MOVE_START}; its X",
                          "is kept in two bytes and given to the chip in nine bits, the",
                          "ninth in $d010. On the screen, the X the program has and the X",
                          "the chip has, read back."], broken=False)


def broken_asm():
    return mover("broken", ["move.asm with the ninth bit forgotten: only the low eight",
                            "bits of X reach the chip. From 256 on the balloon is back",
                            "at the left."], broken=True)


PROGRAMS = ["viewer", "blocks", "window", "parked", "sixteen", "where", "move", "broken"]


def sources():
    return {name + ".asm": globals()[name + "_asm"]() for name in PROGRAMS}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    with open(os.path.join(HERE, "wheels.txt"), "w") as f:
        f.write(wheels_text())
    tool = os.path.join(ROOT, "tools", "sprites.py")
    for src, out in (("shapes.txt", "shapes.bin"), ("wheels.txt", "wheels.bin")):
        subprocess.run([sys.executable, tool, src, "-o", out], cwd=HERE, check=True)
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
