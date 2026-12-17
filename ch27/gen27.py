#!/usr/bin/env python3
"""gen27.py -- the sources of chapter 27, "Scrolling a map: tiles, two
screens, and the Color RAM problem".

    python3 gen27.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The glyphs are chapter 9's
(tiles.txt) and chapter 10's (mctiles.txt), the balloon is chapter 14's
(balloon.txt); tools/glyphs.py and tools/sprites.py turn them into
tiles.bin, mctiles.bin and balloon.bin. It writes:

    world.asm       a map of 64 x 12 tiles moving left, one pixel a frame,
                    with three balloons tied to its towers: two screens, the
                    next one prepared over eight frames and shown with one
                    store to $D018; the Color RAM copied behind the beam, its
                    top half in one frame and its bottom half in the next
    budget.asm      the same, each step of the calendar a bar in the border
    loop.asm        the same with the copies made by loops, not written out
    early.asm       the screens swapped one frame early, before XSCROLL
                    has reached 0 (Where it breaks)
    fixed.asm       the map in multicolour, a colour for each row of the
                    Color RAM, which then never moves

Every program counts its frames in `frames` ($02); chapter 27's photographs
use the count to save the memory and to watch the stores of one frame.
"""

import os
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import glyphs as GL             # noqa: E402

# memory: everything in bank 0, where the VIC-II looks
SCREEN_A, SCREEN_B = 0x0400, 0x3800     # the two screens
SET = 0x3000                            # our character set: codes $40-$57 are the tiles
TILES_AT = SET + 8 * 0x40
BLOCK = 240                             # the balloon: $3C00, after screen B
CODE_END = SET                          # the main code ends below the set
FAR = 0x4000                            # the copies, the map, past what the VIC-II sees


def memptr(screen):
    return (screen // 0x400) << 4 | (SET // 0x800) << 1


MEMPTR_A, MEMPTR_B = memptr(SCREEN_A), memptr(SCREEN_B)
assert (MEMPTR_A, MEMPTR_B) == (0x1C, 0xEC)

# the zero page
FRAMES, SCROLL, FRONT, MAPCOL, CAMLO, CAMHI, HALF, TMP, MSB, COLUMN = range(2, 12)

BORDER_COLOUR, PAPER = 15, 0            # light grey round a black sky
BAR_COPY, BAR_COLUMN, BAR_COLOUR = 11, 12, 0   # budget.asm: dark grey, grey, black

# the screen: rows 0-23 the map, row 24 a row of earth that never moves
ROWS = 24
HALF_ROWS = ROWS // 2
WIDTH = 39                      # bytes a row the copy moves: cells 1-39 to 0-38
FRAME_LINE = 251                # the frame's interrupt, below the window
TOP_LINE = 140                  # the Color RAM's top half: after row 11's bad line (139)

# the map: 64 columns of 12 tiles, two cells by two each
MAP = [
    # 0         1         2         3         4         5         6
    # 0123456789012345678901234567890123456789012345678901234567890123
    "*....*.......*......*.....*........*......*.....*.......*.....*.",   # 0
    "..*.......*.......*....*......*.......*.......*......*.........*",   # 1
    ".....................$...................$......................",   # 2
    "......$.............===.................===.......$.............",   # 3
    ".....===......W..............W..$.W..............===.....F......",   # 4
    "......H.......W..............W====W...............H....WWF......",   # 5
    "......H.......W.......$......W.H..W..........W....H....WWF......",   # 6
    "..W...H.......W......===.....W.H..W....BBBB..W....H....WWF......",   # 7
    "..W...H.......W..BBB.........W.H..W..........W....H....WWF....W.",   # 8
    "..W...H.......W..............W.H..W..........W....H....WWF....W.",   # 9
    "GGGGGGGGGG~~~GGGGGGGGGGGGXXGGGGGGGGGGXXGGGGGGGGGGGGGGGGGG~~~GGGG",   # 10
    "EEEEEEEEEEDDDEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEDDDEEEE",   # 11
]
MAP_COLUMNS, MAP_ROWS = len(MAP[0]), len(MAP)
CELLS = 2 * MAP_COLUMNS                 # 128 columns of cells, 1,024 pixels
assert all(len(r) == MAP_COLUMNS for r in MAP) and MAP_COLUMNS == 64 and MAP_ROWS == 12
assert 2 * MAP_ROWS == ROWS

# the balloons: the world's X of their left edge, above the towers' tops
TOWERS = [14, 29, 34]                           # the three tall towers, rows 4-9
assert all(MAP[3][t] == "." and all(MAP[r][t] == "W" for r in range(4, 10)) for t in TOWERS)
BALLOON_X = [16 * c - 4 for c in TOWERS]        # 24 pixels wide over a tower of 16
BALLOON_Y = 51 + 16 * 4 - 22                    # its last row on the line above the tower
BALLOON_COLOURS = [10, 7, 13]                   # light red, yellow, light green
EDGE = 31                       # the X of the 38-column window's left edge
RIGHT = 344                     # a balloon at this X or more is behind the border
PARK = 0x1F8                    # an X the PAL chip never shows

SP = 0x20


def glyph_file(name):
    return GL.parse_text(open(os.path.join(HERE, name)).read(), name)


def mc_file(name):
    return GL.parse_mc_text(open(os.path.join(HERE, name)).read(), name)


TILES_FIRST, TILES_GLYPHS = glyph_file("tiles.txt")
MC_SHARED, MC_FIRST, MC_GLYPHS = mc_file("mctiles.txt")
assert TILES_FIRST == MC_FIRST == 0x40
CODE = {}
for _code, _label, _rows in TILES_GLYPHS:
    CODE.setdefault(_label.split(":")[0].split(",")[0].strip(), _code)

# tile: (letter, name, [top left, top right, bottom left, bottom right], [colours]): chapter 9's
TILES = [(".", "sky", [SP] * 4, [1] * 4),
         ("*", "stars", [CODE["star"], SP, SP, CODE["twinkle"]], [1, 1, 1, 15]),
         ("W", "wall", [CODE["brick"]] * 4, [2] * 4),
         ("G", "ground", [CODE["grass"]] * 2 + [CODE["earth"]] * 2, [5, 5, 9, 9]),
         ("E", "earth", [CODE["earth"]] * 4, [9] * 4),
         ("~", "water", [CODE["surf"]] * 2 + [CODE["deep water"]] * 2, [14, 14, 6, 6]),
         ("D", "deep", [CODE["deep water"]] * 4, [6] * 4),
         ("F", "fall", [CODE["fall"]] * 4, [3] * 4),
         ("B", "belt", [CODE["belt"]] * 2 + [CODE["rollers"]] * 2, [15, 15, 12, 12]),
         ("X", "fire", [CODE["fire"]] * 2 + [CODE["coals"]] * 2, [7, 7, 2, 2]),
         ("H", "ladder", [CODE["ladder"], CODE["ladder"] + 1] * 2, [8] * 4),
         ("=", "girder", [CODE["girder"]] * 2 + [SP] * 2, [10, 10, 1, 1]),
         ("$", "gem", [CODE["gem"] + k for k in range(4)], [13] * 4)]
TILE = {t[0]: k for k, t in enumerate(TILES)}
assert len(TILES) <= 16
EARTH, EARTH_COLOUR = CODE["earth"], 9          # row 24

# fixed.asm: multicolour, one colour for each row (+ 8: the multicolour bit)
ROW_COLOURS = [7] * 4 + [2] * 16 + [5] + [2] * 4
assert len(ROW_COLOURS) == 25


def cell(c, r):
    """the screen code and the colour of the map's cell: column c (0-127), row r (0-23)"""
    t = TILES[TILE[MAP[r // 2][(c // 2) % MAP_COLUMNS]]]
    k = 2 * (r % 2) + c % 2
    return t[2][k], t[3][k]


# --------------------------------------------------------------------------- the programs

PROGRAMS = {
    "world": dict(what="a map of 64 x 12 tiles moving left, one pixel a frame, with "
                  "three balloons tied to its towers: two screens, and the Color RAM "
                  "copied behind the beam", copies="unrolled", bars=False, swap="on time",
                  colour=True),
    "budget": dict(what="world.asm with a bar in the border for each step of the "
                   "calendar: dark grey a half of the copy, grey the new column, black "
                   "a half of the Color RAM", copies="unrolled", bars=True, swap="on time",
                   colour=True),
    "loop": dict(what="budget.asm with the copies made by loops, a row a loop: fewer "
                 "bytes, more cycles", copies="loop", bars=True, swap="on time",
                 colour=True),
    "early": dict(what="world.asm with the screens swapped one frame early, while "
                  "XSCROLL is still 0 (Where it breaks)", copies="unrolled", bars=False,
                  swap="early", colour=True),
    "fixed": dict(what="the map in multicolour: the fourth colour of each cell comes "
                  "from its row, so the Color RAM is filled once and never moves",
                  copies="unrolled", bars=False, swap="on time", colour=False),
}


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def labelled(lab, lines):
    """the label on the first of the lines"""
    first = lines[0]
    assert first.startswith(" " * 8), first
    ins, _, comment = first[8:].partition(";")
    return [L(lab, ins.strip(), comment.strip())] + lines[1:]


def head(name, what):
    out = textwrap.wrap(f"{name}.asm -- chapter 27: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            L("SCREEN_B", f"= ${SCREEN_B:04x}", "the second screen; the first is SCREEN"),
            L("frames", f"= ${FRAMES:02x}", "one more each frame"),
            L("scroll", f"= ${SCROLL:02x}", "XSCROLL, 7 down to 0"),
            L("front", f"= ${FRONT:02x}", "0: SCREEN is shown, 1: SCREEN_B"),
            L("mapcol", f"= ${MAPCOL:02x}", "the map's next column of cells, 0-127"),
            L("camlo", f"= ${CAMLO:02x}", "the camera: the world's X at the"),
            L("camhi", f"= ${CAMHI:02x}", "window's left edge, 0-1023"),
            L("half", f"= ${HALF:02x}", "0: a tile's left cells, 16: its right"),
            L("tmp", f"= ${TMP:02x}"),
            L("msb", f"= ${MSB:02x}", "the balloons' ninth bits"),
            L("column", f"= ${COLUMN:02x}", "the screen's column being drawn")]
    return out


def row(base, r):
    name = "SCREEN" if base == SCREEN_A else "SCREEN_B" if base == SCREEN_B else "COLRAM"
    return f"{name}+{40 * r}" if r else name


def ctrl2(p):
    return 0xD0 if not p["colour"] else 0xC0      # 38 columns; multicolour for fixed


def bar(p, colour):
    if not p["bars"]:
        return []
    return [L("", f"lda #{colour}" if colour != "border" else "lda #BORDER_COLOUR",
              "the bar starts" if colour != "border" else "the bar ends"),
            L("", "sta BORDER")]


def setup(p):
    out = [L("start", "sei", "no interrupts from the processor's side..."),
           L("", "lda #$7f", "...nor from the CIAs"),
           L("", "sta CIA1ICR"), L("", "sta $dd0d"),
           L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
           L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
           L("", "sta $01"),
           L("", "lda #<nmi", "RESTORE: nothing"),
           L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb"),
           L("", "lda #0"), L("", "sta SPENA", "no sprites yet"),
           L("", "sta frames", "no frames yet"),
           L("", "sta front", "SCREEN in front"),
           L("", "sta camlo", "the camera at the world's left edge"),
           L("", "sta camhi"),
           L("", "sta mapcol", "the map from its column 0"),
           L("", "sta column"),
           L("", "lda #BORDER_COLOUR", "a light grey border..."),
           L("", "sta BORDER"),
           L("", f"lda #{PAPER}", "...round a black sky"),
           L("", "sta BACKGROUND")]
    if not p["colour"]:
        out += [L("", f"lda #{MC_SHARED[1]}", "the two colours every cell shares"),
                L("", "sta BG1"), L("", f"lda #{MC_SHARED[2]}"), L("", "sta BG2")]
    out += [L("draw", "jsr fetch", "the map's next column into the buffers..."),
            L("", "ldx column"),
            L("", "jsr putcol", "...and into column x of SCREEN"),
            L("", "inc column"),
            L("", "lda column"),
            L("", "cmp #40", "40 columns: the map's 0-39"),
            L("", "bne draw"),
            L("", "ldx #39", "row 24: earth, on both screens"),
            L("-", f"lda #${EARTH:02x}"),
            L("", f"sta {row(SCREEN_A, 24)},x"), L("", f"sta {row(SCREEN_B, 24)},x")]
    if p["colour"]:
        out += [L("", f"lda #{EARTH_COLOUR}"), L("", f"sta {row(0xD800, 24)},x")]
    out += [L("", "dex"), L("", "bpl -")]
    if not p["colour"]:
        out += [L("", "ldx #39", "the Color RAM: a colour for each row")]
        for r in range(25):
            out += [L("-" if r == 0 else "", f"lda #{8 + ROW_COLOURS[r]}",
                      "+ 8: multicolour" if r == 0 else ""),
                    L("", f"sta {row(0xD800, r)},x")]
        out += [L("", "dex"), L("", "bmi +"), L("", "jmp -")]
    out += labelled("+" if not p["colour"] else "", [
            L("", f"lda #{BLOCK}", "the balloons' block, for both screens"),
            L("", "ldx #2"),
            L("-", "sta SCREEN+$3f8,x"), L("", "sta SCREEN_B+$3f8,x"),
            L("", "dex"), L("", "bpl -"),
            L("", "ldx #2", "their Y and their colours"),
            L("-", "lda tints,x"), L("", "sta SP0COL,x"),
            L("", "txa"), L("", "asl"), L("", "tay"),
            L("", f"lda #{BALLOON_Y}"), L("", "sta SP0Y,y"),
            L("", "dex"), L("", "bpl -"),
            L("", "lda #7", "XSCROLL 7"), L("", "sta scroll"),
            L("", "jsr xscroll"),
            L("", "jsr sprites", "the balloons' X for the camera"),
            L("", "lda #%00000111", "the three balloons on"), L("", "sta SPENA"),
            L("", f"lda #${MEMPTR_A:02x}", "SCREEN, and our set at $3000"),
            L("", "sta MEMPTR"),
            L("", "lda #$1b", "screen on, 25 rows, YSCROLL 3"),
            L("", "sta CTRL1"),
            L("", "lda #<irq", "the processor jumps through $FFFE"),
            L("", "sta $fffe"), L("", "lda #>irq"), L("", "sta $ffff"),
            L("", f"lda #{FRAME_LINE}", "the frame's line"),
            L("", "sta RASTER"),
            L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens"),
            L("hold", "jmp hold", "the main program: nothing"),
            L("nmi", "rti")])
    return out


def count():
    return [L("", "inc frames", "one frame more"),
            L("dump0", "nop", "the monitor takes the RAM..."),
            L("dump1", "nop", "...saves $0000-$3FFF..."),
            L("dump2", "nop", "...takes the I/O..."),
            L("dump3", "nop", "...and saves $D000-$DBFF")]


def call(p, routine, colour, comment=""):
    return bar(p, colour) + [L("", f"jsr {routine}", comment)] + bar(p, "border")


def handler(p):
    early = p["swap"] == "early"
    out = ["", f"; ---- line {FRAME_LINE}, below the window: once a frame",
           L("irq", "pha"), L("", "txa"), L("", "pha"), L("", "tya"), L("", "pha"),
           L("", "lda #1", "the interrupt answered"), L("", "sta IRR")]
    out += count()
    out += [L("", "inc camlo", "the camera one pixel right"),
            L("", "bne +"), L("", "inc camhi"),
            L("+", "dec scroll", "the map one pixel left"),
            L("", "bpl step", "0-7: a step of the calendar"),
            L("", "lda #7", "past 0: XSCROLL 7...")]
    out += [L("", "sta scroll")]
    out += [L("", "jsr xscroll")]
    if not early:
        out += [L("swap", "jsr flip", "...and the other screen, in one store")]
    else:
        out += [L("swap", "nop", "the other screen is in front already")]
    out += [L("", "jsr sprites")]
    if p["colour"]:
        out += call(p, "colbot", BAR_COLOUR, "the Color RAM's bottom half")
    out += [L("", "jmp out"),
            L("step", "jsr xscroll"),
            L("", "jsr sprites"),
            L("", "lda scroll"),
            L("", "cmp #6"), L("", "beq copy1", "6: the copy's top half"),
            L("", "cmp #5"), L("", "beq copy2", "5: its bottom half"),
            L("", "cmp #4"), L("", "beq new", "4: the new column"),
            L("", "cmp #0"), L("", "beq last", "0: the last frame of this screen"),
            L("", "jmp out", "3, 2, 1: nothing"),
            L("copy1", "lda front", "SCREEN in front?"),
            L("", "bne +")]
    out += call(p, "atob1", BAR_COPY, "rows 0-11 of SCREEN to SCREEN_B")
    out += [L("", "jmp out")]
    out += labelled("+", call(p, "btoa1", BAR_COPY, "rows 0-11 of SCREEN_B to SCREEN"))
    out += [L("", "jmp out"),
            L("copy2", "lda front"), L("", "bne +")]
    out += call(p, "atob2", BAR_COPY, "rows 12-23")
    out += [L("", "jmp out")]
    out += labelled("+", call(p, "btoa2", BAR_COPY, "rows 12-23"))
    out += [L("", "jmp out")]
    out += labelled("new", call(p, "newcol", BAR_COLUMN, "the map's next column, into "
                                "column 39 behind"))
    out += [L("", "jmp out")]
    last = []
    if early:
        last += [L("", "jsr flip", "the other screen now: one frame early")]
    if p["colour"]:
        last += [L("", "lda #<irqtop", f"line {TOP_LINE} of the next frame: the Color RAM's"),
                 L("", "sta $fffe", "top half"),
                 L("", "lda #>irqtop"), L("", "sta $ffff"),
                 L("", f"lda #{TOP_LINE}"), L("", "sta RASTER")]
    if not last:
        last = [L("", "jmp out", "fixed.asm: nothing to do")]
    out += labelled("last", last)
    out += [L("out", "pla"), L("", "tay"), L("", "pla"), L("", "tax"), L("", "pla"),
            L("", "rti")]
    if p["colour"]:
        out += ["", f"; ---- line {TOP_LINE}, in the last frame of a screen: rows 0-11 have been "
                "read", L("irqtop", "pha"), L("", "txa"), L("", "pha"), L("", "tya"),
                L("", "pha"),
                L("", "lda #1", "the interrupt answered"), L("", "sta IRR")]
        out += call(p, "coltop", BAR_COLOUR, "the Color RAM's top half, behind the beam")
        out += [L("", "lda #<irq", f"line {FRAME_LINE} again"),
                L("", "sta $fffe"), L("", "lda #>irq"), L("", "sta $ffff"),
                L("", f"lda #{FRAME_LINE}"), L("", "sta RASTER"),
                L("outtop", "pla"), L("", "tay"), L("", "pla"), L("", "tax"), L("", "pla"),
                L("", "rti")]
    return out


def small_routines(p):
    out = ["", "; ---- XSCROLL for the next frame, in 38 columns",
           L("xscroll", "lda scroll"), L("", f"ora #${ctrl2(p):02x}"),
           L("", "sta CTRL2"), L("", "rts"),
           "", "; ---- the other screen in front: one store to $D018",
           L("flip", "lda front"), L("", "eor #1"), L("", "sta front"), L("", "tax"),
           L("", "lda memptrs,x"), L("", "sta MEMPTR"), L("", "rts"),
           L("memptrs", f"!byte ${MEMPTR_A:02x}, ${MEMPTR_B:02x}",
             "SCREEN or SCREEN_B, our set at $3000")]
    out += ["", "; ---- the balloons: X = world's X - camera + 31, round the world's 1,024",
            "; pixels; from X 344 on, behind the right border or round from the left of",
            "; the window, a balloon waits at X $1F8",
            L("sprites", "lda #0"), L("", "sta msb"),
            L("", "ldx #2", "balloon 2, 1, 0"),
            L("-", "txa"), L("", "asl"), L("", "tay", "Y: its X register, 2x"),
            L("", "lda worldlo,x", "its X in the world, + 31..."),
            L("", "sec"), L("", "sbc camlo", "...- the camera"),
            L("", "sta tmp"),
            L("", "lda worldhi,x"), L("", "sbc camhi"),
            L("", "and #3", "round the world: 0-1023"),
            L("", "beq near", "0-255"),
            L("", "cmp #1"), L("", "bne park", "512 or more"),
            L("", "lda tmp"), L("", f"cmp #{RIGHT - 256}"),
            L("", "bcs park", f"{RIGHT} or more"),
            L("", "lda bits,x", "256-343: the ninth bit"),
            L("", "ora msb"), L("", "sta msb"),
            L("near", "lda tmp"), L("", "sta SP0X,y"),
            L("", "jmp next"),
            L("park", f"lda #${PARK & 0xFF:02x}", f"X ${PARK:03X}: never seen"),
            L("", "sta SP0X,y"),
            L("", "lda bits,x"), L("", "ora msb"), L("", "sta msb"),
            L("next", "dex"), L("", "bpl -"),
            L("", "lda msb"), L("", "sta MSIGX"),
            L("", "rts"),
            L("bits", "!byte 1, 2, 4"),
            L("worldlo", "!byte " + ", ".join(f"<{x + EDGE}" for x in BALLOON_X),
              "the world's X + 31"),
            L("worldhi", "!byte " + ", ".join(f">{x + EDGE}" for x in BALLOON_X)),
            L("tints", "!byte " + ", ".join(str(c) for c in BALLOON_COLOURS),
              "the balloons' colours")]
    return out


def fetch(p):
    """the map's column of cells `mapcol` into codes, and colours, by its tiles"""
    out = ["", "; ---- the map's column of cells `mapcol` (0-127): its 24 codes into",
           "; codes and, by its tiles, " + ("their colours into colours" if p["colour"] else
                                           "nothing else: the colours stay"),
           L("fetch", "lda mapcol"), L("", "lsr", "its tile column: mapcol / 2"),
           L("", "tay"),
           L("", "lda maplo,y", "the column's 12 tiles..."),
           L("", "sta $fb"), L("", "lda maphi,y"), L("", "sta $fc"),
           L("", "lda mapcol"), L("", "and #1", "...their left or right cells"),
           L("", "asl"), L("", "asl"), L("", "asl"), L("", "asl"),
           L("", "sta half", "0 or 16"),
           L("", "ldy #0")]
    for k in range(MAP_ROWS):
        out += [L("", "lda ($fb),y", f"tile row {k}: the tile..." if k == 0 else
                  f"tile row {k}"),
                L("", "ora half"), L("", "tax", "...and its cells' column" if k == 0 else ""),
                L("", "lda tiletop,x", "the top cell's code..." if k == 0 else ""),
                L("", f"sta codes+{2 * k}" if k else "sta codes"),
                L("", "lda tilebot,x", "...the bottom cell's" if k == 0 else ""),
                L("", f"sta codes+{2 * k + 1}")]
        if p["colour"]:
            out += [L("", "lda tilecol,x", "their colours" if k == 0 else ""),
                    L("", f"sta colours+{2 * k}" if k else "sta colours"),
                    L("", "lda tilecol+32,x"), L("", f"sta colours+{2 * k + 1}")]
        if k < MAP_ROWS - 1:
            out += [L("", "iny")]
    out += [L("", "inc mapcol", "the next column"),
            L("", "lda mapcol"), L("", f"and #{CELLS - 1}", "round the map"),
            L("", "sta mapcol"), L("", "rts")]
    out += ["", "; ---- codes and colours into column x of SCREEN and of the Color RAM"]
    put = []
    for r in range(ROWS):
        put += [L("", f"lda codes+{r}" if r else "lda codes"),
                L("", f"sta {row(SCREEN_A, r)},x")]
        if p["colour"]:
            put += [L("", f"lda colours+{r}" if r else "lda colours"),
                    L("", f"sta {row(0xD800, r)},x")]
    out += labelled("putcol", put) + [L("", "rts")]
    out += ["", "; ---- the new column: the map's next one into column 39 of the screen",
            "; behind", L("newcol", "jsr fetch"),
            L("", "lda front"), L("", "bne +"), L("", "jmp tob", "SCREEN in front: into "
                                                 "SCREEN_B"),
            L("+", "jmp toa")]
    for lab, base in (("tob", SCREEN_B), ("toa", SCREEN_A)):
        out += [L(lab, "lda codes")]
        for r in range(ROWS):
            if r:
                out += [L("", f"lda codes+{r}")]
            out += [L("", f"sta {row(base, r)}+39")]
        out += [L(lab + "x", "rts")]
    out += [L("codes", f"!fill {ROWS}, 0", "the new column's codes...")]
    if p["colour"]:
        out += [L("colours", f"!fill {ROWS}, 0", "...and its colours")]
    return out


def copy_rows(p, src, dst, rows, colour=False):
    out = []
    for r in rows:
        if p["copies"] == "unrolled":
            for c in range(WIDTH):
                out += [L("", f"lda {row(src, r)}+{c + 1}", f"row {r}" if c == 0 else ""),
                        L("", f"sta {row(dst, r)}+{c}" if c else f"sta {row(dst, r)}")]
        else:
            out += [L("", "ldx #0", f"row {r}"),
                    L("-", f"lda {row(src, r)}+1,x"), L("", f"sta {row(dst, r)},x"),
                    L("", "inx"), L("", f"cpx #{WIDTH}"), L("", "bne -")]
        if colour:
            out += [L("", f"lda colours+{r}" if r else "lda colours",
                      "and the new column's colour"),
                    L("", f"sta {row(dst, r)}+39")]
    return out


def copies(p):
    top, bottom = range(HALF_ROWS), range(HALF_ROWS, ROWS)
    out = ["", "; ---- the copies, " + ("written out: an LDA and an STA a byte" if
                                       p["copies"] == "unrolled" else "a loop a row"),
           "; at $4000, past the ghost byte and what the VIC-II sees",
           "!if * > $2fff { !error \"the code reaches the character set\" }"]
    out += set_and_screen(p)
    out += [L("", f"* = ${FAR:04x}")]
    for lab, src, dst, rows, what in (("atob1", SCREEN_A, SCREEN_B, top, "rows 0-11"),
                                      ("atob2", SCREEN_A, SCREEN_B, bottom, "rows 12-23"),
                                      ("btoa1", SCREEN_B, SCREEN_A, top, "rows 0-11"),
                                      ("btoa2", SCREEN_B, SCREEN_A, bottom, "rows 12-23")):
        out += ["", f"; ---- {what} of the screen in front, a cell left, into the screen behind"]
        out += labelled(lab, copy_rows(p, src, dst, rows))
        out += [L(lab + "x", "rts")]
    if p["colour"]:
        for lab, rows, what in (("coltop", top, "rows 0-11"), ("colbot", bottom, "rows 12-23")):
            out += ["", f"; ---- {what} of the Color RAM a cell left, and the new column's "
                    "colours"]
            out += labelled(lab, copy_rows(p, 0xD800, 0xD800, rows, colour=True))
            out += [L(lab + "x", "rts")]
    out += map_tables(p)
    return out


def set_and_screen(p):
    """the character set, screen B, the balloon and the ghost byte, all in
    the program: the RAM after power-on is not all zeros"""
    binary = "tiles.bin" if p["colour"] else "mctiles.bin"
    n = len(TILES_GLYPHS) if p["colour"] else len(MC_GLYPHS)
    return ["", "; ---- the character set at $3000: codes $00-$3F empty (a space is $20),",
            f"; $40-${0x40 + n - 1:02x} the tiles, made by tools/glyphs.py; the rest empty",
            L("", f"* = ${SET:04x}"),
            L("", f"!fill ${TILES_AT - SET:03x}, 0"),
            L("", f'!binary "{binary}"', f"{n} glyphs"),
            L("", f"!fill ${SCREEN_B:04x} - *, 0"),
            L("", f"!fill $400, {SP}", "SCREEN_B: spaces, until the first copy"),
            L("", f"* = ${BLOCK * 64:04x}"),
            L("", '!binary "balloon.bin"', f"block {BLOCK}, made by tools/sprites.py"),
            L("", "!fill $3fff - *, 0"),
            L("", "!byte 0", "the ghost byte: idle lines show the sky")]


def map_tables(p):
    out = ["", "; ---- the tiles: for tile t, entry t its left cells, entry 16 + t its right",
           "; ones; " + ", ".join(f"{k} {t[1]}" for k, t in enumerate(TILES[:7])) + ",",
           "; " + ", ".join(f"{k + 7} {t[1]}" for k, t in enumerate(TILES[7:]))]

    def tab(label, k, comment, colours=False):
        idx = 3 if colours else 2
        left = [t[idx][k] for t in TILES] + [0] * (16 - len(TILES))
        right = [t[idx][k + 1] for t in TILES] + [0] * (16 - len(TILES))
        vals = left + right
        fmt = (lambda v: str(v)) if colours else (lambda v: f"${v:02x}")
        out = [f"; {comment}"] if comment else []
        for i in range(0, 32, 8):
            out.append(L(label if i == 0 else "", "!byte " + ", ".join(fmt(v) for v in
                                                                    vals[i:i + 8]),
                         ("left cells" if i == 0 else "right cells" if i == 16 else "")))
        return out
    out += tab("tiletop", 0, "the top cells' codes, tiles 0-15")
    out += tab("tilebot", 2, "the bottom cells' codes")
    if p["colour"]:
        out += tab("tilecol", 0, "the top cells' colours", True)
        out += tab("", 2, "the bottom cells' colours", True)
    out += ["", f"; ---- the map: {MAP_COLUMNS} columns of {MAP_ROWS} tiles, column after column, "
            "from the top"]
    addr = [f"map+{MAP_ROWS * k}" if k else "map" for k in range(MAP_COLUMNS)]
    for i in range(0, MAP_COLUMNS, 5):
        out.append(L("maplo" if i == 0 else "", "!byte " + ", ".join(f"<({a})" for a in
                                                                  addr[i:i + 5])))
    for i in range(0, MAP_COLUMNS, 5):
        out.append(L("maphi" if i == 0 else "", "!byte " + ", ".join(f">({a})" for a in
                                                                  addr[i:i + 5])))
    for c in range(MAP_COLUMNS):
        tiles = [TILE[MAP[r][c]] for r in range(MAP_ROWS)]
        out.append(L("map" if c == 0 else "", "!byte " + ", ".join(str(t) for t in tiles),
                     f"column {c}" if c % 8 == 0 else ""))
    return out


def source(name):
    p = PROGRAMS[name]
    out = head(name, p["what"]) + [""]
    out += setup(p)
    out += handler(p)
    out += small_routines(p)
    out += fetch(p)
    out += copies(p)
    return "\n".join(out) + "\n"


def sources():
    return {f"{n}.asm": source(n) for n in PROGRAMS}


def binaries():
    """tiles.bin and mctiles.bin from the glyphs, balloon.bin from the sprite"""
    open(os.path.join(HERE, "tiles.bin"), "wb").write(GL.to_bytes(TILES_GLYPHS))
    open(os.path.join(HERE, "mctiles.bin"), "wb").write(GL.to_bytes(MC_GLYPHS))
    tool = os.path.join(ROOT, "tools", "sprites.py")
    subprocess.run([sys.executable, tool, "balloon.txt", "-o", "balloon.bin"], cwd=HERE,
                   check=True)


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    binaries()
    for f, text_ in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text_)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
