#!/usr/bin/env python3
"""gen15.py -- the shapes and the sources of chapter 15, "Multicolour,
expansion, and priority".

    python3 gen15.py

No source of this chapter is written by hand. Two shapes are drawn by hand,
in shapes.txt, a fish and a figure, both multicolour; the others are drawn
here, into made.txt: the figure's outline, a solid block, a disc, and a
ringed planet twice, once in four sprites and once in one. tools/sprites.py
turns both files into the bytes the programs take in. The programs:

    mcview.asm   15.1: the fish's 63 bytes as twelve pairs a row, a pair two
                 cells in the colour it stands for, each row's three bytes in
                 hexadecimal, and the sprite beside them, read in pairs and
                 read in bits
    flock.asm    15.1: eight fish, eight colours of their own, two shared
    expand.asm   15.2: the fish four times: as it is, wide, tall, both
    cost.asm     15.2: eight sprites, hires, multicolour, wide, tall, both,
                 and off: for each, a loop counts how many times it runs in a
                 frame
    order.asm    15.3: eight discs on top of one another: sprite 0 in front
    big.asm      15.3: a planet 48 x 42, from four sprites and from one,
                 expanded
    prio_*.asm   15.4: the same stripes in five modes, a sprite behind them,
                 one in front, and a sprite behind them on top of one in
                 front
    layers.asm   15.5: a hires outline over a multicolour figure
    pillar.asm   Where it breaks: the figure behind a pillar of bricks
    broken.asm   the same picture, the bricks drawn with the pair 01

Every picture a program shows is drawn by tools/vicmem.py from the memory
and the registers the monitor saves; meas15.py holds the photographs to it.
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
sys.path.insert(0, os.path.join(ROOT, "ch14"))
import sprites as SP            # noqa: E402
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402
import gen14 as G14             # noqa: E402

A, asm_line, HEAD, quiet, text, say = G8.A, G8.asm_line, G8.HEAD, G8.quiet, G8.text, G8.say
done15 = G11.done11
CLS, DEC3, FRAME = G14.CLS, G14.DEC3, G14.FRAME
xy_table, colours_table, msb, scene = G14.xy_table, G14.colours_table, G14.msb, G14.scene

# --- where the shapes are: bank 0, after the programs -------------------------
SHAPES = 0x3000                 # blocks 192-193: shapes.bin, by hand
FISH, FIGURE = 192, 193
MADE = 0x3080                   # blocks 194-201: made.bin, drawn here
OUTLINE, SOLID, DISC = 194, 195, 196
QUARTERS = 197                  # 197-200: the planet's four quarters
SMALL = 201                     # the planet in one sprite
POINTERS = 0x07F8
GREY = 12                       # the background of most programs

# 15.1: the fish's colours, and the grid
FISH_MC0, FISH_OWN, FISH_MC1 = 0, 7, 1           # $D025 black, yellow, $D026 white
GRID_ROW, GRID_COL = 2, 1       # the grid's first cell: 12 pairs, two cells each
HEX_COL = 26
VIEW_COL = 35
VIEW_X = 24 + 8 * VIEW_COL      # the sprite beside the grid...
VIEW_Y = 50 + 8 * GRID_ROW      # ...its top row on the grid's first line
BITS_Y = VIEW_Y + 40            # the same block as a hires sprite, lower down
PAIR_CODES = [46, 160, 160, 160]  # a full stop for 00, a reversed space for the rest

FLOCK_X = [40 + 72 * (n % 4) for n in range(8)]
FLOCK_Y = [80 if n < 4 else 150 for n in range(8)]
FLOCK_OWN = [7, 2, 3, 6, 13, 9, 15, 1]

# 15.2
EXPAND = [(40, 90, 0, 0, "as drawn"), (112, 90, 1, 0, "$d01d"),
          (200, 90, 0, 1, "$d017"), (264, 90, 1, 1, "both")]
EXPAND_ROW = 17                 # the labels
COST = [("off", 0, 0, 0, 0), ("hires", 0xFF, 0, 0, 0), ("multicolour", 0xFF, 0xFF, 0, 0),
        ("wide", 0xFF, 0, 0xFF, 0), ("tall", 0xFF, 0, 0, 0xFF),
        ("wide and tall", 0xFF, 0, 0xFF, 0xFF)]
COST_X = [24 + 32 * n for n in range(8)]
COST_Y = 100
COUNT_LINE = 240                # a frame is counted from line 241 to line 240

# 15.3
ORDER_X = [80 + 12 * n for n in range(8)]
ORDER_Y = [60 + 10 * n for n in range(8)]
ORDER_COLOURS = [1, 7, 3, 5, 14, 4, 2, 9]
BIG_X, BIG_Y = 64, 90           # the four quarters: (X, Y), (X+24, Y), (X, Y+21), (X+24, Y+21)
SMALL_X, SMALL_Y = 200, 90      # the one sprite, expanded both ways
BIG_COLOUR = 7

# 15.4: the stripes, in five modes
STRIPES = 0b00011011            # pairs 00, 01, 10, 11; bits 0001 1011
STRIPE = 0x1F                   # the stripes' glyph: below $40, for ECM
BAND = (4, 11)                  # rows 4-11: lines 83-146
FONT = 0x2000                   # the text modes' glyphs, the bitmap modes' bitmap
MEMPTR_2000 = 0x18              # the screen at $0400, glyphs or bitmap at $2000
BAND_COLOURS = {"00": 0, "01": 2, "10": 5, "11": 7}   # black, red, green, yellow
ECM_BACKS = [0, 6, 9, 11]       # $D021-$D024: black, blue, brown, dark grey
PRIO_SPRITES = [  # n: (shape, X, Y, colour, wide, behind)
    (DISC, 222, 96, 10, 0, 1),  # 0: a disc behind the stripes...
    (SOLID, 210, 96, 1, 1, 0),  # 1: ...on top of a block in front of them
    (SOLID, 56, 96, 14, 1, 1),  # 2: behind
    (SOLID, 128, 96, 14, 1, 0)]  # 3: in front
MODES = {  # name: ($D011, $D016, what)
    "prio_text": (0x1B, 0xC8, "standard text"),
    "prio_mc": (0x1B, 0xD8, "multicolour text"),
    "prio_ecm": (0x5B, 0xC8, "extended background colour text"),
    "prio_bitmap": (0x3B, 0xC8, "hires bitmap"),
    "prio_mcbitmap": (0x3B, 0xD8, "multicolour bitmap")}

# 15.5 and Where it breaks: the figure
FIG_MC0, FIG_MC1, FIG_OWN = 7, 6, 10            # yellow shirt, blue hair and legs, light red
LAYERS = [(248, 70, "both"), (40, 70, "hires"), (136, 70, "multicolour")]
LAYERS_ROW = 15
PILLAR_COLS = (18, 21)          # the pillar: columns 18-21...
PILLAR_ROWS = (2, 21)           # ...rows 2-21
FLOOR_ROWS = (22, 24)
FIGURE_X, FIGURE_Y = 144, 188   # half of the figure behind the pillar
BRICK, MORTAR, FLOOR_INK = 2, 15, 0              # red, light grey, black


# --- shapes ------------------------------------------------------------------
def body_mask():
    """the figure's pixels, 24 x 21, from shapes.txt"""
    _s, _f, sp = SP.parse_mc_text(open(os.path.join(HERE, "shapes.txt")).read(), "shapes.txt")
    figure = [s for s in sp if s[0] == FIGURE][0]
    return [[c != "." for c in r for _two in (0, 1)] for r in SP.mc_rows_of(figure[2])]


EYES_MOUTH = [(8, 4), (15, 4), (10, 6), (11, 6), (12, 6), (13, 6)]   # (x, y), inside the face


def outline_rows():
    """every pixel outside the figure that touches it, sideways or corner
    to corner, and the eyes and the mouth, inside it"""
    body = body_mask()
    rows = []
    for y in range(SP.H):
        row = ""
        for x in range(SP.W):
            near = any(body[yy][xx] for yy in range(max(0, y - 1), min(SP.H, y + 2))
                       for xx in range(max(0, x - 1), min(SP.W, x + 2)))
            on = (not body[y][x] and near) or (x, y) in EYES_MOUTH
            row += "#" if on else "."
        rows.append(row)
    return rows


def planet(u, v):
    """the planet, in a box 48 wide and 42 high: a ball and a tilted ring,
    which passes in front of the ball below its middle, with a gap of the
    background between the two"""
    dx, dy = u - 24, v - 21
    ball = math.hypot(dx, dy) <= 13.5
    a = math.radians(-20)
    ex, ey = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
    r = math.hypot(ex / 23.5, ey / 8.5)
    ring = 0.80 <= r <= 1.0
    gap = ey > 0 and 0.62 <= r < 0.80
    return ring or (ball and not gap)


def big_rows():
    return [["#" if planet(x + 0.5, y + 0.5) else "." for x in range(48)] for y in range(42)]


def small_rows():
    """the same planet at half the resolution, for one sprite expanded"""
    return ["".join("#" if planet(2 * x + 1, 2 * y + 1) else "." for x in range(SP.W))
            for y in range(SP.H)]


def disc_rows():
    return ["".join("#" if math.hypot(x - 11.5, y - 10) <= 10.4 else "." for x in range(SP.W))
            for y in range(SP.H)]


def made_text():
    out = ["; made.txt -- chapter 15: the shapes gen15.py draws, for blocks 194-201,",
           "; $3080-$327f in bank 0: the figure's outline, a solid block, a disc, the",
           "; planet's four quarters, and the planet in one sprite. Not drawn by hand;",
           "; tools/sprites.py turns it into made.bin.", ""]
    big = big_rows()
    quarters = []
    for qy in (0, 1):
        for qx in (0, 1):
            quarters.append(["".join(big[21 * qy + y][24 * qx:24 * qx + 24]) for y in range(21)])
    shapes = [(OUTLINE, "outline", outline_rows()), (SOLID, "solid", ["#" * 24] * 21),
              (DISC, "disc", disc_rows())]
    shapes += [(QUARTERS + k, f"planet {name}", q)
               for k, (name, q) in enumerate(zip(["top left", "top right", "bottom left",
                                                  "bottom right"], quarters))]
    shapes += [(SMALL, "planet small", small_rows())]
    for block, name, rows in shapes:
        out.append(f"sprite {block} {name}")
        out += rows
        out.append("")
    return "\n".join(out)


def shapes():
    """{block: 63 bytes} of both files"""
    out = {}
    _s, _f, sp = SP.parse_mc_text(open(os.path.join(HERE, "shapes.txt")).read(), "shapes.txt")
    out.update({s[0]: s[2] for s in sp})
    _f, sp = SP.parse_text(open(os.path.join(HERE, "made.txt")).read(), "made.txt")
    out.update({b: d for b, _l, d in sp})
    return out


# --- the sources -------------------------------------------------------------
ZP = """
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; mcview: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
npair   = $0c                   ; mcview: the pairs left in the byte
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; cost: the phase
cnt     = $10                   ; cost: passes of the loop, $10/$11
cp      = $14                   ; mcview: the Color RAM cell, $14/$15
"""

EQU = f"""
SHAPES  = ${SHAPES:04x}                 ; blocks {FISH}-{FIGURE}: the fish, the figure
MADE    = ${MADE:04x}                 ; blocks {OUTLINE}-{SMALL}: outline, solid, disc, planet
POINTERS = SCREEN + $3f8        ; ${POINTERS:04x}: the screen kilobyte's last eight bytes
"""


def head(name, what):
    words = " ".join(w.strip() for w in what)
    L = textwrap.wrap(f"{name}.asm -- chapter 15: {words}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    return L + [HEAD.rstrip("\n"), EQU.strip("\n"), ZP.strip("\n")]


def shape_data():
    return ["", "; ---- the shapes, made by tools/sprites.py from shapes.txt and made.txt",
            "        * = SHAPES", '        !binary "shapes.bin"',
            "        * = MADE", '        !binary "made.bin"']


def sprite_regs(sprites, comment):
    """every register of up to eight sprites, one store each, from a list of
    (block, X, Y, colour); the rest of the registers are left alone"""
    L = A(("", "nop", comment)) if comment else []
    for n, (block, x, y, colour) in enumerate(sprites):
        L += A(("", f"lda #{block}", f"sprite {n}: block {block}"), ("", f"sta POINTERS+{n}"),
               ("", f"lda #{colour}"), ("", f"sta SP0COL+{n}"),
               ("", f"lda #<{x}", f"X {x}"), ("", f"sta SP0X+{2 * n}"),
               ("", f"lda #{y}", f"Y {y}"), ("", f"sta SP0Y+{2 * n}"))
    L += A(("", f"lda #%{msb([s[1] for s in sprites]):08b}", "the ninth bits of X"),
           ("", "sta MSIGX"))
    return L


def bits_of(n):
    return f"%{n:08b}"


def mask(flags):
    return sum(1 << n for n, f in enumerate(flags) if f)


# --- 15.1 --------------------------------------------------------------------
VIEW_TITLE = f"block {FISH} at ${SHAPES:04x}, read in pairs"


def mcview_asm():
    L = head("mcview", [f"the fish's 63 bytes, block {FISH}, read in pairs: twelve pairs a",
                        "row, each pair two cells, a full stop for 00 and for the others a",
                        "reversed space in the colour the pair stands for: $d025, the",
                        "sprite's own, $d026. Each row's three bytes in hexadecimal beside",
                        "it; at the right the sprite, multicolour, and below it the same",
                        "block read as a hires sprite."])
    L += quiet()
    L += scene(GREY, GREY, 0)
    L += say("title", 0, GRID_COL) + say("lpairs", GRID_ROW - 1, VIEW_COL)
    L += say("lbits", GRID_ROW + 4, VIEW_COL)
    L += A(("", f"lda #{FISH_MC0}", "the two shared colours..."), ("", "sta SPMC0"),
           ("", f"lda #{FISH_MC1}"), ("", "sta SPMC1"),
           ("", f"lda #{FISH_OWN}", "...and the fish's own, for both sprites"),
           ("", "sta SP0COL"), ("", "sta SP0COL+1"),
           ("", "lda SPMC0", "the grid's colours, from the registers:"),
           ("", "sta pcol+1", "01: $d025"),
           ("", "lda SP0COL"),
           ("", "sta pcol+2", "10: the sprite's own"),
           ("", "lda SPMC1"),
           ("", "sta pcol+3", "11: $d026"),
           ("", "lda #0"), ("", "sta row"), ("", "sta off"),
           ("vrow", "ldx row", f"the screen row: {GRID_ROW} + the sprite's row"),
           *[("", "inx")] * GRID_ROW,
           ("", f"ldy #{GRID_COL}"),
           ("", "jsr at", "($fd/$fe): the row's first cell..."),
           ("", "lda $fd", "...and the same cell of Color RAM"),
           ("", "sta cp"),
           ("", "lda $fe"),
           ("", "clc"),
           ("", "adc #>(COLRAM-SCREEN)"),
           ("", "sta cp+1"),
           ("", "ldy #0"),
           ("", "lda #3", "three bytes a row"),
           ("", "sta nbyte"),
           ("vbyte", "ldx off"),
           ("", "lda SHAPES,x", "the next byte of the shape..."),
           ("", "sta bits"),
           ("", "lda #4", "...four pairs, bits 7-6 first"),
           ("", "sta npair"),
           ("vpair", "lda #0"),
           ("", "asl bits", "the pair's left bit..."),
           ("", "rol"),
           ("", "asl bits", "...and its right bit"),
           ("", "rol", "A: the pair, 0-3"),
           ("", "tax"),
           ("", "lda pcode,x", "two cells: the code..."),
           ("", "sta ($fd),y"),
           ("", "lda pcol,x", "...and the colour"),
           ("", "sta (cp),y"),
           ("", "iny"),
           ("", "lda pcode,x"),
           ("", "sta ($fd),y"),
           ("", "lda pcol,x"),
           ("", "sta (cp),y"),
           ("", "iny"),
           ("", "dec npair"),
           ("", "bne vpair"),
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
           ("", "bne vrow"))
    L += sprite_regs([(FISH, VIEW_X, VIEW_Y, FISH_OWN), (FISH, VIEW_X, BITS_Y, FISH_OWN)],
                     "the same block twice: sprite 0 in pairs, sprite 1 in bits")
    L += A(("", "lda #%00000001", "sprite 0 multicolour, sprite 1 hires"),
           ("", "sta SPMC"),
           ("", "lda #%00000011"), ("", "sta SPENA"))
    L += done15()
    L += ["", *text("title", VIEW_TITLE), *text("lpairs", "pairs"), *text("lbits", "bits")]
    L += [asm_line("pcode", "!byte " + ", ".join(str(c) for c in PAIR_CODES),
                   "00, 01, 10, 11: the cells' codes..."),
          asm_line("pcol", "!byte 0, 0, 0, 0", "...and colours: 00 black, the rest set above")]
    L += [G8.routines(CLS, G8.ROWS, G8.PRINT).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


FLOCK_TITLE = f"eight fish: $d025 = {FISH_MC0}, $d026 = {FISH_MC1}"


def flock_asm():
    L = head("flock", ["eight multicolour fish: the same shape, eight colours of their",
                       "own in $d027-$d02e, and two colours that all eight share, $d025",
                       "for the outline and $d026 for the eye and the belly."])
    L += quiet()
    L += scene(GREY, GREY, 0)
    L += say("title", 1, 1)
    L += sprite_regs([(FISH, x, y, c) for x, y, c in zip(FLOCK_X, FLOCK_Y, FLOCK_OWN)], "")
    L += A(("multi", "lda #%11111111", "all eight multicolour"),
           ("", "sta SPMC"),
           ("", f"lda #{FISH_MC0}", "01: $d025, the outline, for all eight"),
           ("", "sta SPMC0"),
           ("", f"lda #{FISH_MC1}", "11: $d026, the eye and the belly"),
           ("", "sta SPMC1"),
           ("", "lda #%11111111"),
           ("multi_on", "sta SPENA"))
    L += done15()
    L += ["", *text("title", FLOCK_TITLE)]
    L += [G8.routines(CLS, G8.ROWS, G8.PRINT).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 15.2 --------------------------------------------------------------------
def expand_asm():
    L = head("expand", ["the fish four times: as drawn, wide ($d01d), tall ($d017), and",
                        "both. An expanded sprite keeps its X and Y: it grows to the right",
                        "and down."])
    L += quiet()
    L += scene(GREY, GREY, 0)
    for k, (x, _y, _w, _t, label) in enumerate(EXPAND):
        L += say(f"lab{k}", EXPAND_ROW, (x - 24) // 8)
    L += sprite_regs([(FISH, x, y, FISH_OWN) for x, y, *_r in EXPAND], "")
    wide = mask([e[2] for e in EXPAND])
    tall = mask([e[3] for e in EXPAND])
    L += A(("", "lda #%00001111", "four fish, multicolour"),
           ("", "sta SPMC"),
           ("", f"lda #{FISH_MC0}"), ("", "sta SPMC0"),
           ("", f"lda #{FISH_MC1}"), ("", "sta SPMC1"),
           ("wide", f"lda #{bits_of(wide)}", "sprites 1 and 3: twice as wide"),
           ("", "sta SPEXPX"),
           ("", f"lda #{bits_of(tall)}", "sprites 2 and 3: twice as tall"),
           ("tall", "sta SPEXPY"),
           ("", "lda #%00001111"), ("", "sta SPENA"))
    L += done15()
    L += [""]
    for k, e in enumerate(EXPAND):
        L += text(f"lab{k}", e[4])
    L += [G8.routines(CLS, G8.ROWS, G8.PRINT).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


def cost_asm():
    n = len(COST)
    L = head("cost", ["eight solid sprites at Y 100, in six ways: off, hires,",
                      "multicolour, wide, tall, wide and tall. For each, after two frames,",
                      "a loop of 17 cycles counts how many times it runs between line",
                      f"{COUNT_LINE + 1} and line {COUNT_LINE} of the next frame "
                      "(chapter 14): what the sprites take, the count loses."])
    L += quiet()
    L += G14.setup("places", "colours", f"lda #{SOLID}", msb(COST_X), 0x00,
                   "eight solid sprites, still off")
    L += A(("", "ldx #0", "phase 0"),
           ("phase", "stx ph"),
           ("", "lda mcs,x", "multicolour..."),
           ("", "sta SPMC"),
           ("", "lda wides,x", "...wide..."),
           ("", "sta SPEXPX"),
           ("", "lda talls,x", "...tall..."),
           ("", "sta SPEXPY"),
           ("", "lda enable,x", "...on, or off"),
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
    L += done15()
    L += ["", "; ---- count: passes of a 17-cycle loop from the start of line "
          f"{COUNT_LINE + 1} to the",
          f"; ---- start of line {COUNT_LINE} of the next frame, in cnt/cnt+1 (chapter 14)",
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
    L += [""]
    for label, idx, what in (("enable", 1, "$d015"), ("mcs", 2, "$d01c"),
                             ("wides", 3, "$d01d"), ("talls", 4, "$d017")):
        L += [asm_line(label, "!byte " + ", ".join(f"${c[idx]:02x}" for c in COST),
                       f"{what}, phase by phase")]
    L += [asm_line("counts", f"!fill {2 * n}, 0", "the counts, two bytes each")]
    L += xy_table("places", COST_X, [COST_Y] * 8) + colours_table("colours", [1] * 8)
    L += [G8.routines(FRAME).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 15.3 --------------------------------------------------------------------
def digit_cell(n):
    """the row and column of disc n's number: beside the disc's top right,
    where the next disc, lower down, does not reach"""
    return (ORDER_Y[n] + 1 - 51) // 8, (ORDER_X[n] + 22 - 24) // 8 + 1


def order_asm():
    L = head("order", ["eight discs, each on top of the next: sprite 0 at the top left",
                       "and in front, sprite 7 at the bottom right and behind. The chip's",
                       "order is fixed: the lower number in front. Each disc's number is",
                       "printed at its top right."])
    L += quiet()
    L += scene(0, GREY, 1)
    for n in range(8):
        r, c = digit_cell(n)
        L += A(("", f"lda #${0x30 + n:02x}", f"{n}, at row {r}, column {c}"),
               ("", f"sta SCREEN+{40 * r + c}"))
    L += sprite_regs([(DISC, x, y, c) for x, y, c in zip(ORDER_X, ORDER_Y, ORDER_COLOURS)], "")
    L += A(("", "lda #%11111111"), ("", "sta SPENA"))
    L += done15()
    L += [G8.routines(CLS).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


BIG_LABELS = [("four sprites", 3, (BIG_X - 24) // 8), ("one, expanded", 3, (SMALL_X - 24) // 8)]


def big_asm():
    L = head("big", ["a planet 48 pixels wide and 42 high, twice: from four sprites side by",
                     "side, quarters of one drawing, and from one sprite, drawn at half the",
                     "resolution and expanded both ways."])
    L += quiet()
    L += scene(0, GREY, 1)
    for k, (_t, r, c) in enumerate(BIG_LABELS):
        L += say(f"lab{k}", r, c)
    quarters = [(QUARTERS + 2 * qy + qx, BIG_X + 24 * qx, BIG_Y + 21 * qy, BIG_COLOUR)
                for qy in (0, 1) for qx in (0, 1)]
    L += sprite_regs(quarters + [(SMALL, SMALL_X, SMALL_Y, BIG_COLOUR)],
                     "sprites 0-3: the four quarters; sprite 4: the planet in one")
    L += A(("", "lda #%00010000", "sprite 4: wide..."), ("", "sta SPEXPX"),
           ("", "lda #%00010000", "...and tall"), ("", "sta SPEXPY"),
           ("", "lda #%00011111"), ("", "sta SPENA"))
    L += done15()
    L += [""]
    for k, (t, _r, _c) in enumerate(BIG_LABELS):
        L += text(f"lab{k}", t)
    L += [G8.routines(CLS, G8.ROWS, G8.PRINT).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 15.4 --------------------------------------------------------------------
def band_cells():
    return [40 * r + c for r in range(BAND[0], BAND[1] + 1) for c in range(40)]


def prio_asm(name):
    ctrl1, ctrl2, what = MODES[name]
    bitmap = bool(ctrl1 & 0x20)
    ecm = bool(ctrl1 & 0x40)
    mc = bool(ctrl2 & 0x10)
    c = BAND_COLOURS
    L = head(name, [f"{what}: the same stripes in every program of 15.4, rows",
                    f"{BAND[0]}-{BAND[1]} of the screen, each byte {STRIPES:08b}. Four "
                    "sprites over them:",
                    "a block behind them, a block in front of them, and a disc behind",
                    "them laid on a block in front of them."])
    L += quiet()
    L += A(("", "lda #0", "black, everywhere"), ("", "sta BORDER"), ("", "sta BACKGROUND"))
    L += A(("", "ldx #0", f"${FONT:04x}-${FONT + 0xfff:04x}: zeros"),
           ("", "txa"),
           ("clr", f"sta ${FONT >> 8:02x}00,x"))
    L += A(*[("", f"sta ${(FONT >> 8) + p:02x}00,x") for p in range(1, 16)])
    L += A(("", "inx"), ("", "bne clr"))
    if bitmap:
        first = FONT + 320 * BAND[0]
        count = 320 * (BAND[1] - BAND[0] + 1)
        L += A(("", f"lda #<${first:04x}", f"the bitmap's rows {BAND[0]}-{BAND[1]}: "
                f"{count} bytes of stripes"),
               ("", "sta $fd"), ("", f"lda #>${first:04x}"), ("", "sta $fe"),
               ("", f"ldx #{count // 256}"), ("", "ldy #0"),
               ("", f"lda #{bits_of(STRIPES)}"),
               ("bfill", "sta ($fd),y"), ("", "iny"), ("", "bne bfill"),
               ("", "inc $fe"), ("", "dex"), ("", "bne bfill"))
        rest = count % 256
        if rest:
            L += A(("", f"ldy #{rest - 1}"), ("brest", "sta ($fd),y"), ("", "dey"),
                   ("", "cpy #$ff"), ("", "bne brest"))
    else:
        L += A(("", "ldx #7", f"glyph ${STRIPE:02x}: the stripes"),
               ("", f"lda #{bits_of(STRIPES)}"),
               ("glyph", f"sta ${FONT + 8 * STRIPE:04x},x"), ("", "dex"), ("", "bpl glyph"))
    # the screen and Color RAM: what each cell holds, out of the band and in it
    if bitmap and mc:
        out_scr, out_col = 0x00, 0
        in_scr, in_col = (c["01"] << 4) | c["10"], c["11"]
    elif bitmap:
        out_scr, out_col = 0x00, 0
        in_scr, in_col = (c["11"] << 4) | c["00"], 0
    else:
        out_scr, out_col = 0x20, 0
        in_scr, in_col = STRIPE, (8 + c["11"]) if mc else c["11"]
    L += A(("", "ldx #0", "every cell: the screen..."),
           ("cells", f"lda #${out_scr:02x}"),
           ("", "sta SCREEN,x"), ("", "sta SCREEN+$100,x"),
           ("", "sta SCREEN+$200,x"), ("", "sta SCREEN+$2e8,x"),
           ("", f"lda #{out_col}", "...and Color RAM"),
           ("", "sta COLRAM,x"), ("", "sta COLRAM+$100,x"),
           ("", "sta COLRAM+$200,x"), ("", "sta COLRAM+$2e8,x"),
           ("", "inx"), ("", "bne cells"))
    rows = range(BAND[0], BAND[1] + 1)
    L += A(("", "ldx #39", f"the band, rows {BAND[0]}-{BAND[1]}: column X of each row"),
           ("band", f"lda #${in_scr:02x}" if not ecm else "lda ecmcode,x"))
    L += A(*[("", f"sta SCREEN+{40 * r},x") for r in rows])
    L += A(("", f"lda #{in_col}"))
    L += A(*[("", f"sta COLRAM+{40 * r},x") for r in rows])
    L += A(("", "dex"),
           ("", "bpl band"))
    if ecm:
        for k, b in enumerate(ECM_BACKS):
            L += A(("", f"lda #{b}", f"background {k}, codes ${0x40 * k:02x}-${0x40 * k + 0x3f:02x}"),
                   ("", f"sta BACKGROUND+{k}"))
    elif mc and not bitmap:
        L += A(("", f"lda #{c['01']}", "01: $d022"), ("", "sta BG1"),
               ("", f"lda #{c['10']}", "10: $d023"), ("", "sta BG2"))
    L += sprite_regs([(s[0], s[1], s[2], s[3]) for s in PRIO_SPRITES], "")
    L += A(("", f"lda #{bits_of(mask([s[4] for s in PRIO_SPRITES]))}", "wide"),
           ("", "sta SPEXPX"),
           ("prio", f"lda #{bits_of(mask([s[5] for s in PRIO_SPRITES]))}",
            "sprites 0 and 2 behind the picture"),
           ("", "sta SPPRIO"),
           ("", f"lda #${MEMPTR_2000:02x}", f"the screen at $0400, the rest at ${FONT:04x}"),
           ("", "sta MEMPTR"),
           ("", f"lda #${ctrl2:02x}"), ("", "sta CTRL2"),
           ("", f"lda #${ctrl1:02x}", what), ("", "sta CTRL1"),
           ("", f"lda #{bits_of(mask([1] * len(PRIO_SPRITES)))}"), ("", "sta SPENA"))
    L += done15()
    if ecm:
        codes = [STRIPE + 0x40 * (col % 4) for col in range(40)]
        L += ["", "; ---- the band's codes, column by column: the four backgrounds in turn"]
        for i in range(0, 40, 10):
            L += [asm_line("ecmcode" if i == 0 else "",
                           "!byte " + ", ".join(f"${x:02x}" for x in codes[i:i + 10]))]
    L += shape_data()
    return "\n".join(L) + "\n"


# --- 15.5 and Where it breaks ---------------------------------------------------
def figure_regs(x, y, n_outline, n_body, behind):
    return [(n_outline, OUTLINE, x, y, 0), (n_body, FIGURE, x, y, FIG_OWN)], behind


LAYERS_TITLE = "two sprites, one figure"


def layers_asm():
    L = head("layers", ["the figure three times, every sprite expanded both ways: its",
                        "hires outline alone, its multicolour body alone, and the two laid",
                        "one on the other at the same X and Y, the outline in front: it is",
                        "sprite 0, the body sprite 1."])
    L += quiet()
    L += scene(GREY, GREY, 0)
    L += say("title", 1, 1)
    for k, (x, _y, _l) in enumerate(LAYERS):
        L += say(f"lab{k}", LAYERS_ROW, (x - 24) // 8)
    both, hires, body = LAYERS
    regs = [(OUTLINE, both[0], both[1], 0), (FIGURE, both[0], both[1], FIG_OWN),
            (OUTLINE, hires[0], hires[1], 0), (FIGURE, body[0], body[1], FIG_OWN)]
    L += sprite_regs(regs, "0: outline, 1: body, the same place; 2: outline; 3: body")
    L += A(("", "lda #%00001010", "the bodies, 1 and 3, multicolour"), ("", "sta SPMC"),
           ("", f"lda #{FIG_MC0}", "01: the shirt"), ("", "sta SPMC0"),
           ("", f"lda #{FIG_MC1}", "11: the hair, the trousers"), ("", "sta SPMC1"),
           ("", "lda #%00001111", "all four expanded"), ("", "sta SPEXPX"), ("", "sta SPEXPY"),
           ("", "sta SPENA"))
    L += done15()
    L += ["", *text("title", LAYERS_TITLE)]
    for k, (_x, _y, label) in enumerate(LAYERS):
        L += text(f"lab{k}", label)
    L += [G8.routines(CLS, G8.ROWS, G8.PRINT).rstrip("\n")]
    L += shape_data()
    return "\n".join(L) + "\n"


# the room's glyphs, in pairs: # 11 the cell's own colour, b 10 $D023, a 01 $D022
BRICK_RIGHT = ["###b", "###b", "###b", "bbbb", "#b##", "#b##", "#b##", "bbbb"]
FLOOR = ["bbbb", "#b#b", "b#b#", "#b#b", "b#b#", "#b#b", "b#b#", "#b#b"]
GLYPH_BRICK, GLYPH_FLOOR = 0x40, 0x41
PAIRS = {".": 0, "a": 1, "b": 2, "#": 3}


def brick(broken):
    """the brick glyph: its bricks in the cell's own colour, 11, or, broken,
    in $D022, 01, which the chip counts as background"""
    return [r.replace("#", "a") for r in BRICK_RIGHT] if broken else list(BRICK_RIGHT)


def glyph_bytes(rows):
    return [sum(PAIRS[ch] << (6 - 2 * i) for i, ch in enumerate(r)) for r in rows]


def room_asm(name, broken):
    what = (["the figure behind a pillar of bricks: the bricks are drawn with",
             "the pair 11, the cell's own colour, the mortar with 10, $d023;",
             "the chip counts both as foreground, and the pillar hides the",
             "figure."] if not broken else
            ["pillar.asm with the bricks drawn with the pair 01 and $d022 set",
             "to the bricks' red: the same picture, but the chip counts 01 as",
             "background, and the figure walks into the wall."])
    L = head(name, what)
    L += quiet()
    L += A(("", f"lda #{GREY}"), ("", "sta BORDER"), ("", "sta BACKGROUND"))
    L += A(("", "ldx #0", f"${FONT:04x}-${FONT + 0x7ff:04x}: zeros, glyph $20 a space"),
           ("", "txa"),
           ("clr", f"sta ${FONT >> 8:02x}00,x"))
    L += A(*[("", f"sta ${(FONT >> 8) + p:02x}00,x") for p in range(1, 8)])
    L += A(("", "inx"), ("", "bne clr"),
           ("", "ldx #15", "the brick and the floor"),
           ("gl", "lda glyphs,x"),
           ("", f"sta ${FONT + 8 * GLYPH_BRICK:04x},x"),
           ("", "dex"),
           ("", "bpl gl"))
    L += A(("", "ldx #0", "every cell a space..."),
           ("cells", "lda #$20"),
           ("", "sta SCREEN,x"), ("", "sta SCREEN+$100,x"),
           ("", "sta SCREEN+$200,x"), ("", "sta SCREEN+$2e8,x"),
           ("", "inx"), ("", "bne cells"))
    for r in range(PILLAR_ROWS[0], PILLAR_ROWS[1] + 1):
        L += A(("", f"ldx #{PILLAR_COLS[1] - PILLAR_COLS[0]}", f"row {r}: the pillar")
               if r == PILLAR_ROWS[0] else ("", f"ldx #{PILLAR_COLS[1] - PILLAR_COLS[0]}"),
               (f"p{r}", f"lda #${GLYPH_BRICK:02x}"),
               ("", f"sta SCREEN+{40 * r + PILLAR_COLS[0]},x"),
               ("", f"lda #{8 + BRICK}", "multicolour, own colour red"),
               ("", f"sta COLRAM+{40 * r + PILLAR_COLS[0]},x"),
               ("", "dex"), ("", f"bpl p{r}"))
    first = 40 * FLOOR_ROWS[0]
    L += A(("", "ldx #119", "the floor: rows 22-24"),
           ("fl", f"lda #${GLYPH_FLOOR:02x}"),
           ("", f"sta SCREEN+{first},x"),
           ("", f"lda #{8 + FLOOR_INK}", "multicolour, own colour black"),
           ("", f"sta COLRAM+{first},x"),
           ("", "dex"), ("", "bpl fl"))
    L += A(("", f"lda #{BRICK if broken else 0}",
            "01: $d022, the bricks' red" if broken else "01: $d022, used by no glyph"),
           ("", "sta BG1"),
           ("", f"lda #{MORTAR}", "10: $d023, the mortar"), ("", "sta BG2"))
    L += sprite_regs([(OUTLINE, FIGURE_X, FIGURE_Y, 0), (FIGURE, FIGURE_X, FIGURE_Y, FIG_OWN)],
                     "the figure: outline in front of body, both behind the picture")
    L += A(("", "lda #%00000010"), ("", "sta SPMC"),
           ("", f"lda #{FIG_MC0}"), ("", "sta SPMC0"),
           ("", f"lda #{FIG_MC1}"), ("", "sta SPMC1"),
           ("", "lda #%00000011"), ("", "sta SPEXPX"), ("", "sta SPEXPY"),
           ("", "sta SPPRIO", "both behind"),
           ("", "sta SPENA"),
           ("", f"lda #${MEMPTR_2000:02x}", f"the screen at $0400, the glyphs at ${FONT:04x}"),
           ("", "sta MEMPTR"),
           ("", "lda #$d8", "multicolour text"), ("", "sta CTRL2"))
    L += done15()
    rows = brick(broken)
    L += ["", "; ---- the glyphs, a row a byte, in pairs: . 00, a 01, b 10, # 11"]
    for i, (r, b) in enumerate(zip(rows, glyph_bytes(rows))):
        L += [asm_line("glyphs" if i == 0 else "", f"!byte %{b:08b}", f"{r}: brick")]
    for r, b in zip(FLOOR, glyph_bytes(FLOOR)):
        L += [asm_line("", f"!byte %{b:08b}", f"{r}: floor")]
    L += shape_data()
    return "\n".join(L) + "\n"


def pillar_asm():
    return room_asm("pillar", broken=False)


def broken_asm():
    return room_asm("broken", broken=True)


PROGRAMS = ["mcview", "flock", "expand", "cost", "order", "big", *MODES, "layers", "pillar",
            "broken"]


def sources():
    out = {}
    for name in PROGRAMS:
        out[name + ".asm"] = prio_asm(name) if name in MODES else globals()[name + "_asm"]()
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    with open(os.path.join(HERE, "made.txt"), "w") as f:
        f.write(made_text())
    tool = os.path.join(ROOT, "tools", "sprites.py")
    for src, out in (("shapes.txt", "shapes.bin"), ("made.txt", "made.bin")):
        subprocess.run([sys.executable, tool, src, "-o", out], cwd=HERE, check=True)
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
