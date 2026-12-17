#!/usr/bin/env python3
"""gen01.py -- writes the sources of chapter 1, "What a picture is".

    python3 gen01.py

No source of this chapter is written by hand. They are put together here
from a few shared pieces:

    beam.asm        the screen off, and the border colour up by one every
                    9 cycles: the picture the beam draws while a program runs
    beam_slow.asm   the same with a NOP in the loop: every 11 cycles
    lines.asm       finds the last line of the frame and prints how many
                    lines a frame has
    bits.asm        a byte as eight pixels, and what ORA, AND and EOR do to it
    pairs.asm       multicolour: two bits make one pixel of four colours
    cells.asm       two discs: one ink, and an ink for every cell
    erase.asm       a bar moved sixteen times, each time erased with AND
    erase_bad.asm   the same, erased with ORA ("Where it breaks")

Then ACME:

    acme -f cbm -o beam.prg beam.asm      (and so on for each source)
"""
import math
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# beam.asm: the loop and what each instruction costs (Appendix E)
BEAM = [("inc BORDER", 6), ("jmp loop", 3)]
BEAM_SLOW = [("inc BORDER", 6), ("nop", 2), ("jmp loop", 3)]

# lines.asm: frames to watch before printing, and the key screen.py reads
LINES_FRAMES = 10
KEY = "0123456789ABCDEF "

# bits.asm: the byte, the mask, and the three operations
BYTE, MASK = 0b11110000, 0b00111100
OPS = [("lda", None), ("ora", lambda a, m: a | m), ("and", lambda a, m: a & m),
       ("eor", lambda a, m: a ^ m)]
BITS_ROW0, BITS_COL = 2, 18          # rows 2, 4, 6, 8; the cell in column 18

# pairs.asm: multicolour cells and the four colours of a pair of bits
PAIR_BYTES = [0b00011011, 0b11100100, 0b01010101, 0b10101010, 0b11111111, 0b00000000]
PAIR_COLOURS = {0b00: 1, 0b01: 0, 0b10: 11, 0b11: 15}   # $D021, screen hi, screen lo, Color RAM
PAIR_ROW, PAIR_COL0 = 2, 2           # rows 2-3, columns 2, 4, 6 ...

# cells.asm: two discs of 8 x 8 cells, the second with an ink for every cell
DISC_ROW, DISC_COLS = 6, (6, 26)
DISC_R = 30.5                        # radius in pixels, centre (32, 32) of 64 x 64
INKS = [0, 6, 4, 5]                  # 0 black, 6 blue, 4 purple, 5 green
PAPER = 1                            # 1 white

# erase.asm: the bar, one pixel wide and one cell tall, moved 16 times by 4
ERASE_ROW, ERASE_COL, ERASE_STEP, ERASE_STEPS = 12, 16, 4, 16

NAMES = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow",
         "orange", "brown", "light red", "dark grey", "grey", "light green",
         "light blue", "light grey"]


def scr(s):
    """screen codes of the upper-case set"""
    out = []
    for ch in s:
        o = ord(ch)
        if 0x41 <= o <= 0x5A:
            out.append(o - 0x40)
        elif 0x20 <= o <= 0x3F:
            out.append(o)
        else:
            raise ValueError(ch)
    return out


def byte_rows(values, per=12, indent="        "):
    out = []
    for i in range(0, len(values), per):
        out.append(indent + "!byte " + ", ".join(f"${v:02x}" for v in values[i:i + per]))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# the shared pieces

HEAD = """\
!cpu 6510
!source "vic.inc"
!source "stub.inc"
"""

CLEAR = """\
        ldx #0                  ; 1,000 spaces in white: four strips of 256,
-       lda #$20                ; the last one overlapping the third
        sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        lda #1                  ; 1 white
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -
"""


def bitmap_on(multicolour=False):
    return f"""\
        lda #$3b                ; bitmap mode, screen on, 25 rows (chapter 11)
        sta CTRL1
        lda #${0x18 if multicolour else 0x08:02x}                ; 40 columns, {'multicolour' if multicolour else 'no multicolour'}
        sta CTRL2
        lda #$18                ; colours at $0400, bitmap at $2000 (chapter 6)
        sta MEMPTR
"""


def bitmap_clear(colour_byte, colram=None):
    out = f"""\
        lda #$20                ; clear the bitmap, $2000-$3fff: 32 pages
        sta $fc
        ldy #0
        sty $fb
        tya
        ldx #32
-       sta ($fb),y
        iny
        bne -
        inc $fc
        dex
        bne -
        lda #${colour_byte:02x}                ; every cell's colour byte
        ldx #0
-       sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        inx
        bne -
"""
    if colram is not None:
        out += f"""\
        lda #{colram}                 ; Color RAM: the colour of the pair %11
        ldx #0
-       sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -
"""
    return out


# print and locate, as in chapter 7: text copied from the character ROM
ROUTINES = """\
; ---------------------------------------------------------------------------
; print: text, copied from the character ROM into the bitmap. Each entry: row,
; column, colour byte, number of characters, then their screen codes.
print   lda #<text_table
        sta $f9
        lda #>text_table
        sta $fa
tnext   jsr fetch
        cmp #$ff
        beq tdone
        sta row
        jsr fetch
        sta col
        jsr fetch
        sta colour
        jsr fetch
        sta width
        jsr locate
tchar   jsr fetch               ; the screen code c: its 8 bytes are at
        pha                     ; $d000 + 8c in the character ROM
        lsr
        lsr
        lsr
        lsr
        lsr
        clc
        adc #$d0
        sta $f8
        pla
        asl
        asl
        asl
        sta $f7
        lda #$33                ; the character ROM in, at $d000 (chapter 6)
        sta $01
        ldy #7
-       lda ($f7),y
        sta ($fd),y
        dey
        bpl -
        lda #$37                ; the I/O back
        sta $01
        ldy #0
        lda colour
        sta ($fb),y
        jsr step
        dec width
        bne tchar
        jmp tnext
tdone   rts

; locate: ($fb) = the colour byte of cell (row, col), ($fd) = its 8 bytes
locate  ldy row
        clc
        lda scr_lo,y
        adc col
        sta $fb
        lda scr_hi,y
        adc #0
        sta $fc
        lda col                 ; col * 8 is up to 312: two bytes
        lsr
        lsr
        lsr
        lsr
        lsr
        sta $fe
        lda col
        asl
        asl
        asl
        clc
        adc bmp_lo,y
        sta $fd
        lda bmp_hi,y
        adc $fe
        sta $fe
        rts

; step: one cell to the right
step    inc $fb
        bne +
        inc $fc
+       clc
        lda $fd
        adc #8
        sta $fd
        bcc +
        inc $fe
+       rts

fetch   ldy #0
        lda ($f9),y
        inc $f9
        bne +
        inc $fa
+       rts

row     !byte 0
col     !byte 0
width   !byte 0
colour  !byte 0

scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }
bmp_lo  !for r, 0, 24 { !byte <($2000 + r * 320) }
bmp_hi  !for r, 0, 24 { !byte >($2000 + r * 320) }
"""


def text_table(entries):
    """entries: (row, column, colour byte, text)"""
    out = ["text_table"]
    for row, col, colour, text in entries:
        codes = scr(text)
        out.append(f"        !byte {row}, {col}, ${colour:02x}, {len(codes)}"
                   f"                ; {text}")
        out.append(byte_rows(codes))
    out.append("        !byte $ff")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# the programs

def beam(loop, name, what):
    body = "\n".join(f"{'loop' if i == 0 else '':8}{ins:24}; {c} cycles"
                     for i, (ins, c) in enumerate(loop))
    total = sum(c for _, c in loop)
    return f"""\
; {name}.asm -- chapter 1: {what}
; The screen is switched off, so the whole frame is border, and the loop
; adds one to the border colour every {total} cycles.
{HEAD}
start   sei                     ; no interrupts: nothing else runs
        lda #$0b                ; the screen off: bit 4 of CTRL1 is 0
        sta CTRL1
{body}
"""


def lines():
    key = scr(KEY)
    return f"""\
; lines.asm -- chapter 1: how many lines a frame has. The program watches
; RASTER and the top bit of CTRL1 (bit 8 of the line) for {LINES_FRAMES} frames,
; keeps the highest line it sees, and prints the count of lines in row 2.
; Row 0 is the key that tools/screen.py reads the photograph with.
{HEAD}
start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
{CLEAR}
        ldx #{len(key) - 1}
-       lda key,x               ; row 0: the key
        sta SCREEN,x
        dex
        bpl -

        lda #{LINES_FRAMES}
        sta frames
        lda #0
        sta best
high    lda CTRL1               ; wait for line 256: bit 7 of CTRL1 is
        bpl high                ; bit 8 of the line number
sample  ldx RASTER              ; the low eight bits of the line,
        lda CTRL1               ; and bit 8 again, after them:
        bpl wrapped             ; 0 means the frame began in between
        cpx best
        bcc sample
        stx best                ; the highest so far
        jmp sample
wrapped dec frames
        bne high

        clc                     ; lines = 256 + best + 1
        lda best
        adc #1
        sta nlo
        lda #1
        sta nhi
        ldy #0                  ; three digits, for 100, 10 and 1
        ldx #2
digit   lda #$30                ; screen code of 0
        sta d
sub     sec                     ; subtract the power of ten while it goes
        lda nlo
        sbc pow,x
        sta t
        lda nhi
        sbc #0
        bcc next
        sta nhi
        lda t
        sta nlo
        inc d
        jmp sub
next    lda d
        sta SCREEN + 80,y       ; row 2
        iny
        dex
        bpl digit
done    jmp done

pow     !byte 1, 10, 100
frames  !byte 0
best    !byte 0
nlo     !byte 0
nhi     !byte 0
d       !byte 0
t       !byte 0
key
{byte_rows(key)}
"""


def bits():
    entries, calls = [], []
    for k, (op, _f) in enumerate(OPS):
        row = BITS_ROW0 + 2 * k
        label = f"LDA #%{BYTE:08b}" if op == "lda" else f"{op.upper()} #%{MASK:08b}"
        entries.append((row, 2, 0x01, label))
        if op == "lda":
            calls.append(f"        lda #%{BYTE:08b}         ; the byte")
        else:
            calls.append(f"        lda #%{BYTE:08b}")
            calls.append(f"        {op} #%{MASK:08b}         ; the mask")
        calls.append(f"        ldx #{row}")
        calls.append("        jsr show")
    calls = "\n".join(calls)
    return f"""\
; bits.asm -- chapter 1: a byte is eight pixels. Hires bitmap, black ink on
; white paper. Each row prints an instruction and, in column {BITS_COL}, fills the
; eight lines of one cell with the byte that instruction leaves in A.
{HEAD}
start   sei
        lda #1                  ; 1 white
        sta BORDER
{bitmap_on()}
{bitmap_clear(0x01)}
        jsr print
{calls}
done    jmp done

; show: the byte in A, in all eight lines of the cell at row X, column {BITS_COL}
show    stx row
        pha
        lda #{BITS_COL}
        sta col
        jsr locate
        pla
        ldy #7
-       sta ($fd),y
        dey
        bpl -
        rts

{ROUTINES}
{text_table(entries)}
"""


def pairs():
    rows = []
    for k, b in enumerate(PAIR_BYTES):
        col = PAIR_COL0 + 2 * k
        rows.append(f"        lda #%{b:08b}")
        rows.append(f"        ldx #{col}")
        rows.append("        jsr show")
    calls = "\n".join(rows)
    screen_byte = PAIR_COLOURS[0b01] << 4 | PAIR_COLOURS[0b10]
    return f"""\
; pairs.asm -- chapter 1: in multicolour, two bits make one pixel, twice as
; wide, of one of four colours: %00 the background ($D021), %01 and %10 the
; two halves of the cell's screen byte, %11 its nybble of Color RAM. Six
; cells, two rows tall, each filled with one byte.
{HEAD}
start   sei
        lda #{PAIR_COLOURS[0]}                  ; 1 white: the border and the pair %00
        sta BORDER
        sta BACKGROUND
{bitmap_on(multicolour=True)}
{bitmap_clear(screen_byte, PAIR_COLOURS[0b11])}
{calls}
done    jmp done

; show: the byte in A, in the 16 lines of the cells at rows {PAIR_ROW}-{PAIR_ROW + 1}, column X
show    stx col
        pha
        lda #{PAIR_ROW}
        sta row
        jsr locate
        pla
        pha
        ldy #7
-       sta ($fd),y
        dey
        bpl -
        inc row
        jsr locate
        pla
        ldy #7
-       sta ($fd),y
        dey
        bpl -
        rts

{ROUTINES.split("; locate:")[0].split("; print:")[0]}; locate:{ROUTINES.split("; locate:")[1]}"""


def disc():
    """the disc, 64 x 64 pixels, as 8 x 8 cells in the bitmap's order:
    cell row by cell row, cell by cell, eight lines each"""
    pix = [[(x + 0.5 - 32) ** 2 + (y + 0.5 - 32) ** 2 <= DISC_R ** 2 for x in range(64)]
           for y in range(64)]
    out = []
    for cr in range(8):
        for cc in range(8):
            for line in range(8):
                y = cr * 8 + line
                b = 0
                for i in range(8):
                    b = b << 1 | pix[y][cc * 8 + i]
                out.append(b)
    return out, pix


def ink(r, c):
    """the ink of cell (r, c) of the second disc"""
    return INKS[(r + c) % len(INKS)]


def cells():
    data, _ = disc()
    copy = []
    for cr in range(8):
        for dc in DISC_COLS:
            dest = f"$2000 + {DISC_ROW + cr} * 320 + {dc} * 8"
            copy.append(f"""\
        ldx #63
-       lda disc + {cr * 64},x
        sta {dest},x
        dex
        bpl -""")
    colours = []
    for cr in range(8):
        colours.append(f"""\
        ldx #7
-       lda inks + {cr * 8},x
        sta SCREEN + {DISC_ROW + cr} * 40 + {DISC_COLS[1]},x
        dex
        bpl -""")
    inks = [ink(r, c) << 4 | PAPER for r in range(8) for c in range(8)]
    entries = [(DISC_ROW + 9, DISC_COLS[0], 0x01, "ONE INK"),
               (DISC_ROW + 9, DISC_COLS[1] - 2, 0x01, "AN INK A CELL")]
    return f"""\
; cells.asm -- chapter 1: colour belongs to the cell. The same disc twice,
; in hires: on the left every cell has 0 black ink, on the right each cell
; has its own ink, so the disc is cut into squares of 8 x 8 pixels.
{HEAD}
start   sei
        lda #{PAPER}                  ; 1 white
        sta BORDER
{bitmap_on()}
{bitmap_clear(0x00 << 4 | PAPER)}
        jsr print
{chr(10).join(copy)}
{chr(10).join(colours)}
done    jmp done

{ROUTINES}
{text_table(entries)}

disc                            ; 64 x 64 pixels, in the bitmap's order
{byte_rows(data, per=16)}
inks                            ; the colour byte of each cell: ink << 4 | paper
{byte_rows(inks, per=8)}
"""


def erase(bad):
    op = "ora" if bad else "and"
    name = "erase_bad" if bad else "erase"
    what = ("Where it breaks: the bar erased with ORA, which turns pixels on."
            if bad else "a bar moved sixteen times, erased with AND each time.")
    base = f"$2000 + {ERASE_ROW} * 320 + {ERASE_COL} * 8"
    entries = [(ERASE_ROW - 2, ERASE_COL, 0x01, f"ERASE: {op.upper()}")]
    return f"""\
; {name}.asm -- chapter 1: {what}
; The bar is one pixel wide and eight tall. It starts at the left of
; column {ERASE_COL}, row {ERASE_ROW}, and steps {ERASE_STEP} pixels to the right {ERASE_STEPS - 1} times:
; erase it where it is, draw it where it goes.
{HEAD}
BASE = {base}

start   sei
        lda #1                  ; 1 white
        sta BORDER
{bitmap_on()}
{bitmap_clear(0x01)}
        jsr print
        ldx #0                  ; X: the bar's x, from the left of the cell
        jsr plot
next    jsr erase               ; erase it here,
        txa
        clc
        adc #{ERASE_STEP}
        tax
        jsr plot                ; and draw it {ERASE_STEP} pixels on
        cpx #{ERASE_STEP * (ERASE_STEPS - 1)}
        bne next
done    jmp done

; where: Y = the first of the eight bytes that hold pixel X, and the masks
where   txa
        and #7
        tay
        lda set,y
        sta pmask               ; the pixel's bit
        lda clear,y
        sta cmask               ; every bit but the pixel's
        txa
        and #$38                ; (X / 8) * 8
        tay
        rts

plot    jsr where
        lda #8
        sta count
-       lda BASE,y
        ora pmask               ; turn the pixel on
        sta BASE,y
        iny
        dec count
        bne -
        rts

erase   jsr where
        lda #8
        sta count
-       lda BASE,y
        {op} cmask               ; {'meant to turn the pixel off' if bad else 'turn the pixel off'}
        sta BASE,y
        iny
        dec count
        bne -
        rts

set     !byte $80, $40, $20, $10, $08, $04, $02, $01
clear   !byte $7f, $bf, $df, $ef, $f7, $fb, $fd, $fe
pmask   !byte 0
cmask   !byte 0
count   !byte 0

{ROUTINES}
{text_table(entries)}
"""


PROGRAMS = ["beam", "beam_slow", "lines", "bits", "pairs", "cells", "erase", "erase_bad"]


def sources():
    return {
        "beam.asm": beam(BEAM, "beam", "one moving dot, every 9 cycles a new colour."),
        "beam_slow.asm": beam(BEAM_SLOW, "beam_slow", "the same with a NOP: every 11 cycles."),
        "lines.asm": lines(),
        "bits.asm": bits(),
        "pairs.asm": pairs(),
        "cells.asm": cells(),
        "erase.asm": erase(False),
        "erase_bad.asm": erase(True),
    }


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, text in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(text)


if __name__ == "__main__":
    main()
