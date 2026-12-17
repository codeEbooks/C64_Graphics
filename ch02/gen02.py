#!/usr/bin/env python3
"""gen02.py -- writes the sources of chapter 2, "Meet the VIC-II".

    python3 gen02.py

No source of this chapter is written by hand. They are put together here
from a few shared pieces:

    steal.asm          the screen on and eight empty sprites low in the
                       border; the border and the background black, then
                       white, every 21 cycles: where the processor is stopped
    regs.asm           writes 0 to each of the 64 registers, reads it back,
                       prints the 64 values, and checks the 15 copies
    control.asm        the screen's edges at the power-on values of $D011
                       and $D016: 25 rows, 40 columns
    control_small.asm  the same with bit 3 of both at 0: 24 rows, 38 columns
    mode_text.asm      the picture of scene02.py in standard characters
    mode_multi.asm     ... in multicolour characters
    mode_ecm.asm       ... in extended background colour mode
    mode_bitmap.asm    ... in hires bitmap
    mode_mcbitmap.asm  ... in multicolour bitmap
    mode_sprites.asm   the hires bitmap and eight sprites
    dots.asm           the screen off, the border set to black with STA and
                       to white with INC: on the 8562 and 8565 every write
                       leaves a grey dot
    dots_sta.asm       the same loop with STA only
    bank0.asm-bank3.asm  the screen in each of the VIC-II's four banks, the
                       font at $1000 of the bank, filled with a checkerboard
    den.asm            YSCROLL set to 7 with AND and ORA: the text four lines lower
    den_bad.asm        YSCROLL set to 7 with LDA #7: Where it breaks

Then ACME:

    acme -f cbm -o steal.prg steal.asm      (and so on for each source)
"""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import scene02 as SC            # noqa: E402

# steal.asm: the loop, and the eight sprites, at a Y below the window
STEAL = [("stx BORDER", 4), ("stx BACKGROUND", 4), ("nop", 2),
         ("sty BORDER", 4), ("sty BACKGROUND", 4), ("jmp loop", 3)]      # 21: a line is 3
STEAL_Y = 252                   # sprite DMA in lines 252-272: the lower border
STEAL_BLOCK = 13                # their 63 bytes of zeros at $0340

# regs.asm: the key, where the dump goes, and the registers that change by
# themselves (left out of the copies' test)
KEY = "0123456789ABCDEF "
DUMP_ROW = 4
VOLATILE = (0x11, 0x12, 0x19, 0x1E, 0x1F)

# control.asm: the two values of $D011 and $D016
CONTROL = {"control": (0x1B, 0xC8, "25 ROWS, 40 COLUMNS"),
           "control_small": (0x13, 0xC0, "24 ROWS, 38 COLUMNS")}
EDGE_BORDER, EDGE_PAPER, EDGE_INK = 12, 1, 0      # 12 grey, 1 white, 0 black

# the sprites of mode_sprites.asm: window x, y; colour; multicolour; expanded
BALLOONS = [(136, 12, 1, False, False), (164, 26, 7, False, False),
            (192, 8, 3, False, False), (220, 24, 5, False, False),
            (132, 48, 10, True, False), (160, 60, 13, True, False),
            (188, 44, 14, True, False), (214, 56, 15, True, True)]
BALLOON_MC = (0, 1)             # $D025 0 black (string, outline), $D026 1 white (light)
BALLOON_BLOCKS = (253, 254)     # $3f40 hires, $3f80 multicolour: after the bitmap

# dots.asm
DOTS = [("lda #0", 2), ("sta BORDER", 4), ("inc BORDER", 6), ("jmp loop", 3)]
DOTS_STA = [("lda #0", 2), ("sta BORDER", 4), ("lda #1", 2), ("sta BORDER", 4), ("jmp loop", 3)]

# bank0-3.asm
BANK_TEXT = [(10, 4, "THE VIC-II READS ITS FONT FROM"), (12, 4, "OFFSET $1000 OF BANK n,"),
             (14, 4, "AND THE PROGRAM HAS FILLED THE"), (16, 4, "RAM THERE WITH A CHECKERBOARD.")]
CHECKER = (0xAA, 0x55)

# den.asm
DEN_BORDER, DEN_PAPER, DEN_INK = 12, 1, 0
YSCROLL = 7


def scr(s):
    """screen codes of the upper-case set"""
    out = []
    for ch in s:
        o = ord(ch)
        if 0x41 <= o <= 0x5A:
            out.append(o - 0x40)
        elif 0x20 <= o <= 0x3F:
            out.append(o)
        elif ch == "$":
            out.append(0x24)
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


def clear(colour, screen="SCREEN", code=0x20):
    return f"""\
        ldx #0                  ; 1,000 cells: four strips of 256, the last
-       lda #${code:02x}                ; one overlapping the third
        sta {screen},x
        sta {screen} + $100,x
        sta {screen} + $200,x
        sta {screen} + $2e8,x
        lda #{colour}
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -
"""


def copy1000(src, dst):
    return f"""\
        ldx #0                  ; {src} to {dst}: 1,000 bytes
-       lda {src},x
        sta {dst},x
        lda {src} + $100,x
        sta {dst} + $100,x
        lda {src} + $200,x
        sta {dst} + $200,x
        lda {src} + $2e8,x
        sta {dst} + $2e8,x
        inx
        bne -
"""


# tprint: text straight into screen memory (character mode)
TPRINT = """\
; ---------------------------------------------------------------------------
; tprint: text into the screen. Each entry: row, column, number of
; characters, then their screen codes; $ff ends the table.
tprint  lda #<text_table
        sta $f9
        lda #>text_table
        sta $fa
tnext   jsr fetch
        cmp #$ff
        beq tdone
        tay
        clc
        lda scr_lo,y
        sta $fb
        lda scr_hi,y
        sta $fc
        jsr fetch               ; the column
        clc
        adc $fb
        sta $fb
        bcc +
        inc $fc
+       jsr fetch
        tax                     ; the count
        ldy #0
tchar   sty $f8
        jsr fetch
        ldy $f8
        sta ($fb),y
        iny
        dex
        bne tchar
        jmp tnext
tdone   rts

fetch   ldy #0
        lda ($f9),y
        inc $f9
        bne +
        inc $fa
+       rts

scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }
"""


def text_table(entries):
    """entries: (row, column, text)"""
    out = ["text_table"]
    for row, col, text in entries:
        codes = scr(text)
        out.append(f"        !byte {row}, {col}, {len(codes)}"
                   f"                ; {text}")
        out.append(byte_rows(codes))
    out.append("        !byte $ff")
    return "\n".join(out)


def loop_lines(loop):
    return "\n".join(f"{'loop' if i == 0 else '':8}{ins:24}; {c} cycles"
                     for i, (ins, c) in enumerate(loop))


# ---------------------------------------------------------------------------
# 2.1 the processor stopped

def steal():
    total = sum(c for _, c in STEAL)
    return f"""\
; steal.asm -- chapter 2: where the VIC-II stops the processor. The screen
; is on (25 bad lines) and shows nothing but spaces; eight sprites with no
; pixels have their DMA in lines {STEAL_Y}-{STEAL_Y + 20}, in the lower border. The loop
; turns the border and the background black (X), then white (Y), and takes
; {total} cycles: three to a line of 63, so the stripes stand in columns, and
; they move sideways after every line where the processor had to wait.
{HEAD}
start   sei                     ; no interrupts: nothing else runs
        lda #0                  ; 0 black, both
        sta BORDER
        sta BACKGROUND
{clear(1)}
        lda #0                  ; the sprites' 63 bytes: all 0, no pixel
        ldx #62
-       sta ${STEAL_BLOCK * 64:04x},x
        dex
        bpl -
        ldx #7
-       lda #{STEAL_BLOCK}                 ; every sprite's pointer: block {STEAL_BLOCK}, ${STEAL_BLOCK * 64:04x}
        sta SCREEN + $3f8,x
        dex
        bpl -
        ldx #14
-       lda #{STEAL_Y}                ; Y {STEAL_Y}: below the window
        sta SP0Y,x
        lda #0
        sta SP0X,x
        dex
        dex
        bpl -
        lda #%11111111          ; all eight sprites on
        sta SPENA
        ldx #0                  ; 0 black
        ldy #1                  ; 1 white
{loop_lines(STEAL)}
"""


# ---------------------------------------------------------------------------
# 2.2 the register map

def regs():
    key = scr(KEY)
    vol = [1 if r in VOLATILE else 0 for r in range(64)]
    digits = scr("0123456789ABCDEF")
    header = "REG  " + " ".join(f"+{k}" for k in range(8))
    entries = [(2, 0, "READ BACK AFTER WRITING $00"), (3, 0, header),
               (DUMP_ROW + 9, 0, "COPIES THAT AGREE:")]
    return f"""\
; regs.asm -- chapter 2: the 64 registers of the VIC-II. Each one in turn:
; keep its value, write 0, read it back, put the value back. Then the 64
; values read, in hexadecimal, eight to a row from row {DUMP_ROW}. The VIC-II
; answers at 16 places in $D000-$D3FF: the program compares the 15 copies
; with the first, leaving out the registers that change by themselves
; ($D011, $D012, $D019, $D01E, $D01F), and prints how many agree.
; Row 0 is the key that tools/screen.py reads the photograph with.
{HEAD}
start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
{clear(1)}
        ldx #{len(key) - 1}
-       lda key,x               ; row 0: the key
        sta SCREEN,x
        dex
        bpl -

        ldx #0                  ; the test, register by register
test    lda VIC,x
        sta keep                ; the value before
        lda #0
        sta VIC,x               ; write 0
        lda VIC,x               ; and read it back
        sta result,x
        lda keep
        sta VIC,x               ; the value before, back
        inx
        cpx #64
        bne test
        lda #0                  ; the colours again: the test put them back
        sta BORDER
        sta BACKGROUND

        lda #0                  ; the copies: $D040, $D080 ... $D3C0
        sta same
        lda #$40
        sta $fd
        lda #$d0
        sta $fe
copy    ldy #0
        ldx #0                  ; X counts the registers that differ
cmpr    lda volatile,y
        bne skip
        lda ($fd),y
        cmp VIC,y
        beq skip
        inx
skip    iny
        cpy #64
        bne cmpr
        txa
        bne +
        inc same                ; all 59 agree
+       clc
        lda $fd
        adc #64
        sta $fd
        bcc +
        inc $fe
+       lda $fe
        cmp #$d4
        bne copy

        jsr tprint
        lda #<(SCREEN + {DUMP_ROW} * 40)  ; the dump
        sta $fb
        lda #>(SCREEN + {DUMP_ROW} * 40)
        sta $fc
        ldx #0                  ; X: the register
drow    ldy #0
        lda #$d0                ; the address of the row
        jsr hex
        txa
        jsr hex
dcol    lda result,x
        iny
        jsr hex
        inx
        txa
        and #7
        bne dcol
        clc
        lda $fb
        adc #40
        sta $fb
        bcc +
        inc $fc
+       cpx #64
        bne drow
        lda #<(SCREEN + {DUMP_ROW + 9} * 40 + 19)
        sta $fb
        lda #>(SCREEN + {DUMP_ROW + 9} * 40 + 19)
        sta $fc
        ldy #0
        lda same
        jsr hex
done    jmp done

; hex: A as two hexadecimal digits at ($fb),y; Y moves on by two
hex     stx xsave
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda digits,x
        sta ($fb),y
        iny
        pla
        and #$0f
        tax
        lda digits,x
        sta ($fb),y
        iny
        ldx xsave
        rts

{TPRINT}
{text_table(entries)}

keep    !byte 0
same    !byte 0
xsave   !byte 0
digits
{byte_rows(digits, 16)}
key
{byte_rows(key)}
volatile                        ; 1: left out of the test of the copies
{byte_rows(vol, 16)}
result  !fill 64, 0
"""


# ---------------------------------------------------------------------------
# 2.3 the two control registers

def control(name):
    c1, c2, words = CONTROL[name]
    entries = [(10, 9, f"CTRL1 = ${c1:02X}  CTRL2 = ${c2:02X}"), (12, 10, words)]
    return f"""\
; {name}.asm -- chapter 2: the edges of the screen. A frame of reverse
; spaces around the 40 x 25 cells, and CTRL1 = ${c1:02x}, CTRL2 = ${c2:02x}:
; RSEL (bit 3 of $D011) {'on: 25 rows' if c1 & 8 else 'off: 24 rows'}, CSEL (bit 3 of $D016) {'on: 40 columns' if c2 & 8 else 'off: 38 columns'},
; YSCROLL {c1 & 7}, XSCROLL {c2 & 7}.
{HEAD}
start   sei
        lda #{EDGE_BORDER}                 ; 12 grey
        sta BORDER
        lda #{EDGE_PAPER}                  ; 1 white
        sta BACKGROUND
{clear(EDGE_INK)}
        ldx #39                 ; the frame: rows 0 and 24
-       lda #$a0                ; a reverse space
        sta SCREEN,x
        sta SCREEN + 24 * 40,x
        dex
        bpl -
        ldx #24                 ; columns 0 and 39
-       lda scr_lo,x
        sta $fb
        lda scr_hi,x
        sta $fc
        lda #$a0
        ldy #0
        sta ($fb),y
        ldy #39
        sta ($fb),y
        dex
        bpl -
        jsr tprint
        lda #${c1:02x}                ; %{c1:08b}
        sta CTRL1
        lda #${c2:02x}                ; %{c2:08b}
        sta CTRL2
done    jmp done

{TPRINT}
{text_table(entries)}
"""


# ---------------------------------------------------------------------------
# 2.4 five modes, eight sprites

def balloon(multicolour):
    """the 63 bytes of a balloon, 24 x 21: a round body, a light, a string.
    In multicolour the pairs are %01 the string ($D025), %10 the body (the
    sprite's own colour), %11 the light ($D026)."""
    STRING, BODY, LIGHT = 1, 2, 3
    pix = [[0] * 24 for _ in range(21)]
    for y in range(21):
        for x in range(24):
            if (x - 11.5) ** 2 / 9.5 ** 2 + (y - 7.5) ** 2 / 7.8 ** 2 <= 1:
                pix[y][x] = BODY
    for y in range(16, 21):
        pix[y][12] = STRING
    pix[15][11] = pix[15][12] = BODY                       # the knot
    if multicolour:
        for y in range(3, 7):
            for x in range(6, 10):
                if (x - 7.5) ** 2 + (y - 4.5) ** 2 <= 3:
                    pix[y][x] = LIGHT
    out = []
    for y in range(21):
        for b in range(3):
            v = 0
            if multicolour:
                for i in range(4):
                    x = 8 * b + 2 * i
                    v |= max(pix[y][x], pix[y][x + 1]) << (6 - 2 * i)
            else:
                for i in range(8):
                    v |= (1 if pix[y][8 * b + i] else 0) << (7 - i)
            out.append(v)
    return out


def mode_data():
    """every mode's data, and the picture each should show"""
    px = SC.picture()
    return px, {name: f(px) for name, f in SC.MODES.items()}


MODE_TEXT = {
    "text": "standard characters: one background, an ink for each cell, 256 characters",
    "multi": "multicolour characters: three colours for the screen, an ink 0-7 for each cell",
    "ecm": "extended background colour: four backgrounds, an ink for each cell, 64 characters",
    "bitmap": "hires bitmap: two colours in every 8 x 8 cell",
    "mcbitmap": "multicolour bitmap: the background and three colours in every 4 x 8 cell",
}


def mode_program(name, data, sprites=False):
    lines, regs = [], []
    if name in ("text", "multi", "ecm"):
        regs.append(("CTRL1", 0x5B if name == "ecm" else 0x1B,
                     "extended background, screen on, 25 rows" if name == "ecm"
                     else "character mode, screen on, 25 rows"))
        regs.append(("CTRL2", 0xD8 if name == "multi" else 0xC8,
                     "multicolour, 40 columns" if name == "multi" else "40 columns"))
        regs.append(("MEMPTR", 0x18, "screen at $0400, characters at $2000"))
        if name == "ecm":
            for k, reg in enumerate(("BACKGROUND", "BG1", "BG2", "BG3")):
                regs.append((reg, data["backgrounds"][k], f"background {k}: screen codes {64 * k}-{64 * k + 63}"))
        else:
            regs.append(("BACKGROUND", data["background"], "the background"))
        if name == "multi":
            regs.append(("BG1", data["mc1"], "the second colour of the screen: pair %01"))
            regs.append(("BG2", data["mc2"], "the third: pair %10"))
    else:
        regs.append(("CTRL1", 0x3B, "bitmap mode, screen on, 25 rows"))
        regs.append(("CTRL2", 0xD8 if name == "mcbitmap" else 0xC8,
                     "multicolour, 40 columns" if name == "mcbitmap" else "40 columns"))
        regs.append(("MEMPTR", 0x18, "colours at $0400, bitmap at $2000"))
        if name == "mcbitmap":
            regs.append(("BACKGROUND", data["background"], "the background: pair %00"))
    for reg, v, what in regs:
        lines.append(f"        lda #${v:02x}{'':16}; {what}")
        lines.append(f"        sta {reg}")
    copies = copy1000("screen_data", "SCREEN")
    if "colour" in data:
        copies += copy1000("colour_data", "COLRAM")
    big = "chars" if "chars" in data else "bitmap"
    prog = f"mode_{name}" + ("" if not sprites else "")
    spr = ""
    if sprites:
        spr = sprite_setup()
    what = MODE_TEXT[name] if not sprites else "the hires bitmap, and eight sprites"
    tables = "screen_data !binary \"{0}_screen.bin\"\n".format(f"mode_{name}")
    if "colour" in data:
        tables += "colour_data !binary \"{0}_colour.bin\"\n".format(f"mode_{name}")
    tail = f"""\
* = $2000                       ; where MEMPTR says the {'characters are' if big == 'chars' else 'bitmap is'}
        !binary "mode_{name}_{big}.bin"
"""
    if sprites:
        tail += f"""\
* = ${BALLOON_BLOCKS[0] * 64:04x}                       ; the sprites' shapes, blocks {BALLOON_BLOCKS[0]} and {BALLOON_BLOCKS[1]}
        !binary "balloons.bin"
"""
    name_out = "mode_sprites" if sprites else f"mode_{name}"
    return f"""\
; {name_out}.asm -- chapter 2: the picture of scene02.py in {what}.
; The data was made by scene02.py from the same 320 x 200 picture for all
; five modes. Only the registers below differ from one mode to the next.
{HEAD}
start   sei
        lda #0                  ; 0 black
        sta BORDER
{chr(10).join(lines)}
{copies}{spr}done    jmp done

{tables}
{tail}"""


def sprite_setup():
    out = ["        ldx #7                  ; the pointers: hires shape, multicolour shape"]
    out.append("-       lda pointers,x")
    out.append("        sta SCREEN + $3f8,x")
    out.append("        lda colours,x")
    out.append("        sta SP0COL,x")
    out.append("        dex")
    out.append("        bpl -")
    out.append("        ldx #15                 ; X and Y of the eight")
    out.append("-       lda places,x")
    out.append("        sta SP0X,x")
    out.append("        dex")
    out.append("        bpl -")
    mc = sum(1 << n for n, b in enumerate(BALLOONS) if b[3])
    ex = sum(1 << n for n, b in enumerate(BALLOONS) if b[4])
    for reg, v, what in (("SPMC0", BALLOON_MC[0], "0 black: pair %01, the string"),
                         ("SPMC1", BALLOON_MC[1], "1 white: pair %11, the light"),
                         ("SPMC", mc, "sprites 4-7 in multicolour"),
                         ("SPEXPX", ex, "sprite 7 twice as wide"),
                         ("SPEXPY", ex, "and twice as tall"),
                         ("SPENA", 0xFF, "all eight on")):
        out.append(f"        lda #${v:02x}                ; {what}")
        out.append(f"        sta {reg}")
    places = []
    for x, y, *_r in BALLOONS:
        places += [24 + x, 50 + y]
    pointers = [BALLOON_BLOCKS[1] if b[3] else BALLOON_BLOCKS[0] for b in BALLOONS]
    colours = [b[2] for b in BALLOONS]
    out.append("        jmp done")
    out.append("pointers")
    out.append(byte_rows(pointers, 8))
    out.append("colours")
    out.append(byte_rows(colours, 8))
    out.append("places                          ; X, Y: the window starts at X 24, Y 50")
    out.append(byte_rows(places, 8))
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# 2.5 the family: grey dots

def dots(loop, name, what):
    total = sum(c for _, c in loop)
    return f"""\
; {name}.asm -- chapter 2: {what}
; The screen is switched off, so the whole frame is border. The loop takes
; {total} cycles.
{HEAD}
start   sei                     ; no interrupts: nothing else runs
        lda #$0b                ; the screen off: bit 4 of CTRL1 is 0
        sta CTRL1
{loop_lines(loop)}
"""


# ---------------------------------------------------------------------------
# 2.6 the four banks

def bank(n):
    base = 0x4000 * n
    screen = base + 0x0400
    font = base + 0x1000
    entries = [(r, c, t.replace("BANK n", f"BANK {n}")) for r, c, t in BANK_TEXT]
    entries.append((0, 0, f"BANK {n}: ${base:04X}-${base + 0x3FFF:04X}"))
    ram = n == 3
    return f"""\
; bank{n}.asm -- chapter 2: the VIC-II in bank {n}, ${base:04x}-${base + 0x3fff:04x}. The screen at
; ${screen:04x} (offset $0400), the font at ${font:04x} (offset $1000). The program
; fills the RAM at ${font:04x}-${font + 0x7ff:04x} with a checkerboard{', with the I/O switched out' if ram else ''}:
; where the VIC-II reads its font from RAM, every character is that
; checkerboard; where it reads the character ROM, the text is text.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
FONT   = ${font:04x}
SCREEN_N = ${screen:04x}
start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
{'        lda #$34                ; RAM at $d000: the I/O and the ROMs out (chapter 6)' + chr(10) + '        sta $01' + chr(10) if ram else ''}\
        ldx #0                  ; the checkerboard: $aa, $55, $aa ...
fill    txa
        and #1
        tay
        lda checker,y
        sta FONT,x
        sta FONT + $100,x
        sta FONT + $200,x
        sta FONT + $300,x
        sta FONT + $400,x
        sta FONT + $500,x
        sta FONT + $600,x
        sta FONT + $700,x
        inx
        bne fill
{'        lda #$37                ; the I/O back' + chr(10) + '        sta $01' + chr(10) if ram else ''}\
{clear(1, "SCREEN_N")}
        jsr tprint
        lda #$14                ; screen at offset $0400, font at offset $1000
        sta MEMPTR
        lda CIA2PRA             ; the bank: bits 0-1 of $dd00, inverted
        and #%11111100
        ora #%{3 - n:08b}          ; bank {n}: {3 - n}
        sta CIA2PRA
done    jmp done

checker !byte ${CHECKER[0]:02x}, ${CHECKER[1]:02x}

{TPRINT.replace("SCREEN + r * 40", "SCREEN_N + r * 40")}
{text_table(entries)}
"""


# ---------------------------------------------------------------------------
# Where it breaks: $D011 written from memory

def den(bad):
    rows = [(r, 1, f"ROW {r:02d}") for r in range(25)]
    rows += [(11, 12, "YSCROLL = 7:"), (12, 12, "THE TEXT IS FOUR LINES LOWER")]
    if bad:
        change = f"""\
        lda #%00000{YSCROLL:03b}          ; YSCROLL 7 ... and every other bit 0
        sta CTRL1"""
    else:
        change = f"""\
        lda CTRL1               ; the register as it is
        and #%11111000          ; YSCROLL off, the other bits kept
        ora #%00000{YSCROLL:03b}          ; YSCROLL 7
        sta CTRL1"""
    return f"""\
; {'den_bad' if bad else 'den'}.asm -- chapter 2: {'Where it breaks. ' if bad else ''}moving the text down by four lines:
; YSCROLL, bits 0-2 of $D011, from 3 to 7. {'Written as a whole byte, the' + chr(10) + '; value also clears DEN, bit 4, and the screen goes off.' if bad else 'Read, masked and written' + chr(10) + '; back, the other five bits keep their values.'}
{HEAD}
start   sei
        lda #{DEN_BORDER}                 ; 12 grey
        sta BORDER
        lda #{DEN_PAPER}                  ; 1 white
        sta BACKGROUND
{clear(DEN_INK)}
        jsr tprint
{change}
done    jmp done

{TPRINT}
{text_table(rows)}
"""


PROGRAMS = (["steal", "regs", "control", "control_small"]
            + [f"mode_{m}" for m in SC.MODES] + ["mode_sprites", "dots", "dots_sta"]
            + [f"bank{n}" for n in range(4)] + ["den", "den_bad"])


def sources():
    px, modes = mode_data()
    out = {"steal.asm": steal(), "regs.asm": regs()}
    for name in CONTROL:
        out[name + ".asm"] = control(name)
    binaries = {}
    for name, (data, _shown) in modes.items():
        out[f"mode_{name}.asm"] = mode_program(name, data)
        for k in ("screen", "colour", "chars", "bitmap"):
            if k in data:
                binaries[f"mode_{name}_{k}.bin"] = data[k]
    out["mode_sprites.asm"] = mode_program("bitmap", modes["bitmap"][0], sprites=True) \
        .replace("mode_bitmap_", "mode_bitmap_")
    binaries["balloons.bin"] = bytes(balloon(False) + [0] + balloon(True) + [0])
    out["dots.asm"] = dots(DOTS, "dots", "black with STA, white with INC.")
    out["dots_sta.asm"] = dots(DOTS_STA, "dots_sta", "black and white, both with STA.")
    for n in range(4):
        out[f"bank{n}.asm"] = bank(n)
    out["den.asm"] = den(False)
    out["den_bad.asm"] = den(True)
    return out, binaries


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    texts, binaries = sources()
    for name, text in texts.items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(text)
    for name, data in binaries.items():
        with open(os.path.join(HERE, name), "wb") as f:
            f.write(data)


if __name__ == "__main__":
    main()
