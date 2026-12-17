#!/usr/bin/env python3
"""gen12.py -- the sources of chapter 12, "Multicolour bitmap: 160 x 200 and
four colours per cell".

    python3 gen12.py

Writes, in this folder, the programs of the chapter and the data of its
picture:

  pairs.asm      12.1: one byte, %00011011, in 32 blocks of cells: the four
                 pairs show the four sources of colour, with Color RAM and the
                 screen's high nybble through all sixteen values
  wide.asm       12.2: wide pixels through mcplot: two lines, an axis and a
                 sine curve, one pen each
  slots.asm      12.3: five discs in five colours through mcpen, which finds
                 each colour a place in its cell: where a cell needs a fourth
                 colour of its own, the colour clash of the multicolour bitmap
  landscape.asm  12.4: an original picture, drawn here in Python inside the
                 limits and converted cell by cell
  panel.asm      12.5: the picture above and four lines of text below, the
                 mode switched twice a frame
  broken.asm     Where it breaks: landscape.asm without its Color RAM

Every picture the programs draw is drawn here as well, in Python, by the
same steps: wide_pixels, slots_model and landscape(); meas12.py compares
them with what VICE shows. The routines of chapters 8 and 11 come from
gen08.py and gen11.py, as they are.
"""
import math
import textwrap
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "ch11"))
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402

A, asm_line, HEAD, quiet = G8.A, G8.asm_line, G8.HEAD, G8.quiet
ROWS, routines = G8.ROWS, G8.routines
LINE, CLEAR = G11.LINE, G11.CLEAR
line_pixels, done12 = G11.line_pixels, G11.done11

BITMAP = 0x2000
MEMPTR_BITMAP, CTRL1_BITMAP, CTRL2_MC = 0x18, 0x3B, 0xD8      # bitmap at $2000, BMM, MCM
MEMPTR_TEXT, CTRL1_TEXT, CTRL2_TEXT = 0x15, 0x1B, 0xC8        # the text mode of power-on
PENS = (0x00, 0x55, 0xAA, 0xFF)                               # a pair, four times
BORDER = 11

ZP = G11.ZP.rstrip("\n") + """
pen4    = $2a                   ; mcplot: the pen, its pair four times
ccol    = $2b                   ; mcpen: the cell in Color RAM, $2b/$2c
bgc     = $2d                   ; mcpen: the background, $D021's colour
pdat    = $2e                   ; the table of spans, $2e/$2f
brow    = $30                   ; block: the first row...
bcol    = $31                   ; ...and the first column
scrb    = $32                   ; block: the screen byte...
colb    = $33                   ; ...and Color RAM
kk      = $34                   ; pairs: the block, 0-15
rows7   = $35                   ; block: the rows still to do
"""

MCON = f"""
; ---- mcon: every cell's screen byte set to A and its Color RAM to X, the
; ---- bitmap cleared; then the multicolour bitmap mode on
mcon    ldy #0
mcfill  sta SCREEN,y
        sta SCREEN+$100,y
        sta SCREEN+$200,y
        sta SCREEN+$2e8,y
        iny
        bne mcfill
        txa
mccol   sta COLRAM,y
        sta COLRAM+$100,y
        sta COLRAM+$200,y
        sta COLRAM+$2e8,y
        iny
        bne mccol
        jsr clear
        lda #${MEMPTR_BITMAP:02x}                ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #${CTRL1_BITMAP:02x}                ; BMM on
        sta CTRL1
        lda #${CTRL2_MC:02x}                ; MCM on, 40 columns
        sta CTRL2
        rts
"""

TABLES = """
; ---- line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7), as in chapter 11
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
; ---- wide pixel X: its cell's first byte, 8 x (X / 4), and its pair's mask
xlo     !for x, 0, 159 { !byte <(8 * (x >> 2)) }
xhi     !for x, 0, 159 { !byte >(8 * (x >> 2)) }
xmask   !for x, 0, 159 { !byte $c0 >> (2 * (x & 3)) }
"""

MCPLOT = """
; ---- mcplot: the wide pixel X ($02, 0-159), Y ($04, 0-199) set to the pen in
; ---- $2a: its pair four times, $00, $55, $AA or $FF
mcplot  ldy yy
        ldx xl
        lda xlo,x               ; the cell's first byte...
        clc
        adc ylo,y               ; ...+ the row of cells and the line in the cell
        sta ptr
        lda xhi,x
        adc yhi,y
        sta ptr+1
        ldy #0
        lda (ptr),y
        eor pen4                ; the bits that differ from the pen...
        and xmask,x             ; ...in this pixel's pair only...
        eor (ptr),y             ; ...flipped: the pair becomes the pen's
        sta (ptr),y
        rts
"""

MCPEN = """
; ---- mcpen: the wide pixel X ($02), Y ($04) in colour $24, 0-15. A cell
; ---- has three places for colours of its own: the screen's high nybble
; ---- (pair 01), its low nybble (10) and Color RAM (11). A place that holds
; ---- the background is free. A colour the cell lacks takes the first free
; ---- place; with none, it takes Color RAM, and all of pair 11 changes
mcpen   lda yy
        lsr
        lsr
        lsr
        tay                     ; the row of cells
        lda xl
        lsr
        lsr                     ; X / 4: the column
        clc
        adc rowlo,y
        sta cptr
        sta ccol                ; the same low byte in Color RAM
        lda rowhi,y
        adc #0
        sta cptr+1
        clc
        adc #$d4                ; $D800 - $0400
        sta ccol+1
        ldy #0
        lda ink
        cmp bgc
        beq pen0                ; the background: pair 00
        lda (cptr),y
        lsr
        lsr
        lsr
        lsr
        cmp ink
        beq pen1                ; the high nybble already: 01
        lda (cptr),y
        and #$0f
        cmp ink
        beq pen2                ; the low nybble: 10
        lda (ccol),y
        and #$0f                ; Color RAM has four bits
        cmp ink
        beq pen3                ; Color RAM: 11
        lda (cptr),y            ; a new colour: the high nybble, if free
        lsr
        lsr
        lsr
        lsr
        cmp bgc
        beq take1
        lda (cptr),y            ; the low nybble, if free
        and #$0f
        cmp bgc
        beq take2
take3   lda ink                 ; Color RAM, free or not
        sta (ccol),y
        jmp pen3
take1   lda (cptr),y
        and #$0f
        ldx ink
        ora hi16,x              ; the colour, four bits up
        sta (cptr),y
        jmp pen1
take2   lda (cptr),y
        and #$f0
        ora ink
        sta (cptr),y
        jmp pen2
pen0    lda #$00
        jmp penset
pen1    lda #$55
        jmp penset
pen2    lda #$aa
        jmp penset
pen3    lda #$ff
penset  sta pen4
        jmp mcplot
; ---- the colours 0-15 in the high nybble
hi16    !for c, 0, 15 { !byte c << 4 }
"""

SPANS = """
; ---- draw: spans from the table at ($2e/$2f), four bytes each: Y, the first X,
; ---- the last X, the colour; $FF ends it. Every pixel through mcpen
draw    ldy #0
        lda (pdat),y
        cmp #$ff
        beq drawn
        sta yy
        iny
        lda (pdat),y
        sta xl
        iny
        lda (pdat),y
        sta xbl
        iny
        lda (pdat),y
        sta ink
        lda pdat
        clc
        adc #4
        sta pdat
        bcc dspan
        inc pdat+1
dspan   jsr mcpen
        lda xl
        cmp xbl
        beq draw                ; the last pixel of the span
        inc xl
        jmp dspan
drawn   rts
"""


def head(name, what):
    """the comment at the top, rewrapped to the book's 82 columns"""
    words = " ".join(w.strip() for w in what)
    L = textwrap.wrap(f"{name}.asm -- chapter 12: {words}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    L += [HEAD.rstrip("\n"), f"BITMAP  = ${BITMAP:04x}", ZP.strip("\n")]
    return L


def start(background, screen, colour, border=BORDER):
    """quiet, the colours, then the multicolour bitmap on, every cell alike"""
    return quiet() + A(("", f"lda #{background}", f"the background, pair 00: {background}"),
                       ("", "sta BACKGROUND"), ("", f"lda #{border}"), ("", "sta BORDER"),
                       ("", f"lda #${screen:02x}", f"pairs 01 and 10: {screen >> 4} and "
                        f"{screen & 15}"),
                       ("", f"ldx #{colour}", f"pair 11: {colour}"), ("", "jsr mcon"))


def program(L, parts):
    return "\n".join(L) + "\n" + routines(*parts)


def byte_table(label, values, per=12, decimal=False):
    out = []
    for i in range(0, len(values), per):
        out.append(asm_line(label if i == 0 else "", "!byte " + ", ".join(
            str(v) if v < 10 or decimal else f"${v:02x}" for v in values[i:i + per])))
    return out


# --- 12.1: pairs.asm ---------------------------------------------------------------
PAIRS_BYTE = 0b00011011               # the pairs 00, 01, 10, 11 from the left
PAIRS_BG = 0
PAIRS_SCREEN = 0x72                   # upper blocks: 7 yellow and 2 red
PAIRS_COLOUR = 5                      # lower blocks: 5 green
PAIRS_ROWS = (2, 13)                  # the first row of the upper and lower blocks
PAIRS_W, PAIRS_H = 3, 4               # a block: 3 cells across, 4 rows down
PAIRS_COL = 5                         # block k: from column 5 + 4 x (k AND 7)...
PAIRS_STEP = 5                        # ...and 5 rows lower for k = 8-15


def pairs_blocks():
    """(k, the upper block's row, the lower block's row, the column) of the 16 pairs of blocks"""
    return [(k, PAIRS_ROWS[0] + PAIRS_STEP * (k >> 3), PAIRS_ROWS[1] + PAIRS_STEP * (k >> 3),
             PAIRS_COL + (PAIRS_W + 1) * (k & 7)) for k in range(16)]


BLOCK = f"""
; ---- block: {PAIRS_H} rows of {PAIRS_W} cells from row brow, column bcol: every byte
; ---- %00011011, every screen byte scrb, every Color RAM colb
block   lda #{PAIRS_H}
        sta rows7
        ldx brow
blrow   lda rowlo,x             ; the screen and Color RAM: row X, column bcol
        clc
        adc bcol
        sta cptr
        sta ccol
        lda rowhi,x
        adc #0
        sta cptr+1
        clc
        adc #$d4
        sta ccol+1
        ldy #{PAIRS_W - 1}
blcol   lda scrb
        sta (cptr),y
        lda colb
        sta (ccol),y
        dey
        bpl blcol
        lda bcol                ; the bitmap: $2000 + 320 x row + 8 x column
        asl
        asl
        asl                     ; 8 x the column; bit 8 in the carry
        sta ptr
        lda #0
        rol
        sta ptr+1
        lda ptr
        clc
        adc browlo,x
        sta ptr
        lda ptr+1
        adc browhi,x
        sta ptr+1
        ldy #{8 * PAIRS_W - 1}                 ; {PAIRS_W} cells, {8 * PAIRS_W} bytes
        lda #%00011011
blbyte  sta (ptr),y
        dey
        bpl blbyte
        inx
        dec rows7
        bne blrow
        rts
browlo  !for r, 0, 24 {{ !byte <(BITMAP + 320 * r) }}
browhi  !for r, 0, 24 {{ !byte >(BITMAP + 320 * r) }}
"""


def pairs_asm():
    L = head("pairs", [f"the byte %00011011 in 32 blocks of {PAIRS_W} x {PAIRS_H} cells. Upper "
                       f"blocks: the screen byte ${PAIRS_SCREEN:02X} and Color RAM 0-15. Lower "
                       f"blocks: the screen's high nybble 0-15, its low nybble "
                       f"{PAIRS_SCREEN & 15} and Color RAM {PAIRS_COLOUR}."])
    L += start(PAIRS_BG, 0x00, 0)
    L += A(("", "ldx #15", "the blocks, 15 to 0"),
           ("pblk", "stx kk"), ("", "lda bkcol,x"), ("", "sta bcol"),
           ("", "lda bkup,x"), ("", "sta brow", "the upper block"),
           ("", f"lda #${PAIRS_SCREEN:02x}"), ("", "sta scrb"),
           ("", "lda kk"), ("", "sta colb", "Color RAM: k"), ("", "jsr block"),
           ("", "ldx kk"), ("", "lda bklow,x"), ("", "sta brow", "the lower block"),
           ("", "txa"), ("", "asl"), ("", "asl"), ("", "asl"), ("", "asl"),
           ("", f"ora #${PAIRS_SCREEN & 15:02x}"), ("", "sta scrb", "the high nybble: k"),
           ("", f"lda #{PAIRS_COLOUR}"), ("", "sta colb"), ("", "jsr block"),
           ("", "ldx kk"), ("", "dex"), ("", "bpl pblk"))
    L += done12()
    blocks = pairs_blocks()
    L += ["", "; ---- block k: its column, the upper block's row, the lower block's row"]
    L += byte_table("bkcol", [c for _k, _u, _l, c in blocks], 16, True)
    L += byte_table("bkup", [u for _k, u, _l, _c in blocks], 16, True)
    L += byte_table("bklow", [lo for _k, _u, lo, _c in blocks], 16, True)
    return program(L, [MCON, CLEAR, ROWS, BLOCK])


def pairs_model():
    """{(row, col): (screen byte, Color RAM)} of the 32 blocks' cells"""
    out = {}
    for k, up, low, col in pairs_blocks():
        for r in range(PAIRS_H):
            for d in range(PAIRS_W):
                out[up + r, col + d] = (PAIRS_SCREEN, k)
                out[low + r, col + d] = (k << 4 | PAIRS_SCREEN & 15, PAIRS_COLOUR)
    return out


# --- 12.2: wide.asm ----------------------------------------------------------------
WIDE_BG, WIDE_SCREEN, WIDE_COLOUR = 0, 0x72, 5     # black; 7 yellow, 2 red; 5 green
WIDE_AXIS = 100
SINE = [WIDE_AXIS - round(90 * math.sin(2 * math.pi * x / 160)) for x in range(160)]
WIDE_LINES = [(0, 0, 159, 199), (0, 199, 159, 0)]   # pen 3, Color RAM's


def wide_asm():
    L = head("wide", ["two lines in pen 3, an axis in pen 2 and a sine curve in pen 1,",
                      "every wide pixel through mcplot. The monitor stops at diag, axis,",
                      "curve and wide_end."])
    L += start(WIDE_BG, WIDE_SCREEN, WIDE_COLOUR)
    L += A(("diag", f"lda #${PENS[3]:02x}", "pen 3: Color RAM's colour"), ("", "sta pen4"))
    for x0, y0, x1, y1 in WIDE_LINES:
        L += G11.line_to(x0, y0, x1, y1)
    L += A(("axis", f"lda #${PENS[2]:02x}", "pen 2: the low nybble"), ("", "sta pen4"),
           ("", f"lda #{WIDE_AXIS}"), ("", "sta yy"), ("", "lda #0"), ("", "sta xh"),
           ("", "sta xl"),
           ("aloop", "jsr mcplot"), ("", "inc xl"), ("", "lda xl"), ("", "cmp #160"),
           ("", "bne aloop"),
           ("curve", f"lda #${PENS[1]:02x}", "pen 1: the high nybble"), ("", "sta pen4"),
           ("", "ldx #0"),
           ("cloop", "stx xl"), ("", "lda sine,x"), ("", "sta yy"), ("", "jsr mcplot"),
           ("", "ldx xl"), ("", "inx"), ("", "cpx #160"), ("", "bne cloop"),
           ("wide_end", "nop"))
    L += done12()
    L += ["", "; ---- the curve: Y = 100 - 90 sin(2 pi X / 160), rounded"]
    L += byte_table("sine", SINE)
    L += ["", "dot     = mcplot                ; every pixel of a line through mcplot"]
    return program(L, [MCON, CLEAR, MCPLOT, LINE, TABLES])


def wide_pixels():
    """{(x, y): pen} in the order the program draws"""
    out = {}
    for x0, y0, x1, y1 in WIDE_LINES:
        for p in line_pixels(x0, y0, x1, y1):
            out[p] = 3
    for x in range(160):
        out[x, WIDE_AXIS] = 2
    for x in range(160):
        out[x, SINE[x]] = 1
    return out


# --- 12.3: slots.asm ---------------------------------------------------------------
SLOTS_BG = 0
DISC_COLOURS = [2, 5, 3, 7, 1]        # red, green, cyan, yellow, white
DISC_RX, DISC_RY = 18, 36             # wide pixels across, lines down: a round disc
DISC_CENTRES = [(80 + round(14 * math.cos(math.radians(-90 + 72 * k))),
                 100 + round(28 * math.sin(math.radians(-90 + 72 * k)))) for k in range(5)]


def disc_spans(cx, cy):
    out = []
    for y in range(cy - DISC_RY, cy + DISC_RY + 1):
        t = 1 - ((y - cy) / DISC_RY) ** 2
        half = int(DISC_RX * math.sqrt(max(t, 0)) + 0.5) if t > 0 else 0
        out.append((y, cx - half, cx + half))
    return out


def spans():
    """(y, x0, x1, colour) in the order slots.asm draws them"""
    return [(y, a, b, c) for (cx, cy), c in zip(DISC_CENTRES, DISC_COLOURS)
            for y, a, b in disc_spans(cx, cy)]


def slots_model():
    """mcpen in Python: (pixels {(x, y): pair}, screen {cell: byte}, colour {cell: nybble},
    wanted {(x, y): colour}, events: the cells where a fourth colour took Color RAM)"""
    screen, colour, pix, wanted, events = {}, {}, {}, {}, []
    bg = SLOTS_BG
    for y, a, b, c in spans():
        for x in range(a, b + 1):
            cell = (y >> 3, x >> 2)
            s = screen.get(cell, bg << 4 | bg)
            k = colour.get(cell, bg)
            wanted[x, y] = c
            if c == bg:
                pair = 0
            elif s >> 4 == c:
                pair = 1
            elif s & 15 == c:
                pair = 2
            elif k == c:
                pair = 3
            elif s >> 4 == bg:
                screen[cell], pair = (c << 4) | (s & 15), 1
            elif s & 15 == bg:
                screen[cell], pair = (s & 0xF0) | c, 2
            else:
                if k != bg:
                    events.append((cell, k, c))
                colour[cell], pair = c, 3
            pix[x, y] = pair
    return pix, screen, colour, wanted, events


def slots_asm():
    sp = spans()
    L = head("slots", [f"five discs in five colours, {len(sp)} spans, every wide pixel",
                       "through mcpen, which finds the colour a place in its cell. The",
                       "monitor stops at draw and draw_end."])
    L += start(SLOTS_BG, SLOTS_BG << 4 | SLOTS_BG, SLOTS_BG)
    L += A(("", f"lda #{SLOTS_BG}", "mcpen's background"), ("", "sta bgc"),
           ("", "lda #0"), ("", "sta xh"),
           ("", "lda #<discs"), ("", "sta pdat"), ("", "lda #>discs"), ("", "sta pdat+1"),
           ("draw0", "jsr draw"), ("draw_end", "nop"))
    L += done12()
    L += ["", "; ---- the discs: Y, first X, last X, colour"]
    for k, ((cx, cy), c) in enumerate(zip(DISC_CENTRES, DISC_COLOURS)):
        L.append(f"; disc {k}: centre ({cx}, {cy}), colour {c}")
        for i, (y, a, b) in enumerate(disc_spans(cx, cy)):
            if i % 4 == 0:
                L.append(asm_line("discs" if k == 0 and i == 0 else "", "!byte " + ", ".join(
                    f"{v}" for row in [(yy, aa, bb, c) for yy, aa, bb in
                                       disc_spans(cx, cy)[i:i + 4]] for v in row)))
    L.append(asm_line("", "!byte $ff", "the end"))
    return program(L, [MCON, CLEAR, MCPLOT, MCPEN, SPANS, ROWS, TABLES])


# --- 12.4: the picture -------------------------------------------------------------
LAND_BG = 0                           # black: the outlines, and the background of every cell
LAND_BORDER = 0
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
COLOUR_NAMES = ["black", "white", "red", "cyan", "purple", "green", "blue", "yellow",
                "orange", "brown", "light red", "dark grey", "grey", "light green",
                "light blue", "light grey"]


def ridge_mountains(x):
    peaks = [(10, 92), (38, 70), (62, 88), (90, 66), (124, 90), (150, 74)]
    return int(min(py + abs(x - px) * 1.1 for px, py in peaks))


def ridge_hill(x):
    return int(126 - 14 * math.sin((x + 10) / 160 * math.pi * 1.3)
               + 6 * math.sin(x / 9.0) * 0.3)


def edge(mask, W=160, H=200):
    """the pixels of a shape with a neighbour, left, right, above or below,
    outside it: its outline, one wide pixel thick. The picture's own edges
    do not count"""
    out = set()
    for x, y in mask:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in mask:
                out.add((x, y))
                break
    return out


def landscape():
    """the picture, 200 rows of 160 colours: original, drawn by these rules.
    Every shape has a black outline, and black is the background: the
    outlines, and the dithers with black, cost no cell a colour"""
    W, H = 160, 200
    img = [[LAND_BG] * W for _ in range(H)]

    def fill(mask, colour):
        for x, y in mask:
            img[y][x] = colour

    def shape(mask, colour, line=True):
        fill(mask, colour)
        if line:
            fill(edge(mask), 0)

    def dither(y, x, level):                            # level 0-16: how much of the new colour
        return BAYER[y % 4][x % 4] < level

    for y in range(H):                                  # the sky: black, blue, cyan
        for x in range(W):
            if y < 12:
                c = 0
            elif y < 28:
                c = 6 if dither(y, x, (y - 12) + 1) else 0
            elif y < 36:
                c = 6
            elif y < 68:
                c = 3 if dither(y, x, (y - 36) // 2) else 6
            else:
                c = 3
            img[y][x] = c
    sx, sy, sr = 112, 32, 11                            # the sun
    shape({(x, y) for y in range(H) for x in range(W)
           if (2 * (x - sx) + 1) ** 2 + (y - sy) ** 2 < (2 * sr) ** 2}, 7)
    shape({(x, y) for y in range(H) for x in range(W)   # clouds, one outline round them all
           if any(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
                  for cx, cy, rx, ry in ((30, 52, 14, 5), (44, 48, 9, 4), (70, 60, 10, 4)))}, 1)
    mountains = {(x, y) for x in range(W) for y in range(ridge_mountains(x), H)}
    shape(mountains, 12)
    for x in range(W):                                  # snow under the higher peaks
        r = ridge_mountains(x)
        if r < 80:
            for y in range(r + 1, r + 6):
                img[y][x] = 1
    fill(edge(mountains), 0)
    hill = {(x, y) for x in range(W) for y in range(ridge_hill(x), H)}
    shape(hill, 5)
    for x, y in hill:                                   # the hill's shadow: black dots
        if x > 112 and dither(y, x, (x - 112) // 6) and (x, y - 1) in hill:
            img[y][x] = 0
    fill({(x, y) for x in range(40, 42) for y in range(140, 158)}, 0)     # a tree
    crown = {(x, y) for x in range(28, 54) for y in range(114, 144)
             if ((x - 40.5) / 9.9) ** 2 + ((y - 128) / 12.9) ** 2 <= 1}
    shape(crown, 5)
    fill({(x, y) for x, y in crown if dither(y, x, 3)}, 0)
    walls = {(x, y) for x in range(80, 104) for y in range(136, 152)}     # the house
    shape(walls, 2)                                     # on whole cells: columns 20-25, rows 17-18
    for x0 in (83, 96):
        shape({(x, y) for x in range(x0, x0 + 5) for y in range(139, 145)}, 7)
    fill({(x, y) for x in range(90, 94) for y in range(141, 152)}, 0)
    roof = set()
    for y in range(120, 136):
        half = (y - 120) * 13 // 15 + 1
        roof |= {(x, y) for x in range(92 - half, 92 + half)}
    shape(roof, 4)
    lake = {(x, y) for x in range(4, 78) for y in range(164, 196)       # a lake, with glints
            if ((x - 40.5) / 35) ** 2 + ((y - 179.5) / 13) ** 2 <= 1}
    shape(lake, 3)
    fill({(x, y) for x, y in lake - edge(lake) if y % 6 == 2 and (x + 2 * y) % 13 < 4}, 1)
    return img


def own_counts(img, bg):
    """{n: cells with n colours of their own} with this background"""
    out = {}
    for r in range(25):
        for c in range(40):
            own = {img[y][x] for y in range(8 * r, 8 * r + 8)
                   for x in range(4 * c, 4 * c + 4)} - {bg}
            out[len(own)] = out.get(len(own), 0) + 1
    return out


def convert(img, bg):
    """a picture of 160 x 200 colours -> (bitmap, screen, Color RAM, the colours of
    each cell). Each cell's own colours, those other than the background, go by how
    many pixels use them: the commonest to Color RAM (pair 11), then the screen's
    high nybble (01), then its low one (10). More than three is an error."""
    bitmap, screen, colour, cells = bytearray(8000), bytearray(1000), bytearray(1000), []
    for r in range(25):
        for c in range(40):
            count = {}
            for y in range(8 * r, 8 * r + 8):
                for x in range(4 * c, 4 * c + 4):
                    k = img[y][x]
                    if k != bg:
                        count[k] = count.get(k, 0) + 1
            own = sorted(count, key=lambda k: (-count[k], k))
            if len(own) > 3:
                raise ValueError(f"cell row {r}, column {c}: {len(own)} colours of its own, "
                                 f"{own}")
            slot = {bg: 0}
            for pair, k in zip((3, 1, 2), own):
                slot[k] = pair
            hi = next((k for k in own if slot[k] == 1), bg)
            lo = next((k for k in own if slot[k] == 2), bg)
            n = 40 * r + c
            screen[n], colour[n] = hi << 4 | lo, next((k for k in own if slot[k] == 3), bg)
            for line in range(8):
                v = 0
                for x in range(4 * c, 4 * c + 4):
                    v = v << 2 | slot[img[8 * r + line][x]]
                bitmap[8 * n + line] = v
            cells.append(own)
    return bytes(bitmap), bytes(screen), bytes(colour), cells


# --- 12.5: the panel ---------------------------------------------------------------
PANEL_ROWS = 19                       # rows 0-18 of the picture
PANEL_TEXT_LINE = 205                 # the text mode from here: row 19, empty in both modes
PANEL_PICTURE_LINE = 251              # and the picture from here: the lower border
PANEL_INK = 1
PANEL_TEXT = ["",
              " a picture above, text below:",
              f" the mode changes on line {PANEL_TEXT_LINE},",
              f" and back on line {PANEL_PICTURE_LINE}, every frame.",
              ""]


def scr(ch):
    """a character as a screen code of the upper-case set"""
    if "a" <= ch <= "z":
        return ord(ch) - ord("a") + 1
    if ch == "@":
        return 0
    assert 32 <= ord(ch) < 64, ch
    return ord(ch)


def panel_data():
    """the picture's rows 0-18, row 19 empty, and five rows of text"""
    bitmap, screen, colour, _cells = convert(landscape(), LAND_BG)
    keep = 320 * PANEL_ROWS
    bm = bitmap[:keep] + bytes(8000 - keep)
    sc, co = bytearray(screen), bytearray(colour)
    for n in range(40 * PANEL_ROWS, 1000):
        sc[n], co[n] = 0x20, PANEL_INK
    for k, s in enumerate(PANEL_TEXT):
        for i, ch in enumerate(s.ljust(40)):
            sc[40 * (PANEL_ROWS + 1 + k) + i] = scr(ch)
    # between the three stores of line 205 the text mode reads its glyphs
    # from $2000, the bitmap: the space of row 19, code 32, is then cell 32
    # of the picture, sky, and must be empty there too
    assert not any(bm[8 * 0x20:8 * 0x21]) and set(sc[40 * PANEL_ROWS:40 * PANEL_ROWS + 40]) == {0x20}
    return bm, bytes(sc), bytes(co)


def picture_asm(name, what, colours=True, loop=False):
    L = head(name, what)
    L += quiet()
    L += A(("", f"lda #{LAND_BG}", f"the background, pair 00: {LAND_BG}, {COLOUR_NAMES[LAND_BG]}"),
           ("", "sta BACKGROUND"), ("", f"lda #{LAND_BORDER}"), ("", "sta BORDER"),
           ("copy", "ldx #0", "1,000 bytes of colours: the screen" +
            (" and Color RAM" if colours else " only")),
           ("cploop", "lda scrdata,x"), ("", "sta SCREEN,x"),
           ("", "lda scrdata+$100,x"), ("", "sta SCREEN+$100,x"),
           ("", "lda scrdata+$200,x"), ("", "sta SCREEN+$200,x"),
           ("", "lda scrdata+$2e8,x"), ("", "sta SCREEN+$2e8,x"))
    if colours:
        L += A(("", "lda coldata,x"), ("", "sta COLRAM,x"),
               ("", "lda coldata+$100,x"), ("", "sta COLRAM+$100,x"),
               ("", "lda coldata+$200,x"), ("", "sta COLRAM+$200,x"),
               ("", "lda coldata+$2e8,x"), ("", "sta COLRAM+$2e8,x"))
    L += A(("", "inx"), ("", "bne cploop"),
           ("copy_end", f"lda #${MEMPTR_BITMAP:02x}", "the screen at $0400, the bitmap at $2000"),
           ("", "sta MEMPTR"),
           ("", f"lda #${CTRL1_BITMAP:02x}", "BMM on"), ("", "sta CTRL1"),
           ("", f"lda #${CTRL2_MC:02x}", "MCM on"), ("", "sta CTRL2"))
    L += done12(hang=not loop)
    if loop:
        L += A(("frame", f"lda #{PANEL_TEXT_LINE}", f"line {PANEL_TEXT_LINE}: row 19, empty"),
               ("pw1", "cmp RASTER"), ("", "bne pw1"),
               ("", f"lda #${CTRL1_TEXT:02x}", "BMM off..."), ("", "sta CTRL1"),
               ("", f"lda #${CTRL2_TEXT:02x}", "...MCM off..."), ("", "sta CTRL2"),
               ("", f"lda #${MEMPTR_TEXT:02x}", "...and the characters from the ROM at $1000"),
               ("", "sta MEMPTR"),
               ("text_on", f"lda #{PANEL_PICTURE_LINE}", f"line {PANEL_PICTURE_LINE}: the lower border"),
               ("pw2", "cmp RASTER"), ("", "bne pw2"),
               ("", f"lda #${CTRL1_BITMAP:02x}", "the picture again"), ("", "sta CTRL1"),
               ("", f"lda #${CTRL2_MC:02x}"), ("", "sta CTRL2"),
               ("", f"lda #${MEMPTR_BITMAP:02x}"), ("", "sta MEMPTR"),
               ("pic_on", "jmp frame"))
    data = "panel" if loop else "landscape"
    L += ["", "; ---- the bitmap, where the VIC-II reads it; the colours after it",
          "        * = BITMAP", f'        !binary "{data}_bitmap.bin"',
          f'scrdata !binary "{data}_screen.bin"']
    if colours:
        L += [f'coldata !binary "{data}_colour.bin"']
    return "\n".join(L) + "\n"


def landscape_asm():
    return picture_asm("landscape", ["an original picture, 160 x 200 in blue, cyan, white, yellow,",
                                     "grey, green, black, red and purple, never more than three",
                                     "colours of its own in a cell. The bitmap loads at $2000; the",
                                     "program copies the screen's colours and Color RAM."])


def panel_asm():
    return picture_asm("panel", ["the picture's rows 0-18 above, five rows of text below. Every",
                                 f"frame the text mode goes on in line {PANEL_TEXT_LINE}, in the empty "
                                 f"row 19, and the picture's mode in line {PANEL_PICTURE_LINE},",
                                 "in the lower border. The monitor stops at frame, text_on and",
                                 "pic_on."], loop=True)


def broken_asm():
    return picture_asm("broken", ["Where it breaks. landscape.asm without the copy of Color",
                                  "RAM: pair 11 shows whatever Color RAM held."], colours=False)


PROGRAMS = ["pairs", "wide", "slots", "landscape", "panel", "broken"]


def sources():
    return {name + ".asm": globals()[name + "_asm"]() for name in PROGRAMS}


def data():
    bm, sc, co, _cells = convert(landscape(), LAND_BG)
    pb, ps, pc = panel_data()
    return {"landscape_bitmap.bin": bm, "landscape_screen.bin": sc, "landscape_colour.bin": co,
            "panel_bitmap.bin": pb, "panel_screen.bin": ps, "panel_colour.bin": pc}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, b in data().items():
        open(os.path.join(HERE, name), "wb").write(b)
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
