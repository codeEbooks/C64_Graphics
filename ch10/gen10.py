#!/usr/bin/env python3
"""gen10.py -- the sources of chapter 10, "Multicolour and extended
background: two more character modes, and three that show nothing".

    python3 gen10.py

Writes, in this folder, the programs of the chapter and the bytes of the
multicolour glyphs:

  cells.asm      10.1-10.2: the sixteen values of Color RAM in multicolour
                 mode, on a glyph of four stripes; the same text in colours
                 0-7 and 8-15
  mcroom.asm     10.3: chapter 9's room, its glyphs drawn again in
                 multicolour (mctiles.txt), and a status line in hires
  menu.asm       10.4: chapter 8's window in extended background colour:
                 four backgrounds, and a bar that moves by rewriting codes
  inv_*.asm      10.6: one screen and three sprites in the standard text
                 mode, with the screen off (DEN), and in the three invalid
                 modes; each measures a loop and reads $D01F
  hide.asm       10.6: an invalid mode for five rows of every frame
  broken.asm     Where it breaks: the status line in colour 14

and mctiles.bin, which tools/glyphs.py makes from mctiles.txt. The routines
of chapters 8 and 9 come from gen08.py and gen09.py, as they are.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch09"))
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen08 as G8              # noqa: E402
import gen09 as G9              # noqa: E402
import glyphs as GL             # noqa: E402

HEAD, A, asm_line, quiet, text, say = G8.HEAD, G8.A, G8.asm_line, G8.quiet, G8.text, G8.say
ROWS, PRINT, PAGE, FILL, routines = G8.ROWS, G8.PRINT, G8.PAGE, G8.FILL, G8.routines
COPYROM, PUT, TILE, byte_table = G9.COPYROM, G9.PUT, G9.TILE, G9.byte_table
SET, MEMPTR_SET = G9.SET, G9.MEMPTR_SET


def mc_file(name):
    return GL.parse_mc_text(open(os.path.join(HERE, name)).read(), name)


SHARED, MC_FIRST, MC_GLYPHS = mc_file("mctiles.txt")
MC_COLOUR = {code: colour for code, _l, _r, colour in MC_GLYPHS}
assert MC_FIRST == G9.TILES_FIRST and [g[0] for g in MC_GLYPHS] == list(range(0x40, 0x53))
MCM = 0x10                      # bit 4 of $D016
ECM, BMM, DEN = 0x40, 0x20, 0x10   # bits of $D011
CTRL1_TEXT = 0x1B               # DEN, 25 rows, YSCROLL 3


def done10(hang=True):
    """the end of a measured program: the monitor saves the RAM at `done`,
    switches to the I/O at `done_io`, saves Color RAM at `done_col` and the
    VIC-II's registers at `done_vic`; each runs once"""
    L = A(("done", "nop", "the monitor saves the RAM here..."),
          ("done_io", "nop", "...looks at the I/O..."),
          ("done_col", "nop", "...saves Color RAM..."),
          ("done_vic", "nop", "...and the VIC-II's registers"))
    if hang:
        L += A(("-", "jmp -", "the picture stays on the screen"))
    return L


def ink_all(colour):
    return A(("", "ldx #0", f"{colour} in all of Color RAM"), ("", f"lda #{colour}"),
             ("-", "sta COLRAM,x"), ("", "sta COLRAM+$100,x"), ("", "sta COLRAM+$200,x"),
             ("", "sta COLRAM+$2e8,x"), ("", "inx"), ("", "bne -"))


def ink_row(row, colour, first=0, count=40):
    return A(("", f"ldy #{count - 1}", f"row {row}: colour {colour}"), ("", f"lda #{colour}"),
             ("-", f"sta COLRAM+{40 * row + first},y"), ("", "dey"), ("", "bpl -"))


def multicolour_on(shared):
    return A(("", f"lda #{shared[0]}", "the background: pairs 00"), ("", "sta BACKGROUND"),
             ("", f"lda #{shared[1]}", "pairs 01"), ("", "sta BG1"),
             ("", f"lda #{shared[2]}", "pairs 10"), ("", "sta BG2"),
             ("", "lda CTRL2"), ("", "ora #%00010000", "MCM: multicolour"), ("", "sta CTRL2"))


def copy_and_put(label, first, count, comment):
    return (G9.copy_to_set()
            + G9.put_glyphs(label, first, count, comment)
            + A(("", f"lda #${MEMPTR_SET:02x}", f"the set at ${SET:04x}"), ("", "sta MEMPTR")))


# --- 10.1 and 10.2: cells.asm --------------------------------------------------------
STRIPES = 0b00011011            # every row: pairs 00, 01, 10, 11
STRIPE_CODE = 0x40
BLOCK_W, BLOCK_H = 4, 3
BLOCK_ROWS = (2, 9)             # colours 0-7, then 8-15
CELLS_LINES = [(15, 7, "colour 7: a hires cell, 7 yellow"),
               (17, 15, "colour 15: multicolour, its own 7"),
               (19, 1, "colour 1: a hires cell, 1 white"),
               (21, 9, "colour 9: multicolour, its own 1")]
CELLS_TITLES = [(0, "colour ram 0-7: hires cells"), (7, "colour ram 8-15: multicolour cells"),
                (13, "the same text in four colours:")]


def block_at(k):
    """block k (Color RAM k): its row and column"""
    return BLOCK_ROWS[k // 8], 5 * (k % 8)


def hexdigit(k):
    return 0x30 + k if k < 10 else k - 9          # screen codes: 0-9, a-f


def cells_asm():
    L = ["; cells.asm -- chapter 10: multicolour mode, and what bit 3 of Color RAM",
         "; does. One glyph, four stripes, the pairs 00, 01, 10 and 11 in every row,",
         "; in sixteen blocks, one for each value of Color RAM: 0-7 are hires cells,",
         "; 8-15 multicolour. Below them, the ROM's letters in colours 7, 15, 1, 9.",
         HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    L += copy_and_put("stripes", STRIPE_CODE, 1, "the glyph of stripes, code $40")
    L += ink_all(1)
    L += multicolour_on(SHARED)
    L += A(("", "lda #0", "the sixteen blocks"), ("", "sta $0f"),
           ("nextb", "ldx $0f"), ("", "lda bcolour,x"), ("", "sta $05", "Color RAM: the block's number"),
           ("", f"lda #${STRIPE_CODE:02x}"), ("", "sta $04"),
           ("", f"lda #{BLOCK_W}"), ("", "sta $02"), ("", f"lda #{BLOCK_H}"), ("", "sta $03"),
           ("", "ldy bcolumn,x"), ("", "lda brow,x"), ("", "tax"), ("", "jsr fill"),
           ("", "ldx $0f", "its number, under it"), ("", "lda blabel,x"), ("", "pha"),
           ("", "ldy bcolumn,x"), ("", "iny"), ("", "lda brow,x"), ("", "clc"),
           ("", f"adc #{BLOCK_H}"), ("", "tax"), ("", "jsr at"), ("", "pla"), ("", "ldy #0"),
           ("", "sta ($fd),y"),
           ("", "inc $0f"), ("", "lda $0f"), ("", "cmp #16"), ("", "bne nextb"))
    for k, (row, s) in enumerate(CELLS_TITLES):
        L += say(f"t_title{k}", row, 0)
    for k, (row, colour, s) in enumerate(CELLS_LINES):
        L += say(f"t_line{k}", row, 0)
        L += ink_row(row, colour)
    L += done10()
    L.append(routines(COPYROM, PUT, FILL, PAGE, ROWS, PRINT))
    blocks = [block_at(k) for k in range(16)]
    L += ["; each block's row, column, Color RAM value and label, a hex digit"]
    L += byte_table("brow", [r for r, _c in blocks])
    L += byte_table("bcolumn", [c for _r, c in blocks])
    L += byte_table("bcolour", list(range(16)))
    L += byte_table("blabel", [hexdigit(k) for k in range(16)])
    L += [asm_line("stripes", "!fill 8, %00011011", "pairs 00 01 10 11 in every row")]
    for k, (row, s) in enumerate(CELLS_TITLES):
        L += text(f"t_title{k}", s)
    for k, (row, colour, s) in enumerate(CELLS_LINES):
        L += text(f"t_line{k}", s)
    return "\n".join(L) + "\n"


# --- 10.3: mcroom.asm and broken.asm -------------------------------------------------
SP = G9.SP
MC_SPACE = 8                    # a space's cells: multicolour too, colour 0


def mc_colour(code):
    """Color RAM for a cell of the room: 8 + the glyph's own colour"""
    return MC_SPACE if code == SP else 8 + MC_COLOUR[code]


def mc_tile_tables():
    L = ["; the codes of the tiles: chapter 9's"]
    for i, lab in enumerate(("t_tl", "t_tr", "t_bl", "t_br")):
        L += byte_table(lab, [t[1][i] for t in G9.TILES])
    L += ["; their colours: 8 + the glyph's own"]
    for i, lab in enumerate(("c_tl", "c_tr", "c_bl", "c_br")):
        L += byte_table(lab, [mc_colour(t[1][i]) for t in G9.TILES])
    return L


STATUS_INK, BROKEN_INK = 1, 14


def room_program(name, ink, what, sprites=()):
    L = [f"; {name}.asm -- chapter 10: {what}", HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    L += copy_and_put("mctiles", MC_FIRST, len(MC_GLYPHS),
                      "our multicolour glyphs over the PETSCII graphics")
    L += multicolour_on(SHARED)
    L += A(("", f"lda #{G9.ROOM_BORDER}", "a dark grey border"), ("", "sta BORDER"))
    L += G9.room_draw()
    L += A(("", "ldx #39", f"the status line: colour {ink}"), ("", f"lda #{ink}"),
           ("-", "sta COLRAM + 960,x"), ("", "dex"), ("", "bpl -"))
    L += say("status", 24, 4)
    if sprites:
        L += sprites_on(sprites)
        L += A(("", "lda SBCOLL", "reading $D01F empties it"))
        L += wait_frames(2)
        L += A(("", "lda SBCOLL", "sprites that met the foreground in two frames"),
               ("", "sta hits"))
    L += done10()
    L.append(routines(COPYROM, PUT, TILE, PAGE, ROWS, PRINT))
    L += mc_tile_tables()
    L += ["map"] + sum((byte_table("", row) for row in G9.TMAP), [])
    L += text("status", G9.STATUS)
    L += [asm_line("mctiles", '!binary "mctiles.bin"',
                   f"{len(MC_GLYPHS)} multicolour glyphs, made by tools/glyphs.py")]
    if sprites:
        L += ["; a disc, 21 pixels across"] + G8.byte_rows("disc", disc(), 12)
        L += [asm_line("hits", "!byte 0", "$D01F, after two frames")]
    return "\n".join(L) + "\n"


def mcroom_asm():
    return room_program("mcroom", STATUS_INK,
                        "chapter 9's room in multicolour: the same\n"
                        "; tiles, the same map and the same routine, glyphs drawn again in\n"
                        "; mctiles.txt, the colours 8 + each glyph's own. The status line in\n"
                        "; colour 1: a hires cell. The monitor stops at draw and draw_end.")


def broken_asm():
    return room_program("broken", BROKEN_INK,
                        "Where it breaks. mcroom.asm with the status line in\n"
                        "; colour 14, light blue: 8 and up in Color RAM makes a cell multicolour,\n"
                        "; and the ROM's letters fall into pairs.")


# --- 10.3: behind.asm: what a sprite behind the picture sees --------------------------------
BEHIND_INK = 15                 # light grey: no glyph of the room has it
# (X, Y, colour, behind): over a star, the wall, the fire, the ground, the water, the
# earth and the status line, which is hires, and beside the ladder, where it meets only
# pairs 00 and 01; no two of them overlap
BEHIND_SPRITES = [(116, 52, BEHIND_INK, True), (30, 110, BEHIND_INK, True),
                  (124, 186, BEHIND_INK, True), (94, 210, BEHIND_INK, True),
                  (244, 210, BEHIND_INK, True), (64, 229, BEHIND_INK, True),
                  (68, 180, BEHIND_INK, True)]


def behind_asm():
    return room_program("behind", STATUS_INK,
                        "mcroom.asm with seven sprites behind\n"
                        "; the picture: over a star, the wall, the fire, the ground, the water,\n"
                        "; the status line and beside the ladder. After two frames the program\n"
                        "; keeps $D01F at hits.",
                        BEHIND_SPRITES)


# --- the two bits on the screen BASIC left: kernal_mcm.asm, kernal_ecm.asm ------------
# lines printed by CHROUT, in the KERNAL's own colours: (PETSCII before, text, after).
# In ACME's !pet, lower case is the unshifted letters and upper case the shifted
# ones, which set 1 draws as graphics.
KERNAL_LINES = [("$93", "the kernal's own screen: colour 14", "13"),
                ("5", "this line is white: colour 1", "13, $9a"),
                ("$12", "reversed: codes 128 and up", "$92, 13"),
                ("", "shifted: GRAPHICS", "13"),
                ("$12", "reversed and shifted: GRAPHICS", "$92, 0")]
KERNAL_MODES = {"kernal_mcm": ("CTRL2", MCM, "MCM", "POKE 53270,PEEK(53270) OR 16"),
                "kernal_ecm": ("CTRL1", 0x40, "ECM", "POKE 53265,PEEK(53265) OR 64")}


def kernal_asm(name):
    reg, bit, word, basic = KERNAL_MODES[name]
    L = [f"; {name}.asm -- chapter 10: {word} on the screen BASIC left. Five lines",
         "; printed by the KERNAL's CHROUT in its own colours, then one bit set, as",
         f"; {basic} would set it. The interrupts stay on.", HEAD]
    L += A(("start", "ldx #0", "the lines, through CHROUT"),
           ("print", "lda lines,x"), ("", "beq printed"), ("", "jsr CHROUT"),
           ("", "inx"), ("", "bne print"),
           ("printed", f"lda {reg}", f"{word}: bit {bit.bit_length() - 1} of "
            + ("$D016" if reg == "CTRL2" else "$D011")),
           ("", f"ora #%{bit:08b}"), ("", f"sta {reg}"))
    L += done10()
    for k, (before, words, after) in enumerate(KERNAL_LINES):
        parts = [p for p in (before, f'"{words}"', after) if p]
        L.append(asm_line("lines" if k == 0 else "", "!pet " + ", ".join(parts)))
    return "\n".join(L) + "\n"


# --- 10.4: menu.asm --------------------------------------------------------------------
# chapter 8's window (box.asm), its four parts now four backgrounds
ECM_COLOURS = (1, 11, 6, 14)    # $D021-$D024: white paper, the shadow, the frame, the bar
ECM_BOXES = [("shadow", 5, 8, 26, 13, 1), ("frame", 4, 7, 26, 13, 2),
             ("inside", 5, 8, 24, 11, 0), ("bar", 9, 8, 24, 1, 3)]
MENU, MENU_ROW, MENU_COL = G8.MENU, G8.MENU_ROW, G8.MENU_COL
BAR_FROM, BAR_TO = 9, 13        # the bar: on "options", then on "credits"
MENU_INK, TITLE_INK = 0, 1
KEY_ROW = 21
KEY = [("$d021", 4), ("$d022", 13), ("$d023", 22), ("$d024", 31)]
KEY_INK = [0, 1, 1, 0]

HILITE = """
; ---- the bar: bits 7-6 of the code choose the background. hilite sets them
; ---- to 11, $D024, in the 24 cells of the window's row X; unhilite to 00
hilite  ldy #8
        jsr at                  ; ($fd/$fe): the row's first cell in the window
        ldy #23
-       lda ($fd),y
        ora #%11000000          ; background 3: $D024
        sta ($fd),y
        dey
        bpl -
        rts

unhilite ldy #8
        jsr at
        ldy #23
-       lda ($fd),y
        and #%00111111          ; background 0: $D021
        sta ($fd),y
        dey
        bpl -
        rts
"""


def menu_asm():
    L = ["; menu.asm -- chapter 10: chapter 8's window in extended background colour.",
         "; ECM: bits 7-6 of every code choose one of four backgrounds, $D021-$D024,",
         "; and the code's other six bits one of 64 glyphs; the ink is Color RAM's.",
         "; The bar moves from the second item to the fourth by rewriting codes",
         "; alone: the monitor stops at move and move_end.", HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    L += A(("", f"lda #{ECM_COLOURS[0]}", "$D021-$D024: the four backgrounds"),
           ("", "sta BACKGROUND"))
    for k, reg in ((1, "BG1"), (2, "BG2"), (3, "BG3")):
        L += A(("", f"lda #{ECM_COLOURS[k]}"), ("", f"sta {reg}"))
    for name, row, col, w, h, bg in ECM_BOXES:
        L += A(("", f"lda #{w}", f"{name}: {w} x {h}, background {bg}"), ("", "sta $02"),
               ("", f"lda #{h}"), ("", "sta $03"), ("", f"lda #${0x20 | bg << 6:02x}"),
               ("", "sta $04"), ("", f"lda #{MENU_INK}"), ("", "sta $05"), ("", f"ldx #{row}"),
               ("", f"ldy #{col}"), ("", "jsr fill"))
    L += say("t_title", ECM_BOXES[1][1], ECM_BOXES[1][2] + 2)
    L += ink_row(ECM_BOXES[1][1], TITLE_INK, ECM_BOXES[1][2] + 2, 6)
    for k, item in enumerate(MENU):
        L += say(f"t_item{k}", MENU_ROW + 2 * k, MENU_COL)
    for k, (s, col) in enumerate(KEY):
        L += say(f"t_key{k}", KEY_ROW, col)
        if KEY_INK[k] != MENU_INK:
            L += ink_row(KEY_ROW, KEY_INK[k], col, len(s))
    L += A(("", "lda CTRL1"), ("", "ora #%01000000", "ECM: extended background colour"),
           ("", "sta CTRL1"))
    L += A(("", f"ldx #{BAR_FROM}", "the bar on the second item"), ("", "jsr hilite"),
           ("move", f"ldx #{BAR_FROM}", "the bar moves: off the second item..."),
           ("", "jsr unhilite"),
           ("", f"ldx #{BAR_TO}", "...and on the fourth"), ("", "jsr hilite"),
           ("move_end", "nop"))
    L += done10()
    L.append(routines(HILITE, FILL, PAGE, ROWS, PRINT))
    # the title sits on the frame, background 2; the key's labels on their own
    L += [asm_line("t_title", "!byte " + ", ".join(f"${c | 0x80:02x}" for c in scr(" menu "))
                   + ", 0", "on the frame: + $80, background 2")]
    for k, item in enumerate(MENU):
        L += text(f"t_item{k}", item)
    for k, (s, col) in enumerate(KEY):
        L += [asm_line(f"t_key{k}", "!byte " + ", ".join(f"${c | k << 6:02x}" for c in scr(s))
                       + ", 0", f"background {k}" if k else "the key: each on its background")]
    return "\n".join(L) + "\n"


def scr(s):
    """screen codes of the ROM's set 1, for the few characters the book prints"""
    out = []
    for ch in s:
        if "a" <= ch <= "z":
            out.append(ord(ch) - 96)
        elif ch == "@":
            out.append(0)
        elif 0x20 <= ord(ch) <= 0x3F:
            out.append(ord(ch))
        else:
            raise ValueError(ch)
    return out


# --- 10.6: the invalid modes -----------------------------------------------------------
INV_MODES = {"inv_text": (CTRL1_TEXT, 0x08, "the standard text mode, for comparison"),
             "inv_den": (CTRL1_TEXT & ~DEN, 0x08, "the screen off: DEN, bit 4 of $D011, at 0"),
             "inv_ecm_mcm": (CTRL1_TEXT | ECM, 0x18, "ECM and MCM: invalid text mode"),
             "inv_ecm_bmm": (CTRL1_TEXT | ECM | BMM, 0x08, "ECM and BMM: invalid bitmap mode"),
             "inv_ecm_bmm_mcm": (CTRL1_TEXT | ECM | BMM, 0x18,
                                 "ECM, BMM and MCM: invalid multicolour bitmap mode")}
INV_LINE = "the chip reads this line in every frame."
INV_ROWS = [(r, 1) for r in range(2, 9)] + [(r, 15) for r in range(10, 17)]
INV_BLOCK = (18, 4, 32, 5)      # row, column, width, height: reversed spaces, colour 1
INV_PAPER, INV_BORDER = 6, 14
SPRITE_BLOCK = 13               # the sprite's 63 bytes at 13 x 64 = $0340
# (X, Y, colour, behind the foreground?)
INV_SPRITES = [(60, 66, 2, False), (150, 130, 7, True), (240, 195, 5, True)]
WORK_Y = 20                     # the measured loop: 20 x 256 turns of DEX/BNE


def disc():
    """a disc 21 pixels across, in 24 x 21: the sprite's 63 bytes"""
    rows = []
    for y in range(21):
        bits = 0
        for x in range(24):
            if (x - 11.5) ** 2 + (y - 10) ** 2 <= 10.5 ** 2:
                bits |= 1 << (23 - x)
        rows += [bits >> 16, (bits >> 8) & 255, bits & 255]
    return rows


def sprites_on(sprites, pointer_base=0x07F8):
    L = A(("", "ldx #62", "the disc, to $0340"),
          ("-", "lda disc,x"), ("", f"sta ${SPRITE_BLOCK * 64:04x},x"), ("", "dex"),
          ("", "bpl -"))
    behind, enable = 0, 0
    for n, (x, y, colour, back) in enumerate(sprites):
        L += A(("", f"lda #{SPRITE_BLOCK}", f"sprite {n}: X {x}, Y {y}, colour {colour}"
                + (", behind" if back else ", in front")),
               ("", f"sta ${pointer_base + n:04x}"),
               ("", f"lda #{x}"), ("", f"sta SP0X+{2 * n}"), ("", f"lda #{y}"),
               ("", f"sta SP0Y+{2 * n}"), ("", f"lda #{colour}"), ("", f"sta SP0COL+{n}"))
        behind |= back << n
        enable |= 1 << n
    L += A(("", f"lda #%{behind:08b}", "behind the foreground: sprites 1 and 2"
            if behind == 6 else "behind the foreground"), ("", "sta SPPRIO"),
           ("", f"lda #%{enable:08b}"), ("", "sta SPENA"))
    return L


def wait_frames(n):
    return A(("", f"ldx #{n}", f"{n} frames: line 250, {n} times"),
             ("--", "lda #250"), ("-", "cmp RASTER"), ("", "bne -"),
             ("-", "cmp RASTER", "and past it"), ("", "beq -"), ("", "dex"), ("", "bne --"))


def inv_asm(name):
    ctrl1, ctrl2, what = INV_MODES[name]
    head = f"; {name}.asm -- chapter 10: {what}."
    if len(head) > 82:
        head = f"; {name}.asm -- chapter 10:\n; {what}."
    L = [head,
         "; One screen, the same in all five programs: text in colour 1, text in",
         "; colour 15, a block of reversed spaces, and three sprites, the first in",
         "; front of the foreground and the other two behind it. After two frames",
         "; the program keeps $D01F, and then runs a loop the monitor times, from",
         "; work to work_end.", HEAD]
    L += quiet()
    L += A(("", "jsr page"),
           ("", f"lda #{INV_PAPER}", "the colours of power-on"), ("", "sta BACKGROUND"),
           ("", f"lda #{INV_BORDER}"), ("", "sta BORDER"))
    L += ink_all(1)
    for k, (row, colour) in enumerate(INV_ROWS):
        L += say("t_line", row, 0)
        if colour != 1:
            L += ink_row(row, colour)
    r, c, w, h = INV_BLOCK
    L += A(("", f"lda #{w}", f"the block: {w} x {h}"), ("", "sta $02"), ("", f"lda #{h}"),
           ("", "sta $03"), ("", "lda #$a0"), ("", "sta $04"), ("", "lda #1"), ("", "sta $05"),
           ("", f"ldx #{r}"), ("", f"ldy #{c}"), ("", "jsr fill"))
    L += sprites_on(INV_SPRITES)
    short = what if len(what) <= 41 else what.split(":")[0]
    L += A(("", f"lda #${ctrl1:02x}", f"$D011: {short}"), ("", "sta CTRL1"),
           ("", f"lda #${ctrl2:02x}"), ("", "sta CTRL2"),
           ("", "lda SBCOLL", "reading $D01F empties it"))
    L += wait_frames(2)
    L += A(("", "lda SBCOLL", "sprites that met the foreground in two frames"),
           ("", "sta hits"))
    L += wait_frames(1)
    L += A(("work", f"ldy #{WORK_Y}", f"the loop: {WORK_Y} x 256 turns"), ("", "ldx #0"),
           ("-", "dex"), ("", "bne -"), ("", "dey"), ("", "bne -"),
           ("work_end", "nop"))
    L += done10()
    L.append(routines(FILL, PAGE, ROWS, PRINT))
    L += text("t_line", INV_LINE)
    L += ["; a disc, 21 pixels across"] + G8.byte_rows("disc", disc(), 12)
    L += [asm_line("hits", "!byte 0", "$D01F, after two frames")]
    return "\n".join(L) + "\n"


# --- hide.asm ------------------------------------------------------------------------------
HIDE_FROM, HIDE_TO = 10, 14     # the rows hidden
HIDE_PAPER, HIDE_BORDER, HIDE_INK = 0, 11, 1
HIDE_SPRITE = (200, 120, 7, False)


def hide_line(row):
    """the last raster line of a row: its glyphs' empty eighth row"""
    return 51 + 8 * row + 7


HIDE_OFF, HIDE_ON = hide_line(HIDE_FROM - 1), hide_line(HIDE_TO)


def hide_rows():
    out = []
    for r in range(25):
        if HIDE_FROM <= r <= HIDE_TO:
            s = f"row {r:02d}: hidden but still fetched"
        else:
            s = f"row {r:02d}: shown"
        out.append(s.ljust(40))
    return out


def hide_asm():
    L = ["; hide.asm -- chapter 10: rows 10-14 hidden in every frame. ECM and BMM",
         f"; go on in line {HIDE_OFF}, the empty last line of row 9, and off in line {HIDE_ON},",
         "; the last of row 14: between them the window is black, but the VIC-II",
         "; fetches as before, and a sprite crosses the band. The monitor stops after",
         "; each of the two stores, at blank and show.", HEAD]
    L += quiet()
    L += A(("", "jsr page"),
           ("", f"lda #{HIDE_PAPER}", "black paper"), ("", "sta BACKGROUND"),
           ("", f"lda #{HIDE_BORDER}", "a dark grey border"), ("", "sta BORDER"))
    L += ink_all(HIDE_INK)
    L += A(("", "lda #<rows", "the 25 rows of text, 1,000 codes"), ("", "sta $fb"),
           ("", "lda #>rows"), ("", "sta $fc"), ("", "lda #<SCREEN"), ("", "sta $fd"),
           ("", "lda #>SCREEN"), ("", "sta $fe"), ("", "ldx #4", "four pages: 1,024 bytes"),
           ("", "ldy #0"), ("-", "lda ($fb),y"), ("", "sta ($fd),y"), ("", "iny"),
           ("", "bne -"), ("", "inc $fc"), ("", "inc $fe"), ("", "dex"), ("", "bne -"))
    L += sprites_on([HIDE_SPRITE])
    L += done10(hang=False)
    L += A(("frame", f"lda #{HIDE_OFF}", f"line {HIDE_OFF}: the end of row {HIDE_FROM - 1}"),
           ("-", "cmp RASTER"), ("", "bne -"),
           ("", f"lda #${CTRL1_TEXT | ECM | BMM:02x}", "ECM and BMM: black from here"),
           ("", "sta CTRL1"),
           ("blank", f"lda #{HIDE_ON}", f"line {HIDE_ON}: the end of row {HIDE_TO}"),
           ("-", "cmp RASTER"), ("", "bne -"),
           ("", f"lda #${CTRL1_TEXT:02x}", "the text mode again"), ("", "sta CTRL1"),
           ("show", "jmp frame"))
    L.append(routines(PAGE, ROWS))
    L += ["rows"] + [asm_line("", f'!scr "{s}"') for s in hide_rows()]
    L += [asm_line("", "!fill 24, $20", "to 1,024: the rest of the fourth page")]
    L += ["; a disc, 21 pixels across"] + G8.byte_rows("disc", disc(), 12)
    return "\n".join(L) + "\n"


PROGRAMS = ["cells", "mcroom", "behind", "menu", "kernal_mcm", "kernal_ecm"] + list(INV_MODES) + ["hide", "broken"]


def sources():
    out = {"cells.asm": cells_asm(), "mcroom.asm": mcroom_asm(), "behind.asm": behind_asm(),
           "menu.asm": menu_asm()}
    for name in KERNAL_MODES:
        out[name + ".asm"] = kernal_asm(name)
    for name in INV_MODES:
        out[name + ".asm"] = inv_asm(name)
    out["hide.asm"] = hide_asm()
    out["broken.asm"] = broken_asm()
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    open(os.path.join(HERE, "mctiles.bin"), "wb").write(GL.to_bytes(MC_GLYPHS))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
