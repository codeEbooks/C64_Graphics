#!/usr/bin/env python3
"""gen09.py -- writes the sources of chapter 9, "Custom characters".

    python3 gen09.py

No source of this chapter is written by hand; the glyphs are drawn by hand,
in digits.txt and tiles.txt, and tools/glyphs.py turns them into digits.bin
and tiles.bin, which the sources take in whole with !binary. It writes:

    glyph.asm      three glyphs of the ROM, read with the I/O switched out,
                   drawn large, a cell a bit, with their eight bytes
    copy.asm       the ROM's set 1 copied to the RAM twice, by a loop through
                   two pointers and by a loop of eight pages; the screen of
                   chapter 8's codes.asm, drawn from the copy
    partial.asm    the copy, then our digits and our tiles over part of it
    ours.asm       eight of our glyphs drawn large, from the set in RAM
    room.asm       a room of 20 x 12 tiles of 2 x 2 cells, from a map of 240
                   bytes
    hall.asm       the same room, from a map of 10 x 6 blocks of 2 x 2 tiles
    anim.asm       the room, then four of its glyphs rewritten in every
                   frame: the surf, the belt, the waterfall and the fire
    mover.asm      three balls made of characters, one pixel a frame: two
                   across the screen (one shifted every frame, one from a
                   table) and one down it
    broken.asm     the copy of the ROM with the interrupts on: Where it breaks

Then ACME: acme -f cbm -o NAME.prg NAME.asm

The routines of chapter 8 (the rows, at, print, hex8, page) are taken from
ch08/gen08.py as they are.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen08 as G8              # noqa: E402
import glyphs as GL             # noqa: E402

HEAD, A, asm_line, quiet, done, text, say = (G8.HEAD, G8.A, G8.asm_line, G8.quiet, G8.done,
                                              G8.text, G8.say)
ROWS, PRINT, PAGE = G8.ROWS, G8.PRINT, G8.PAGE
routines = G8.routines
BORDER_GREY, INK, PAPER = G8.BORDER_GREY, G8.INK, G8.PAPER

SET = 0x3000                    # our character set: bank 0, $D018 = $1C
FAST = 0x3800                   # copy.asm's second copy
MEMPTR_SET = 0x10 | (SET // 0x800) << 1
assert MEMPTR_SET == 0x1C


def glyph_file(name):
    return GL.parse_text(open(os.path.join(HERE, name)).read(), name)


DIGITS_FIRST, DIGITS = glyph_file("digits.txt")
TILES_FIRST, TILES_GLYPHS = glyph_file("tiles.txt")
CODE = {}
for _code, _label, _rows in TILES_GLYPHS:          # a name's first glyph: "ladder" is the left half
    CODE.setdefault(_label.split(":")[0].split(",")[0].strip(), _code)
SURF, DEEP, FALL, BELT, ROLLERS = (CODE[k] for k in ("surf", "deep water", "fall", "belt",
                                                     "rollers"))
FIRE, COALS, BALL = CODE["fire"], CODE["coals"], CODE["ball"]
FIRE_FRAMES = [g[0] for g in TILES_GLYPHS if g[1].startswith("fire, frame")]
assert FIRE_FRAMES == list(range(FIRE_FRAMES[0], FIRE_FRAMES[0] + 4))

# --- the routines of this chapter ------------------------------------------------
COPYROM = """
; ---- copyrom: the ROM's set 1, 2 KB from $D000, to the RAM at ($fd/$fe).
; ---- No interrupt may come while the ROM is in: the I/O chips are out
copyrom php                     ; the interrupt flag, as it is...
        sei                     ; ...then off
        lda $01
        pha
        and #%11111011          ; CHAREN to 0: the character ROM at $D000
        sta $01
        lda #<$d000
        sta $fb
        lda #>$d000
        sta $fc
        ldx #8                  ; 8 pages: 256 glyphs of 8 bytes
        ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        bne -
        inc $fc                 ; the next page, in both
        inc $fe
        dex
        bne -
        pla                     ; $01 as it was: the I/O back
        sta $01
        plp                     ; and the interrupt flag
        rts
"""

# the same, without the two lines that keep the interrupts out
COPYIRQ = (COPYROM.replace("; ---- copyrom: the ROM's set 1, 2 KB from $D000, to the RAM at "
                           "($fd/$fe).\n; ---- No interrupt may come while the ROM is in: the "
                           "I/O chips are out\ncopyrom php                     ; the interrupt "
                           "flag, as it is...\n        sei                     ; ...then off\n"
                           "        lda $01",
                           "; ---- copyirq: copyrom without PHP, SEI and PLP: the interrupts "
                           "stay on\ncopyirq lda $01")
           .replace("        plp                     ; and the interrupt flag\n", ""))
assert "sei" not in COPYIRQ and "plp" not in COPYIRQ and "copyirq lda $01" in COPYIRQ

COPYFAST = f"""
; ---- copyfast: the same 2 KB to ${FAST:04x}, eight pages in every turn of
; ---- X: no pointers, and nine cycles a byte
copyfast php
        sei
        lda $01
        pha
        and #%11111011
        sta $01
        ldx #0
-       !for p, 0, 7 {{
        lda $d000 + p * $100,x
        sta ${FAST:04x} + p * $100,x
        }}
        inx
        bne -
        pla
        sta $01
        plp
        rts
"""

PUT = """
; ---- put: $02 bytes (1-256; 0 is 256) from ($fb/$fc) to ($fd/$fe): our glyphs
; ---- over the copy
put     ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        cpy $02
        bne -
        rts
"""

BITS = """
; ---- bits: the byte in A as eight cells from ($fd/$fe) + Y, bit 7 first: a
; ---- block for a 1, a dot for a 0
bits    ldx #8
-       asl                     ; the next bit, into the carry
        pha
        lda #$2e                ; a dot...
        bcc +
        lda #$a0                ; ...or a block: the reversed space
+       sta ($fd),y
        pla
        iny
        dex
        bne -
        rts
"""

TILE = """
; ---- tile: tile A at tile row X, tile column Y: four codes and four colours,
; ---- from the eight tables of the tiles
tile    sta $07                 ; the tile
        tya
        asl                     ; its first cell: column 2 x Y...
        tay
        txa
        asl                     ; ...row 2 x X
        tax
        jsr at                  ; ($fd/$fe): the top left cell
        lda $fd
        sta $fb
        lda $fe
        clc
        adc #>(COLRAM - SCREEN) ; ($fb/$fc): the same cell in Color RAM
        sta $fc
        ldx $07
        ldy #0
        lda t_tl,x              ; top left
        sta ($fd),y
        lda c_tl,x
        sta ($fb),y
        iny
        lda t_tr,x              ; top right
        sta ($fd),y
        lda c_tr,x
        sta ($fb),y
        ldy #40
        lda t_bl,x              ; bottom left: forty cells further on
        sta ($fd),y
        lda c_bl,x
        sta ($fb),y
        iny
        lda t_br,x              ; bottom right
        sta ($fd),y
        lda c_br,x
        sta ($fb),y
        rts
"""

BLOCK = """
; ---- block: block A at block row X, block column Y: four tiles, from the
; ---- four tables of the blocks
block   sta $0c                 ; the block
        txa
        asl
        sta $0d                 ; its first tile row: 2 x X
        tya
        asl
        sta $0e                 ; its first tile column: 2 x Y
        ldx $0c
        lda b_tl,x              ; top left
        ldx $0d
        ldy $0e
        jsr tile
        ldx $0c
        lda b_tr,x              ; top right
        ldx $0d
        ldy $0e
        iny
        jsr tile
        ldx $0c
        lda b_bl,x              ; bottom left
        ldx $0d
        inx
        ldy $0e
        jsr tile
        ldx $0c
        lda b_br,x              ; bottom right
        ldx $0d
        inx
        ldy $0e
        iny
        jsr tile
        rts
"""


def byte_table(label, values, comment=""):
    return [asm_line(label, "!byte " + ", ".join(str(v) if v < 10 else f"${v:02x}"
                                                  for v in values), comment)]


def copy_to_set():
    return A(("", f"lda #<${SET:04x}", "the ROM's set 1, to our set"), ("", "sta $fd"),
             ("", f"lda #>${SET:04x}"), ("", "sta $fe"), ("", "jsr copyrom"))


def put_glyphs(label, first, count, comment):
    dest = SET + 8 * first
    return A(("", f"lda #<{label}", comment), ("", "sta $fb"), ("", f"lda #>{label}"),
             ("", "sta $fc"), ("", f"lda #<${dest:04x}", f"code ${first:02x} of the set"),
             ("", "sta $fd"), ("", f"lda #>${dest:04x}"), ("", "sta $fe"),
             ("", f"lda #{8 * count & 255}", f"{8 * count} bytes"), ("", "sta $02"),
             ("", "jsr put"))


def glyph_data():
    return [asm_line("digits", '!binary "digits.bin"', f"{len(DIGITS)} glyphs, made by "
                     "tools/glyphs.py"),
            asm_line("tiles", '!binary "tiles.bin"', f"{len(TILES_GLYPHS)} glyphs")]


def our_glyphs():
    return (put_glyphs("digits", DIGITS_FIRST, len(DIGITS), "our digits over the ROM's")
            + put_glyphs("tiles", TILES_FIRST, len(TILES_GLYPHS),
                         "our tiles over the PETSCII graphics"))


# --- 9.1: glyph.asm -------------------------------------------------------------------
# (code, what) of set 1: drawn large, a cell a bit
SHOWN = [(0x01, "the letter a"), (0x81, "a, reversed"), (0x53, "a heart")]
PANEL_COL = [1, 14, 27]
PANEL_ROW = 5                   # the first of the eight rows of bits


def glyph_asm():
    L = ["; glyph.asm -- chapter 9: three glyphs of the ROM's set 1, read with the",
         "; character ROM switched in at $D000, then drawn large: a cell a bit, a",
         "; block for a 1 and a dot for a 0, with the byte of each row in",
         "; hexadecimal. Under each, the character itself, at its own size.", HEAD]
    L += quiet()
    L += A(("", "jsr page"),
           ("", "lda $01", "the ROM in: $01 without CHAREN"), ("", "pha"),
           ("", "and #%11111011"), ("", "sta $01"),
           ("", "ldx #7", "eight bytes of each glyph"))
    for k, (code, _w) in enumerate(SHOWN):
        L += A(("-" if k == 0 else "", f"lda ${0xD000 + 8 * code:04x},x",
                f"code ${code:02x}: ${0xD000 + 8 * code:04x}-${0xD000 + 8 * code + 7:04x}"),
               ("", f"sta buf+{8 * k},x"))
    L += A(("", "dex"), ("", "bpl -"), ("", "pla", "the I/O back"), ("", "sta $01"))
    L += say("t_title", 0, 0)
    for k, (code, _w) in enumerate(SHOWN):
        col = PANEL_COL[k]
        L += say(f"t_name{k}", PANEL_ROW - 3, col)
        L += say(f"t_addr{k}", PANEL_ROW - 2, col)
        L += A(("", "lda #0"), ("", "sta $08", "the row of the glyph, 0-7"),
               (f"grow{k}", "lda $08"), ("", "clc"), ("", f"adc #{PANEL_ROW}"), ("", "tax"),
               ("", f"ldy #{col}"), ("", "jsr at"),
               ("", "ldx $08"), ("", f"lda buf+{8 * k},x"), ("", "ldy #0"), ("", "jsr bits"),
               ("", "ldx $08"), ("", f"lda buf+{8 * k},x"), ("", "ldy #9"), ("", "jsr hex8"),
               ("", "inc $08"), ("", "lda $08"), ("", "cmp #8"), ("", f"bne grow{k}"),
               ("", f"lda #${code:02x}", "the character, at its own size"),
               ("", f"sta SCREEN + {40 * (PANEL_ROW + 10) + col}"))
        L += say(f"t_size{k}", PANEL_ROW + 10, col + 2)
    L += done()
    L.append(routines(BITS, PAGE, ROWS, PRINT))
    L += text("t_title", "eight bytes a glyph: three from the rom")
    for k, (code, what) in enumerate(SHOWN):
        L += text(f"t_name{k}", what)
        L += text(f"t_addr{k}", f"${0xD000 + 8 * code:04x}-{0xD000 + 8 * code + 7:04x}")
        L += text(f"t_size{k}", "true size")
    L += [asm_line("buf", f"!fill {8 * len(SHOWN)}, 0")]
    return "\n".join(L) + "\n"


# --- 9.3 and 9.5: ours.asm --------------------------------------------------------------
# (code, label): our glyphs drawn large, from the set in RAM, four to a row
OURS_SHOWN = [(SURF, "surf"), (BELT, "belt"), (FALL, "fall"), (BALL, "ball")] + \
    [(c, f"fire {k}") for k, c in enumerate(FIRE_FRAMES)]
OURS_COL = [1, 11, 21, 31]
OURS_ROW = [3, 14]              # the label's row; the eight rows of bits below it


def ours_asm():
    L = ["; ours.asm -- chapter 9: eight of our glyphs, drawn large from the set",
         "; at $3000 after copyrom and put, a cell a bit, as glyph.asm draws the ROM's:",
         "; the three that turn or move, the ball, and the four frames of the fire.",
         "; The screen stays in set 1 of the ROM.", HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    L += copy_to_set()
    L += our_glyphs()
    L += say("t_title", 0, 0)
    for k, (code, name) in enumerate(OURS_SHOWN):
        col, row = OURS_COL[k % 4], OURS_ROW[k // 4]
        L += say(f"t_n{k}", row, col)
        L += A(("", "lda #0"), ("", "sta $08", "the row of the glyph, 0-7"),
               (f"orow{k}", "lda $08"), ("", "clc"), ("", f"adc #{row + 1}"), ("", "tax"),
               ("", f"ldy #{col}"), ("", "jsr at"),
               ("", "ldx $08"), ("", f"lda {addr(code)},x", f"code ${code:02x} of our set"),
               ("", "ldy #0"), ("", "jsr bits"),
               ("", "inc $08"), ("", "lda $08"), ("", "cmp #8"), ("", f"bne orow{k}"))
    L += done()
    L.append(routines(COPYROM, PUT, BITS, PAGE, ROWS, PRINT))
    L += text("t_title", "our glyphs, from the set at $3000")
    for k, (code, name) in enumerate(OURS_SHOWN):
        L += text(f"t_n{k}", name if name.startswith("fire") else f"${code:02x} {name}")
    L += glyph_data()
    return "\n".join(L) + "\n"


# --- 9.1: copy.asm --------------------------------------------------------------------
def grid_screen(title_label):
    """chapter 8's codes.asm, as it is, from the title on: the 256 codes and
    the sample line, plain and reversed"""
    GR, GC = G8.GRID_ROW, G8.GRID_COL
    L = say(title_label, 0, 0)
    L += G8.grid()
    L += A(("", f"ldy #{GC - 1}", "the 16 codes of the row"),
           ("-", "lda $07"), ("", "sta ($fd),y"), ("", "inc $07"), ("", "iny"), ("", "iny"),
           ("", f"cpy #{GC - 1 + 32}"), ("", "bne -"),
           ("", "inc $06"), ("", "lda $06"), ("", "cmp #16"), ("", "bne grow"))
    L += say("sample", GR + 17, 0)
    L += say("sample", GR + 19, 0)
    L += A(("", "ldy #0", "the second copy, reversed: bit 7 of every code"),
           ("-", "lda ($fd),y"), ("", "ora #$80"), ("", "sta ($fd),y"), ("", "iny"),
           ("", f"cpy #{len(G8.SAMPLE)}"), ("", "bne -"))
    return L


def copy_asm():
    L = ["; copy.asm -- chapter 9: the ROM's set 1 copied to the RAM, at $3000 by",
         "; copyrom (two pointers) and at $3800 by copyfast (eight pages a turn);",
         "; the monitor stops at copy1, copy1_end, copy2 and copy2_end. Then $D018",
         "; points at the copy at $3000, and the screen is chapter 8's codes.asm:",
         "; the photograph must be the same.", HEAD]
    L += quiet()
    L += A(("", "jsr page"),
           ("", f"lda #<${SET:04x}"), ("", "sta $fd"), ("", f"lda #>${SET:04x}"),
           ("", "sta $fe"), ("copy1", "jsr copyrom"), ("copy1_end", "nop"),
           ("copy2", "jsr copyfast"), ("copy2_end", "nop"),
           ("", f"lda #${MEMPTR_SET:02x}", f"the screen at $0400, the set at ${SET:04x}"),
           ("", "sta MEMPTR"))
    L += grid_screen("title")
    L += done()
    L.append(routines(COPYROM, COPYFAST, PAGE, ROWS, PRINT))
    L += text("title", "the 256 screen codes")
    L += text("sample", G8.SAMPLE)
    return "\n".join(L) + "\n"


# --- 9.2 and 9.3: partial.asm --------------------------------------------------------------
STATUS = "score 004250   lives 3   room 01"
PARTIAL_LINES = ["0123456789 are ours,", "and so are the tiles."]


def partial_asm():
    L = ["; partial.asm -- chapter 9: the ROM's set 1 copied to $3000, then our",
         "; glyphs over part of it: the digits ($30-$39) and the tiles ($40-$57),",
         "; from digits.bin and tiles.bin, which tools/glyphs.py made from",
         "; digits.txt and tiles.txt. The monitor stops at `ours` and `ours_end`.",
         "; Then the 256 codes, as in copy.asm.", HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    L += copy_to_set()
    L += [asm_line("ours", "nop")]
    L += our_glyphs()
    L += [asm_line("ours_end", "nop")]
    L += A(("", f"lda #${MEMPTR_SET:02x}", f"the set at ${SET:04x}"), ("", "sta MEMPTR"))
    GR = G8.GRID_ROW
    L += say("title", 0, 0)
    L += G8.grid()
    L += A(("", f"ldy #{G8.GRID_COL - 1}"),
           ("-", "lda $07"), ("", "sta ($fd),y"), ("", "inc $07"), ("", "iny"), ("", "iny"),
           ("", f"cpy #{G8.GRID_COL - 1 + 32}"), ("", "bne -"),
           ("", "inc $06"), ("", "lda $06"), ("", "cmp #16"), ("", "bne grow"))
    L += say("line1", GR + 17, 0)
    L += say("line2", GR + 18, 0)
    L += say("status", GR + 20, 0)
    L += done()
    L.append(routines(COPYROM, PUT, PAGE, ROWS, PRINT))
    L += text("title", "our glyphs over the rom's")
    L += text("line1", PARTIAL_LINES[0])
    L += text("line2", PARTIAL_LINES[1])
    L += text("status", STATUS)
    L += glyph_data()
    return "\n".join(L) + "\n"


# --- 9.4: the room -----------------------------------------------------------------------
SP = 0x20
# tile: (name, [top left, top right, bottom left, bottom right], [their colours])
TILES = [("sky", [SP, SP, SP, SP], [1, 1, 1, 1]),
         ("stars", [CODE["star"], SP, SP, CODE["twinkle"]], [1, 1, 1, 15]),
         ("wall", [CODE["brick"]] * 4, [2] * 4),
         ("ground", [CODE["grass"], CODE["grass"], CODE["earth"], CODE["earth"]], [5, 5, 9, 9]),
         ("earth", [CODE["earth"]] * 4, [9] * 4),
         ("water", [SURF, SURF, DEEP, DEEP], [14, 14, 6, 6]),
         ("deep", [DEEP] * 4, [6] * 4),
         ("fall", [FALL] * 4, [3] * 4),
         ("belt", [BELT, BELT, ROLLERS, ROLLERS], [15, 15, 12, 12]),
         ("fire", [FIRE, FIRE, COALS, COALS], [7, 7, 2, 2]),
         ("ladder", [CODE["ladder"], CODE["ladder"] + 1] * 2, [8] * 4),
         ("girder", [CODE["girder"], CODE["girder"], SP, SP], [10, 10, 1, 1]),
         ("gem", [CODE["gem"], CODE["gem"] + 1, CODE["gem"] + 2, CODE["gem"] + 3], [13] * 4)]
T = {name: k for k, (name, _c, _k) in enumerate(TILES)}
# block: (name, [top left, top right, bottom left, bottom right] tiles)
BLOCKS = [("sky", ["sky"] * 4), ("stars", ["stars", "sky", "sky", "stars"]),
          ("wall", ["wall"] * 4), ("ground", ["ground", "ground", "earth", "earth"]),
          ("water", ["water", "water", "deep", "deep"]), ("fall", ["fall"] * 4),
          ("belt", ["sky", "sky", "belt", "belt"]), ("fire", ["sky", "sky", "fire", "fire"]),
          ("ladder", ["ladder", "sky", "ladder", "sky"]),
          ("gem", ["gem", "sky", "girder", "girder"]),
          ("girder", ["sky", "sky", "girder", "girder"])]
B = {name: k for k, (name, _t) in enumerate(BLOCKS)}
HALL = ["wall stars  sky    stars  sky    stars  sky    sky    stars  wall",
        "wall gem    girder sky    sky    girder girder fall   sky    wall",
        "wall ladder sky    sky    belt   belt   sky    fall   gem    wall",
        "wall ladder sky    sky    sky    sky    sky    fall   sky    wall",
        "wall ladder fire   fire   sky    girder girder fall   sky    wall",
        "wall ground ground ground ground ground water  water  water  wall"]
BMAP = [[B[w] for w in row.split()] for row in HALL]
assert all(len(r) == 10 for r in BMAP) and len(BMAP) == 6


def tile_map():
    """the hall's 10 x 6 blocks, spelt out as 20 x 12 tiles"""
    out = [[0] * 20 for _ in range(12)]
    for br, row in enumerate(BMAP):
        for bc, b in enumerate(row):
            tl, tr, bl, br_ = (T[t] for t in BLOCKS[b][1])
            out[2 * br][2 * bc], out[2 * br][2 * bc + 1] = tl, tr
            out[2 * br + 1][2 * bc], out[2 * br + 1][2 * bc + 1] = bl, br_
    return out


TMAP = tile_map()
ROOM_BORDER, ROOM_PAPER, STATUS_INK = 11, 0, 1


def tile_tables():
    L = []
    for i, lab in enumerate(("t_tl", "t_tr", "t_bl", "t_br")):
        L += byte_table(lab, [t[1][i] for t in TILES], "the codes of the tiles" if i == 0 else "")
    for i, lab in enumerate(("c_tl", "c_tr", "c_bl", "c_br")):
        L += byte_table(lab, [t[2][i] for t in TILES], "their colours" if i == 0 else "")
    return L


def room_start(name, what):
    L = [f"; {name}.asm -- chapter 9: {what}", HEAD]
    return L


def room_setup():
    L = quiet()
    L += A(("", "jsr page"))
    L += copy_to_set()
    L += our_glyphs()
    L += A(("", f"lda #${MEMPTR_SET:02x}", f"the set at ${SET:04x}"), ("", "sta MEMPTR"),
           ("", f"lda #{ROOM_PAPER}", "black paper"), ("", "sta BACKGROUND"),
           ("", f"lda #{ROOM_BORDER}", "a dark grey border"), ("", "sta BORDER"))
    return L


def room_draw():
    return A(("draw", "lda #<map", "240 tiles, row after row"), ("", "sta $0a"),
             ("", "lda #>map"), ("", "sta $0b"),
             ("", "lda #0"), ("", "sta $08", "the tile row"),
             ("trow", "lda #0"), ("", "sta $09", "the tile column"),
             ("tcol", "ldy #0"), ("", "lda ($0a),y", "the next tile of the map"),
             ("", "ldx $08"), ("", "ldy $09"), ("", "jsr tile"),
             ("", "inc $0a"), ("", "bne +"), ("", "inc $0b"),
             ("+", "inc $09"), ("", "lda $09"), ("", "cmp #20"), ("", "bne tcol"),
             ("", "inc $08"), ("", "lda $08"), ("", "cmp #12"), ("", "bne trow"),
             ("draw_end", "nop"))


def hall_draw():
    return A(("draw", "lda #0", "60 blocks, row after row"),
             ("", "sta $0a", "the byte of the map"),
             ("", "sta $08", "the block row"),
             ("brow", "lda #0"), ("", "sta $09", "the block column"),
             ("bcol", "ldx $0a"), ("", "lda bmap,x"), ("", "ldx $08"), ("", "ldy $09"),
             ("", "jsr block"),
             ("", "inc $0a"), ("", "inc $09"), ("", "lda $09"), ("", "cmp #10"),
             ("", "bne bcol"),
             ("", "inc $08"), ("", "lda $08"), ("", "cmp #6"), ("", "bne brow"),
             ("draw_end", "nop"))


def status_line():
    L = A(("", "ldx #39", "the status line: white"), ("", f"lda #{STATUS_INK}"),
          ("-", "sta COLRAM + 960,x"), ("", "dex"), ("", "bpl -"))
    L += say("status", 24, 4)
    return L


def room_tail(extra=()):
    L = []
    L.append(routines(COPYROM, PUT, *extra, TILE, PAGE, ROWS, PRINT))
    L += tile_tables()
    return L


def room_asm():
    L = room_start("room", "a room of 20 x 12 tiles, each of 2 x 2 cells, from a\n"
                   "; map of 240 bytes, one a tile. The monitor stops at draw and draw_end.")
    L += room_setup()
    L += room_draw()
    L += status_line()
    L += done()
    L += room_tail()
    L += ["map"] + sum((byte_table("", row) for row in TMAP), [])
    L += text("status", STATUS)
    L += glyph_data()
    return "\n".join(L) + "\n"


def hall_asm():
    L = room_start("hall", "the room of room.asm, from a map of 10 x 6 blocks,\n"
                   "; each of 2 x 2 tiles: 60 bytes, one a block. The monitor stops at draw\n"
                   "; and draw_end. The screen must be room.asm's.")
    L += room_setup()
    L += hall_draw()
    L += status_line()
    L += done()
    L += room_tail(extra=(BLOCK,))
    for i, lab in enumerate(("b_tl", "b_tr", "b_bl", "b_br")):
        L += byte_table(lab, [T[b[1][i]] for b in BLOCKS], "the tiles of the blocks" if i == 0
                        else "")
    L += ["bmap"] + sum((byte_table("", row) for row in BMAP), [])
    L += text("status", STATUS)
    L += glyph_data()
    return "\n".join(L) + "\n"


# --- 9.5: anim.asm ---------------------------------------------------------------------------
STEP_LINE = 251                 # the step starts on the first line of the lower border
BAND = 0
COUNT = 0x0F                    # the frame count, in zero page


def addr(code):
    return f"${SET + 8 * code:04x}"


ANIMATE = f"""
; ---- animate: one frame of the four moving glyphs. Each changes eight bytes,
; ---- and every cell that shows its code changes with them
animate inc ${COUNT:02x}                 ; the frame count
        lda ${COUNT:02x}
        and #3
        bne +
water   ldx #7                  ; every fourth frame: the surf, one pixel right
-       lda {addr(SURF)},x
        lsr                     ; bit 0 into the carry...
        bcc ++
        ora #$80                ; ...and back in at bit 7
++      sta {addr(SURF)},x
        dex
        bpl -
water_end
+       lda ${COUNT:02x}
        and #1
        bne +
belt    ldx #7                  ; every second frame: the belt, one pixel left
-       lda {addr(BELT)},x
        asl                     ; bit 7 into the carry...
        adc #0                  ; ...and back in at bit 0
        sta {addr(BELT)},x
        dex
        bpl -
belt_end
+
fall    ldy {addr(FALL)}+7             ; every frame: the waterfall, one row down;
        ldx #6                  ; the bottom row comes back at the top
-       lda {addr(FALL)},x
        sta {addr(FALL)}+1,x
        dex
        bpl -
        sty {addr(FALL)}
fall_end
        lda ${COUNT:02x}
        and #3
        cmp #2
        bne +
fire    lda ${COUNT:02x}                 ; every fourth frame: the next of four
        and #%00001100          ; frames, (count / 4) mod 4, times 4...
        asl                     ; ...times 8: its first byte
        tax
        ldy #0
-       lda {addr(FIRE_FRAMES[0])},x
        sta {addr(FIRE)},y
        inx
        iny
        cpy #8
        bne -
fire_end
+       rts
"""


def anim_asm():
    L = room_start("anim", "the room of room.asm, then four of its glyphs\n"
                   "; rewritten in every frame, from line 251, with the border black while\n"
                   "; it runs. The monitor saves the memory at done, before the first frame,\n"
                   "; and stops at go and back in every frame, and at the start and end of\n"
                   "; each of the four.")
    L += room_setup()
    L += room_draw()
    L += status_line()
    L += A(("", "lda #0", "the frame count"), ("", f"sta ${COUNT:02x}"),
           ("done", "nop", "the monitor saves the RAM here..."),
           ("done_io", "nop", "...looks at the I/O..."),
           ("done_col", "nop", "...and saves Color RAM here"),
           ("frame", f"lda #{STEP_LINE}", "wait for line 251"),
           ("-", "cmp RASTER"), ("", "bne -"),
           ("", f"lda #{BAND}", "the border black..."), ("", "sta BORDER"),
           ("go", "jsr animate", "...while the glyphs change"),
           ("back", f"lda #{ROOM_BORDER}"), ("", "sta BORDER"),
           ("", "jmp frame"))
    L += room_tail(extra=(ANIMATE,))
    L += ["map"] + sum((byte_table("", row) for row in TMAP), [])
    L += text("status", STATUS)
    L += glyph_data()
    return "\n".join(L) + "\n"


# --- 9.6: mover.asm ---------------------------------------------------------------------------
ROW_A, ROW_B = 6, 12            # the tracks of balls a and b
FIRST, LAST = 2, 35             # the left cell of a window goes from FIRST to LAST
COL_C, TOP_C, BOTTOM_C = 37, 2, 20   # ball c: its column, and its top cell's rows
CODES = {"a": 0x60, "b": 0x62, "c": 0x64}   # two codes each, in a row of the set
TABLE = 0x3F80                  # b's table: 8 shifts x 16 bytes, at the end of the bank
BANDS = {"a": 0, "b": 1, "c": 15}
MOVER_BORDER = BORDER_GREY
ZP = {"a": (0x10, 0x11), "b": (0x12, 0x13), "c": (0x14, 0x15)}  # (cell, pixel)
MOVER_TEXT = [(ROW_A - 2, "a: shifted in every frame"), (ROW_B - 2, "b: copied from a table"),
              (22, "c: one pixel down a frame")]

SHIFT = f"""
; ---- shift: the ball moved right by the count in $04 (0-7), as two glyphs at
; ---- ($fd/$fe): the left one, then the right one, 16 bytes
shift   ldy #7                  ; the rows, from the bottom
-       lda {addr(BALL)},y
        sta $02                 ; the left glyph's row...
        lda #0
        sta $03                 ; ...and the right one's
        ldx $04
        beq +
--      lsr $02                 ; one pixel: out of the left glyph...
        ror $03                 ; ...into the right one
        dex
        bne --
+       lda $02
        sta ($fd),y
        tya
        ora #8                  ; the right glyph: eight bytes on
        tay
        lda $03
        sta ($fd),y
        tya
        and #7
        tay
        dey
        bpl -
        rts
"""


def mover_track(ball):
    """the window of a or b moves one cell: two spaces, then two codes"""
    cell, _px = ZP[ball]
    row = ROW_A if ball == "a" else ROW_B
    base = f"SCREEN + {40 * row}"
    return A(("", f"ldx ${cell:02x}"), ("", "lda #$20", "spaces where the ball was"),
             ("", f"sta {base},x"), ("", f"sta {base} + 1,x"),
             ("", "inx", "one cell right..."), ("", f"cpx #{LAST + 1}"), ("", "bne +"),
             ("", f"ldx #{FIRST}", "...or back to the start"),
             ("+", f"stx ${cell:02x}"), ("", f"lda #${CODES[ball]:02x}"),
             ("", f"sta {base},x"), ("", f"lda #${CODES[ball] + 1:02x}"),
             ("", f"sta {base} + 1,x"))


def mover_asm():
    ga, gb, gc = (addr(CODES[k]) for k in "abc")
    L = ["; mover.asm -- chapter 9: three balls made of characters, one pixel a",
         "; frame. a and b move right through a window of two cells: a's two glyphs",
         "; are shifted in every frame, b's are copied from a table of the eight",
         "; shifts, made once at the start. c moves down through a window of two",
         "; cells, one above the other. From line 251, with the border black for a,",
         "; white for b and light grey for c; the monitor stops at each.", HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    L += copy_to_set()
    L += our_glyphs()
    L += A(("", f"lda #${MEMPTR_SET:02x}"), ("", "sta MEMPTR"))
    for row, s in MOVER_TEXT:
        L += say(f"t_{row}", row, 1)
    L += A(("", "lda #0", "the table: the eight shifts, once"), ("", "sta $04"),
           ("pre", f"lda #<${TABLE:04x}"), ("", "sta $fd"), ("", f"lda #>${TABLE:04x}"),
           ("", "sta $fe"),
           ("-", "jsr shift"), ("", "lda $fd"), ("", "clc"), ("", "adc #16"), ("", "sta $fd"),
           ("", "inc $04"), ("", "lda $04"), ("", "cmp #8"), ("", "bne -"),
           ("pre_end", "nop"))
    for ball in "ab":
        cell, px = ZP[ball]
        row = ROW_A if ball == "a" else ROW_B
        L += A(("", f"lda #{FIRST}", f"{ball}: the first window, before pixel 0"),
               ("", f"sta ${cell:02x}"), ("", "lda #$ff"), ("", f"sta ${px:02x}"),
               ("", f"lda #${CODES[ball]:02x}"), ("", f"sta SCREEN + {40 * row + FIRST}"),
               ("", f"lda #${CODES[ball] + 1:02x}"),
               ("", f"sta SCREEN + {40 * row + FIRST + 1}"))
    cell, px = ZP["c"]
    L += A(("", f"lda #{TOP_C}", "c: the same, down"), ("", f"sta ${cell:02x}"),
           ("", "lda #$ff"), ("", f"sta ${px:02x}"),
           ("", f"lda #${CODES['c']:02x}"), ("", f"sta SCREEN + {40 * TOP_C + COL_C}"),
           ("", f"lda #${CODES['c'] + 1:02x}"), ("", f"sta SCREEN + {40 * (TOP_C + 1) + COL_C}"))
    L += A(("done", "nop", "the monitor saves the RAM here..."),
           ("done_io", "nop", "...looks at the I/O..."),
           ("done_col", "nop", "...and saves Color RAM here"),
           ("frame", f"lda #{STEP_LINE}"), ("-", "cmp RASTER"), ("", "bne -"),
           ("", f"lda #{BANDS['a']}", "black: a"), ("", "sta BORDER"),
           ("go_a", "jsr move_a"),
           ("", f"lda #{BANDS['b']}", "white: b"), ("", "sta BORDER"),
           ("go_b", "jsr move_b"),
           ("", f"lda #{BANDS['c']}", "light grey: c"), ("", "sta BORDER"),
           ("go_c", "jsr move_c"),
           ("back", f"lda #{MOVER_BORDER}"), ("", "sta BORDER"),
           ("", "jmp frame"))
    # a
    ca, pa = ZP["a"]
    L.append("\n; ---- move_a: one pixel right; the glyphs shifted now")
    L += A(("move_a", f"inc ${pa:02x}"), ("", f"lda ${pa:02x}"), ("", "cmp #8"),
           ("", "bne shift_a", "still in the same window"),
           ("", "lda #0"), ("", f"sta ${pa:02x}"))
    L += mover_track("a")
    L += A(("shift_a", f"lda ${pa:02x}"), ("", "sta $04"), ("", f"lda #<{ga}"), ("", "sta $fd"),
           ("", f"lda #>{ga}"), ("", "sta $fe"), ("", "jmp shift"))
    # b
    cb, pb = ZP["b"]
    L.append("\n; ---- move_b: one pixel right; the glyphs copied from the table")
    L += A(("move_b", f"inc ${pb:02x}"), ("", f"lda ${pb:02x}"), ("", "cmp #8"),
           ("", "bne copy_b"), ("", "lda #0"), ("", f"sta ${pb:02x}"))
    L += mover_track("b")
    L += A(("copy_b", f"lda ${pb:02x}"), ("", "asl"), ("", "asl"), ("", "asl"), ("", "asl",
                                                                          "16 bytes a shift"),
           ("", "tax"), ("", "ldy #0"),
           ("-", f"lda ${TABLE:04x},x"), ("", f"sta {gb},y"), ("", "inx"), ("", "iny"),
           ("", "cpy #16"), ("", "bne -"), ("", "rts"))
    # c
    cc, pc_ = ZP["c"]
    L.append("\n; ---- move_c: one pixel down; the two glyphs, one above the other, are\n"
             "; ---- 16 bytes in a row: the ball's eight go in at byte $15")
    L += A(("move_c", f"inc ${pc_:02x}"), ("", f"lda ${pc_:02x}"), ("", "cmp #8"),
           ("", "bne glyph_c"), ("", "lda #0"), ("", f"sta ${pc_:02x}"),
           ("", f"ldx ${cc:02x}"), ("", f"ldy #{COL_C}"), ("", "jsr at"),
           ("", "lda #$20", "spaces where it was"), ("", "ldy #0"), ("", "sta ($fd),y"),
           ("", "ldy #40"), ("", "sta ($fd),y"),
           ("", f"ldx ${cc:02x}"), ("", "inx", "one cell down..."), ("", f"cpx #{BOTTOM_C + 1}"),
           ("", "bne +"), ("", f"ldx #{TOP_C}", "...or back to the top"),
           ("+", f"stx ${cc:02x}"), ("", f"ldy #{COL_C}"), ("", "jsr at"),
           ("", f"lda #${CODES['c']:02x}"), ("", "ldy #0"), ("", "sta ($fd),y"),
           ("", f"lda #${CODES['c'] + 1:02x}"), ("", "ldy #40"), ("", "sta ($fd),y"),
           ("glyph_c", "ldx #15"), ("", "lda #0", "both glyphs empty..."),
           ("-", f"sta {gc},x"), ("", "dex"), ("", "bpl -"),
           ("", f"ldx ${pc_:02x}"), ("", "ldy #0"),
           ("-", f"lda {addr(BALL)},y", "...then the ball, $15 rows down"), ("", f"sta {gc},x"),
           ("", "inx"), ("", "iny"), ("", "cpy #8"), ("", "bne -"), ("", "rts"))
    L.append(routines(SHIFT, COPYROM, PUT, PAGE, ROWS, PRINT))
    for row, s in MOVER_TEXT:
        L += text(f"t_{row}", s)
    L += glyph_data()
    return "\n".join(L) + "\n"


# --- Where it breaks: broken.asm ----------------------------------------------------------------
def broken_asm():
    L = ["; broken.asm -- chapter 9, Where it breaks: the copy of copy.asm, made",
         "; with the interrupts on, as BASIC leaves them. The set at $3000 is",
         "; emptied first, and $D018 points at it before the copy starts, so that",
         "; the screen shows how far the copy got. The monitor stops at copy and",
         "; copy_end, and at $FF48, where the KERNAL's interrupt handler starts.", HEAD]
    L += A(("start", "jsr page", "no SEI, no quiet: the interrupts are on"),
           ("", "lda #0", "our set, empty: 2 KB of zeros"), ("", "tax"),
           ("-", "!for p, 0, 7 { sta $%04x + p * $100,x }" % SET),
           ("", "inx"), ("", "bne -"),
           ("", f"lda #${MEMPTR_SET:02x}", f"the set at ${SET:04x}, still empty"),
           ("", "sta MEMPTR"))
    L += grid_screen("title")
    L += A(("", f"lda #<${SET:04x}"), ("", "sta $fd"), ("", f"lda #>${SET:04x}"),
           ("", "sta $fe"), ("copy", "jsr copyirq"), ("copy_end", "nop"))
    L += done()
    L.append(routines(COPYIRQ, PAGE, ROWS, PRINT))
    L += text("title", "copied with the interrupts on")
    L += text("sample", G8.SAMPLE)
    return "\n".join(L) + "\n"


PROGRAMS = ["glyph", "copy", "partial", "ours", "room", "hall", "anim", "mover", "broken"]


def sources():
    return {"glyph.asm": glyph_asm(), "copy.asm": copy_asm(), "partial.asm": partial_asm(),
            "ours.asm": ours_asm(), "room.asm": room_asm(), "hall.asm": hall_asm(), "anim.asm": anim_asm(),
            "mover.asm": mover_asm(), "broken.asm": broken_asm()}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for txt in ("digits", "tiles"):
        first, glyphs = glyph_file(txt + ".txt")
        open(os.path.join(HERE, txt + ".bin"), "wb").write(GL.to_bytes(glyphs))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
