#!/usr/bin/env python3
"""gen11.py -- the sources of chapter 11, "Hires bitmap: 320 x 200,
plotting, lines, and colour cells".

    python3 gen11.py

Writes, in this folder, the programs of the chapter:

  order.asm      11.1: the bitmap at $2000 and 723 bytes of it set, in the
                 order of memory: cell by cell, eight lines each
  rom.asm        11.1: the bitmap at $0000, where the VIC-II sees the
                 character ROM from $1000 on
  colours.asm    11.2: the 256 pairs of ink and paper of a cell's screen byte
  clash.asm      11.2: three lines in three colours, two of them sharing
                 cells: the colour clash
  plot.asm       11.3: a sine curve and its axis, 640 pixels through plot
  lines.asm      11.4: 30 lines from the centre, Bresenham's way
  shapes.asm     11.5: a box, a filled box, a circle and a disc
  clear.asm      11.6: two ways to clear 8,000 bytes, timed
  swap.asm       11.6: a turning star drawn in the hidden one of two
                 bitmaps, shown when it is finished
  text.asm       11.7: the ROM's glyphs copied into the bitmap
  broken.asm     Where it breaks: plot.asm with the bitmap taken for rows of
                 40 bytes

The routines of chapter 8 come from gen08.py, as they are. Every figure the
programs draw is also drawn here, in Python, by the same integer steps
(line_pixels, circle_pixels, disc_pixels): meas11.py compares the two.
"""
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch08"))
import gen08 as G8              # noqa: E402

A, asm_line, HEAD, quiet, text = G8.A, G8.asm_line, G8.HEAD, G8.quiet, G8.text
ROWS, routines = G8.ROWS, G8.routines

BITMAP = 0x2000                 # bank 0: $D018 bit 3 set
BITMAP2 = 0x6000                # bank 1, for swap.asm
SCREEN2 = 0x4400
MEMPTR_BITMAP = 0x18            # the screen (the colours) at $0400, the bitmap at $2000
CTRL1_BITMAP = 0x3B             # BMM, DEN, 25 rows, YSCROLL 3
PAPER_INK = 0x10                # 1 white ink on 0 black paper


def done11(hang=True):
    """the end of a measured program: the monitor saves the RAM at `done`,
    switches to the I/O at `done_io`, saves Color RAM at `done_col`, the
    VIC-II's registers at `done_vic` and CIA 2's ports at `done_cia`"""
    L = A(("done", "nop", "the monitor saves the RAM here..."),
          ("done_io", "nop", "...looks at the I/O..."),
          ("done_col", "nop", "...saves Color RAM..."),
          ("done_vic", "nop", "...the VIC-II's registers..."),
          ("done_cia", "nop", "...and CIA 2's ports: the bank"))
    if hang:
        L += A(("hang", "jmp hang", "the picture stays on the screen"))
    return L


ZP = """
; ---- zero page
xl      = $02                   ; plot: X, 0-319, low byte...
xh      = $03                   ; ...and high byte
yy      = $04                   ; plot: Y, 0-199
x0l     = $05                   ; line: from (x0, y0)...
x0h     = $06
y0      = $07
x1l     = $08                   ; ...to (x1, y1)
x1h     = $09
y1      = $0a
dxl     = $0b                   ; line: |x1 - x0|
dxh     = $0c
dy      = $0d                   ; line: |y1 - y0|
errl    = $0e                   ; line: the error
errh    = $0f
sx      = $10                   ; line: the step in X, 1 or -1
sy      = $11                   ; line: the step in Y, 1 or -1
cntl    = $12                   ; line: the pixels still to go
cnth    = $13
xbl     = $14                   ; span: the right end
xbh     = $15
cells   = $16                   ; span: cells from the left end to the right
lmask   = $17                   ; span: the left end's byte
rmask   = $18                   ; span: the right end's byte
cxl     = $19                   ; circle: the centre...
cxh     = $1a
cy      = $1b
rad     = $1c                   ; ...and the radius
cu      = $1d                   ; circle: the point (u, v) of the octant
cv      = $1e
du      = $1f                   ; circle: the offsets of the four points
dv      = $20
dl      = $21                   ; circle: the midpoint's decision, signed
dh      = $22
tmp     = $23
ink     = $24                   ; colour: the screen byte, ink and paper
tix     = $25                   ; btext: the next character
src     = $26                   ; btext: the glyph in the ROM, $26/$27
cptr    = $28                   ; colour: the cell in the screen, $28/$29
ptr     = $fb                   ; plot: the byte in the bitmap, $fb/$fc
txt     = $fd                   ; btext: the text, $fd/$fe
"""

BMON = f"""
; ---- bmon: every cell's colours (the screen at $0400) set to A, the border
; ---- to X, the bitmap cleared; then the hires bitmap mode on
bmon    stx BORDER
        ldx #0
bmfill  sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne bmfill
        jsr clear
        lda #${MEMPTR_BITMAP:02x}                ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #${CTRL1_BITMAP:02x}                ; BMM on; the screen on, 25 rows, YSCROLL 3
        sta CTRL1
        rts
"""


def clear_routine(label, base, fill_entry=None):
    """32 pages from `base`, one store each, X from 0 to 255"""
    L = [f"; ---- {label}: the 8,000 bytes of the bitmap at ${base:04x} and the 192 after",
         "; ---- them to 0, 32 stores in a loop that runs 256 times"]
    L += A((label, "lda #0"))
    if fill_entry:
        L += A((fill_entry, "ldx #0", "fill: the same, with the byte in A"))
    else:
        L += A(("", "ldx #0"))
    for p in range(32):
        L.append(asm_line(f"{label}_l" if p == 0 else "", f"sta ${base + 256 * p:04x},x"))
    L += A(("", "inx"), ("", f"bne {label}_l"), ("", "rts"))
    return "\n" + "\n".join(L) + "\n"


CLEAR = clear_routine("clear", BITMAP, "fillbm")

CLEAR1 = """
; ---- clear1: the same 32 pages with one store in the loop, through ($fb/$fc)
clear1  lda #<BITMAP
        sta ptr
        lda #>BITMAP
        sta ptr+1
        ldx #32                 ; 32 pages
        lda #0
        tay
c1loop  sta (ptr),y
        iny
        bne c1loop
        inc ptr+1
        dex
        bne c1loop
        rts
"""


def plot_routine(page=False):
    extra = ("        ora hpage               ; the bitmap of the other bank: + $4000\n"
             if page else "")
    return f"""
; ---- plot: the pixel at X ($02/$03, 0-319), Y ($04, 0-199) set to 1
plot    ldy yy
        lda xl
        and #%11111000          ; 8 x (X / 8): the cell's first byte, 0-248...
        clc
        adc ylo,y               ; ...+ the row of cells and the line in the cell
        sta ptr
        lda yhi,y
        adc xh                  ; X 256-319: one page more
{extra}        sta ptr+1
        lda xl
        and #%00000111          ; the pixel in the byte, 0-7 from the left
        tax
        ldy #0
        lda (ptr),y
        ora pixbit,x
        sta (ptr),y
        rts
"""


PLOT = plot_routine()

TABLES = """
; ---- the line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7)
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
pixbit  !byte $80, $40, $20, $10, $08, $04, $02, $01
"""

COLOUR = """
; ---- colour: the cell of the pixel X ($02/$03), Y ($04) takes the screen byte
; ---- in $24: ink in the high nybble, paper in the low
colour  lda yy
        lsr
        lsr
        lsr                     ; the row of cells, 0-24
        tay
        lda xh
        lsr                     ; bit 8 of X, into the carry...
        lda xl
        ror                     ; ...and back in: X / 2
        lsr
        lsr                     ; X / 8: the column of cells, 0-39
        clc
        adc rowlo,y
        sta cptr
        lda rowhi,y
        adc #0
        sta cptr+1
        ldy #0
        lda ink
        sta (cptr),y
        rts
"""

LINE = """
; ---- line: from (x0, y0) to (x1, y1), every pixel through dot. Bresenham:
; ---- step along the longer axis; the error decides the steps on the other
line    sec
        lda x1l
        sbc x0l
        sta dxl
        lda x1h
        sbc x0h
        sta dxh                 ; x1 - x0
        ldx #1                  ; right: sx = 1
        bcs dxpos
        lda #0                  ; left: dx = 0 - dx, sx = -1
        sec
        sbc dxl
        sta dxl
        lda #0
        sbc dxh
        sta dxh
        ldx #$ff
dxpos   stx sx
        sec
        lda y1
        sbc y0
        ldx #1                  ; down: sy = 1
        bcs dypos
        eor #$ff                ; up: dy = 0 - dy (the carry is clear: +1)
        adc #1
        ldx #$ff
dypos   sta dy
        stx sy
        lda x0l                 ; the first pixel
        sta xl
        lda x0h
        sta xh
        lda y0
        sta yy
        lda dxh
        bne xmajor              ; dx 256 or more: X is the longer axis
        lda dxl
        cmp dy
        bcs xmajor              ; dx >= dy
        jmp ymajor
; ---- X the longer: dx + 1 pixels, the error starts at dx / 2
xmajor  lda dxh
        lsr
        sta errh
        lda dxl
        ror
        sta errl
        lda dxl
        sta cntl
        lda dxh
        sta cnth
xloop   jsr dot
        lda cntl                ; the last pixel?
        bne xcount
        lda cnth
        beq xdone
        dec cnth
xcount  dec cntl
        lda sx                  ; X one step
        bmi xleft
        inc xl
        bne xerr
        inc xh
        jmp xerr
xleft   lda xl
        bne xleft1
        dec xh
xleft1  dec xl
xerr    sec                     ; error - dy...
        lda errl
        sbc dy
        sta errl
        lda errh
        sbc #0
        sta errh
        bcs xloop               ; ...still 0 or more: Y stays
        lda errl                ; below 0: error + dx, and Y one step
        adc dxl                 ; (the carry is clear)
        sta errl
        lda errh
        adc dxh
        sta errh
        lda yy
        clc
        adc sy
        sta yy
        jmp xloop
xdone   rts
; ---- Y the longer: dy + 1 pixels, the error starts at dy / 2
ymajor  lda dy
        lsr
        sta errl
        lda dy
        sta cntl
yloop   jsr dot
        lda cntl                ; the last pixel?
        beq ydone
        dec cntl
        lda yy                  ; Y one step
        clc
        adc sy
        sta yy
        sec                     ; error - dx...
        lda errl
        sbc dxl
        sta errl
        bcs yloop               ; ...still 0 or more: X stays
        adc dy                  ; below 0: error + dy (the carry is clear)...
        sta errl
        lda sx                  ; ...and X one step
        bmi yleft
        inc xl
        bne yloop
        inc xh
        jmp yloop
yleft   lda xl
        bne yleft1
        dec xh
yleft1  dec xl
        jmp yloop
ydone   rts
"""

SPAN = """
; ---- span: every pixel from X ($02/$03) to xb ($14/$15) on line Y ($04),
; ---- a byte at a time: the two ends in part, the cells between whole
span    ldy yy
        lda xl
        and #%11111000
        clc
        adc ylo,y
        sta ptr
        lda yhi,y
        adc xh
        sta ptr+1               ; the left end's byte, as plot finds it
        lda xbh
        lsr
        lda xbl
        ror
        lsr
        lsr
        sta tmp                 ; the right end's column of cells
        lda xh
        lsr
        lda xl
        ror
        lsr
        lsr                     ; the left end's
        eor #$ff
        sec
        adc tmp
        sta cells               ; how many cells from the left end to the right
        lda xl
        and #7
        tax
        lda leftb,x
        sta lmask
        lda xbl
        and #7
        tax
        lda rightb,x
        sta rmask
        ldy #0
        lda cells
        bne spanl
        lda lmask               ; one cell: the pixels both ends allow
        and rmask
        ora (ptr),y
        sta (ptr),y
        rts
spanl   lda lmask               ; the left end
        ora (ptr),y
        sta (ptr),y
        ldx cells
spanm   dex
        beq spanr
        jsr snext
        lda #$ff                ; a whole cell's line
        sta (ptr),y
        jmp spanm
spanr   jsr snext
        lda rmask               ; the right end
        ora (ptr),y
        sta (ptr),y
        rts
snext   lda ptr                 ; the next cell: 8 bytes on
        clc
        adc #8
        sta ptr
        bcc snext1
        inc ptr+1
snext1  rts
leftb   !byte $ff, $7f, $3f, $1f, $0f, $07, $03, $01
rightb  !byte $80, $c0, $e0, $f0, $f8, $fc, $fe, $ff
"""

CIRCLE = """
; ---- circle and disc: centre (cx, cy), radius rad, by the midpoint method:
; ---- (u, v) walks the octant from (rad, 0) while v <= u; circle plots the
; ---- eight points (cx +/- u, cy +/- v), (cx +/- v, cy +/- u), disc draws
; ---- the four spans between them
circle  lda #<eight
        ldx #>eight
        jmp midp
disc    lda #<spans
        ldx #>spans
midp    sta each+1
        stx each+2
        lda rad
        sta cu
        lda #0
        sta cv
        sec                     ; d = 1 - rad
        lda #1
        sbc rad
        sta dl
        lda #0
        sbc #0
        sta dh
cloop   lda cu
        cmp cv
        bcc cdone               ; v > u: the octant is done
each    jsr eight
        inc cv
        lda dh
        bmi cin                 ; d < 0: the midpoint is inside
        dec cu                  ; outside: u one step in, d + 2v + 1 - 2u
        jsr addv
        lda cu
        asl
        sta tmp
        sec
        lda dl
        sbc tmp
        sta dl
        lda dh
        sbc #0
        sta dh
        jmp cloop
cin     jsr addv                ; d + 2v + 1
        jmp cloop
cdone   rts
addv    lda cv
        asl
        ora #1
        clc
        adc dl
        sta dl
        lda dh
        adc #0
        sta dh
        rts
; ---- the eight points: (u, v) as they are, then swapped
eight   lda cu
        sta du
        lda cv
        sta dv
        jsr four
        lda cv
        sta du
        lda cu
        sta dv
four    lda cy                  ; (cx +/- du, cy + dv)...
        clc
        adc dv
        sta yy
        jsr pair
        lda cy                  ; ...and (cx +/- du, cy - dv)
        sec
        sbc dv
        sta yy
pair    clc
        lda cxl
        adc du
        sta xl
        lda cxh
        adc #0
        sta xh
        jsr dot
        sec
        lda cxl
        sbc du
        sta xl
        lda cxh
        sbc #0
        sta xh
        jmp dot
; ---- the four spans: from cx - du to cx + du on lines cy +/- dv
spans   lda cu
        sta du
        lda cv
        sta dv
        jsr spans2
        lda cv
        sta du
        lda cu
        sta dv
spans2  lda cy
        clc
        adc dv
        sta yy
        jsr span1
        lda cy
        sec
        sbc dv
        sta yy
span1   sec
        lda cxl
        sbc du
        sta xl
        lda cxh
        sbc #0
        sta xh
        clc
        lda cxl
        adc du
        sta xbl
        lda cxh
        adc #0
        sta xbh
        jmp span
"""

BTEXT = """
; ---- btext: screen codes from ($fd/$fe), up to a 0, into the bitmap from
; ---- row X, column Y; each glyph's 8 bytes from the character ROM
btext   lda #0
        sta tmp
        tya
        asl
        asl
        asl                     ; 8 x the column: bit 8 in the carry...
        rol tmp                 ; ...kept
        clc
        adc browlo,x
        sta ptr
        lda browhi,x
        adc tmp
        sta ptr+1               ; $2000 + 320 x row + 8 x column
        lda #0
        sta tix
bnext   ldy tix
        lda (txt),y
        beq bdone               ; the 0 at the end
        sta src                 ; $D000 + 8 x the code
        lda #0
        sta src+1
        asl src
        rol src+1
        asl src
        rol src+1
        asl src
        rol src+1
        lda src+1
        ora #$d0
        sta src+1
        lda #$33                ; the character ROM in, at $D000
        sta $01
        ldy #7
bcopy   lda (src),y             ; the glyph's 8 bytes are the cell's 8 bytes
        sta (ptr),y
        dey
        bpl bcopy
        lda #$37                ; the I/O back
        sta $01
        lda ptr                 ; the next cell: 8 bytes on
        clc
        adc #8
        sta ptr
        bcc bsame
        inc ptr+1
bsame   inc tix
        jmp bnext
bdone   rts
; ---- the first byte of each row of cells in the bitmap: $2000 + 320 x row
browlo  !for r, 0, 24 { !byte <(BITMAP + 320 * r) }
browhi  !for r, 0, 24 { !byte >(BITMAP + 320 * r) }
"""


def head(name, what):
    """the comment at the top, the includes, the zero page and BITMAP"""
    L = [f"; {name}.asm -- chapter 11: {what[0]}"] + [f"; {w}" for w in what[1:]]
    L += [HEAD.rstrip("\n"), f"BITMAP  = ${BITMAP:04x}", ZP.strip("\n")]
    return L


def start(colours=PAPER_INK, border=11):
    """quiet, then the bitmap on: cleared, every cell in `colours`"""
    return quiet() + A(("", f"lda #${colours:02x}", f"every cell: ink {colours >> 4}, "
                        f"paper {colours & 15}"),
                       ("", f"ldx #{border}", f"the border: {border}"), ("", "jsr bmon"))


def btext_at(label, row, col):
    return A(("", f"lda #<{label}"), ("", "sta txt"), ("", f"lda #>{label}"), ("", "sta txt+1"),
             ("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", "jsr btext"))


def set_xy(x, y, lo="xl", hi="xh", yv="yy"):
    return A(("", f"lda #<{x}"), ("", f"sta {lo}"), ("", f"lda #>{x}"), ("", f"sta {hi}"),
             ("", f"lda #{y}"), ("", f"sta {yv}"))


def line_to(x0, y0, x1, y1, label=""):
    L = A((label, f"lda #<{x0}", f"from ({x0}, {y0}) to ({x1}, {y1})"))
    L += A(("", "sta x0l"), ("", f"lda #>{x0}"), ("", "sta x0h"), ("", f"lda #{y0}"),
           ("", "sta y0"), ("", f"lda #<{x1}"), ("", "sta x1l"), ("", f"lda #>{x1}"),
           ("", "sta x1h"), ("", f"lda #{y1}"), ("", "sta y1"), ("", "jsr line"))
    return L


def byte_table(label, values, per=16):
    out = []
    for i in range(0, len(values), per):
        out.append(asm_line(label if i == 0 else "", "!byte " + ", ".join(
            str(v) if v < 10 else f"${v:02x}" for v in values[i:i + per])))
    return out


def program(L, parts):
    return "\n".join(L) + "\n" + routines(*parts)


# --- the figures, drawn in Python by the same integer steps as the routines --------
def line_pixels(x0, y0, x1, y1):
    dx, sx = (x1 - x0, 1) if x1 >= x0 else (x0 - x1, -1)
    dy, sy = (y1 - y0, 1) if y1 >= y0 else (y0 - y1, -1)
    x, y, out = x0, y0, []
    if dx >= dy:
        err, count = dx >> 1, dx
        while True:
            out.append((x, y))
            if count == 0:
                return out
            count -= 1
            x += sx
            err -= dy
            if err < 0:
                err += dx
                y += sy
    err, count = dy >> 1, dy
    while True:
        out.append((x, y))
        if count == 0:
            return out
        count -= 1
        y += sy
        err -= dx
        if err < 0:
            err += dy
            x += sx


def midpoint(r):
    """the (u, v) the routine visits, in order"""
    u, v, d, out = r, 0, 1 - r, []
    while v <= u:
        out.append((u, v))
        v += 1
        if d < 0:
            d += 2 * v + 1
        else:
            u -= 1
            d += 2 * v + 1 - 2 * u
    return out


def circle_pixels(cx, cy, r):
    pts = set()
    for u, v in midpoint(r):
        for a, b in ((u, v), (v, u)):
            for y in (cy + b, cy - b):
                pts.add((cx + a, y))
                pts.add((cx - a, y))
    return pts


def disc_pixels(cx, cy, r):
    pts = set()
    for u, v in midpoint(r):
        for a, b in ((u, v), (v, u)):
            for y in (cy + b, cy - b):
                pts.update((x, y) for x in range(cx - a, cx + a + 1))
    return pts


def box_pixels(x0, y0, x1, y1):
    return set(line_pixels(x0, y0, x1, y0) + line_pixels(x1, y0, x1, y1)
               + line_pixels(x1, y1, x0, y1) + line_pixels(x0, y1, x0, y0))


# --- 11.1: order.asm ---------------------------------------------------------------
ORDER_FILL = 2 * 320 + 10 * 8 + 3     # two rows of cells, ten cells, three lines of one
ORDER_INKS = (12, 15)                 # even and odd columns of cells: grey, light grey


def order_asm():
    L = head("order", ["the bitmap at $2000, and its first 723 bytes set to $FF, in the",
                       "order of memory. Even columns of cells in grey ink, odd ones in light",
                       "grey, all on black paper."])
    L += start(ORDER_INKS[0] << 4)
    L += A(("", f"lda #${ORDER_INKS[1] << 4:02x}", "odd columns: light grey ink"),
           ("", "ldx #0"),
           ("odd", "sta SCREEN+1,x"), ("", "sta SCREEN+$101,x"), ("", "sta SCREEN+$201,x"),
           ("", "sta SCREEN+$2e9,x"), ("", "inx"), ("", "inx"), ("", "bne odd"))
    rest = ORDER_FILL - 512
    L += A(("fill", "lda #$ff", f"bytes 0-{ORDER_FILL - 1} of the bitmap, in order"),
           ("", "ldx #0"),
           ("fill1", "sta BITMAP,x"), ("", "sta BITMAP+$100,x"), ("", "inx"),
           ("", "bne fill1", "the first 512..."),
           ("fill2", "sta BITMAP+$200,x"), ("", "inx"), ("", f"cpx #{rest}"),
           ("", "bne fill2", f"...and {rest} more"))
    L += done11()
    return program(L, [BMON, CLEAR])


# --- 11.1: rom.asm -----------------------------------------------------------------
def rom_asm():
    L = head("rom", ["the bitmap at $0000 of bank 0. Its first half is the zero",
                     "page, the stack, the screen and this program; from $1000 the VIC-II",
                     "reads the character ROM, whatever the RAM there holds: the program",
                     "fills $1000-$1FFF with 0 first."])
    L += quiet()
    L += A(("", f"lda #${PAPER_INK:02x}", "every cell: ink 1, paper 0"), ("", "ldx #11"),
           ("", "stx BORDER"), ("", "ldx #0"),
           ("rfill", "sta SCREEN,x"), ("", "sta SCREEN+$100,x"), ("", "sta SCREEN+$200,x"),
           ("", "sta SCREEN+$2e8,x"), ("", "inx"), ("", "bne rfill"),
           ("", "lda #0", "$1000-$1FFF, the RAM under the ROM's image, to 0"),
           ("", "ldy #16"),
           ("rpage", "sta $1000,x"), ("", "inx"), ("", "bne rpage"), ("", "inc rpage+2"),
           ("", "dey"), ("", "bne rpage"),
           ("", "lda #$10", "the screen at $0400, the bitmap at $0000"), ("", "sta MEMPTR"),
           ("", f"lda #${CTRL1_BITMAP:02x}", "BMM on"), ("", "sta CTRL1"))
    L += done11()
    return program(L, [])


# --- 11.2: colours.asm -------------------------------------------------------------
GRID_ROW, GRID_COL = 5, 12            # the 16 x 16 cells: ink across, paper down
GRID_BYTES = (0xF0, 0xF0, 0xF0, 0xF0, 0x0F, 0x0F, 0x0F, 0x0F)
HEX = "0123456789abcdef"
COLOURS_TEXT = [(1, 1, "each cell: ink in the high nybble,"),
                (2, 1, "paper in the low one"),
                (GRID_ROW - 2, GRID_COL, "ink"),
                (GRID_ROW + 7, 3, "paper")]


def colours_asm():
    L = head("colours", ["the 256 screen bytes $00-$FF, one a cell, on 16 x 16 cells:",
                         "ink across, from the high nybble, paper down, from the low. Each",
                         "cell's bitmap is four pixels of ink and four of paper, both ways."])
    L += start()
    L += A(("", "ldx #15", "the paper, 15 to 0: a row of the grid each"),
           ("grow", "stx tmp"),
           ("", "lda gbmlo,x"), ("", "sta ptr"), ("", "lda gbmhi,x"), ("", "sta ptr+1"),
           ("", "ldy #127", "16 cells, 128 bytes"),
           ("gbyte", "tya"), ("", "and #7"), ("", "tax"), ("", "lda gpat,x"),
           ("", "sta (ptr),y"), ("", "dey"), ("", "bpl gbyte"),
           ("", "ldx tmp"), ("", "lda gsclo,x"), ("", "sta cptr"), ("", "lda gschi,x"),
           ("", "sta cptr+1"),
           ("", "ldy #15", "the ink, 15 to 0: a cell each"),
           ("gcell", "tya"), ("", "asl"), ("", "asl"), ("", "asl"), ("", "asl"),
           ("", "ora tmp", "ink x 16 + paper"), ("", "sta (cptr),y"), ("", "dey"),
           ("", "bpl gcell"),
           ("", "ldx tmp"), ("", "dex"), ("", "bpl grow"))
    for k, (r, c, _s) in enumerate(COLOURS_TEXT):
        L += btext_at(f"t{k}", r, c)
    L += btext_at("thex", GRID_ROW - 1, GRID_COL)
    for k in range(16):
        L += btext_at(f"h{k}", GRID_ROW + k, GRID_COL - 2)
    L += done11()
    L.append("gbmlo   !for r, 0, 15 { !byte <(BITMAP + 320 * (GRID_ROW + r) + 8 * GRID_COL) }")
    L.append("gbmhi   !for r, 0, 15 { !byte >(BITMAP + 320 * (GRID_ROW + r) + 8 * GRID_COL) }")
    L.append("gsclo   !for r, 0, 15 { !byte <(SCREEN + 40 * (GRID_ROW + r) + GRID_COL) }")
    L.append("gschi   !for r, 0, 15 { !byte >(SCREEN + 40 * (GRID_ROW + r) + GRID_COL) }")
    L.append(asm_line("gpat", "!byte " + ", ".join(f"${b:02x}" for b in GRID_BYTES),
                      "four pixels of ink, four of paper"))
    for k, (_r, _c, s) in enumerate(COLOURS_TEXT):
        L += text(f"t{k}", s)
    L += text("thex", HEX)
    for k in range(16):
        L += text(f"h{k}", HEX[k])
    L.insert(L.index(HEAD.rstrip("\n")) + 1, f"GRID_ROW = {GRID_ROW}\nGRID_COL = {GRID_COL}")
    return program(L, [BMON, CLEAR, BTEXT])


# --- 11.2: clash.asm ---------------------------------------------------------------
# (x0, y0, x1, y1, ink), on white paper: a black line, a cyan one four pixels below
# it, and a red one across both
CLASH_PAPER = 1
CLASH_LINES = [(8, 16, 311, 180, 0), (8, 20, 311, 184, 3), (8, 184, 311, 20, 2)]


def clash_asm():
    L = head("clash", ["three lines on white paper, each pixel's cell coloured as it is",
                       "plotted: a black line, a cyan one four pixels below it, a red one",
                       "across both. A cell has one ink: the last line to reach it colours",
                       "all its pixels."])
    L += start(CLASH_PAPER)
    for k, (x0, y0, x1, y1, ink) in enumerate(CLASH_LINES):
        L += A((f"line{k}", f"lda #${ink << 4 | CLASH_PAPER:02x}",
                f"ink {ink}, paper {CLASH_PAPER}"), ("", "sta ink"))
        L += line_to(x0, y0, x1, y1)
    L += A(("lines_end", "nop"))
    L += done11()
    L += ["", "; ---- dot: plot the pixel, then colour its cell",
          asm_line("dot", "jsr plot"), asm_line("", "jmp colour")]
    return program(L, [BMON, CLEAR, PLOT, COLOUR, LINE, ROWS, TABLES])


# --- 11.3: plot.asm and broken.asm -------------------------------------------------
AXIS_Y = 100
SINE = [AXIS_Y - round(90 * math.sin(2 * math.pi * x / 320)) for x in range(320)]


def curve_code():
    """320 points of the sine table, then the axis: X in two loops, 0-255
    and 256-319, so that X itself indexes the table"""
    return A(("curve", "lda #0", "the curve: X 0-255..."), ("", "sta xh"), ("", "ldx #0"),
             ("cloop1", "stx xl"), ("", "lda sine,x"), ("", "sta yy"), ("", "jsr plot"),
             ("", "ldx xl"), ("", "inx"), ("", "bne cloop1"),
             ("", "inc xh", "...and 256-319"),
             ("cloop2", "stx xl"), ("", "lda sine+256,x"), ("", "sta yy"), ("", "jsr plot"),
             ("", "ldx xl"), ("", "inx"), ("", "cpx #64"), ("", "bne cloop2"),
             ("", f"lda #{AXIS_Y}", f"the axis: line {AXIS_Y}, X 319 down to 0"),
             ("", "sta yy"),
             ("aloop", "jsr plot"), ("", "lda xl"), ("", "bne adec"), ("", "lda xh"),
             ("", "beq curve_end"), ("", "dec xh"),
             ("adec", "dec xl"), ("", "jmp aloop"),
             ("curve_end", "nop"))


def plot_asm():
    L = head("plot", ["a sine curve, 320 pixels, and its axis, 320 more, every one",
                      "through plot. The monitor stops at curve and curve_end."])
    L += start()
    L += curve_code()
    L += done11()
    L += ["", "; ---- the curve: Y = 100 - 90 sin(2 pi X / 320), rounded"]
    L += byte_table("sine", SINE)
    return program(L, [BMON, CLEAR, PLOT, TABLES])


BROKEN_PLOT = """
; ---- plot, as if the bitmap were 200 rows of 40 bytes: the byte at
; ---- $2000 + 40 x Y + X / 8
plot    ldy yy
        lda xh
        lsr                     ; bit 8 of X, into the carry...
        lda xl
        ror
        lsr
        lsr                     ; ...X / 8
        clc
        adc rowlo40,y
        sta ptr
        lda rowhi40,y
        adc #0
        sta ptr+1
        lda xl
        and #%00000111
        tax
        ldy #0
        lda (ptr),y
        ora pixbit,x
        sta (ptr),y
        rts
rowlo40 !for y, 0, 199 { !byte <(BITMAP + 40 * y) }
rowhi40 !for y, 0, 199 { !byte >(BITMAP + 40 * y) }
pixbit  !byte $80, $40, $20, $10, $08, $04, $02, $01
"""


def broken_asm():
    L = head("broken", ["Where it breaks. plot.asm with a plot that takes the",
                        "bitmap for 200 rows of 40 bytes, as the screen is. The curve and the",
                        "axis land in the wrong cells."])
    L += start()
    L += curve_code()
    L += done11()
    L += ["", "; ---- the curve: Y = 100 - 90 sin(2 pi X / 320), rounded"]
    L += byte_table("sine", SINE)
    return program(L, [BMON, CLEAR, BROKEN_PLOT])


# --- 11.4: lines.asm ---------------------------------------------------------------
CENTRE = (160, 100)
FAN = ([(x, 0) for x in range(0, 320, 40)] + [(319, y) for y in range(0, 200, 25)]
       + [(x, 199) for x in range(319, 0, -40)] + [(0, y) for y in range(199, 0, -25)])


def lines_asm():
    L = head("lines", [f"{len(FAN)} lines from the centre to the edges, every pixel",
                       "through plot. The monitor stops at each line and at fan_end."])
    L += start()
    cx, cy = CENTRE
    for k, (x, y) in enumerate(FAN):
        L += line_to(cx, cy, x, y, f"fan{k}")
    L += A(("fan_end", "nop"))
    L += done11()
    L += ["", "dot     = plot                  ; every pixel through plot"]
    return program(L, [BMON, CLEAR, PLOT, LINE, TABLES])


# --- 11.5: shapes.asm --------------------------------------------------------------
BOX = (16, 12, 140, 88)               # x0, y0, x1, y1: the outline
FBOX = (16, 110, 140, 188)            # the filled box
CIRC = (232, 52, 44)                  # cx, cy, r
DISC = (232, 148, 44)


def shapes_asm():
    L = head("shapes", ["a box of four lines, a box filled by spans, a circle and a",
                        "disc by the midpoint method. The monitor stops at each shape and at",
                        "its end."])
    L += start()
    x0, y0, x1, y1 = BOX
    L += A(("box", "nop"))
    L += line_to(x0, y0, x1, y0) + line_to(x1, y0, x1, y1)
    L += line_to(x1, y1, x0, y1) + line_to(x0, y1, x0, y0)
    x0, y0, x1, y1 = FBOX
    L += A(("fbox", f"lda #{y0}", f"the filled box: lines {y0}-{y1}, X {x0}-{x1}"),
           ("", "sta yy"),
           ("fline", "lda #<" + str(x0)), ("", "sta xl"), ("", f"lda #>{x0}"), ("", "sta xh"),
           ("", f"lda #<{x1}"), ("", "sta xbl"), ("", f"lda #>{x1}"), ("", "sta xbh"),
           ("", "jsr span"), ("", "inc yy"), ("", "lda yy"), ("", f"cmp #{y1 + 1}"),
           ("", "bne fline"))
    for lab, (cx, cy, r), entry in (("circ", CIRC, "circle"), ("disk", DISC, "disc")):
        L += A((lab, f"lda #<{cx}", f"centre ({cx}, {cy}), radius {r}"), ("", "sta cxl"),
               ("", f"lda #>{cx}"), ("", "sta cxh"), ("", f"lda #{cy}"), ("", "sta cy"),
               ("", f"lda #{r}"), ("", "sta rad"), ("", f"jsr {entry}"))
    L += A(("shapes_end", "nop"))
    L += done11()
    L += ["", "dot     = plot                  ; every pixel through plot"]
    return program(L, [BMON, CLEAR, PLOT, LINE, SPAN, CIRCLE, TABLES])


# --- 11.6: clear.asm and swap.asm --------------------------------------------------
def clear_asm():
    L = head("clear", ["the bitmap filled with $AA and cleared twice: by clear1, one",
                       "store in a loop, and by clear, 32. The monitor stops at c1, c1_end,",
                       "c2 and c2_end."])
    L += start()
    L += A(("", "lda #$aa"), ("", "jsr fillbm", "every byte $AA"),
           ("c1", "jsr clear1"), ("c1_end", "lda #$aa"), ("", "jsr fillbm"),
           ("c2", "jsr clear"), ("c2_end", "nop"))
    L += done11()
    return program(L, [BMON, CLEAR, CLEAR1])


STAR_PICTURES = 12                    # the star turns 6 degrees a picture
STAR_R = 90


def star_points(k):
    """the five points of picture k, every second one joined"""
    out = []
    for i in range(5):
        a = math.radians(-90 + 72 * i + 6 * k)
        out.append((160 + round(STAR_R * 1.4 * math.cos(a)), 100 + round(STAR_R * math.sin(a))))
    return out


def star_lines(k):
    p = star_points(k)
    return [(p[i] + p[(i + 2) % 5]) for i in range(5)]


SWAP_LINE = 251                       # the swap: in the lower border, after the window


def swap_asm():
    L = head("swap", [f"a five-pointed star, {STAR_PICTURES} pictures, each drawn in the",
                      "bitmap that is not shown: bank 0's at $2000 or bank 1's at $6000. When",
                      f"a picture is finished, the program waits for line {SWAP_LINE} and switches",
                      "the bank. The monitor stops at picture, drawn and swap."])
    L += [f"BITMAP2 = ${BITMAP2:04x}", f"SCREEN2 = ${SCREEN2:04x}",
          "hpage   = $2a                   ; plot: $00 for bank 0's bitmap, $40 for bank 1's",
          f"pic     = $2b                   ; the picture, 0-{STAR_PICTURES - 1}",
          "lp      = $2c                   ; the picture's lines, $2c/$2d",
          "lix     = $2e                   ; the next byte of them"]
    L += start()
    L += A(("", f"lda #${PAPER_INK:02x}", "bank 1's screen: ink 1, paper 0 too"),
           ("", "ldx #0"),
           ("s2fill", "sta SCREEN2,x"), ("", "sta SCREEN2+$100,x"), ("", "sta SCREEN2+$200,x"),
           ("", "sta SCREEN2+$2e8,x"), ("", "inx"), ("", "bne s2fill"),
           ("", "jsr clear2"),
           ("", "lda #0"), ("", "sta pic"),
           ("", "lda #$40", "bank 0 is shown: draw in bank 1's"), ("", "sta hpage"))
    L += A(("picture", "lda hpage"), ("", "bne pclr2"), ("", "jsr clear"), ("", "jmp pdraw"),
           ("pclr2", "jsr clear2"),
           ("pdraw", "ldx pic", "the picture's five lines, from the table"),
           ("", "lda piclo,x"), ("", "sta lp"), ("", "lda pichi,x"), ("", "sta lp+1"),
           ("", "ldy #0"),
           ("pline", "lda (lp),y"), ("", "sta x0l"), ("", "iny"),
           ("", "lda (lp),y"), ("", "sta x0h"), ("", "iny"),
           ("", "lda (lp),y"), ("", "sta y0"), ("", "iny"),
           ("", "lda (lp),y"), ("", "sta x1l"), ("", "iny"),
           ("", "lda (lp),y"), ("", "sta x1h"), ("", "iny"),
           ("", "lda (lp),y"), ("", "sta y1"), ("", "iny"),
           ("", "sty lix"), ("", "jsr line"), ("", "ldy lix"), ("", "cpy #30"),
           ("", "bne pline"),
           ("drawn", f"lda #{SWAP_LINE}", f"finished: wait for line {SWAP_LINE}"),
           ("pwait", "cmp RASTER"), ("", "bne pwait"),
           ("", "lda CIA2PRA"), ("", "and #%11111100"), ("", "ldx hpage"),
           ("", "beq show0"),
           ("", "ora #%00000010", "bank 1"), ("", "jmp swap"),
           ("show0", "ora #%00000011", "bank 0"),
           ("swap", "sta CIA2PRA"),
           ("", "lda hpage", "and draw in the other"), ("", "eor #$40"), ("", "sta hpage"),
           ("", "inc pic"), ("", "lda pic"), ("", f"cmp #{STAR_PICTURES}"),
           ("", "bne picture"))
    L += done11()
    L += ["", "; ---- the lines of the pictures: x0, y0, x1, y1, six bytes a line"]
    L += [f"piclo   !for k, 0, {STAR_PICTURES - 1} {{ !byte <(stars + 30 * k) }}",
          f"pichi   !for k, 0, {STAR_PICTURES - 1} {{ !byte >(stars + 30 * k) }}"]
    for k in range(STAR_PICTURES):
        row = []
        for x0, y0, x1, y1 in star_lines(k):
            row += [x0 & 255, x0 >> 8, y0, x1 & 255, x1 >> 8, y1]
        L += byte_table("stars" if k == 0 else "", row, 15)
    L += ["", "dot     = plot                  ; every pixel through plot"]
    return program(L, [BMON, CLEAR, clear_routine("clear2", BITMAP2), plot_routine(True),
                       LINE, TABLES])


# --- 11.7: text.asm ----------------------------------------------------------------
TEXT_LINES = [(2, 2, "text on a bitmap"),
              (5, 2, "each glyph is eight bytes in the"),
              (6, 2, "character rom, and each cell of the"),
              (7, 2, "bitmap is eight bytes in a row: a"),
              (8, 2, "glyph goes into a cell whole."),
              (10, 2, "the rom is read with charen at 0.")]
TEXT_BOX = (4, 4, 315, 195)
TEXT_DISC = (250, 150, 30)


def text_asm():
    L = head("text", ["the ROM's glyphs copied into the bitmap, cell by cell, beside",
                      "a frame and a disc. The monitor stops at each line of text and at",
                      "text_end."])
    L += start()
    x0, y0, x1, y1 = TEXT_BOX
    L += line_to(x0, y0, x1, y0) + line_to(x1, y0, x1, y1)
    L += line_to(x1, y1, x0, y1) + line_to(x0, y1, x0, y0)
    cx, cy, r = TEXT_DISC
    L += A(("", f"lda #<{cx}"), ("", "sta cxl"), ("", f"lda #>{cx}"), ("", "sta cxh"),
           ("", f"lda #{cy}"), ("", "sta cy"), ("", f"lda #{r}"), ("", "sta rad"),
           ("", "jsr disc"))
    for k, (row, col, _s) in enumerate(TEXT_LINES):
        L += A((f"tline{k}", "nop"))
        L += btext_at(f"t{k}", row, col)
    L += A(("text_end", "nop"))
    L += done11()
    for k, (_r, _c, s) in enumerate(TEXT_LINES):
        L += text(f"t{k}", s)
    L += ["", "dot     = plot                  ; every pixel through plot"]
    return program(L, [BMON, CLEAR, PLOT, LINE, SPAN, CIRCLE, BTEXT, TABLES])


PROGRAMS = ["order", "rom", "colours", "clash", "plot", "lines", "shapes", "clear", "swap",
            "text", "broken"]


def sources():
    return {name + ".asm": globals()[name + "_asm"]() for name in PROGRAMS}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
