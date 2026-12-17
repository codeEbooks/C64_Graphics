#!/usr/bin/env python3
"""gen06.py -- writes the sources of chapter 6, "Where the VIC-II looks".

    python3 gen06.py

No source of this chapter is written by hand. It writes:

    bank.asm        reads CIA 2's port $DD00 and its direction register; switches
                    the VIC-II's bank the right way and the wrong way, and prints
                    what the port reads after each change
    screens.asm     a label in every kilobyte of bank 0 that it can write, then
                    $D018 through its sixteen screens, one every eight frames
    fonts.asm       the 256 codes on the screen, four fonts made from the
                    character ROM, then $D018 through its eight character sets
                    and the two bitmaps, one every eight frames
    port.asm        the processor's port $01: the eight settings of its three
                    bits, and what the processor reads at $A000, $D000, $E000
    colour.asm      Color RAM: its 1,024 places, and the four bits it does not have
    sprite_rom.asm  a sprite's shape written to $1000 in bank 0: Where it breaks
    sprite_ram.asm  the same shape at $2000
    map_*.asm       three layouts of a program's graphics: text, bitmap, demo
    rings_*.bin     the picture of the two bitmap layouts, drawn here

Then ACME: acme -f cbm -o NAME.prg NAME.asm
"""
import math
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

HEAD = """\
!cpu 6510
!source "vic.inc"
!source "stub.inc"
"""

STEP = 8                          # screens, fonts: frames between two changes of $D018
# the colours of every photograph that is not a layout: black on white
BORDER_GREY, INK, PAPER = 12, 0, 1
# screens.asm: the kilobytes of bank 0 that get a label. $0000 (the zero page,
# the stack), $0800 (this program) and $0C00 are left as they are
LABELLED = [0x04] + list(range(0x10, 0x40, 4))
LABEL = "screen at $"             # then the address, then a space: 16 characters
# fonts.asm: the steps, as (CTRL1, $D018): eight character sets, two bitmaps
FONT_STEPS = [(0x1B, 0x10 | 2 * k) for k in range(8)] + [(0x3B, 0x10), (0x3B, 0x18)]
FONTS = {0x2000: "bold", 0x2800: "upside down", 0x3000: "mirrored", 0x3800: "italic"}
ITALIC_ROWS = 4                   # rows 0-3 of a character move one pixel right
# port.asm: what the program writes before it reads
MARK = {0xA000: 0x11, 0xD000: 0x22, 0xE000: 0x33}    # into the RAM under each
SP0X_VALUE = 0x44                                     # into the I/O at $D000
PORT_ADDRS = [0xA000, 0xD000, 0xE000]
PORT_COLS = [1, 8, 14, 20]                            # under "$01  $a000 $d000 $e000"
# colour.asm: the byte the VIC-II reads while the screen is off, two values
IDLE_VALUES = [0xA0, 0x50]
READS = 256
# sprite_*.asm: the shape, where it goes, and the sprite's place
ROCKET = ["..........#.............",
          ".........###............",
          "........#####...........",
          "........##.##...........",
          ".......###.###..........",
          ".......##...##..........",
          ".......#######..........",
          ".......#######..........",
          ".......###.###..........",
          ".......##...##..........",
          ".......###.###..........",
          ".......#######..........",
          "......#########.........",
          ".....###########........",
          "....####.###.####.......",
          "...####..###..####......",
          "...###...###...###......",
          "...##....###....##......",
          "........#####...........",
          ".......##...##..........",
          "......##.....##........."]
SPRITE_AT = {"sprite_rom": 0x1000, "sprite_ram": 0x2000}
SPRITE_XY = (160, 110)           # expanded: 48 x 42 pixels round the middle
# map_text: a scene of tiles, a score line and a player
TILES = {0x40: ["11111111", "10001000", "11111111", "00100010",      # brick
                "11111111", "10001000", "11111111", "00100010"],
         0x41: ["10000001", "11111111", "10000001", "10000001",      # ladder
                "10000001", "11111111", "10000001", "10000001"],
         0x42: ["00000000", "01000100", "01010101", "11111111",      # grass on top
                "11111111", "10001000", "11111111", "00100010"],
         0x43: ["00111100", "01111110", "11100111", "11000011",      # coin
                "11000011", "11100111", "01111110", "00111100"]}
PLAYER = ["........######..........",
          ".......########.........",
          ".......##.##.##.........",
          ".......########.........",
          "........######..........",
          ".........####...........",
          "......##########........",
          ".....############.......",
          "....##.########.##......",
          "....##.########.##......",
          "....##.########.##......",
          ".......########.........",
          ".......###..###.........",
          ".......###..###.........",
          ".......###..###.........",
          ".......###..###.........",
          "......####..####........",
          "......####..####........",
          "........................",
          "........................",
          "........................"]
BALL = ["........########........",
        "......############......",
        ".....##############.....",
        "....######....######....",
        "...#####........#####...",
        "...####..........####...",
        "..####............####..",
        "..####............####..",
        "..####............####..",
        "..####............####..",
        "..####............####..",
        "..####............####..",
        "..####............####..",
        "...####..........####...",
        "...#####........#####...",
        "....######....######....",
        ".....##############.....",
        "......############......",
        "........########........",
        "........................",
        "........................"]
# the three layouts (6.6): the bank, the places, and what is drawn where
MAPS = {
    "map_text": dict(bank=0, screen=0x0400, chars=0x3800, bitmap=None, sprites=0x3000,
                     level=0x1000, border=12, background=1, sprite_colour=6,
                     sprite_xy=(120, 200), shape=PLAYER),
    "map_bitmap": dict(bank=1, screen=0x5C00, chars=None, bitmap=0x6000, sprites=0x4000,
                       level=None, border=0, background=0, sprite_colour=1,
                       sprite_xy=(80, 80), shape=BALL),
    "map_demo": dict(bank=3, screen=0xCC00, chars=None, bitmap=0xE000, sprites=0xD000,
                     level=None, border=0, background=0, sprite_colour=1,
                     sprite_xy=(240, 160), shape=BALL)}
SCORE = "score 000150      lives 3"


def d018(m):
    """the value of $D018 for a layout: screen and characters (or bitmap),
    each as an offset into the bank"""
    base = m["bank"] * 0x4000
    low = (m["chars"] - base) // 0x400 if m["chars"] is not None else \
        (m["bitmap"] - base) // 0x400
    return ((m["screen"] - base) // 0x400) << 4 | low


def asm_line(label, ins, comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def A(*rows):
    """rows of (label, instruction[, comment]) -> lines"""
    return [asm_line(*(r if len(r) == 3 else (*r, ""))) for r in rows]


def sprite_bytes(shape):
    """24 x 21 characters -> the 63 bytes of a sprite"""
    out = []
    for row in shape:
        bits = row.replace(".", "0").replace("#", "1")
        out += [int(bits[i:i + 8], 2) for i in (0, 8, 16)]
    return out


def byte_rows(label, data, per=16, comment=""):
    out = []
    for i in range(0, len(data), per):
        line = "!byte " + ", ".join(f"${b:02x}" for b in data[i:i + per])
        out.append(asm_line(label if i == 0 else "", line, comment if i == 0 else ""))
    return out


def quiet():
    return A(("start", "sei", "no interrupts from the processor's side..."),
             ("", "lda #$7f", "...nor from the CIAs"),
             ("", "sta CIA1ICR"),
             ("", "sta $dd0d"),
             ("", "lda CIA1ICR", "forget any that were waiting"),
             ("", "lda $dd0d"),
             ("", "lda #0", "no sprites"),
             ("", "sta SPENA"))


def new_frame(comment="wait for the lower half of a frame..."):
    return A(("-", "bit CTRL1", comment),
             ("", "bpl -"),
             ("-", "bit CTRL1", "...then for line 0 of the next"),
             ("", "bmi -"))


def colours(border, background, ink=None):
    rows = [("", f"lda #{border}", "the border"), ("", "sta BORDER"),
            ("", f"lda #{background}", "the background"), ("", "sta BACKGROUND")]
    if ink is not None:
        rows += [("", "ldx #0"), ("", f"lda #{ink}", "the ink: every place of Color RAM"),
                 ("-", "sta COLRAM,x"), ("", "sta COLRAM+$100,x"), ("", "sta COLRAM+$200,x"),
                 ("", "sta COLRAM+$300,x"), ("", "inx"), ("", "bne -")]
    return A(*rows)


def ptrs(pairs):
    """zero-page pointers: (address of the pointer, value)"""
    rows = []
    for zp, value in pairs:
        rows += [("", f"lda #<({value})"), ("", f"sta ${zp:02x}"),
                 ("", f"lda #>({value})"), ("", f"sta ${zp + 1:02x}")]
    return A(*rows)


def call_copy(src, dst, count, comment=""):
    return A(("", f"lda #<({src})", comment), ("", "sta $fb"), ("", f"lda #>({src})"),
             ("", "sta $fc"), ("", f"lda #<({dst})"), ("", "sta $fd"), ("", f"lda #>({dst})"),
             ("", "sta $fe"), ("", f"lda #<{count}"), ("", "sta $02"), ("", f"lda #>{count}"),
             ("", "sta $03"), ("", "jsr copy"))


def print_hex(src, row, col, count):
    """the arguments of hexout: (src), the screen cell, the number of bytes"""
    dst = f"SCREEN+{40 * row + col}"
    return A(("", f"lda #<({src})"), ("", "sta $fb"), ("", f"lda #>({src})"), ("", "sta $fc"),
             ("", f"lda #<({dst})"), ("", "sta $fd"), ("", f"lda #>({dst})"), ("", "sta $fe"),
             ("", f"lda #<{count}"), ("", "sta $02"), ("", f"lda #>{count}"), ("", "sta $03"),
             ("", "jsr hexout"))


def print_text(label, row, col):
    dst = f"SCREEN+{40 * row + col}"
    return A(("", f"lda #<{label}"), ("", "sta $fb"), ("", f"lda #>{label}"), ("", "sta $fc"),
             ("", f"lda #<({dst})"), ("", "sta $fd"), ("", f"lda #>({dst})"), ("", "sta $fe"),
             ("", "jsr say"))


COPY = """
; ---- copy: ($02/$03) bytes from ($fb/$fc) to ($fd/$fe), one at a time
copy    ldy #0
-       lda ($fb),y
        sta ($fd),y
        inc $fb                 ; the next byte to read...
        bne +
        inc $fc
+       inc $fd                 ; ...and to write
        bne +
        inc $fe
+       lda $02                 ; one fewer to copy
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne -
        rts
"""

REPORT = """
; ---- page: the screen of a report. Black on white, a grey border, every
; ---- cell a space, and on row 0 the key that tools/screen.py reads
page    lda #0
        sta SPENA
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$15                ; the screen at $0400, the characters of the ROM
        sta MEMPTR
        lda #1                  ; 1 white paper
        sta BACKGROUND
        lda #12                 ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20                ; a space in every cell...
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and 0 black ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        ldx #16                 ; row 0: the key
-       lda hexdig,x
        sta SCREEN,x
        dex
        bpl -
        rts

; ---- hexout: ($02/$03) bytes from ($fb/$fc) as two hexadecimal digits
; ---- each, one after the other from the cell ($fd/$fe)
hexout  ldy #0
        lda ($fb),y
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        iny
        sta ($fd),y
        inc $fb                 ; the next byte
        bne +
        inc $fc
+       clc                     ; two cells further on
        lda $fd
        adc #2
        sta $fd
        bcc +
        inc $fe
+       lda $02                 ; one fewer to print
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne hexout
        rts

; ---- say: screen codes from ($fb/$fc), up to a 0, from the cell ($fd/$fe)
say     ldy #0
-       lda ($fb),y
        beq +
        sta ($fd),y
        iny
        bne -
+       rts

hexdig  !scr "0123456789abcdef "    ; the key: the digits, then a space
"""


def text_label(label, text):
    return [asm_line(label, f'!scr "{text}"'), asm_line("", "!byte 0")]


# --- 6.1 bank.asm ------------------------------------------------------------
BANK_ROWS = [("dd02", "$dd02: the bits' direction"),
             ("start", "$dd00 at the start"),
             ("right1", "and/ora: bank 1"),
             ("right0", "ora #%11: bank 0"),
             ("wrong0", "lda #%11, sta: bank 0"),
             ("d018", "$d018 at the start")]
VALUE_COL = 30


def bank_asm():
    L = ["; bank.asm -- chapter 6: the port that chooses the VIC-II's bank, port A",
         "; of CIA 2 at $DD00, with its direction register at $DD02. It reads both,",
         "; switches to bank 1 and back the right way, changing bits 0-1 alone,",
         "; then the wrong way, with a plain store, reads $DD00 after each change,",
         "; and prints the five bytes, at column 30, and $D018 as it found it.", HEAD]
    L += quiet()
    L += A(("", "lda MEMPTR", "$D018 as the KERNAL left it"), ("", "sta res+5"),
           ("", "lda $dd02", "the direction: 1 = an output"), ("", "sta res"),
           ("", "lda CIA2PRA", "the port as the KERNAL left it"), ("", "sta res+1"),
           ("", "lda CIA2PRA", "bank 1, the right way:"),
           ("", "and #%11111100", "clear bits 0-1, keep the six others..."),
           ("", "ora #%00000010", "...and set %10: bank 1, inverted"),
           ("", "sta CIA2PRA"), ("", "lda CIA2PRA"), ("", "sta res+2"),
           ("", "lda CIA2PRA", "back to bank 0: %11"), ("", "ora #%00000011"),
           ("", "sta CIA2PRA"), ("", "lda CIA2PRA"), ("", "sta res+3"),
           ("", "lda #%00000011", "bank 0, the wrong way: the six others to 0"),
           ("", "sta CIA2PRA"), ("", "lda CIA2PRA"), ("", "sta res+4"),
           ("", "lda res+1", "the port as it was"), ("", "sta CIA2PRA"),
           ("", "jsr page"))
    for i, (key, _text) in enumerate(BANK_ROWS):
        L += print_text("t_" + key, 2 + 2 * i, 0)
        L += print_hex(f"res+{i}", 2 + 2 * i, VALUE_COL, 1)
    L += A(("-", "jmp -", "done: the report stays on the screen"))
    L.append(REPORT)
    L += [asm_line("res", "!fill 6, 0")]
    for key, text in BANK_ROWS:
        L += text_label("t_" + key, text)
    return "\n".join(L) + "\n"


# --- 6.2 screens.asm ---------------------------------------------------------
def screens_asm():
    labelled = ", ".join(f"${p:02x}" for p in LABELLED)
    L = ["; screens.asm -- chapter 6: the sixteen screens of bank 0. Every kilobyte",
         "; it can write gets a label, \"screen at $hhhh \" over and over: $0400 and",
         "; $1000-$3c00 (under $1000-$1fff, the RAM that the VIC-II does not see in",
         "; bank 0). $0000, $0800 (this program) and $0c00 keep what they hold.",
         "; Then $D018 takes the sixteen screens in turn, one every eight frames,",
         "; with the characters of the ROM at $1000. From `go` on, nothing in the",
         "; RAM changes: the loop uses the registers alone.", HEAD]
    L += quiet()
    L += colours(BORDER_GREY, PAPER, INK)
    L += A(("", "ldx #0", "the label of every kilobyte in the list"),
           ("kb", "lda kbs,x"), ("", "beq go", "0 ends the list"),
           ("", "stx $04"), ("", "jsr fillkb"), ("", "ldx $04"), ("", "inx"),
           ("", "bne kb"),
           ("go", "ldx #0", "the step: screen X, at X kilobytes"),
           ("step", "txa"), ("", "asl"), ("", "asl"), ("", "asl"), ("", "asl"),
           ("", "ora #$05", "the characters: $1000, the ROM"),
           ("", "sta MEMPTR"),
           ("", f"ldy #{STEP}", f"{STEP} frames"))
    L += [asm_line("wait", "bit CTRL1", "wait for the lower half of a frame..."),
          asm_line("", "bpl wait"),
          asm_line("-", "bit CTRL1", "...then for line 0 of the next"),
          asm_line("", "bmi -")]
    L += A(("", "dey"), ("", "bne wait"), ("", "inx"), ("", "cpx #16"), ("", "bne step"),
           ("", "ldx #0", "and round again"), ("", "beq step"))
    L.append("""
; ---- fillkb: the kilobyte at A x 256, the label written 64 times
fillkb  sta $fc
        lsr                     ; the address, in hexadecimal, into the label
        lsr
        lsr
        lsr
        tax
        lda hexdig,x
        sta label+11
        lda $fc
        and #$0f
        tax
        lda hexdig,x
        sta label+12
        lda #0
        sta $fb
        lda #4                  ; four pages
        sta $02
--      ldy #0
-       tya
        and #$0f                ; the label is 16 characters long
        tax
        lda label,x
        sta ($fb),y
        iny
        bne -
        inc $fc
        dec $02
        bne --
        rts
""")
    L += [asm_line("label", f'!scr "{LABEL}hh00 "'),
          asm_line("hexdig", '!scr "0123456789abcdef"'),
          asm_line("kbs", f"!byte {labelled}, 0")]
    return "\n".join(L) + "\n"


# --- 6.2, 6.3 fonts.asm --------------------------------------------------------
def fonts_asm():
    ctrl = ", ".join(f"${c:02x}" for c, _m in FONT_STEPS)
    mem = ", ".join(f"${m:02x}" for _c, m in FONT_STEPS)
    L = ["; fonts.asm -- chapter 6: the eight character sets of bank 0, and its two",
         "; bitmaps. The screen at $0400 holds the codes 0-255 over and over. Four",
         "; fonts are made from the upper-case half of the character ROM, which the",
         "; processor reads at $D000 with $01 = $33: bold at $2000, upside down at",
         "; $2800, mirrored at $3000, italic at $3800. Then $D018 takes the eight",
         "; sets in turn, and the two bitmaps, one every eight frames. From `go`",
         "; on, nothing in the RAM changes.", HEAD]
    L += quiet()
    L += colours(BORDER_GREY, PAPER, INK)
    L += A(("", "ldx #0", "the screen: cell n holds the code n, modulo 256"),
           ("-", "txa"), ("", "sta SCREEN,x"), ("", "sta SCREEN+$100,x"),
           ("", "sta SCREEN+$200,x"), ("", "sta SCREEN+$300,x"), ("", "inx"), ("", "bne -"))
    L += ptrs([(0xFB, 0xD000), (0x10, 0x2000), (0x12, 0x2800), (0x14, 0x3000), (0x16, 0x3800)])
    L += A(("", "lda #8", "2,048 bytes: eight pages"), ("", "sta $04"),
           ("", "lda #$33", "the character ROM at $D000, for the processor"),
           ("", "sta $01"),
           ("", "ldy #0"),
           ("cbyte", "lda ($fb),y", "a byte of the ROM: one row of a character"),
           ("", "sta $02"),
           ("", "lsr", "bold: the row, and the row one pixel right"),
           ("", "ora $02"), ("", "sta ($10),y"),
           ("", "lda $02", "mirrored: the eight bits in the other order"),
           ("", "sta $03"), ("", "ldx #8"),
           ("-", "asl $03"), ("", "ror"), ("", "dex"), ("", "bne -"),
           ("", "sta ($14),y"),
           ("", "lda $02", "italic: rows 0-3 one pixel right"),
           ("", "sta $03"), ("", "tya"), ("", "and #4"),
           ("", "bne +", "rows 4-7 as they are"), ("", "lsr $03"),
           ("+", "lda $03"), ("", "sta ($16),y"),
           ("", "sty $03", "upside down: the row goes to row 7 - row"),
           ("", "tya"), ("", "eor #7"), ("", "tay"), ("", "lda $02"), ("", "sta ($12),y"),
           ("", "ldy $03"),
           ("", "iny"), ("", "bne cbyte"),
           ("", "inc $fc", "the next page of each"), ("", "inc $11"), ("", "inc $13"),
           ("", "inc $15"), ("", "inc $17"), ("", "dec $04"), ("", "bne cbyte"),
           ("", "lda #$37", "the I/O back at $D000"), ("", "sta $01"),
           ("go", "ldx #0", "the step"),
           ("step", "lda ctrl1,x", "text or bitmap..."), ("", "sta CTRL1"),
           ("", "lda memptr,x", "...and where"), ("", "sta MEMPTR"),
           ("", f"ldy #{STEP}", f"{STEP} frames"))
    L += [asm_line("wait", "bit CTRL1", "wait for the lower half of a frame..."),
          asm_line("", "bpl wait"),
          asm_line("-", "bit CTRL1", "...then for line 0 of the next"),
          asm_line("", "bmi -")]
    L += A(("", "dey"), ("", "bne wait"), ("", "inx"), ("", f"cpx #{len(FONT_STEPS)}"),
           ("", "bne step"), ("", "ldx #0", "and round again"), ("", "beq step"))
    L += [asm_line("ctrl1", f"!byte {ctrl}"), asm_line("memptr", f"!byte {mem}")]
    return "\n".join(L) + "\n"


def font_transform(rom_chars):
    """the four fonts of fonts.asm, from 2,048 bytes of the ROM: what the
    program should leave at $2000-$3FFF"""
    bold, upside, mirror, italic = (bytearray(2048) for _ in range(4))
    for i, b in enumerate(rom_chars):
        bold[i] = b | (b >> 1)
        upside[i ^ 7] = b
        mirror[i] = int(f"{b:08b}"[::-1], 2)
        italic[i] = b >> 1 if (i & 7) < ITALIC_ROWS else b
    return bytes(bold + upside + mirror + italic)


# --- 6.5 port.asm -------------------------------------------------------------
def port_asm():
    L = ["; port.asm -- chapter 6: the processor's port $01. Bits 0-2 decide what",
         "; the processor sees at $A000, $D000 and $E000. First the program writes a",
         "; byte of its own into the RAM under each: with the ROMs in, straight",
         "; through them; under the I/O, with $01 = $34. Then it sets the eight",
         "; values of the three bits in turn and reads the three addresses, and",
         "; prints, a row for each: the value, then the three bytes it read.", HEAD]
    L += quiet()
    L += A(("", "lda $00", "the direction of the port's bits..."), ("", "sta ddr"),
           ("", "lda $01", "...and the port, as the KERNAL left it"), ("", "sta port"),
           ("", f"lda #${SP0X_VALUE:02x}", "the I/O at $D000: sprite 0's X"),
           ("", "sta SP0X"),
           ("", f"lda #${MARK[0xA000]:02x}", "BASIC is in: the write goes to the RAM under it"),
           ("", "sta $a000"),
           ("", f"lda #${MARK[0xE000]:02x}", "the same under the KERNAL"),
           ("", "sta $e000"),
           ("", "lda #$34", "all RAM..."), ("", "sta $01"),
           ("", f"lda #${MARK[0xD000]:02x}", "...to write under the I/O"),
           ("", "sta $d000"))
    for v in range(8):
        L += A(("", f"lda #${0x30 | v:02x}", f"bits 0-2 = %{v:03b}"), ("", "sta $01"),
               ("", "lda $a000"), ("", f"sta res+{4 * v + 1}"),
               ("", "lda $d000"), ("", f"sta res+{4 * v + 2}"),
               ("", "lda $e000"), ("", f"sta res+{4 * v + 3}"))
    L += A(("", "lda #$37", "as the KERNAL had it"), ("", "sta $01"), ("", "jsr page"))
    L += print_text("t_head", 2, 0)
    for v in range(8):
        for k, col in enumerate(PORT_COLS):
            L += print_hex(f"res+{4 * v + k}", 4 + 2 * v, col, 1)
    L += print_text("t_ddr", 21, 0)
    L += print_hex("ddr", 21, VALUE_COL, 1)
    L += print_hex("port", 21, VALUE_COL + 3, 1)
    L += A(("-", "jmp -", "done: the report stays on the screen"))
    L.append(REPORT)
    res = []
    for v in range(8):
        res += [0x30 | v, 0, 0, 0]
    L += byte_rows("res", res, per=4)
    L += [asm_line("ddr", "!byte 0", "$00 and $01 as they were"), asm_line("port", "!byte 0")]
    L += text_label("t_head", "$01  $a000 $d000 $e000")
    L += text_label("t_ddr", "$00 and $01 at the start")
    return "\n".join(L) + "\n"


# --- 6.4 colour.asm -----------------------------------------------------------
def colour_asm():
    L = ["; colour.asm -- chapter 6: Color RAM. First its 1,024 places: each is",
         "; written with a pattern and read back, then with the opposite pattern,",
         "; and the program counts the reads whose low four bits are wrong. Then",
         "; the four bits it does not have: it reads $D800 256 times with the",
         "; screen off, after filling every byte the VIC-II reads in that state",
         "; with $A0, again with $50, then 256 times with the screen on, and counts",
         "; the high four bits of the reads. It prints the count of wrong reads",
         "; (two bytes), then the three tables of 16 counts (two bytes each).", HEAD]
    L += quiet()
    L += A(("", "lda #0", "pass 1: the pattern; pass 2: the opposite"), ("", "sta mask"),
           ("pass", "lda #>COLRAM"), ("", "sta $fc"), ("", "lda #0"), ("", "sta $fb"),
           ("", "sta $04", "the page, 0-3"),
           ("cpage", "ldy #0"),
           ("-", "tya", "the value: the place, plus 5 a page, modulo 16"),
           ("", "clc"), ("", "adc $04"), ("", "and #$0f"), ("", "eor mask"),
           ("", "sta ($fb),y"), ("", "iny"), ("", "bne -"),
           ("-", "tya", "read it back"), ("", "clc"), ("", "adc $04"), ("", "and #$0f"),
           ("", "eor mask"), ("", "sta $02"),
           ("", "lda ($fb),y"), ("", "and #$0f", "the four bits Color RAM has"),
           ("", "cmp $02"), ("", "beq +"),
           ("", "inc errors+1", "one more wrong (high byte first, for the print)"),
           ("", "bne +"), ("", "inc errors"),
           ("+", "iny"), ("", "bne -"),
           ("", "inc $fc"), ("", "lda $04"), ("", "clc"), ("", "adc #5"), ("", "sta $04"),
           ("", "cmp #20"), ("", "bne cpage"),
           ("", "lda mask"), ("", "bne +"), ("", "lda #$0f"), ("", "sta mask"),
           ("", "bne pass"),
           ("+", "lda #$0b", "the screen off: DEN = 0"), ("", "sta CTRL1"))
    L += new_frame()
    for n, value in enumerate(IDLE_VALUES):
        L += A(("", f"lda #${value:02x}", "the bytes the VIC-II reads with the screen off:"),
               ("", "ldx #0"),
               ("-", "sta $3f00,x", "the idle reads ($3FFF) and the refresh ($3F00-$3FFF)"),
               ("", "inx"), ("", "bne -"), ("", "ldx #7"),
               ("-", "sta SCREEN+$3f8,x", "the eight sprite pointers"),
               ("", "dex"), ("", "bpl -"))
        L += new_frame()
        L += A(("", "ldx #0"), ("-", "lda COLRAM", f"{READS} reads of $D800"),
               ("", f"sta buf+{READS * n},x"), ("", "inx"), ("", "bne -"))
    L += A(("", "lda #$1b", "the screen on"), ("", "sta CTRL1"))
    L += new_frame()
    L += A(("", "ldx #0"), ("-", "lda COLRAM"), ("", f"sta buf+{READS * 2},x"), ("", "inx"),
           ("", "bne -"))
    for n in range(3):
        L += A(("", "ldx #0", f"count the high four bits of table {n + 1}"),
               (f"count{n}", f"lda buf+{READS * n},x"),
               ("", "lsr"), ("", "lsr"), ("", "lsr"), ("", "lsr"), ("", "asl", "two bytes a count"),
               ("", "tay"),
               ("", f"lda hist+{32 * n}+1,y", "low byte second: the print reads high first"),
               ("", "clc"), ("", "adc #1"), ("", f"sta hist+{32 * n}+1,y"),
               ("", "bcc +"),
               ("", f"lda hist+{32 * n},y"), ("", "adc #0"), ("", f"sta hist+{32 * n},y"),
               ("+", "inx"), ("", f"bne count{n}"))
    L += A(("", "jsr page"))
    L += print_text("t_err", 2, 0)
    L += print_hex("errors", 2, VALUE_COL, 2)
    for n, t in enumerate(("t_off1", "t_off2", "t_on")):
        L += print_text(t, 5 + 5 * n, 0)
        for k in range(16):
            L += print_hex(f"hist+{32 * n + 2 * k}", 6 + 5 * n + k // 8, 5 * (k % 8), 2)
    L += A(("-", "jmp -", "done: the report stays on the screen"))
    L.append(REPORT)
    L += [asm_line("mask", "!byte 0"), asm_line("errors", "!byte 0, 0"),
          asm_line("hist", "!fill 96, 0", "three tables of 16 counts")]
    L += text_label("t_err", "wrong reads of 2,048")
    L += text_label("t_off1", "screen off, $a0: high bits 0-f")
    L += text_label("t_off2", "screen off, $50: high bits 0-f")
    L += text_label("t_on", "screen on: high bits 0-f")
    L += [asm_line("buf", "= $c000", "three tables of 256 reads")]
    return "\n".join(L) + "\n"


# --- Where it breaks: sprite_rom.asm, sprite_ram.asm ---------------------------
def sprite_asm(name):
    at = SPRITE_AT[name]
    what = ("Where it breaks: in bank 0 the VIC-II sees the character ROM there, "
            "not the shape" if at == 0x1000 else "the fix: out of $1000-$1FFF")
    x, y = SPRITE_XY
    L = [f"; {name}.asm -- chapter 6: a sprite whose shape is written to ${at:04x},",
         f"; block {at // 64} of bank 0. {what}.",
         "; Sprite 0, both ways expanded, black on the white of a report.", HEAD]
    L += quiet()
    L += colours(BORDER_GREY, PAPER, INK)
    L += A(("", "ldx #0", "every cell a space"), ("", "lda #$20"),
           ("-", "sta SCREEN,x"), ("", "sta SCREEN+$100,x"), ("", "sta SCREEN+$200,x"),
           ("", "sta SCREEN+$2e8,x"), ("", "inx"), ("", "bne -"),
           ("", "ldx #62", f"the 63 bytes of the shape, to ${at:04x}"),
           ("-", "lda shape,x"), ("", f"sta ${at:04x},x"), ("", "dex"), ("", "bpl -"),
           ("", f"lda #{at // 64}", f"the pointer: block {at // 64}, ${at:04x} / 64"),
           ("", "sta SCREEN+$3f8"),
           ("", f"lda #{x}"), ("", "sta SP0X"), ("", f"lda #{y}"), ("", "sta SP0Y"),
           ("", "lda #0", "no ninth bit of X"), ("", "sta MSIGX"),
           ("", "lda #1", "both ways expanded"), ("", "sta SPEXPX"), ("", "sta SPEXPY"),
           ("", f"lda #{INK}"), ("", "sta SP0COL"),
           ("", "lda #1"), ("", "sta SPENA"),
           ("done", "clc", "everything is in place: the monitor saves the RAM here"),
           ("-", "bcc -", "and the program waits for ever"))
    L += byte_rows("shape", sprite_bytes(ROCKET), per=3)
    return "\n".join(L) + "\n"


# --- 6.6 the three layouts ------------------------------------------------------
def scene():
    """map_text's screen: 1,000 codes and 1,000 colours"""
    codes = [0x20] * 1000
    cols = [0] * 1000
    for i, ch in enumerate(SCORE):
        codes[40 + 1 + i] = ord(ch) - 0x60 if "a" <= ch <= "z" else ord(ch)
    def put(r, c, code, colour):
        codes[40 * r + c], cols[40 * r + c] = code, colour
    for c in range(40):                                  # the ground
        put(22, c, 0x42, 5)
        put(23, c, 0x40, 2)
        put(24, c, 0x40, 2)
    for r, c0, c1 in ((17, 4, 15), (12, 20, 33), (7, 6, 18)):   # three platforms
        for c in range(c0, c1 + 1):
            put(r, c, 0x42, 5)
            put(r + 1, c, 0x40, 2)
    for r in range(12, 22):                              # two ladders
        put(r, 30, 0x41, 8)
    for r in range(7, 17):
        put(r, 10, 0x41, 8)
    for r, c in ((16, 6), (16, 13), (11, 22), (11, 26), (6, 8), (6, 15), (21, 36)):
        put(r, c, 0x43, 7)
    return codes, cols


def rings():
    """the picture of the two bitmap layouts: rings round the middle, in hires
    cells of two colours. 8,000 bytes of bitmap, 1,000 of colours"""
    inks = [1, 7, 13, 3, 15, 10, 12, 14]
    bm = bytearray(8000)
    sc = bytearray(1000)
    for cell in range(1000):
        r, c = divmod(cell, 40)
        d = math.hypot(8 * c + 4 - 160, 8 * r + 4 - 100)
        sc[cell] = inks[int(d / 24) % len(inks)] << 4 | 11
        for y in range(8):
            byte = 0
            for x in range(8):
                dd = math.hypot(8 * c + x - 160, 8 * r + y - 100)
                if int(dd / 6) % 2 == 0:
                    byte |= 0x80 >> x
            bm[8 * cell + y] = byte
    return bytes(bm), bytes(sc)


def map_asm(name):
    m = MAPS[name]
    bank, sx, sy = m["bank"], *m["sprite_xy"]
    base = bank * 0x4000
    block = (m["sprites"] - base) // 64
    L = [f"; {name}.asm -- chapter 6: a layout of a program's graphics, in bank {bank}",
         f"; (${base:04x}-${base + 0x3fff:04x}). The screen at ${m['screen']:04x}, "
         + (f"the characters at ${m['chars']:04x}," if m["chars"] is not None
            else f"the bitmap at ${m['bitmap']:04x},"),
         f"; the sprites from ${m['sprites']:04x} (block {block} of the bank). $D018 = "
         f"${d018(m):02x}.", HEAD]
    L += quiet()
    L += colours(m["border"], m["background"])
    if name == "map_text":
        L += A(("", "lda #$33", "the character ROM at $D000, for the processor"),
               ("", "sta $01"))
        L += call_copy("$d000", f"${m['chars']:04x}", 2048, "its upper-case half, to the font")
        L += A(("", "lda #$37", "the I/O back"), ("", "sta $01"),
               ("", "ldx #31", "four tiles over the codes $40-$43"),
               ("-", "lda tiles,x"), ("", f"sta ${m['chars'] + 8 * 0x40:04x},x"),
               ("", "dex"), ("", "bpl -"))
        L += call_copy("level", "SCREEN", 1000, "the screen, from the level at $1000")
        L += call_copy("level+1000", "COLRAM", 1000, "its colours")
    else:
        L += call_copy("rings_bitmap", f"${m['bitmap']:04x}", 8000,
                       "the bitmap" + (", under the KERNAL: the ROM is in, the write "
                                       "goes to the RAM" if m["bitmap"] >= 0xE000 else ""))
        L += call_copy("rings_screen", f"${m['screen']:04x}", 1000, "its colours")
    if m["sprites"] >= 0xD000 and m["sprites"] < 0xE000:
        L += A(("", "lda #$34", "all RAM: the shape goes under the I/O"), ("", "sta $01"))
    L += call_copy("shape", f"${m['sprites']:04x}", 63, f"the sprite's shape: block {block}")
    if m["sprites"] >= 0xD000 and m["sprites"] < 0xE000:
        L += A(("", "lda #$37", "the I/O back"), ("", "sta $01"))
    L += A(("", f"lda #{block}", "its pointer, the screen's last eight bytes"),
           ("", f"sta ${m['screen'] + 0x3f8:04x}"),
           ("", f"lda #{sx}"), ("", "sta SP0X"), ("", f"lda #{sy}"), ("", "sta SP0Y"),
           ("", f"lda #{m['sprite_colour']}"), ("", "sta SP0COL"),
           ("", "lda #1"), ("", "sta SPENA"),
           ("", "lda CIA2PRA", f"bank {bank}: bits 0-1 = %{3 - bank:02b}"),
           ("", "and #%11111100"), ("", f"ora #%{3 - bank:08b}"), ("", "sta CIA2PRA"),
           ("", f"lda #${d018(m):02x}", "the screen and the "
            + ("characters" if m["chars"] is not None else "bitmap")),
           ("", "sta MEMPTR"))
    if m["bitmap"] is not None:
        L += A(("", "lda #$3b", "bitmap mode"), ("", "sta CTRL1"))
    L += A(("done", "clc", "everything is in place: the monitor saves the RAM here"),
           ("-", "bcc -", "and the program waits for ever"))
    L.append(COPY)
    L += byte_rows("shape", sprite_bytes(m["shape"]), per=3)
    if name == "map_text":
        tiles = []
        for code in sorted(TILES):
            tiles += [int(r, 2) for r in TILES[code]]
        L += byte_rows("tiles", tiles, per=8)
        L += ["!if * > $1000 { !error \"the program runs into the level at $1000\" }",
              "* = $1000", "; the level: data for the processor alone. In bank 0 the VIC-II",
              "; sees the character ROM here, so nothing it shows can live here."]
        codes, cols = scene()
        L += byte_rows("level", codes, per=20)
        L += byte_rows("", cols, per=20)
    else:
        L += [asm_line("rings_bitmap", '!binary "rings_bitmap.bin"'),
              asm_line("rings_screen", '!binary "rings_screen.bin"')]
        L += [f"!if * > ${base if bank else 0x10000:04x} {{ !error \"the program runs into bank {bank}\" }}"]
    return "\n".join(L) + "\n"


PROGRAMS = ["bank", "screens", "fonts", "port", "colour", "sprite_rom", "sprite_ram",
            "map_text", "map_bitmap", "map_demo"]


def sources():
    out = {"bank.asm": bank_asm(), "screens.asm": screens_asm(), "fonts.asm": fonts_asm(),
           "port.asm": port_asm(), "colour.asm": colour_asm()}
    for name in SPRITE_AT:
        out[name + ".asm"] = sprite_asm(name)
    for name in MAPS:
        out[name + ".asm"] = map_asm(name)
    return out


def binaries():
    bm, sc = rings()
    return {"rings_bitmap.bin": bm, "rings_screen.bin": sc}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, text in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(text)
    for name, data in binaries().items():
        with open(os.path.join(HERE, name), "wb") as f:
            f.write(data)


if __name__ == "__main__":
    main()
