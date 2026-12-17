#!/usr/bin/env python3
"""gen07.py -- writes the sources of chapter 7, "Sixteen colours".

    python3 gen07.py

No source of this chapter is written by hand. They are put together here
from a few shared pieces, so that the five programs clear the screen, set
up the bitmap and draw a panel in exactly the same way:

    bars.asm      the sixteen colours, one bar each, with its number
    ramp.asm      the sixteen colours as bands, darkest to lightest
    ramp_bad.asm  the same bands in the order of their numbers ("Where it breaks")
    mix.asm       the seven pairs of equal luminance, side by side and mixed
    text.asm      ten lines of text, ten pairs of colours
    pic.asm       a picture: an evening sea, drawn for this book

pic.asm also needs pic_bitmap.bin and pic_screen.bin, which are written here
too, from the drawing in picture(). Then ACME:

    acme -f cbm -o bars.prg bars.asm      (and so on for each source)
"""
import math
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---------------------------------------------------------------------------
# the colours: number, name, and the luminance order of Pepto's measurements
# (the model meas07.py holds the photographs to)
NAMES = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow",
         "orange", "brown", "light red", "dark grey", "grey", "light green",
         "light blue", "light grey"]
# Pepto, "Calculating the color palette of the VIC II": luminance on a scale
# of 32, for the later chips and for the first revision
PEPTO_LUMA = {0: 0, 6: 8, 9: 8, 2: 10, 11: 10, 4: 12, 8: 12, 12: 15, 14: 15,
              5: 16, 10: 16, 3: 20, 15: 20, 7: 24, 13: 24, 1: 32}
PEPTO_LUMA_FIRST = {0: 0, 2: 8, 6: 8, 9: 8, 11: 8, 4: 16, 5: 16, 8: 16, 10: 16,
                    12: 16, 14: 16, 3: 24, 7: 24, 13: 24, 15: 24, 1: 32}
# the order of the ramp: by luminance; inside a pair, the lower number first
RAMP = sorted(range(16), key=lambda c: (PEPTO_LUMA[c], c))
# ... and the order a hurried programmer might pick: the colour numbers
RAMP_BAD = list(range(16))
PAIRS = [(6, 9), (2, 11), (4, 8), (12, 14), (5, 10), (3, 15), (7, 13)]
CONTROL = (6, 14)                    # the C64's own blues: not a pair
# four ramps for chapter 7's table: each darker to lighter, no step back
RAMPS = {"greys": [0, 11, 12, 15, 1], "blues": [0, 6, 14, 3, 1],
         "warm": [0, 9, 2, 8, 10, 7, 1], "greens": [0, 11, 5, 13, 1]}

# text.asm: foreground on background, one line each
TEXT_LINES = [(14, 6), (1, 0), (0, 1), (7, 6), (12, 11), (1, 7),
              (5, 10), (2, 11), (13, 7), (3, 15)]
TEXT = "SIXTEEN COLOURS, NINE GREYS"

# patterns of a panel: the byte of the even rows of a cell, the byte of the odd
SOLID, LINES, DOTS = (0xFF, 0xFF), (0xFF, 0x00), (0xAA, 0x55)


def scr(s):
    """screen codes of the upper-case set: what !scr writes"""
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

BITMAP_ON = """\
        lda #$3b                ; bitmap mode, screen on, 25 rows (chapter 11)
        sta CTRL1
        lda #$08                ; 40 columns, no multicolour
        sta CTRL2
        lda #$18                ; colours at $0400, bitmap at $2000 (chapter 6)
        sta MEMPTR
"""

BITMAP_CLEAR = """\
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
        ldx #0                  ; every cell black on black: colour byte $00
-       sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        inx
        bne -
"""

# panel and print walk their tables with a pointer, ($f9), because a table
# may be longer than 256 bytes. fetch reads the next byte of it.
ROUTINES = """\
; ---------------------------------------------------------------------------
; panels: rectangles of cells. Each entry: row, column, width, height (in
; cells), the colour byte (foreground << 4 | background), and the bit patterns
; of the even and the odd lines of every cell. $ff ends the table.
panels  lda #<panel_table
        sta $f9
        lda #>panel_table
        sta $fa
pnext   jsr fetch
        cmp #$ff
        beq pdone
        sta row
        jsr fetch
        sta col
        jsr fetch
        sta width
        jsr fetch
        sta height
        jsr fetch
        sta colour
        jsr fetch
        sta even
        jsr fetch
        sta odd
prow    jsr locate
        ldx width
pcell   ldy #0
        lda colour
        sta ($fb),y             ; the cell's two colours
        ldy #7
-       lda odd                 ; lines 7, 5, 3, 1
        sta ($fd),y
        dey
        lda even                ; lines 6, 4, 2, 0
        sta ($fd),y
        dey
        bpl -
        jsr step
        dex
        bne pcell
        inc row
        dec height
        bne prow
        jmp pnext
pdone   rts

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
height  !byte 0
colour  !byte 0
even    !byte 0
odd     !byte 0

scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }
bmp_lo  !for r, 0, 24 { !byte <($2000 + r * 320) }
bmp_hi  !for r, 0, 24 { !byte >($2000 + r * 320) }
"""


def byte_rows(values, per=12, indent="        "):
    out = []
    for i in range(0, len(values), per):
        out.append(indent + "!byte " + ", ".join(f"${v:02x}" for v in values[i:i + per]))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# the programs

def bars():
    labels = "".join(f"{c:2d}" for c in range(16))
    return f"""\
; bars.asm -- chapter 7: the sixteen colours, one bar each. Columns 4-35 of
; rows 2-21 are reversed spaces, two columns to a colour; under each bar, in
; row 23, its number. Background and border 0 black, so bar 0 is not there.
{HEAD}
start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
{CLEAR}
        lda #<(SCREEN + 40*2 + 4)       ; the screen and Color RAM
        sta $fb                 ; are both on a page boundary:
        sta $fd                 ; the low bytes are the same
        lda #>(SCREEN + 40*2 + 4)
        sta $fc
        lda #>(COLRAM + 40*2 + 4)
        sta $fe
        ldx #20                 ; 20 rows
row     ldy #31                 ; 32 columns
-       lda #$a0                ; screen code 160: a reversed space
        sta ($fb),y
        tya
        lsr                     ; columns 2c and 2c + 1 get colour c
        sta ($fd),y
        dey
        bpl -
        clc                     ; down one row: 40 bytes on, in both
        lda $fb
        adc #40
        sta $fb
        sta $fd
        bcc +
        inc $fc
        inc $fe
+       dex
        bne row
        ldx #31                 ; the numbers, in 1 white
-       lda labels,x
        sta SCREEN + 40*23 + 4,x
        dex
        bpl -
        jmp *

labels  !scr "{labels}"
"""


def ramp(order, name, what):
    tens = "".join(" " if c < 10 else "1" for c in order)
    units = "".join(str(c % 10) for c in order)
    return f"""\
; {name}.asm -- chapter 7: {what}
; Rows 4-19 are sixteen bands of reversed spaces, columns 4-39, one colour
; each from the table `colours`; at the left of each band, its number.
{HEAD}
start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
{CLEAR}
        lda #<(SCREEN + 40*4)
        sta $fb
        sta $fd
        lda #>(SCREEN + 40*4)
        sta $fc
        lda #>(COLRAM + 40*4)
        sta $fe
        ldx #0                  ; band number
band    ldy #39
-       lda #$a0                ; a reversed space...
        sta ($fb),y
        lda colours,x           ; ...in the band's colour
        sta ($fd),y
        dey
        cpy #3
        bne -
        ldy #1                  ; the number, in columns 1 and 2
        lda tens,x
        sta ($fb),y
        iny
        lda units,x
        sta ($fb),y
        clc
        lda $fb
        adc #40
        sta $fb
        sta $fd
        bcc +
        inc $fc
        inc $fe
+       inx
        cpx #16
        bne band
        jmp *

colours !byte {", ".join(str(c) for c in order)}
tens    !scr "{tens}"
units   !scr "{units}"
"""


def mix_table():
    """mix.asm: for each pair, four panels: a, b, a and b on alternate lines,
    a and b on alternate dots. Two rows of cells each, a row of gap between."""
    rows = []
    entries = list(PAIRS) + [CONTROL]
    for k, (a, b) in enumerate(entries):
        r = 1 + 3 * k
        rows.append((r, 6, 7, 2, a << 4, *SOLID, f"{a} {NAMES[a]}"))
        rows.append((r, 14, 7, 2, b << 4, *SOLID, f"{b} {NAMES[b]}"))
        rows.append((r, 22, 8, 2, a << 4 | b, *LINES, "alternate lines"))
        rows.append((r, 31, 8, 2, a << 4 | b, *DOTS, "alternate dots"))
    texts = []
    for k, (a, b) in enumerate(entries):
        label = f"{a:2d}{b:3d}"
        texts.append((1 + 3 * k, 0, 0x10, label))
    return rows, texts


def mix():
    rows, texts = mix_table()
    return bitmap_program("mix", "the seven pairs of equal luminance, and one pair that is not",
                          """\
; Each row: colour a alone, colour b alone, a and b on alternate lines, a and
; b on alternate dots; the numbers at the left. The last row is 6 blue and
; 14 light blue, the C64's own two colours, which are not a pair.""", rows, texts)


def text_table():
    texts = []
    for k, (fg, bg) in enumerate(TEXT_LINES):
        r = 2 + 2 * k
        texts.append((r, 0, 0x10, f"{fg:2d} ON{bg:3d}"))
        texts.append((r, 9, fg << 4 | bg, " " + TEXT + " "))
    return texts


def text():
    return bitmap_program("text", "ten lines of text in ten pairs of colours", f"""\
; Each line: foreground on background, at the left in 1 white on 0 black,
; then the same words in those two colours. The last four lines are pairs
; of equal luminance.""", [], text_table())


def bitmap_program(name, what, more, rows, texts):
    prow = []
    for r, c, w, h, colour, ev, od, comment in rows:
        prow.append(f"        !byte {r:2d}, {c:2d}, {w}, {h}, ${colour:02x}, ${ev:02x}, ${od:02x}"
                    f"   ; {comment}")
    trow = []
    for r, c, colour, s in texts:
        codes = scr(s)
        trow.append(f"        !byte {r:2d}, {c:2d}, ${colour:02x}, {len(codes)}   ; \"{s.strip()}\"")
        trow.append(byte_rows(codes))
    return f"""\
; {name}.asm -- chapter 7: {what}.
{more}
; The bitmap is chapter 11's subject: here it only gives every 8 x 8 cell two
; colours of its own, which character mode does not.
{HEAD}
start   sei
        lda #0                  ; 0 black
        sta BORDER
{BITMAP_ON}
{BITMAP_CLEAR}
        jsr panels
        jsr print
        jmp *

{ROUTINES}
panel_table
{chr(10).join(prow)}
        !byte $ff

text_table
{chr(10).join(trow)}
        !byte $ff
"""


# ---------------------------------------------------------------------------
# the picture: an evening sea. Drawn here, pixel by pixel, for this book.

SUN = (232, 94, 17)                  # centre x, y and radius, in pixels
BOAT_X = 96


def picture():
    """the 320 x 200 picture as colour numbers; every cell holds two at most"""
    W, H = 320, 200

    def sky(x, y):
        r = y // 8
        if r <= 3:
            return 6                                   # 6 blue
        if r == 4:
            return 6 if y % 2 == 0 else 14             # blue and light blue, mixed
        if r <= 7:
            return 14                                  # 14 light blue
        if r == 8:
            return 14 if y % 2 == 0 else 3
        return 3                                       # 3 cyan, to the horizon

    def hill(x):
        """the top of the headland on the left, a y for each x"""
        if x >= 136:
            return 999
        return int(80 + 32 * (x / 136) ** 2 - 6 * math.sin(x / 9))

    px = [[0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            r = y // 8
            if r < 14:                                 # the sky, rows 0-13
                c = sky(x, y)
                if (x - SUN[0]) ** 2 + (y - SUN[1]) ** 2 <= SUN[2] ** 2:
                    c = 7                              # 7 yellow: the sun
                if r >= 10 and y >= hill(x):
                    c = 5                              # 5 green: the headland
            elif r < 16:                               # the sea near the horizon
                c = 14
                if abs(x - SUN[0]) < 18 - 3 * (r - 14) and y % 3 == 0 and (x + y) % 5 < 3:
                    c = 7                              # the sun on the water
            elif r < 21:                               # the sea, 6 blue
                c = 6
            else:                                      # the beach, 7 yellow
                c = 7
                if r >= 22 and ((x * 7 + (y // 8) * 13) % 23 < 2) and y % 8 > 2:
                    c = 13                             # 13 light green: grass
            px[y][x] = c
    # the boat: a sail of 1 white in rows 16-17, a hull of 9 brown in row 18
    for y in range(128, 144):
        k = y - 128
        for x in range(BOAT_X + 14 - k // 2, BOAT_X + 16 + k):
            px[y][x] = 1
    for y in range(144, 151):
        k = y - 144
        for x in range(BOAT_X - 4 + k, BOAT_X + 40 - k):
            px[y][x] = 9
    # the shore: a wavy edge inside row 21
    for x in range(W):
        edge = 168 + int(2.5 + 2.5 * math.sin(x / 14))
        for y in range(168, edge):
            px[y][x] = 6
    return px


def picture_cells(px):
    """bitmap bytes and colour bytes; the lighter colour of a cell is the
    foreground. Fails if a cell holds three colours."""
    from_lum = {c: (PEPTO_LUMA[c], c) for c in range(16)}
    bitmap, screen = [], []
    for row in range(25):
        for col in range(40):
            cols = sorted({px[row * 8 + j][col * 8 + i] for j in range(8) for i in range(8)},
                          key=lambda c: from_lum[c])
            assert len(cols) <= 2, f"cell {row},{col} holds {cols}"
            bg, fg = (cols[0], cols[-1])
            screen.append(fg << 4 | bg)
    for row in range(25):
        for col in range(40):
            fg = screen[row * 40 + col] >> 4
            for j in range(8):
                b = 0
                for i in range(8):
                    if px[row * 8 + j][col * 8 + i] == fg and fg != (screen[row * 40 + col] & 15):
                        b |= 0x80 >> i
                bitmap.append(b)
    return bytes(bitmap), bytes(screen)


def pic():
    return f"""\
; pic.asm -- chapter 7: a picture, to see what grey does to it. An evening
; sea: a sky in three blues, the sun, a headland, a boat, a beach. The 8,000
; bytes of the bitmap and the 1,000 colour bytes were drawn by gen07.py.
{HEAD}
start   sei
        lda #0                  ; 0 black
        sta BORDER
{BITMAP_ON}
        ldx #0                  ; the colour bytes, to the screen
-       lda colours,x
        sta SCREEN,x
        lda colours + $100,x
        sta SCREEN + $100,x
        lda colours + $200,x
        sta SCREEN + $200,x
        lda colours + $2e8,x
        sta SCREEN + $2e8,x
        inx
        bne -
        jmp *

colours !binary "pic_screen.bin"

* = $2000                       ; the bitmap, where $d018 says it is
        !binary "pic_bitmap.bin"
"""


def write(name, text_):
    with open(os.path.join(HERE, name), "w") as f:
        f.write(text_)


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    write("bars.asm", bars())
    write("ramp.asm", ramp(RAMP, "ramp", "the sixteen colours, from the darkest to the lightest."))
    write("ramp_bad.asm", ramp(RAMP_BAD, "ramp_bad",
                               "the same bands in the order of their numbers: Where it breaks."))
    write("mix.asm", mix())
    write("text.asm", text())
    bm, sc = picture_cells(picture())
    open(os.path.join(HERE, "pic_bitmap.bin"), "wb").write(bm)
    open(os.path.join(HERE, "pic_screen.bin"), "wb").write(sc)
    write("pic.asm", pic())


PROGRAMS = ["bars", "ramp", "ramp_bad", "mix", "text", "pic"]

if __name__ == "__main__":
    main()
