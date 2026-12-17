#!/usr/bin/env python3
"""gen28.py -- the sources of chapter 28, "Eight directions, a fixed panel,
and parallax".

    python3 gen28.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The glyphs are chapter 10's
multicolour tiles (mctiles.txt), chapter 9's digits (digits.txt) and two
letters of the panel (panel.txt); tools/glyphs.py turns them into
mctiles.bin, digits.bin and panel.bin. It writes:

    vertical.asm    a mine of 32 x 32 tiles, the camera going down one pixel
                    a frame: two screens, YSCROLL, a new row at the bottom;
                    an interrupt in line 198 paints the border white, and
                    lands late when line 198 is a bad line
    eight.asm       the camera round an octagon, the eight directions in
                    turn; 19 rows of map and, below, a panel that does not
                    move: a band of 8 lines in an invalid mode, and the
                    panel's YSCROLL set where no bad line can come too soon
    jumpy.asm       eight.asm with the panel cut done the obvious way, its
                    YSCROLL in line 199: the panel jumps (Where it breaks)
    parallax.asm    three bands moving at three speeds, each with its own
                    XSCROLL set by a raster split and its own copy
    charpar.asm     pillars moving a pixel a frame over a wall that moves
                    half as fast: the wall's glyph rotated a bit every other
                    frame
    stars.asm       three layers of stars: two of characters, whose glyphs
                    move the star, and one of sprites

Every program counts its frames in `frames` ($02); chapter 28's photographs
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
SET = 0x3000                            # our character set
MAP_AT = 0x4000                         # the map, a byte a cell, past what the VIC-II sees


def memptr(screen, charset=SET):
    return (screen // 0x400) << 4 | (charset // 0x800) << 1


MEMPTR_A, MEMPTR_B = memptr(SCREEN_A), memptr(SCREEN_B)
assert (MEMPTR_A, MEMPTR_B) == (0x1C, 0xEC)

BORDER_COLOUR, PAPER = 15, 0            # light grey round black
SP = 0x20
CYC = 63

# --------------------------------------------------------------------------- the glyphs


def glyph_file(name):
    return GL.parse_text(open(os.path.join(HERE, name)).read(), name)


def mc_file(name):
    return GL.parse_mc_text(open(os.path.join(HERE, name)).read(), name)


MC_SHARED, MC_FIRST, MC_GLYPHS = mc_file("mctiles.txt")
DIGITS_FIRST, DIGITS = glyph_file("digits.txt")
PANEL_FIRST, PANEL_GLYPHS = glyph_file("panel.txt")
assert MC_FIRST == 0x40 and DIGITS_FIRST == 0x30 and PANEL_FIRST == 0x18
CODE = {}
for _g in MC_GLYPHS:
    CODE.setdefault(_g[1].split(":")[0].split(",")[0].strip(), _g[0])
PLAY_COLOUR = 7                 # yellow: the fourth colour of every cell of the map

# --------------------------------------------------------------------------- the map

# a mine of 32 x 32 tiles, two cells by two each: 64 x 64 cells, a byte a cell
MAP = [
    # 0         1         2         3
    # 01234567890123456789012345678901
    "*......*.........*......*.......",   # 0
    "...*.......*.........*.......*..",   # 1
    "......*........*...........*....",   # 2
    "*..........*.........*........*.",   # 3
    "...WW.........$.......WW........",   # 4
    "...WW.$......===......WW....$...",   # 5
    "GGGGGGGGGHGGGGGGGGGGGGGGGGHGGGGG",   # 6
    "EEEEEEEEEHEEEEEEEEEEEEEEEEHEEEEE",   # 7
    "EE.......H...$....EE......H...EE",   # 8
    "EE..$....H..===...EE..$...H...EE",   # 9
    "EE=======H=====.H.EE======H==.EE",   # 10
    "EE....H........H..EE....H.....EE",   # 11
    "EE....H....$...H..EE....H..$..EE",   # 12
    "EE====H===BBBBBH==EE====H=====EE",   # 13
    "EEEEE.H.EEEEEE.H.EEEEEE.H.EEEEEE",   # 14
    "EE....H........H........H....$EE",   # 15
    "EE.$..H...$....H...$....H.....EE",   # 16
    "EE=====H========H=====H======.EE",   # 17
    "EE.....H........H.....H.......EE",   # 18
    "EE..$..H..XXXX..H..$..H..$....EE",   # 19
    "EE=====H==EEEE==H=====H=====H=EE",   # 20
    "EEEEEEEHEEEEEEEEHEEEEEHEEEEEHEEE",   # 21
    "EE.....H........H.....H.....H.EE",   # 22
    "EE..$..H...$....H..$..H.$...H.EE",   # 23
    "EE===H==========H=BBBBBB====H=EE",   # 24
    "EE...H..........H...........H.EE",   # 25
    "EE...H..$...F...H....$..F...H.EE",   # 26
    "EE...H......F...H.......F...H.EE",   # 27
    "EE~~~~~~~~~~F~~~~~~~~~~~F~~~~~EE",   # 28
    "EEDDDDDDDDDDDDDDDDDDDDDDDDDDDDEE",   # 29
    "EEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEE",   # 30
    "EEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEE",   # 31
]
MAP_TILES = len(MAP)
MAP_CELLS = 2 * MAP_TILES                       # 64 x 64 cells
assert all(len(r) == MAP_TILES for r in MAP) and MAP_TILES == 32

# tile: (letter, name, [top left, top right, bottom left, bottom right]): chapter 9's
TILES = [(".", "empty", [SP] * 4),
         ("*", "stars", [CODE["star"], SP, SP, CODE["twinkle"]]),
         ("W", "wall", [CODE["brick"]] * 4),
         ("G", "ground", [CODE["grass"]] * 2 + [CODE["earth"]] * 2),
         ("E", "earth", [CODE["earth"]] * 4),
         ("~", "water", [CODE["surf"]] * 2 + [CODE["deep water"]] * 2),
         ("D", "deep", [CODE["deep water"]] * 4),
         ("F", "fall", [CODE["fall"]] * 4),
         ("B", "belt", [CODE["belt"]] * 2 + [CODE["rollers"]] * 2),
         ("X", "fire", [CODE["fire"]] * 2 + [CODE["coals"]] * 2),
         ("H", "ladder", [CODE["ladder"], CODE["ladder"] + 1] * 2),
         ("=", "girder", [CODE["girder"]] * 2 + [SP] * 2),
         ("$", "gem", [CODE["gem"] + k for k in range(4)])]
TILE = {t[0]: t for t in TILES}


def cell(c, r):
    """the screen code of the map's cell: column c, row r (0-63)"""
    t = TILE[MAP[r // 2][c // 2]]
    return t[2][2 * (r % 2) + c % 2]


def map_bytes():
    return bytes(cell(c, r) for r in range(MAP_CELLS) for c in range(MAP_CELLS))


# --------------------------------------------------------------------------- the screen

# eight.asm and jumpy.asm: rows 0-18 the map, rows 19-24 the panel; 24 rows (RSEL 0),
# the window lines 55-246
WIN_TOP, WIN_BOTTOM = 55, 246
FRAME_LINE = 251                # the frame's interrupt, below the window
CUT_LINE = 197                  # the panel's interrupt: line 198 is a bad line when YSCROLL is 6
PANEL_ROWS = 19                 # rows of map above the panel
BAND = (199, 206)               # eight.asm: the band of black lines, an invalid mode
PANEL_LINE = 207                # eight.asm: the panel's first bad line, YSCROLL 7
NAIVE_LINE = 200                # jumpy.asm: the panel's first bad line, YSCROLL 0
MARK_LINE = 198                 # vertical.asm: the border goes white here
MARK_COLOUR = 1

PLAY_CTRL1 = 0x10               # screen on, 24 rows; + YSCROLL
INVALID = 0x70                  # ECM and BMM together: an invalid mode, every pixel black
PLAY_CTRL2 = 0xD0               # multicolour, 38 columns; + XSCROLL
HIRES_CTRL2 = 0xC0              # charpar.asm: hires, 38 columns; + XSCROLL
PANEL_CTRL2 = 0xD7              # the panel: multicolour, 38 columns, XSCROLL 7: columns 0-37

# the eight directions: (dx, dy), 16 frames each, round an octagon
DIRECTIONS = [("right", 1, 0), ("down and right", 1, 1), ("down", 0, 1),
              ("down and left", -1, 1), ("left", -1, 0), ("up and left", -1, -1),
              ("up", 0, -1), ("up and right", 1, -1)]
LEG = 16
LOOP = LEG * len(DIRECTIONS)
assert LOOP == 128

PANEL_TEXT = {20: (6, "x"), 22: (6, "y")}       # row: (column, letter); the number after it
PANEL_DECOR = [(19, CODE["girder"]), (24, CODE["girder"])]
PANEL_COLOURS = {19: 2, 20: 1, 21: 1, 22: 1, 23: 1, 24: 2}  # hires cells: colours 0-7
ZERO = 0x30

# --------------------------------------------------------------------------- the programs

WALL_GLYPH = 0x70               # charpar.asm: the far wall, turned in the frame's interrupt
WALL_ROWS = 20                  # charpar.asm: rows 0-19 the wall and the pillars, 20-24 ground
PILLARS = [3, 13, 21, 33, 40, 51, 58]           # the left halves' columns, in the map
CHARPAR_COLOURS = [15] * WALL_ROWS + [5] + [9] * 4      # hires: a colour for each row

PROGRAMS = {
    "vertical": dict(what="a mine of 32 x 32 tiles, the camera going down one pixel a "
                     "frame: two screens, YSCROLL and a new row at the bottom; an "
                     "interrupt in line 198 paints the border white",
                     kind="engine", rows=25, cut="mark", path="down", map="mine",
                     mode="mc", start=(12, 0)),
    "eight": dict(what="the camera round an octagon, the eight directions in turn, over "
                  "19 rows of map; below them a panel that does not move: a band of "
                  "black lines in an invalid mode, and the panel's YSCROLL set where no "
                  "bad line can come too soon", kind="engine", rows=PANEL_ROWS,
                  cut="band", path="octagon", map="mine", mode="mc", start=(10, 16)),
    "jumpy": dict(what="eight.asm with the panel cut the obvious way, its YSCROLL set "
                  "in line 199: the panel jumps (Where it breaks)", kind="engine",
                  rows=PANEL_ROWS, cut="naive", path="octagon", map="mine", mode="mc",
                  start=(10, 16)),
    "parallax": dict(what="three bands moving left at three speeds, a pixel every four "
                     "frames, every two and every frame: each band its own XSCROLL, set "
                     "by a raster split, and its own copy", kind="bands"),
    "charpar": dict(what="pillars moving left a pixel a frame in front of a wall that "
                    "moves half as fast: the wall is one glyph, turned a pixel to the "
                    "right every other frame", kind="engine", rows=25, cut=None,
                    path="right", map="wallmap", mode="hires", start=(0, 0)),
    "stars": dict(what="three layers of stars moving left: two of characters, a pixel "
                  "every other frame and a pixel a frame, whose glyphs move the star, "
                  "and one of sprites, three pixels a frame", kind="stars"),
}
ENGINES = [n for n, q in PROGRAMS.items() if q["kind"] == "engine"]

# zero page
ZP = dict(frames=0x02, front=0x03, xs=0x04, ys=0x05, mx=0x06, my=0x07, step=0x08,
          mdx=0x09, mdy=0x0A, cdx=0x0B, cdy=0x0C, x0=0x0D, y0=0x0E, x1=0x0F,
          band=0x10, nmx=0x11, nmy=0x12, tmp=0x13, num=0x14, numhi=0x15,
          ptr=0xFB, dst=0xFD)
ZP_NOTES = dict(frames="one more each frame", front="0: SCREEN is shown, 1: SCREEN_B",
                xs="XSCROLL", ys="YSCROLL", mx="the map's column and row at the",
                my="screen's cell 0, 0", step="the frame's place on the octagon, 0-127",
                mdx="this frame's move: -1, 0 or 1", mdy="",
                cdx="a coarse step: the cells move", cdy="by -1, 0 or 1",
                x0="the copy: first column written,", y0="first column read,",
                x1="column after the last", band="eight.asm: $70 + YSCROLL",
                nmx="the map's column and row after", nmy="the coarse step",
                tmp="", num="a number to print", numhi="", ptr="pointers",
                dst="")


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


def head(name, what, zp):
    out = textwrap.wrap(f"{name}.asm -- chapter 28: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            L("SCREEN_B", f"= ${SCREEN_B:04x}", "the second screen; the first is SCREEN"),
            L("MAP", f"= ${MAP_AT:04x}", "the map: 64 x 64 cells, a byte a cell")]
    for k in zp:
        out += [L(k, f"= ${ZP[k]:02x}", ZP_NOTES.get(k, ""))]
    return out


def row(base, r):
    name = {SCREEN_A: "SCREEN", SCREEN_B: "SCREEN_B", 0xD800: "COLRAM"}[base]
    return f"{name}+{40 * r}" if r else name


def count():
    return [L("", "inc frames", "one frame more"),
            L("dump0", "nop", "the monitor takes the RAM..."),
            L("dump1", "nop", "...saves $0000-$3FFF..."),
            L("dump2", "nop", "...takes the I/O..."),
            L("dump3", "nop", "...and saves $D000-$DBFF")]


def stop_cias():
    return [L("start", "sei", "no interrupts from the processor's side..."),
            L("", "lda #$7f", "...nor from the CIAs"),
            L("", "sta CIA1ICR"), L("", "sta $dd0d"),
            L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
            L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
            L("", "sta $01"),
            L("", "lda #<nmi", "RESTORE: nothing"),
            L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb")]


def arm(label, line, comment=""):
    return [L("", f"lda #<{label}", comment), L("", "sta $fffe"),
            L("", f"lda #>{label}"), L("", "sta $ffff"),
            L("", f"lda #{line}"), L("", "sta RASTER")]


def push():
    return [L("", "pha"), L("", "txa"), L("", "pha"), L("", "tya"), L("", "pha"),
            L("", "lda #1", "the interrupt answered"), L("", "sta IRR")]


def pull():
    return [L("", "pla"), L("", "tay"), L("", "pla"), L("", "tax"), L("", "pla"),
            L("", "rti")]


# --------------------------------------------------------------------------- the engine

def path(name):
    """(dx, dy) of the move made in the interrupt of frame count n (1-255):
    index n & 127"""
    return [(dx, dy) for dx, dy in moves(name) for _k in range(LEG)]


def moves(name):
    """the eight (dx, dy) of the program's tables dxs and dys, 16 frames each"""
    return {"octagon": [(dx, dy) for _w, dx, dy in DIRECTIONS], "down": [(0, 1)] * 8,
            "right": [(1, 0)] * 8}[PROGRAMS[name]["path"]]


def simulate(name, frames=None):
    """the engine in Python: after the interrupt of count n, (xs, ys, mx, my,
    coarse dx, coarse dy). The checks: at most one coarse step a frame on
    each axis, and the camera inside the map"""
    mx, my = PROGRAMS[name]["start"]
    xs = ys = 7
    out = {0: (xs, ys, mx, my, 0, 0)}
    frames = frames or (190 if PROGRAMS[name]["path"] == "right" else 256)
    p = path(name)
    for n in range(1, frames):
        dx, dy = p[n % LOOP]
        cdx = cdy = 0
        if dx:
            xs -= dx
            if xs < 0:
                xs, mx, cdx = 7, mx + 1, 1
            elif xs > 7:
                xs, mx, cdx = 0, mx - 1, -1
        if dy:
            ys -= dy
            if ys < 0:
                ys, my, cdy = 7, my + 1, 1
            elif ys > 7:
                ys, my, cdy = 0, my - 1, -1
        rows = PROGRAMS[name]["rows"]
        assert 0 <= mx and mx + 40 <= MAP_CELLS and 0 <= my and my + rows <= MAP_CELLS, name
        out[n] = (xs, ys, mx, my, cdx, cdy)
    return out


def camera(xs, ys, mx, my):
    """the world's pixel at the window's top left corner (X 31, line 55)"""
    return 8 * mx + 7 - xs, 8 * my + 7 - ys


def engine_setup(name, p):
    rows = p["rows"]
    mx, my = p["start"]
    out = stop_cias()
    out += [L("", "lda #0"), L("", "sta SPENA", "no sprites"),
            L("", "sta frames", "no frames yet"),
            L("", "sta front", "SCREEN in front"),
            L("", "sta step"),
            L("", "lda #7", "XSCROLL 7, YSCROLL 7"), L("", "sta xs"), L("", "sta ys"),
            L("", f"lda #{mx}", "the map's cell at the screen's top left"),
            L("", "sta mx"), L("", f"lda #{my}"), L("", "sta my"),
            L("", "lda #BORDER_COLOUR", "a light grey border..."),
            L("", "sta BORDER"),
            L("", f"lda #{PAPER}", "...round black"), L("", "sta BACKGROUND"),
            ]
    if p["mode"] == "mc":
        out += [L("", f"lda #{MC_SHARED[1]}", "the two colours every cell shares"),
                L("", "sta BG1"), L("", f"lda #{MC_SHARED[2]}"), L("", "sta BG2"),
                L("", "ldx #0", "the Color RAM: the map's rows all one colour"),
                L("", f"lda #{8 + PLAY_COLOUR}", "+ 8: multicolour"),
                L("-", "sta COLRAM,x"), L("", "sta COLRAM+$100,x"),
                L("", "sta COLRAM+$200,x"), L("", "sta COLRAM+$2e8,x"),
                L("", "inx"), L("", "bne -")]
    else:
        out += [L("", "ldx #39", "the Color RAM: a colour for each row")]
        for r in range(25):
            out += [L("-" if r == 0 else "", f"lda #{CHARPAR_COLOURS[r]}"),
                    L("", f"sta {row(0xD800, r)},x")]
        out += [L("", "dex"), L("", "bmi +"), L("", "jmp -", "too far for a branch"),
                L("+")]
    if p["cut"] in ("band", "naive"):
        out += [L("", "ldx #39", f"rows {rows}-24: the panel, hires, on both screens"),
                L("-", f"lda #{SP}")]
        for r in range(rows, 25):
            out += [L("", f"sta {row(SCREEN_A, r)},x"), L("", f"sta {row(SCREEN_B, r)},x")]
        out += [L("", "dex"), L("", "bpl -"), L("", "ldx #39")]
        for r in range(rows, 25):
            out += [L("-" if r == rows else "", f"lda #{PANEL_COLOURS[r]}"),
                    L("", f"sta {row(0xD800, r)},x")]
        for r, code in PANEL_DECOR:
            out += [L("", f"lda #${code:02x}"), L("", f"sta {row(SCREEN_A, r)},x"),
                    L("", f"sta {row(SCREEN_B, r)},x")]
        out += [L("", "dex"), L("", "bpl -")]
        for r, (c, letter) in PANEL_TEXT.items():
            code = 0x18 if letter == "x" else 0x19
            out += [L("", f"lda #${code:02x}", f"the letter {letter.upper()}"),
                    L("", f"sta {row(SCREEN_A, r)}+{c}"), L("", f"sta {row(SCREEN_B, r)}+{c}")]
    out += [L("", "lda mx", f"the map's rows 0-{rows - 1} into SCREEN"),
            L("", "sta nmx"), L("", "lda my"), L("", "sta nmy"),
            L("", "lda #0"), L("", "sta num"),
            L("-", "ldx num"),
            L("", "lda #<SCREEN"), L("", "sta dst"), L("", "lda #>SCREEN"),
            L("", "sta dst+1"),
            L("", "jsr putrow"),
            L("", "inc num"), L("", "lda num"), L("", f"cmp #{rows}"), L("", "bne -")]
    if p["cut"] in ("band", "naive"):
        out += [L("", "jsr panel", "the camera's X and Y in the panel")]
    out += [L("", "jsr regs", "the registers for the first frame"),
            L("", f"lda #${MEMPTR_A:02x}", "SCREEN, and our set at $3000"),
            L("", "sta MEMPTR")]
    out += arm("irq", FRAME_LINE, "the frame's interrupt")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens"),
            L("hold", "jmp hold", "the main program: nothing"),
            L("nmi", "rti")]
    return out


def engine_handler(name, p):
    panel = p["cut"] in ("band", "naive")
    out = ["", f"; ---- line {FRAME_LINE}, below the window: once a frame"]
    out += labelled("irq", push())
    if p["cut"] == "mark":
        out += [L("", "lda #BORDER_COLOUR", "the border grey again"), L("", "sta BORDER")]
    out += count()
    out += [L("", "inc step", {"octagon": "the octagon: this frame's move"}.get(
                p["path"], "this frame's move")),
            L("", "lda step"), L("", f"and #{LOOP - 1}"), L("", "sta step"),
            L("", "lsr", "16 frames a direction"), L("", "lsr"), L("", "lsr"), L("", "lsr"),
            L("", "tax"),
            L("", "lda dxs,x"), L("", "sta mdx"), L("", "lda dys,x"), L("", "sta mdy"),
            L("", "jsr move", "XSCROLL, YSCROLL and the map's corner"),
            L("", "lda cdx"), L("", "ora cdy"),
            L("", "beq +", "no coarse step"),
            L("swap", "jsr flip", "a coarse step: the screen behind is ready"),
            L("+", "jsr regs", "the registers for the next frame")]
    if p["map"] == "wallmap":
        out += wall_turn()
    if panel:
        out += [L("", "jsr panel", "the camera's X and Y in the panel")]
    out += [L("", "jsr ahead", "the next frame's move: a step? the copy now")]
    if p["cut"]:
        line = MARK_LINE if p["cut"] == "mark" else CUT_LINE
        out += arm("cut", line, f"line {line}: " + ("the panel" if panel else "the border"))
    out += labelled("out", pull())
    out += cut_handler(name, p)
    return out


def wall_turn():
    """charpar.asm: every other frame the wall's glyph a pixel to the right, the
    pixel that falls off its right edge back in on the left"""
    out = [L("", "lda frames", "every other frame..."), L("", "and #1"),
           L("", "bne turned"), L("turn", f"lda WALL", "...the wall's eight bytes")]
    for k in range(8):
        if k:
            out += [L("", f"lda WALL+{k}")]
        out += [L("", "lsr", "a pixel right" if k == 0 else ""),
                L("", "bcc +"), L("", "ora #$80", "the last pixel back in first" if k == 0
                                  else ""),
                L("+", f"sta WALL+{k}" if k else "sta WALL")]
    out += [L("turned", "nop")]
    return out


def cut_handler(name, p):
    if not p["cut"]:
        return []
    if p["cut"] == "mark":
        return (["", f"; ---- line {MARK_LINE}: the border white, in the right border if line "
                 f"{MARK_LINE} is", "; not a bad line"]
                + labelled("cut", [L("", "pha"), L("", "txa"), L("", "pha"),
                                   L("", "lda #1", "the interrupt answered"),
                                   L("", "sta IRR"),
                                   L("", f"ldx #{MARK_WAIT}", "wait..."),
                                   L("-", "dex"), L("", "bne -"),
                                   L("", "nop"),
                                   L("", f"lda #{MARK_COLOUR}"),
                                   L("mark", "sta BORDER", "...then white")])
                + arm("irq", FRAME_LINE, "the frame's interrupt again")
                + [L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti")])
    if p["cut"] == "band":
        out = ["", f"; ---- line {CUT_LINE}: the panel. Each store waits for its line in "
               "RASTER, so that", "; it lands early in the line whatever the bad lines did "
               "before"]
        out += labelled("cut", [L("", "pha"), L("", "txa"), L("", "pha"),
                                L("", "lda #1", "the interrupt answered"), L("", "sta IRR")])
        out += [L("", "ldx band", "the invalid mode, YSCROLL unchanged"),
                L("", f"lda #{BAND[0]}"),
                L("-", "cmp RASTER"), L("", "bne -"),
                L("black", "stx CTRL1", f"line {BAND[0]}: black from its left edge"),
                L("", f"lda #${INVALID | 6:02x}", "YSCROLL 6: no bad line before line "
                  f"{BAND[0] + 7}"),
                L("ys6", "sta CTRL1", "after line 199's bad line, if YSCROLL was 7"),
                L("", f"lda #${PANEL_CTRL2:02x}", "the panel's XSCROLL, unseen"),
                L("", "sta CTRL2"),
                L("", f"ldx #${INVALID | 7:02x}", "YSCROLL 7, still black"),
                L("", f"lda #{BAND[0] + 1}"),
                L("-", "cmp RASTER"), L("", "bne -"),
                L("ys7", "stx CTRL1", f"line {BAND[0] + 1}: the next bad line is "
                  f"{PANEL_LINE}"),
                L("", f"ldx #${PLAY_CTRL1 | 7:02x}", "a valid mode again"),
                L("", f"lda #{PANEL_LINE}"),
                L("-", "cmp RASTER"), L("", "bne -"),
                L("show", "stx CTRL1", f"line {PANEL_LINE}, before its bad line takes "
                  "the bus")]
    else:
        out = ["", f"; ---- line {CUT_LINE}: the panel, the obvious way: its YSCROLL in line "
               f"{NAIVE_LINE - 1}"]
        out += labelled("cut", [L("", "pha"), L("", "txa"), L("", "pha"),
                                L("", "lda #1", "the interrupt answered"), L("", "sta IRR")])
        out += [L("", f"lda #{NAIVE_LINE - 1}"),
                L("-", "cmp RASTER"), L("", "bne -"),
                L("", "nop", "past cycle 14: line 199's bad line,"),
                L("", "nop", "if there is one, has begun"),
                L("", "nop"), L("", "nop"), L("", "nop"),
                L("", f"ldx #${PLAY_CTRL1:02x}", "YSCROLL 0: the panel's first bad line "
                  f"is {NAIVE_LINE}"),
                L("ys0", "stx CTRL1"),
                L("", f"ldx #${PANEL_CTRL2:02x}", "the panel's XSCROLL"),
                L("", f"lda #{NAIVE_LINE}"),
                L("-", "cmp RASTER"), L("", "bne -"),
                L("show", "stx CTRL2", f"line {NAIVE_LINE}, before the bad line takes the "
                  "bus")]
    out += arm("irq", FRAME_LINE, "the frame's interrupt again")
    out += [L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti")]
    return out


MARK_WAIT = 5           # vertical.asm: dex/bne, 5 cycles each, to reach the right border


def engine_routines(name, p):
    rows = p["rows"]
    out = ["", "; ---- this frame's move, mdx and mdy: XSCROLL and YSCROLL, and when one",
           "; passes 0 or 7 the coarse step, cdx and cdy, and the map's corner",
           L("move", "lda #0"), L("", "sta cdx"), L("", "sta cdy"),
           L("", "lda mdx"), L("", "beq vert", "no move across"),
           L("", "bmi left"),
           L("", "dec xs", "right: the map one pixel left"),
           L("", "bpl vert"),
           L("", "lda #7"), L("", "sta xs"), L("", "inc mx"), L("", "inc cdx", "cells left"),
           L("", "jmp vert"),
           L("left", "inc xs", "left: the map one pixel right"),
           L("", "lda xs"), L("", "cmp #8"), L("", "bne vert"),
           L("", "lda #0"), L("", "sta xs"), L("", "dec mx"), L("", "dec cdx", "cells right"),
           L("vert", "lda mdy"), L("", "beq moved", "no move up or down"),
           L("", "bmi up"),
           L("", "dec ys", "down: the map one pixel up"),
           L("", "bpl moved"),
           L("", "lda #7"), L("", "sta ys"), L("", "inc my"), L("", "inc cdy", "cells up"),
           L("", "rts"),
           L("up", "inc ys", "up: the map one pixel down"),
           L("", "lda ys"), L("", "cmp #8"), L("", "bne moved"),
           L("", "lda #0"), L("", "sta ys"), L("", "dec my"), L("", "dec cdy", "cells down"),
           L("moved", "rts"),
           "", "; ---- the next frame's XSCROLL and YSCROLL"]
    ctrl2 = PLAY_CTRL2 if p['mode'] == 'mc' else HIRES_CTRL2
    regs = [L("regs", "lda xs"), L("", f"ora #${ctrl2:02x}",
                                    "multicolour, 38 columns" if p["mode"] == "mc"
                                    else "hires, 38 columns"),
            L("", "sta CTRL2"),
            L("", "lda ys"), L("", f"ora #${PLAY_CTRL1:02x}", "screen on, 24 rows"),
            L("", "sta CTRL1")]
    if p["cut"] == "band":
        regs += [L("", f"ora #${INVALID:02x}", "and for the cut, the invalid mode"),
                 L("", "sta band")]
    out += regs + [L("", "rts")]
    out += ["", "; ---- the other screen in front: one store to $D018",
            L("flip", "lda front"), L("", "eor #1"), L("", "sta front"), L("", "tax"),
            L("", "lda memptrs,x"), L("", "sta MEMPTR"), L("", "rts"),
            L("memptrs", f"!byte ${MEMPTR_A:02x}, ${MEMPTR_B:02x}",
              "SCREEN or SCREEN_B, our set at $3000")]
    out += ahead(name, p)
    if p["cut"] in ("band", "naive"):
        out += panel_print()
    out += putrow_putcol(p)
    out += copies(p)
    mv = moves(name)
    out += [L("dxs", "!byte " + ", ".join(str(dx & 0xFF) for dx, _dy in mv),
              {"octagon": "the moves: right, down and right...", "down": "down only",
               "right": "right only"}[p["path"]]),
            L("dys", "!byte " + ", ".join(str(dy & 0xFF) for _dx, dy in mv))]
    return out


def ahead(name, p):
    rows = p["rows"]
    out = ["", "; ---- the next frame's move: if it makes a coarse step, the screen behind",
           "; gets the screen in front moved by cdx and cdy, the new column and the new",
           "; row, now; the next frame's interrupt shows it",
           L("ahead", "lda step"), L("", "clc"), L("", "adc #1"), L("", f"and #{LOOP - 1}"),
           L("", "lsr"), L("", "lsr"), L("", "lsr"), L("", "lsr"), L("", "tax"),
           L("", "lda #0"), L("", "sta cdx"), L("", "sta cdy"),
           L("", "lda dxs,x"), L("", "beq +", "no move across: no step"),
           L("", "bmi ++"),
           L("", "lda xs", "right: a step if XSCROLL is 0"), L("", "bne +"),
           L("", "lda #1"), L("", "sta cdx"), L("", "jmp +"),
           L("++", "lda xs", "left: a step if XSCROLL is 7"), L("", "cmp #7"), L("", "bne +"),
           L("", "lda #$ff"), L("", "sta cdx"),
           L("+", "lda dys,x"), L("", "beq +", "no move up or down: no step"),
           L("", "bmi ++"),
           L("", "lda ys", "down: a step if YSCROLL is 0"), L("", "bne +"),
           L("", "lda #1"), L("", "sta cdy"), L("", "jmp +"),
           L("++", "lda ys", "up: a step if YSCROLL is 7"), L("", "cmp #7"), L("", "bne +"),
           L("", "lda #$ff"), L("", "sta cdy"),
           L("+", "lda cdx"), L("", "ora cdy"), L("", "bne +"),
           L("", "rts", "no coarse step next frame"),
           L("+", "lda mx", "the map's corner after the step"),
           L("", "clc"), L("", "adc cdx"), L("", "sta nmx"),
           L("", "lda my"), L("", "clc"), L("", "adc cdy"), L("", "sta nmy"),
           L("", "ldx #0", "the columns: cdx 0, 0-39 from 0-39"),
           L("", "ldy #0"), L("", "lda #40"), L("", "sta x1"),
           L("", "lda cdx"), L("", "beq ++"), L("", "bmi +"),
           L("", "iny", "cdx 1: 0-38 from 1-39"), L("", "dec x1"), L("", "jmp ++"),
           L("+", "inx", "cdx -1: 1-39 from 0-38"),
           L("++", "stx x0"), L("", "sty y0"),
           L("", "lda cdy", "the rows: a routine for each cdy and screen"),
           L("", "clc"), L("", "adc #1"), L("", "asl"), L("", "ora front"), L("", "asl"),
           L("", "tax"),
           L("", "lda copytab,x"), L("", "sta jump+1"),
           L("", "lda copytab+1,x"), L("", "sta jump+2"),
           L("jump", "jsr $ffff", "the copy, between the two screens"),
           L("copied", "lda front", "the screen behind, for the new column and row"),
           L("", "eor #1"), L("", "tax"),
           L("", "lda cdx"), L("", "beq therow", "no new column"),
           L("", "lda #39", "cdx 1: column 39"), L("", "ldy cdx"), L("", "bpl +"),
           L("", "lda #0", "cdx -1: column 0"),
           L("+", "jsr putcol"),
           L("therow", "lda cdy"), L("", "beq done", "no new row"),
           L("", "ldy #0", "cdy -1: row 0"), L("", "lda cdy"), L("", "bmi +"),
           L("", f"ldy #{rows - 1}", f"cdy 1: row {rows - 1}"),
           L("+", "lda front"), L("", "eor #1"), L("", "tax"),
           L("", "tya"), L("", "jsr putrowx", "the corner too, the same byte again"),
           L("done", "rts"),
           L("copytab", "!word ab_m, ba_m, ab_0, ba_0, ab_p, ba_p",
             "cdy -1, 0, 1; each screen")]
    return out


def panel_print():
    out = ["", "; ---- the camera's X (8 mx + 7 - XSCROLL) and Y (8 my + 7 - YSCROLL),",
           "; in decimal, in the panel of both screens"]
    for k, (r, (c, letter)) in enumerate(PANEL_TEXT.items()):
        a, s = ("mx", "xs") if letter == "x" else ("my", "ys")
        off = 40 * r + c + 2
        out += [L("panel" if k == 0 else "", "lda #0"), L("", "sta numhi"),
                L("", f"lda {a}", f"the camera's {letter.upper()}"),
                L("", "asl"), L("", "rol numhi"), L("", "asl"), L("", "rol numhi"),
                L("", "asl"), L("", "rol numhi"),
                L("", "ora #7"), L("", "sec"), L("", f"sbc {s}"), L("", "sta num"),
                L("", "jsr decimal"),
                L("", "ldx #2", "three digits"),
                L("-", "lda digits,x"), L("", f"sta SCREEN+{off},x"),
                L("", f"sta SCREEN_B+{off},x"), L("", "dex"), L("", "bpl -")]
    out += [L("", "rts"),
            "", "; ---- num, numhi (0-999) in three digits",
            L("decimal", "ldx #0", "the hundreds, then the tens")]
    out += [L("--", "ldy #0"),
            L("-", "lda num"), L("", "sec"), L("", "sbc tens,x"), L("", "sta tmp"),
            L("", "lda numhi"), L("", "sbc #0"), L("", "bcc +", "below: this digit done"),
            L("", "sta numhi"), L("", "lda tmp"), L("", "sta num"),
            L("", "iny"), L("", "jmp -"),
            L("+", "tya"), L("", f"ora #${ZERO:02x}", "a digit's screen code"),
            L("", "sta digits,x"), L("", "inx"), L("", "cpx #2"), L("", "bne --"),
            L("", "lda num", "the units"), L("", f"ora #${ZERO:02x}"),
            L("", "sta digits+2"), L("", "rts"),
            L("tens", "!byte 100, 10"),
            L("digits", "!fill 3, 0")]
    return out


def putrow_putcol(p):
    rows = p["rows"]
    return ["", "; ---- the map's row nmy + a, from its column nmx, into row a of SCREEN",
            "; (x = 0) or SCREEN_B (x = 1); putrow takes the row in x and SCREEN at dst",
            L("putrowx", "pha"),
            L("", "lda screens,x"), L("", "sta dst+1"),
            L("", "lda #0"), L("", "sta dst"),
            L("", "pla"), L("", "tax"),
            L("putrow", "txa"), L("", "clc"), L("", "adc nmy", "the map's row..."),
            L("", "lsr", "...times 64: its address"), L("", "ror tmp"),
            L("", "lsr"), L("", "ror tmp"),
            L("", "ora #>MAP"), L("", "sta ptr+1"),
            L("", "lda tmp"), L("", "and #$c0"), L("", "clc"), L("", "adc nmx"),
            L("", "sta ptr"),
            L("", "lda dst", "the screen's row x"), L("", "clc"),
            L("", "adc row40lo,x"), L("", "sta dst"),
            L("", "lda dst+1"), L("", "adc row40hi,x"), L("", "sta dst+1"),
            L("", "ldy #39", "40 cells"),
            L("-", "lda (ptr),y"), L("", "sta (dst),y"), L("", "dey"), L("", "bpl -"),
            L("", "rts"),
            "", "; ---- the map's column nmx + a, from its row nmy, into column a of the",
            f"; screen x: {rows} cells, 64 bytes apart in the map, 40 on the screen",
            L("putcol", "sta tmp"),
            L("", "lda screens,x"), L("", "sta dst+1"),
            L("", "lda tmp"), L("", "sta dst"),
            L("", "lda nmy"), L("", "lsr"), L("", "ror ptr"), L("", "lsr"), L("", "ror ptr"),
            L("", "ora #>MAP"), L("", "sta ptr+1"),
            L("", "lda ptr"), L("", "and #$c0"), L("", "clc"), L("", "adc nmx"),
            L("", "clc"), L("", "adc tmp"), L("", "sta ptr"),
            L("", f"ldx #{rows}"),
            L("-", "ldy #0"), L("", "lda (ptr),y"), L("", "sta (dst),y"),
            L("", "lda ptr"), L("", "clc"), L("", "adc #64"), L("", "sta ptr"),
            L("", "bcc +"), L("", "inc ptr+1"),
            L("+", "lda dst"), L("", "clc"), L("", "adc #40"), L("", "sta dst"),
            L("", "bcc +"), L("", "inc dst+1"),
            L("+", "dex"), L("", "bne -"),
            L("", "rts"),
            L("screens", "!byte >SCREEN, >SCREEN_B"),
            L("row40lo", "!byte " + ", ".join(f"<{40 * r}" for r in range(9))),
            L("", "!byte " + ", ".join(f"<{40 * r}" for r in range(9, 17))),
            L("", "!byte " + ", ".join(f"<{40 * r}" for r in range(17, 25))),
            L("row40hi", "!byte " + ", ".join(f">{40 * r}" for r in range(9))),
            L("", "!byte " + ", ".join(f">{40 * r}" for r in range(9, 17))),
            L("", "!byte " + ", ".join(f">{40 * r}" for r in range(17, 25)))]


def copies(p):
    rows = p["rows"]
    out = ["", "; ---- the copies: the screen in front into the screen behind, moved by",
           "; cdx and cdy. A routine for each cdy: x the column written, y the column",
           "; read, y = x + cdx; the rows written out, the columns a loop"]
    for dy, tag in ((-1, "m"), (0, "0"), (1, "p")):
        dst_rows = range(1, rows) if dy == -1 else range(rows - 1) if dy == 1 else range(rows)
        for lab, src, dst in ((f"ab_{tag}", SCREEN_A, SCREEN_B),
                              (f"ba_{tag}", SCREEN_B, SCREEN_A)):
            body = [L("", "ldx x0"), L("", "ldy y0")]
            loop = []
            for r in dst_rows:
                loop += [L("", f"lda {row(src, r + dy)},y", f"row {r + dy} into row {r}"
                           if r == dst_rows[0] else ""),
                         L("", f"sta {row(dst, r)},x")]
            loop = labelled("-", loop)
            out += ["", f"; cdy {dy}: rows {dst_rows[0] + dy}-{dst_rows[-1] + dy} into "
                    f"{dst_rows[0]}-{dst_rows[-1]}, " + ("SCREEN to SCREEN_B" if src == SCREEN_A
                                                         else "SCREEN_B to SCREEN")]
            if 6 * len(dst_rows) + 7 < 128:
                end = [L("", "bne -")]
            else:
                end = [L("", f"beq {lab}x"), L("", "jmp -", "too far for a branch")]
            out += labelled(lab, body + loop + [L("", "inx"), L("", "iny"), L("", "cpx x1")]
                            + end + [L(lab + "x", "rts")])
    return out


def wall_map():
    """charpar.asm's map, 64 x 64 cells: the wall and its pillars in rows 0-19,
    grass in row 20, earth below"""
    out = []
    for r in range(MAP_CELLS):
        line = []
        for c in range(MAP_CELLS):
            if r < WALL_ROWS:
                k = WALL_GLYPH
                for pc in PILLARS:
                    if c == pc:
                        k = WALL_GLYPH + 1
                    elif c == pc + 1:
                        k = WALL_GLYPH + 2
                line.append(k)
            else:
                line.append(HIRES["grass"] if r == WALL_ROWS else HIRES["earth"])
        out.append(bytes(line))
    return b"".join(out)


def engine_data(p):
    out = ["", "!if * > $2fff { !error \"the code reaches the character set\" }"]
    if p["map"] == "mine":
        out += ["; ---- the character set at $3000: the panel's X and Y at $18-$19, a space",
                "; at $20, the digits at $30-$39, the tiles at $40-$52; the rest empty",
                L("", f"* = ${SET:04x}"),
                L("", f"!fill ${8 * 0x18:03x}, 0"),
                L("", '!binary "panel.bin"', "X and Y"),
                L("", f"!fill ${SET + 8 * 0x30:04x} - *, 0"),
                L("", '!binary "digits.bin"', "0-9"),
                L("", f"!fill ${SET + 8 * 0x40:04x} - *, 0"),
                L("", '!binary "mctiles.bin"', f"{len(MC_GLYPHS)} glyphs")]
    else:
        out += ["; ---- the character set at $3000: a space at $20, chapter 9's tiles at",
                f"; $40-$57, the wall and the pillars at ${WALL_GLYPH:02x}-${WALL_GLYPH + 2:02x}",
                L("", f"* = ${SET:04x}"),
                L("", f"!fill ${8 * 0x40:03x}, 0"),
                L("", '!binary "tiles.bin"', f"{len(TILES_GLYPHS)} glyphs"),
                L("", f"!fill ${SET + 8 * WALL_GLYPH:04x} - *, 0"),
                L("WALL", '!binary "wall.bin"', "the wall, turned; the pillars")]
    out += [L("", f"!fill ${SCREEN_B:04x} - *, 0"),
            L("", f"!fill $400, {SP}", "SCREEN_B: spaces, until the first copy"),
            L("", "!fill $3fff - *, 0"),
            L("", "!byte 0", "the ghost byte: idle lines show black"),
            "", "; ---- the map: 64 x 64 cells, row after row, made by gen28.py" +
            (" from its" if p["map"] == "mine" else ""),
            "; 32 x 32 tiles" if p["map"] == "mine" else "; the wall, the pillars, the ground",
            L("", f"* = ${MAP_AT:04x}"),
            L("", f'!binary "{p["map"]}.bin"', "4,096 bytes")]
    return out


def engine_source(name):
    p = PROGRAMS[name]
    zp = list(ZP)
    if p["cut"] != "band":
        zp.remove("band")
    if p["cut"] not in ("band", "naive"):
        zp = [k for k in zp if k not in ("num", "numhi")] + ["num"]
    out = head(name, p["what"], zp) + [""]
    out += engine_setup(name, p)
    out += engine_handler(name, p)
    out += engine_routines(name, p)
    out += engine_data(p)
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- parallax.asm

# the bands: (rows, a move every 2^k frames, the rows' colours)
BANDS = [(range(0, 8), 2, [12] * 8),            # far mountains: a pixel every 4 frames
         (range(8, 15), 1, [5] * 7),            # hills: every 2 frames
         (range(15, 25), 0, [2] * 5 + [5] + [9] * 4)]   # the town: every frame
SPLIT_IRQ = [113, 169]          # the splits' interrupts: a line before the line before the band
SPLIT_WAIT = 10                 # dey/bne, 5 cycles each: from the poll to the right border
MOUNTAINS = [(4, 4), (13, 6), (20, 3), (30, 7), (37, 4), (47, 5), (55, 3)]   # (peak, rows)
HILLS = [(6, 8), (20, 12), (31, 6), (44, 10), (56, 8)]   # (peak, half rows)
HOUSES = [(1, 3, 2), (6, 4, 4), (12, 2, 1), (16, 5, 3), (24, 3, 5), (29, 2, 2), (33, 6, 3),
          (42, 3, 4), (47, 4, 2), (54, 5, 5), (60, 2, 3)]       # (column, width, rows)
HIRES = {}


def _hires_codes():
    first, glyphs = glyph_file("tiles.txt")
    for g in glyphs:
        HIRES.setdefault(g[1].split(":")[0].split(",")[0].strip(), g[0])
    return glyphs


TILES_GLYPHS = _hires_codes()
BANDS_FIRST, BANDS_GLYPHS = glyph_file("bands.txt")
WALL_FIRST, WALL_GLYPHS = glyph_file("wall.txt")
assert BANDS_FIRST == 0x60 and WALL_FIRST == WALL_GLYPH


def _height(peaks, x, floor):
    """the skyline at x (in cells), the highest of the peaks, falling one a cell,
    never under floor"""
    h = floor
    for p, top in peaks:
        d = min((x - p) % 64, (p - x) % 64)
        h = max(h, top - d)
    return h


def band_map():
    """the three bands' maps, 64 columns each, row after row: rows 0-24"""
    rows = []
    for r in range(25):
        line = []
        for c in range(64):
            if r < 8:                                   # mountains, 45 degrees
                b = 7 - r
                fl, fr = _height(MOUNTAINS, c, 1), _height(MOUNTAINS, c + 1, 1)
                if min(fl, fr) >= b + 1:
                    k = 0x62
                elif fl <= b and fr >= b + 1:
                    k = 0x60
                elif fl >= b + 1 and fr <= b:
                    k = 0x61
                else:
                    k = SP
            elif r < 15:                                # hills, a row every two cells
                b = 14 - r
                fl, fr = _height(HILLS, c, 2) / 2, _height(HILLS, c + 1, 2) / 2
                if min(fl, fr) >= b + 1:
                    k = 0x67
                elif fl == b and fr == b + 0.5:
                    k = 0x63
                elif fl == b + 0.5 and fr == b + 1:
                    k = 0x64
                elif fl == b + 1 and fr == b + 0.5:
                    k = 0x65
                elif fl == b + 0.5 and fr == b:
                    k = 0x66
                else:
                    k = SP
            elif r < 20:                                # houses of brick, a girder on top
                k = SP
                for c0, w, h in HOUSES:
                    if c0 <= c < c0 + w:
                        top = 20 - h
                        if r == top - 1:
                            k = HIRES["girder"]
                        elif r >= top:
                            k = HIRES["brick"]
            elif r == 20:
                k = HIRES["grass"]
            else:
                k = HIRES["earth"]
            line.append(k)
        rows.append(bytes(line))
    return rows


def band_starts():
    """XSCROLL of each band at the start, chosen so that no two bands make their
    coarse step in the same frame"""
    for x0 in range(8):
        for x1 in range(8):
            for x2 in range(8):
                xs = [x0, x1, x2]
                ok = True
                for n in range(1, 256):
                    steps = 0
                    for k, (_rows, shift, _c) in enumerate(BANDS):
                        if n % (1 << shift) == 0:
                            xs[k] -= 1
                            if xs[k] < 0:
                                xs[k] = 7
                                steps += 1
                    if steps > 1:
                        ok = False
                        break
                if ok:
                    return [x0, x1, x2]
    raise ValueError("no start")


BAND_START = band_starts()


def parallax_source():
    p = PROGRAMS["parallax"]
    zp = dict(frames=0x02, x0=0x03, x1=0x04, x2=0x05, col0=0x06, col1=0x07, col2=0x08)
    notes = dict(frames="one more each frame", x0="XSCROLL of each band", x1="", x2="",
                 col0="each band's map column at the", col1="screen's column 0",
                 col2="")
    out = textwrap.wrap(f"parallax.asm -- chapter 28: {p['what']}", 78,
                        initial_indent="; ", subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            L("MAPS", f"= ${MAP_AT:04x}", "the bands' maps: 25 rows of 64 cells")]
    out += [L(k, f"= ${v:02x}", notes[k]) for k, v in zp.items()]
    out += [""] + stop_cias()
    out += [L("", "lda #BORDER_COLOUR", "a light grey border..."), L("", "sta BORDER"),
            L("", f"lda #{PAPER}", "...round black"), L("", "sta BACKGROUND"),
            L("", "lda #0"), L("", "sta SPENA", "no sprites"), L("", "sta frames"),
            L("", "sta col0", "the maps from their column 0"), L("", "sta col1"),
            L("", "sta col2")]
    for k in range(3):
        out += [L("", f"lda #{BAND_START[k]}", "XSCROLL at the start: no two bands step "
                  "together" if k == 0 else ""), L("", f"sta x{k}")]
    out += [L("", "ldx #39", "25 rows: the maps' columns 0-39, the colours")]
    colours = [c for _r, _s, cs in BANDS for c in cs]
    for r in range(25):
        out += [L("-" if r == 0 else "", f"lda MAPS+{64 * r},x" if r else "lda MAPS,x"),
                L("", f"sta SCREEN+{40 * r},x" if r else "sta SCREEN,x"),
                L("", f"lda #{colours[r]}"), L("", f"sta COLRAM+{40 * r},x" if r else
                                              "sta COLRAM,x")]
    out += [L("", "dex"), L("", "bmi +"), L("", "jmp -", "too far for a branch"),
            L("+", "lda #$1b", "screen on, 25 rows, YSCROLL 3: rows from line 51"),
            L("", "sta CTRL1"),
            L("", f"lda #${MEMPTR_A:02x}", "SCREEN, our set at $3000"), L("", "sta MEMPTR"),
            L("", "lda x0"), L("", f"ora #${HIRES_CTRL2:02x}", "hires, 38 columns"),
            L("", "sta CTRL2")]
    out += arm("irq", FRAME_LINE, "the frame's interrupt")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"), L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens"),
            L("hold", "jmp hold", "the main program: nothing"),
            L("nmi", "rti")]
    # the frame
    out += ["", f"; ---- line {FRAME_LINE}: once a frame, each band moved, the top band's "
            "XSCROLL", "; set, and a band's copy when it makes its coarse step"]
    out += labelled("irq", push()) + count()
    for k, (rows, shift, _c) in enumerate(BANDS):
        nxt = f"band{k + 1}" if k < 2 else "moved"
        what = {0: "a pixel every four frames", 1: "a pixel every two frames",
                2: "a pixel a frame"}[k]
        out += [L(f"band{k}" if k else "", "lda frames" if shift else "nop",
                  f"band {k}: {what}")]
        if shift:
            out += [L("", f"and #{(1 << shift) - 1}"), L("", f"bne {nxt}")]
        out += [L("", f"dec x{k}", "the band one pixel left"), L("", f"bpl {nxt}"),
                L("", "lda #7"), L("", f"sta x{k}"),
                L("", f"inc col{k}", "its coarse step: a cell left, a new column"),
                L("", f"jsr copy{k}")]
    out += [L("moved", "lda x0", "the top band's XSCROLL, for the next frame"),
            L("", f"ora #${HIRES_CTRL2:02x}"), L("", "sta CTRL2")]
    out += arm("split1", SPLIT_IRQ[0], f"line {SPLIT_IRQ[0]}: the second band")
    out += labelled("out", pull())
    # the splits
    for k, line in ((1, SPLIT_IRQ[0]), (2, SPLIT_IRQ[1])):
        top = 51 + 8 * BANDS[k][0][0]
        out += ["", f"; ---- line {line}: band {k}'s XSCROLL, in the right border of line "
                f"{top - 1}, the line", f"; before its first bad line, {top}"]
        out += labelled(f"split{k}", [L("", "pha"), L("", "txa"), L("", "pha"),
                                      L("", "tya"), L("", "pha"),
                                      L("", "lda #1", "the interrupt answered"),
                                      L("", "sta IRR")])
        out += [L("", f"lda x{k}"), L("", f"ora #${HIRES_CTRL2:02x}"), L("", "tax"),
                L("", f"lda #{top - 1}"),
                L("-", "cmp RASTER", f"line {top - 1}..."), L("", "bne -"),
                L("", f"ldy #{SPLIT_WAIT}", "...its right border"),
                L("-", "dey"), L("", "bne -"),
                L(f"set{k}", "stx CTRL2")]
        if k == 1:
            out += arm("split2", SPLIT_IRQ[1], f"line {SPLIT_IRQ[1]}: the third band")
        else:
            out += arm("irq", FRAME_LINE, "the frame's interrupt again")
        out += pull()
    # the copies
    for k, (rows, _shift, _c) in enumerate(BANDS):
        out += ["", f"; ---- band {k}, rows {rows[0]}-{rows[-1]}: a cell left, in place, "
                "from the left, the beam", "; past them; then the map's next column into "
                "column 39"]
        body = [L("", "ldx #0")]
        loop = []
        for r in rows:
            loop += [L("", f"lda SCREEN+{40 * r + 1},x", f"row {r}" if r == rows[0] else ""),
                     L("", f"sta SCREEN+{40 * r},x" if r else "sta SCREEN,x")]
        body += labelled("-", loop) + [L("", "inx"), L("", "cpx #39"), L("", "bne -"),
                                       L("", f"lda col{k}", "the map's column at screen "
                                         "column 39"),
                                       L("", "clc"), L("", "adc #39"), L("", "and #63"),
                                       L("", "tay")]
        for r in rows:
            body += [L("", f"lda MAPS+{64 * r},y" if r else "lda MAPS,y"),
                     L("", f"sta SCREEN+{40 * r + 39}")]
        out += labelled(f"copy{k}", body) + [L(f"copy{k}x", "rts")]
    out += ["", "!if * > $2fff { !error \"the code reaches the character set\" }",
            "; ---- the character set at $3000: a space at $20, chapter 9's tiles at",
            "; $40-$57, the bands' glyphs at $60-$67",
            L("", f"* = ${SET:04x}"), L("", f"!fill ${8 * 0x40:03x}, 0"),
            L("", '!binary "tiles.bin"', f"{len(TILES_GLYPHS)} glyphs"),
            L("", f"!fill ${SET + 8 * 0x60:04x} - *, 0"),
            L("", '!binary "bands.bin"', f"{len(BANDS_GLYPHS)} glyphs"),
            L("", "!fill $3fff - *, 0"),
            L("", "!byte 0", "the ghost byte"),
            "", "; ---- the bands' maps: 25 rows of 64 cells, made by gen28.py",
            L("", f"* = ${MAP_AT:04x}"),
            L("", '!binary "skyline.bin"', "1,600 bytes")]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- stars.asm

STAR_CODE = 0x80                # the stars' glyphs: one each, $80-$9F
N_STARS = 16                    # in each layer of characters
STAR_COLOURS = (12, 1)          # far stars grey on the even rows, near ones white on the odd
N_SPRITES = 8
SPRITE_SPEED = 3
SPRITE_COLOUR = 7
STAR_BLOCK = 240                # $3C00


def _lcg(seed):
    while True:
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        yield seed >> 8


def star_places():
    """(row, column, glyph line, bit) of the 32 character stars: layer 0 on the
    even rows, layer 1 on the odd ones; no two in one cell"""
    rnd = _lcg(2028)
    used, out = set(), []
    for layer in range(2):
        rows = [r for r in range(25) if r % 2 == layer]
        while len([s for s in out if s[0] % 2 == layer]) < N_STARS:
            r = rows[next(rnd) % len(rows)]
            c = next(rnd) % 40
            if (r, c) in used or (r, c - 1) in used or (r, c + 1) in used:
                continue
            used.add((r, c))
            out.append((r, c, next(rnd) % 8, next(rnd) % 8))
    return out


STARS = star_places()
def sprite_places():
    """(X, Y) of the eight sprite stars: one in each eighth of the 504 X
    positions and one in each eighth of the lines 60-235, shuffled"""
    rnd = _lcg(64)
    band = [3, 6, 1, 4, 7, 2, 5, 0]
    return [(63 * k + next(rnd) % 48, 60 + 22 * band[k] + next(rnd) % 16)
            for k in range(N_SPRITES)]


SPRITE_STARS = sprite_places()


def stars_source():
    p = PROGRAMS["stars"]
    zp = dict(frames=0x02, ptr=0xFB)
    out = textwrap.wrap(f"stars.asm -- chapter 28: {p['what']}", 78,
                        initial_indent="; ", subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            L("GLYPHS", f"= ${SET + 8 * STAR_CODE:04x}", f"the stars' glyphs, codes "
              f"${STAR_CODE:02x}-${STAR_CODE + 2 * N_STARS - 1:02x}"),
            L("frames", "= $02", "one more each frame"), L("ptr", "= $fb", "a pointer"),
            ""]
    out += stop_cias()
    out += [L("", "lda #BORDER_COLOUR", "a light grey border..."), L("", "sta BORDER"),
            L("", f"lda #{PAPER}", "...round black"), L("", "sta BACKGROUND"),
            L("", "lda #0"), L("", "sta frames"),
            L("", "ldx #0", "the screen empty; a colour for each row")]
    out += [L("-", f"lda #{SP}"), L("", "sta SCREEN,x"), L("", "sta SCREEN+$100,x"),
            L("", "sta SCREEN+$200,x"), L("", "sta SCREEN+$2e8,x"),
            L("", "inx"), L("", "bne -"), L("", "ldx #39")]
    for r in range(25):
        out += [L("-" if r == 0 else "", f"lda #{STAR_COLOURS[r % 2]}"),
                L("", f"sta COLRAM+{40 * r},x" if r else "sta COLRAM,x")]
    out += [L("", "dex"), L("", "bmi +"), L("", "jmp -", "too far for a branch"),
            L("+", f"ldx #{2 * N_STARS - 1}", "each star's code in its cell"),
            L("-", "lda rowlo,x"), L("", "sta ptr"), L("", "lda rowhi,x"), L("", "sta ptr+1"),
            L("", "ldy column,x"), L("", "txa"), L("", f"ora #${STAR_CODE:02x}"),
            L("", "sta (ptr),y"), L("", "dex"), L("", "bpl -"),
            L("", f"lda #{STAR_BLOCK}", "the near stars: eight sprites"),
            L("", "ldx #7"),
            L("-", "sta SCREEN+$3f8,x"), L("", "dex"), L("", "bpl -"),
            L("", "ldx #7"), L("", f"lda #{SPRITE_COLOUR}"),
            L("-", "sta SP0COL,x"), L("", "dex"), L("", "bpl -"),
            L("", "ldx #14", "their Y"), L("", "ldy #7"),
            L("-", "lda spy,y"), L("", "sta SP0Y,x"), L("", "dex"), L("", "dex"),
            L("", "dey"), L("", "bpl -"),
            L("", "jsr flyby", "their X"),
            L("", "lda #$ff"), L("", "sta SPENA"),
            L("", "lda #$1b", "screen on, 25 rows"), L("", "sta CTRL1"),
            L("", "lda #$c8", "hires, 40 columns, XSCROLL 0"), L("", "sta CTRL2"),
            L("", f"lda #${MEMPTR_A:02x}", "SCREEN, our set at $3000"), L("", "sta MEMPTR")]
    out += arm("irq", FRAME_LINE, "the frame's interrupt")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"), L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens"),
            L("hold", "jmp hold", "the main program: nothing"),
            L("nmi", "rti")]
    out += ["", f"; ---- line {FRAME_LINE}: once a frame, the stars a pixel left: the far ones",
            "; every other frame, the near ones every frame, the sprites three pixels"]
    out += labelled("irq", push()) + count()
    out += [L("", "lda frames"), L("", "and #1"), L("", "bne +"),
            L("", f"ldx #{N_STARS - 1}", "the far stars, 0-15"),
            L("", "jsr layer"),
            L("+", f"ldx #{2 * N_STARS - 1}", "the near stars, 16-31"),
            L("", "jsr layer"),
            L("", "jsr flyby"),
            L("", "jsr moveby")]
    out += labelled("out", pull())
    out += ["", "; ---- stars x down to x - 15 a pixel left: the glyph's byte shifted; when",
            "; the pixel falls off the left edge, the star moves a cell left and starts",
            "; again from the cell's right edge",
            L("layer", "txa"), L("", "sec"), L("", f"sbc #{N_STARS}"), L("", "sta last"),
            L("next", "ldy line,x", "the byte of the star's glyph"),
            L("", "lda GLYPHS,y"),
            L("", "asl", "its pixel one to the left"),
            L("", "bcc same", "still in the cell"),
            L("", "lda rowlo,x", "out of it: the star a cell left"),
            L("", "sta ptr"), L("", "lda rowhi,x"), L("", "sta ptr+1"),
            L("", "ldy column,x"), L("", f"lda #{SP}"),
            L("", "sta (ptr),y", "a space where it was"),
            L("", "dey"), L("", "bpl +"), L("", "ldy #39", "round from column 0 to 39"),
            L("+", "tya"), L("", "sta column,x"),
            L("", "txa"), L("", f"ora #${STAR_CODE:02x}"), L("", "sta (ptr),y", "the star there"),
            L("", "ldy line,x"),
            L("", "lda #1", "its pixel at the cell's right edge"),
            L("same", "sta GLYPHS,y"),
            L("", "dex"), L("", "cpx last"), L("", "bne next"), L("", "rts"),
            L("last", "!byte 0"),
            "", "; ---- the sprites three pixels left, round 0-503",
            L("moveby", "ldx #7"),
            L("-", "lda spxlo,x"), L("", "sec"), L("", f"sbc #{SPRITE_SPEED}"),
            L("", "sta spxlo,x"), L("", "lda spxhi,x"), L("", "sbc #0"),
            L("", "bpl +"), L("", "lda spxlo,x", "below 0: + 504"), L("", "clc"),
            L("", "adc #<504"), L("", "sta spxlo,x"), L("", "lda #>504"),
            L("+", "sta spxhi,x"), L("", "dex"), L("", "bpl -"), L("", "rts"),
            "", "; ---- the sprites' X into the VIC-II: eight low bytes and the ninth bits",
            L("flyby", "ldx #7", "sprite 7 first: its bit ends in bit 7"),
            L("-", "txa"), L("", "asl"), L("", "tay"),
            L("", "lda spxlo,x"), L("", "sta SP0X,y"),
            L("", "lda spxhi,x"), L("", "lsr"), L("", "rol msb"),
            L("", "dex"), L("", "bpl -"),
            L("", "lda msb"), L("", "sta MSIGX"), L("", "rts"),
            L("msb", "!byte 0")]
    rl = [STARS[k][0] for k in range(2 * N_STARS)]
    out += [L("rowlo", "!byte " + ", ".join(f"<SCREEN+{40 * r}" for r in rl[:5])),
            *(L("", "!byte " + ", ".join(f"<SCREEN+{40 * r}" for r in rl[i:i + 5]))
              for i in range(5, 2 * N_STARS, 5)),
            L("rowhi", "!byte " + ", ".join(f">SCREEN+{40 * r}" for r in rl[:5])),
            *(L("", "!byte " + ", ".join(f">SCREEN+{40 * r}" for r in rl[i:i + 5]))
              for i in range(5, 2 * N_STARS, 5)),
            L("column", "!byte " + ", ".join(str(STARS[k][1]) for k in range(16))),
            L("", "!byte " + ", ".join(str(STARS[k][1]) for k in range(16, 32))),
            L("line", "!byte " + ", ".join(str(8 * k + STARS[k][2]) for k in range(8)),
              "8 x star + glyph row"),
            *(L("", "!byte " + ", ".join(str(8 * k + STARS[k][2])
                                         for k in range(i, i + 8)))
              for i in range(8, 32, 8)),
            L("spxlo", "!byte " + ", ".join(f"<{x}" for x, _y in SPRITE_STARS)),
            L("spxhi", "!byte " + ", ".join(f">{x}" for x, _y in SPRITE_STARS)),
            L("spy", "!byte " + ", ".join(str(y) for _x, y in SPRITE_STARS))]
    glyph = bytearray(8 * 2 * N_STARS)
    for k, (_r, _c, ln, bit) in enumerate(STARS):
        glyph[8 * k + ln] = 1 << bit
    out += ["", "!if * > $2fff { !error \"the code reaches the character set\" }",
            "; ---- the character set at $3000: a space at $20 and the stars' glyphs, one",
            "; pixel each",
            L("", f"* = ${SET:04x}"), L("", f"!fill ${8 * STAR_CODE:03x}, 0")]
    for k in range(2 * N_STARS):
        out += [L("", "!byte " + ", ".join(f"${b:02x}" for b in glyph[8 * k:8 * k + 8]),
                  f"star {k}")]
    out += [L("", f"* = ${STAR_BLOCK * 64:04x}"),
            L("", '!binary "star.bin"', f"block {STAR_BLOCK}, made by tools/sprites.py"),
            L("", "!fill $3fff - *, 0"), L("", "!byte 0", "the ghost byte")]
    return "\n".join(out) + "\n"


def source(name):
    kind = PROGRAMS[name]["kind"]
    if kind == "engine":
        return engine_source(name)
    if kind == "bands":
        return parallax_source()
    return stars_source()


def sources():
    return {f"{n}.asm": source(n) for n in PROGRAMS}


def binaries():
    """the glyphs', the sprite's and the maps' bytes"""
    open(os.path.join(HERE, "mctiles.bin"), "wb").write(GL.to_bytes(MC_GLYPHS))
    open(os.path.join(HERE, "digits.bin"), "wb").write(GL.to_bytes(DIGITS))
    open(os.path.join(HERE, "panel.bin"), "wb").write(GL.to_bytes(PANEL_GLYPHS))
    open(os.path.join(HERE, "tiles.bin"), "wb").write(GL.to_bytes(TILES_GLYPHS))
    open(os.path.join(HERE, "bands.bin"), "wb").write(GL.to_bytes(BANDS_GLYPHS))
    open(os.path.join(HERE, "wall.bin"), "wb").write(GL.to_bytes(WALL_GLYPHS))
    open(os.path.join(HERE, "mine.bin"), "wb").write(map_bytes())
    open(os.path.join(HERE, "wallmap.bin"), "wb").write(wall_map())
    open(os.path.join(HERE, "skyline.bin"), "wb").write(b"".join(band_map()))
    tool = os.path.join(ROOT, "tools", "sprites.py")
    subprocess.run([sys.executable, tool, "star.txt", "-o", "star.bin"], cwd=HERE, check=True)


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    binaries()
    for name in ENGINES:
        simulate(name)
    for f, text_ in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text_)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
