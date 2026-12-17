#!/usr/bin/env python3
"""gen33.py -- the sources of chapter 33, "FLD, tech-tech, and DYCP: moving
what should not move".

    python3 gen33.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The letters are chapter 30's
(font.txt); the big letters of the logo are the same, each pixel four by
four; the shades of the plasma are drawn here. Each program writes one
effect:

    fld.asm         Flexible Line Distance: YSCROLL written once a line, so
                    that the bad line of a row comes late. Under row r of the
                    first eleven, r empty lines. A loop that reads $D012 and
                    writes when the line changes, in no particular cycle
    bounce.asm      fld.asm's loop for a logo of four rows that bounces: a gap
                    above it of n lines and one under it of 40 - n, so that
                    the text below stays where it is
    edge.asm        fld.asm's rows, written by a kernel after chapter 22's
                    stable raster, each store in the last cycle of its line,
                    cycle 63
    late.asm        edge.asm with each store one cycle later: cycle 1 of the
                    next line (Where it breaks)
    techtech.asm    the logo waving sideways: in each of its 32 lines a
                    character set ($D018) and an XSCROLL ($D016), from a kernel
                    after the stable raster at line 110; four character sets,
                    the logo moved a column further in each
    dycp.asm        a line of 40 letters, each at its own height: five rows of
                    characters, a column of five codes for each letter, its
                    eight bytes written again at a new height each frame
    plasma.asm      twelve rows of plasma: sixteen shades as characters, the
                    sum of two tables of sines for each cell

Every program counts its frames in `frames` ($02).
"""
import math
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch22", "ch23", "ch24", "ch30"):
    sys.path.insert(0, os.path.join(ROOT, d))
import gen22 as G22             # noqa: E402
import gen24 as G24             # noqa: E402
import gen30 as G30             # noqa: E402

L = G30.L
WIDTH = G30.WIDTH
byte_rows = G30.byte_rows
ORDER = G30.ORDER

# --------------------------------------------------------------------------- the memory

SCREEN = 0x0400
CHARSETS = [0x2000, 0x2800, 0x3000, 0x3800]     # techtech.asm's four; the rest use $3800
CHARSET = 0x3800
CODE = 0x4000
IDLE = 0x3FFF                   # what the chip shows where it shows no row: 0, nothing


def memptr(cs):
    return (SCREEN // 0x400) << 4 | (cs // 0x800) << 1


MEMPTR_TEXT = memptr(CHARSET)
assert MEMPTR_TEXT == 0x1E and memptr(CHARSETS[0]) == 0x18

CTRL_ON, CTRL_OFF = 0x1B, 0x0B  # 25 rows, the screen on, YSCROLL 3; the screen off
ROWS_ON = 0x18                  # 25 rows, the screen on: YSCROLL is added to it
CTRL2 = 0x08                    # 40 columns, XSCROLL 0, no multicolour

BORDER_COLOUR, PAPER = 14, 6    # light blue round blue
TOP = 51                        # row 0's first line with YSCROLL 3
FRAME_LINE = 251                # the frame's interrupt
FIRST = 47                      # the first line an FLD program writes: it decides line 48

ZP = dict(frames=0x02, flag=0x03, za=0x08, zx=0x09, tmp=0x0A, phase=0x0B,
          src=0x10, dst=0x12)
ZP_NOTES = dict(frames="one more each frame", flag="1: the frame's interrupt has run",
                za="the stable handler keeps A here...", zx="...and X here",
                tmp="scratch", phase="the wave's step this frame",
                src="a letter's eight bytes (two bytes)",
                dst="where they go (two bytes)")

# --------------------------------------------------------------------------- the letters

def font():
    return G30.font()


def letter_bytes(ch):
    return [sum(1 << (7 - x) for x in range(8) if row[x]) for row in font()[ch]]


def codes(text):
    return [ORDER.index(c) for c in text]


LOGO_WORD = "VIC-II"
LOGO_COLS = 4 * len(LOGO_WORD)  # 24 columns, four rows: each pixel of a letter 4 x 4
BLOCK = 0x80                    # the 16 blocks: a character is 2 x 2 of the letter's pixels


def logo_pixels():
    """32 x 192 booleans: the word, each pixel of the font four by four"""
    f = font()
    out = [[False] * (8 * LOGO_COLS) for _ in range(32)]
    for i, ch in enumerate(LOGO_WORD):
        for y in range(8):
            for x in range(8):
                if f[ch][y][x]:
                    for dy in range(4):
                        for dx in range(4):
                            out[4 * y + dy][32 * i + 4 * x + dx] = True
    return out


def block_bytes(k):
    """block k: bit 3 the top left quarter, 2 the top right, 1 the bottom left,
    0 the bottom right"""
    out = []
    for y in range(8):
        top = y < 4
        left = k >> (3 if top else 1) & 1
        right = k >> (2 if top else 0) & 1
        out.append((0xF0 if left else 0) | (0x0F if right else 0))
    return out


def logo_blocks():
    """4 x 24 block numbers: the logo as characters"""
    f = font()
    out = []
    for r in range(4):
        row = []
        for i, ch in enumerate(LOGO_WORD):
            for c in range(4):
                y, x = 2 * r, 2 * c
                row.append(f[ch][y][x] << 3 | f[ch][y][x + 1] << 2 |
                           f[ch][y + 1][x] << 1 | f[ch][y + 1][x + 1])
        out.append(row)
    return out


def text_charset(extra=None):
    """2,048 bytes: the 44 letters from code 0, and `extra` {code: 8 bytes}"""
    out = bytearray(2048)
    for g, ch in enumerate(ORDER):
        out[8 * g: 8 * g + 8] = bytes(letter_bytes(ch))
    for code, b in (extra or {}).items():
        out[8 * code: 8 * code + 8] = bytes(b)
    return out


# --------------------------------------------------------------------------- FLD

def plan(starts, first=FIRST, last=None):
    """{line: the $D011 written in it}: a line whose next one starts a row
    writes that row's YSCROLL, a line that starts one keeps it, every other
    line the YSCROLL of the line after next: never its own, never its next's"""
    s = set(starts)
    last = max(starts) if last is None else last
    out = {}
    for ln in range(first, last + 1):
        if ln in s:
            ys = ln & 7
        elif ln + 1 in s:
            ys = (ln + 1) & 7
        else:
            ys = (ln + 2) & 7
        out[ln] = ROWS_ON | ys
    return out


GAPS = list(range(11))          # fld.asm: under row r (0-10), r empty lines


def fld_starts():
    """the first line of each row whose place the program decides: rows 0-11"""
    out, ln = [], TOP
    for g in GAPS:
        out.append(ln)
        ln += 8 + g
    out.append(ln)
    return out


def fld_rows():
    """the first line of every row the chip shows, rows 0 on, until line 247"""
    s = fld_starts()
    out = list(s)
    while out[-1] + 8 <= 247:
        out.append(out[-1] + 8)
    return out


def fld_text():
    rows = {}
    for r in range(25):
        if r < len(GAPS):
            t = f"ROW {r}: {GAPS[r]} EMPTY LINE{'S' if GAPS[r] != 1 else ''} UNDER IT"
        else:
            t = f"ROW {r}"
        rows[r] = t
    return rows


MAXN = 40                       # bounce.asm: the two gaps together
PERIOD = 64                     # frames a bounce


def heights():
    """the gap above the logo, a frame each: 40 on the floor, 0 at the top"""
    return [MAXN - round(4 * MAXN * (k / PERIOD) * (1 - k / PERIOD)) for k in range(PERIOD)]


def bounce_n(count):
    return heights()[count & (PERIOD - 1)]


BOUNCE_LAST = TOP + 32 + MAXN   # row 4's first line, the same in every frame: 123
assert BOUNCE_LAST & 7 == CTRL_ON & 7


def bounce_starts(n):
    e = TOP + n
    return [e, e + 8, e + 16, e + 24, BOUNCE_LAST]


def bounce_plan(n):
    return plan(bounce_starts(n), last=BOUNCE_LAST)


LOGO_COL = 8                    # bounce.asm: the logo in columns 8-31 of rows 0-3
LOGO_COLOURS = [7, 7, 8, 2]     # its rows: yellow, yellow, orange, red
BOUNCE_TEXT = {6: "THE LOGO BOUNCES ON THE TEXT,", 7: "AND THE TEXT STAYS PUT:",
               9: "N EMPTY LINES ABOVE THE LOGO,", 10: "40 - N UNDER IT.",
               13: "NO PIXEL OF IT IS MOVED:", 14: "THE CHIP IS ONLY TOLD,",
               15: "LINE AFTER LINE, THAT THE", 16: "NEXT ROW IS NOT YET DUE.",
               20: "C64 VIC-II GRAPHICS", 22: "CHAPTER 33: FLD"}

# --------------------------------------------------------------------------- tech-tech

TT_ROW = 8                      # the logo in rows 8-11: lines 115-146
TT_COL = 6                      # columns 6-33: the logo and three more columns
TT_COLS = LOGO_COLS + 4
TT_CODE = 0x40                  # codes $40-$AF: a code for each place
TT_FIRST = TOP + 8 * TT_ROW     # 115
TT_LINES = 32
TT_LINE = 110                   # the stable interrupt
MEMPTR_CYCLE, XSCROLL_CYCLE = 8, 12
TT_COLOURS = [13, 3, 14, 6]     # the logo's rows: light green, cyan, light blue, blue
TT_WAVE = [round(15.5 + 15.5 * math.sin(2 * math.pi * k / 128)) for k in range(128)]
TT_TEXT = {1: "TECH-TECH: EVERY LINE OF THE", 2: "LOGO MOVED ON ITS OWN,",
           3: "0 TO 31 PIXELS:", 5: "XSCROLL FOR THE LAST THREE BITS,",
           6: "A CHARACTER SET FOR THE REST.", 15: "FOUR SETS OF CHARACTERS: IN",
           16: "SET K THE LOGO STANDS K", 17: "COLUMNS TO THE RIGHT.",
           20: "C64 VIC-II GRAPHICS", 22: "CHAPTER 33: TECH-TECH"}
PAPER_TT = 0                    # black


def tt_offsets(count):
    """the 32 lines' offsets, 0-31 pixels, for the frame after `count`"""
    return [TT_WAVE[(i + 2 * count) & 127] for i in range(TT_LINES)]


def tt_regs(s):
    """($D018, $D016) for an offset of s pixels"""
    return memptr(CHARSETS[s >> 3]), CTRL2 | (s & 7)


def tt_charsets():
    """four 2,048-byte sets: the letters, and the logo's 4 x 28 places, the
    logo k columns to the right in set k"""
    blocks = logo_blocks()
    out = []
    for k in range(4):
        extra = {}
        for r in range(4):
            for c in range(TT_COLS):
                src = c - k
                b = blocks[r][src] if 0 <= src < LOGO_COLS else 0
                extra[TT_CODE + r * TT_COLS + c] = block_bytes(b)
        out.append(bytes(text_charset(extra)))
    return out


# --------------------------------------------------------------------------- DYCP

DY_ROW, DY_ROWS = 10, 5         # rows 10-14: lines 131-170
DY_CODE = 56                    # column c: codes 56 + 5c to 60 + 5c, top to bottom
DY_TEXT = "  EVERY LETTER AT ITS OWN HEIGHT: DYCP  "
assert len(DY_TEXT) == 40 and DY_CODE + 5 * 40 == 256
DY_WAVE = [round(16 + 16 * math.sin(2 * math.pi * k / 64)) for k in range(64)]
assert max(DY_WAVE) == 8 * DY_ROWS - 8
DY_STEP, DY_SPEED = 4, 2        # the next column's place on the wave; steps a frame
DY_COLOURS = [7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13, 5, 5, 1, 1]
DY_TEXT_ROWS = {2: "DYCP: DIFFERENT Y", 3: "CHARACTER POSITIONS.",
                5: "FORTY COLUMNS OF FIVE CHARACTERS,", 6: "EACH LETTER WRITTEN INTO ITS",
                7: "OWN COLUMN, AT ITS OWN HEIGHT.",
                18: "EIGHT BYTES OUT, EIGHT BYTES IN,", 19: "FORTY TIMES A FRAME.",
                22: "CHAPTER 33: DYCP"}
PAPER_DY = 0


def dy_heights(count):
    return [DY_WAVE[(DY_STEP * c + DY_SPEED * count) & 63] for c in range(40)]


def dy_strip(c):
    return CHARSET + 8 * (DY_CODE + 5 * c)


# --------------------------------------------------------------------------- plasma

PL_ROW, PL_ROWS = 12, 12        # rows 12-23
SHADE_CODE = 0x40               # codes $40-$4F: 0 to 15 pixels of 16 lit
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
PL_SINE = [round(31.5 + 31.5 * math.sin(2 * math.pi * k / 64)) for k in range(64)]
PL_COLOURS = [6, 4, 14, 3, 13, 1, 13, 3, 14, 4, 6, 6]
PL_TEXT = {2: "PLASMA: SIXTEEN SHADES MADE", 3: "OF CHARACTERS, AND FOR EACH CELL",
           4: "THE SUM OF TWO TABLES OF SINES:", 6: "THE SHADE OF X PLUS Y",
           9: "CHAPTER 33: PLASMA"}
PAPER_PL = 0


def shade_bytes(k):
    return [sum(1 << (7 - x) for x in range(8) if BAYER[y & 3][x & 3] < k) for y in range(8)]


def shade_table():
    """256 codes: the sum's shade, up and down again every 256 / 32 x 8"""
    out = []
    for v in range(256):
        lv = (v >> 3) & 31
        out.append(SHADE_CODE + (lv if lv < 16 else 31 - lv))
    return out


def pl_xbuf(count):
    return [PL_SINE[(3 * x + count) & 63] + PL_SINE[(2 * x + 3 * count) & 63]
            for x in range(40)]


def pl_ybuf(count):
    return [PL_SINE[(5 * y + 2 * count) & 63] + PL_SINE[(3 * y + count) & 63]
            for y in range(PL_ROWS)]


def plasma_codes(count):
    xb, yb, sh = pl_xbuf(count), pl_ybuf(count), shade_table()
    return [[sh[xb[x] + yb[y]] for x in range(40)] for y in range(PL_ROWS)]


# --------------------------------------------------------------------------- the programs

STD = {"lines": 312, "cycles": 63, "chip": "6569"}

PROGRAMS = {
    "fld": "rows of text, under row r of the first eleven r empty lines: YSCROLL "
           "written in each line from 47 to 194 by a loop that waits for $D012",
    "bounce": "a logo of four rows that bounces: n empty lines above it and 40 - n "
              "under it, the same loop as fld.asm",
    "edge": "fld.asm's rows, each line's store placed by a kernel in its last "
            "cycle, 63, after the stable raster at line 44",
    "late": "edge.asm with every store one cycle later: in cycle 1 of the next line",
    "techtech": "a logo waving sideways: a character set and an XSCROLL for each of "
                "its 32 lines, written by a kernel after the stable raster at line 110",
    "dycp": "40 letters, each at its own height, written into five rows of "
            "characters again each frame",
    "plasma": "twelve rows of plasma: sixteen shades as characters, the sum of two "
              "tables of sines for each cell",
}
STABLE = {"edge": 44, "late": 44, "techtech": TT_LINE}
POLLED = ("fld", "bounce")


def paper(name):
    return {"techtech": PAPER_TT, "dycp": PAPER_DY, "plasma": PAPER_PL}.get(name, PAPER)


def border(name):
    return BORDER_COLOUR if name not in ("techtech", "dycp", "plasma") else 11


def head(name):
    out = textwrap.wrap(f"{name}.asm -- chapter 33: {PROGRAMS[name]}", 78,
                        initial_indent="; ", subsequent_indent="; ")
    out += [f"; Counted for the {STD['chip']}: {STD['cycles']} cycles a line, "
            f"{STD['lines']} lines a frame.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    if name in STABLE:
        out += ['!source "stable.inc"' + " " * 14 + "; chapter 22's routine: symbols and macros"]
    out += [L("BORDER_COLOUR", f"= {border(name)}"), L("PAPER", f"= {paper(name)}")]
    for k in ZP:
        out.append(L(k, f"= ${ZP[k]:02x}", ZP_NOTES[k]))
    return out


def arm(label, line, comment=""):
    return G30.arm(label, line, comment)


def count():
    return G30.count()


def first_irq(name):
    if name in POLLED:
        return "fldirq", FIRST - 2
    if name in STABLE:
        return "kirq", STABLE[name]
    return "birq", FRAME_LINE


def charset_memptr(name):
    return memptr(CHARSETS[0]) if name == "techtech" else MEMPTR_TEXT


def setup(name):
    out = [L("", "* = $0810"),
           L("start", "jmp setup", "the program is at $4000"),
           "", f"* = ${CODE:04x}",
           L("setup", "sei", "no interrupts from the processor's side..."),
           L("", "lda #$7f", "...nor from the CIAs"),
           L("", "sta CIA1ICR"), L("", "sta $dd0d"),
           L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
           L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
           L("", "sta $01"),
           L("", "lda #<nmi", "RESTORE: nothing"),
           L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb"),
           L("", f"lda #${CTRL_OFF:02x}", "the screen off while it is filled"),
           L("", "sta CTRL1"),
           L("", "lda #BORDER_COLOUR"), L("", "sta BORDER"),
           L("", "lda #PAPER"), L("", "sta BACKGROUND"),
           L("", "lda #0", "no sprites"), L("", "sta SPENA"),
           L("", "ldx #0", "the screen and Color RAM, from their copies"),
           L("-", "lda screen,x"), L("", "sta SCREEN,x"),
           L("", "lda screen+$100,x"), L("", "sta SCREEN+$100,x"),
           L("", "lda screen+$200,x"), L("", "sta SCREEN+$200,x"),
           L("", "lda screen+$2e8,x"), L("", "sta SCREEN+$2e8,x"),
           L("", "lda colours,x"), L("", "sta COLRAM,x"),
           L("", "lda colours+$100,x"), L("", "sta COLRAM+$100,x"),
           L("", "lda colours+$200,x"), L("", "sta COLRAM+$200,x"),
           L("", "lda colours+$2e8,x"), L("", "sta COLRAM+$2e8,x"),
           L("", "inx"), L("", "bne -"),
           L("", f"lda #${charset_memptr(name):02x}",
             f"the screen at $0400, the letters at "
             f"${CHARSETS[0] if name == 'techtech' else CHARSET:04x}"),
           L("", "sta MEMPTR"),
           L("", f"lda #${CTRL2:02x}", "40 columns, XSCROLL 0"),
           L("", "sta CTRL2"),
           L("", "lda #0"), L("", "sta frames"), L("", "sta flag")]
    if name in STABLE:
        out += [L("", "jsr stable_init", "timer A in step with the lines (screen off)")]
    out += [L("", f"lda #${CTRL_ON:02x}", "the screen on: 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    lab, line = first_irq(name)
    out += arm(lab, line, "the first interrupt")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens")]
    return out


WORK = {"bounce": "prep", "techtech": "tech", "dycp": "dycp", "plasma": "plasma"}


def main_loop(name):
    out = ["", "; ---- the main program: a frame's work, after line 251",
           L("main", "lda flag", "the frame's interrupt has run?"),
           L("", "beq main"),
           L("", "lda #0"), L("", "sta flag")]
    if name in WORK:
        out += [L("", f"jsr {WORK[name]}")]
    out += [L("", "jmp main")]
    return out


def birq(name):
    nxt, line = first_irq(name)
    out = ["", f"; ---- the frame's interrupt, line {FRAME_LINE}",
           L("birq", "pha")]
    if name in POLLED + ("edge", "late"):
        out += [L("", f"lda #${CTRL_ON:02x}", "YSCROLL 3 again, for the next frame's top"),
                L("", "sta CTRL1")]
    out += count()
    out += [L("", "lda #1", "the main program may go"), L("", "sta flag")]
    if nxt != "birq":
        out += arm(nxt, line, "the next interrupt")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "pla"), L("", "rti")]
    return out


def fld_last(name):
    return max(fld_starts()) if name == "fld" else BOUNCE_LAST


def fldirq(name):
    last = fld_last(name)
    return ["", f"; ---- the FLD: from line {FIRST} to line {last}, in each line the "
            "$D011 of",
            "; the table, as soon as $D012 says the line has come",
            L("fldirq", "pha"), L("", "txa"), L("", "pha"),
            L("", f"ldx #{FIRST}", "the first line"),
            L("-", "cpx RASTER", "has it come?"),
            L("", "bne -"),
            L("", f"lda table-{FIRST},x", "this line's YSCROLL..."),
            L("", "sta CTRL1", "...now, in whatever cycle"),
            L("", "inx", "the next line"),
            L("", f"cpx #{last + 1}"),
            L("", "bne -")] + [L("fldout", "lda #<birq", "the frame's interrupt next"),
                               L("", "sta $fffe"), L("", "lda #>birq"), L("", "sta $ffff"),
                               L("", f"lda #{FRAME_LINE}"), L("", "sta RASTER"),
                               L("", "lda #1", "acknowledged"), L("", "sta IRR"),
                               L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti")]


def prep_code():
    base = TOP - FIRST
    return ["", "; prep: the table for the next frame. n = heights(frames): the logo's",
            "; rows start in lines 51 + n, + 8, + 16, + 24; row 4 in line 123, always",
            L("prep", f"ldx #{BOUNCE_LAST - FIRST}", "first the lines that start no row"),
            L("-", "lda plain,x"), L("", "sta table,x"), L("", "dex"), L("", "bpl -"),
            L("", "lda frames"), L("", f"and #{PERIOD - 1}"), L("", "tax"),
            L("", "lda heights,x", "n"),
            L("", "tax", "x: the table's place of line 51 + n"),
            L("", "clc"), L("", f"adc #{TOP}", "the logo's first line..."),
            L("", "and #7", "...its YSCROLL"), L("", f"ora #${ROWS_ON:02x}"),
            L("", "ldy #4", "four rows"),
            L(".row", f"sta table+{base},x", "the row's first line keeps it..."),
            L("", f"sta table+{base - 1},x", "...and the line before writes it"),
            L("", "pha"), L("", "txa"), L("", "clc"), L("", "adc #8", "the next row"),
            L("", "tax"), L("", "pla"),
            L("", "dey"), L("", "bne .row"),
            L("prepped", "rts")]


def tech_code():
    return ["", "; tech: the 32 lines' character sets and XSCROLLs for the next frame,",
            "; from the wave, two steps further each frame",
            L("tech", "lda frames"), L("", "asl"), L("", "sta phase"),
            L("", "ldx #0"),
            L("-", "txa"), L("", "clc"), L("", "adc phase"), L("", "and #127"), L("", "tay"),
            L("", "lda msets,y", "the set: offset / 8"), L("", "sta mtab,x"),
            L("", "lda xsets,y", "XSCROLL: offset and 7"), L("", "sta xtab,x"),
            L("", "inx"), L("", f"cpx #{TT_LINES}"), L("", "bne -"),
            L("teched", "rts")]


def dycp_code():
    out = ["", "; dycp: for each column, its letter out of its old height and into the",
           "; new one",
           L("dycp", "lda frames"), L("", "asl", f"{DY_SPEED} steps a frame"),
           L("", "sta phase"),
           L("", "ldx #39", "the columns, right to left"),
           L(".col", "lda stlo,x", "the column's 40 bytes"), L("", "sta dst"),
           L("", "lda sthi,x"), L("", "sta dst+1"),
           L("", "ldy oldy,x", "out of the old height..."),
           L("", "lda #0")]
    for k in range(8):
        out += [L("", "sta (dst),y")] + ([L("", "iny")] if k < 7 else [])
    out += [L("", "txa", "the new height: the wave's step"),
            L("", "asl"), L("", "asl", f"{DY_STEP} steps a column"),
            L("", "clc"), L("", "adc phase"), L("", "and #63"), L("", "tay"),
            L("", "lda wave,y"), L("", "sta oldy,x", "kept for the next frame"),
            L("", "clc"), L("", "adc dst"), L("", "sta dst"),
            L("", "bcc +"), L("", "inc dst+1"),
            L("+", "lda glo,x", "the letter's eight bytes"), L("", "sta src"),
            L("", "lda ghi,x"), L("", "sta src+1"),
            L("", "ldy #0")]
    for k in range(8):
        out += [L("", "lda (src),y"), L("", "sta (dst),y")] + ([L("", "iny")] if k < 7 else [])
    out += [L("", "dex"), L("", "bmi +"), L("", "jmp .col"),
            L("+", ""), L("dycped", "rts")]
    return out


def plasma_code():
    out = ["", "; plasma: the sums of the next frame. x(c) and y(r), each two sines;",
           "; then for each cell the shade of x(c) + y(r), at most 252: no carry",
           L("plasma", "ldx #39", "x(c): sine(3c + f) + sine(2c + 3f)"),
           L("", "lda frames"), L("", "sta tmp", "f"),
           L("", "asl"), L("", "clc"), L("", "adc tmp"), L("", "sta phase", "3f"),
           L("-", "txa"), L("", "asl"), L("", "sta src", "2c"),
           L("", "txa"), L("", "clc"), L("", "adc src", "3c"),
           L("", "clc"), L("", "adc tmp"), L("", "and #63", "3c + f"),
           L("", "tay"), L("", "lda sine,y"), L("", "sta src+1"),
           L("", "lda src"), L("", "clc"), L("", "adc phase"), L("", "and #63", "2c + 3f"),
           L("", "tay"), L("", "lda sine,y"), L("", "clc"), L("", "adc src+1"),
           L("", "sta xbuf,x"), L("", "dex"), L("", "bpl -"),
           L("", f"ldx #{PL_ROWS - 1}", "y(r): sine(5r + 2f) + sine(3r + f)"),
           L("-", "stx src", "r"), L("", "txa"), L("", "asl"), L("", "asl"),
           L("", "clc"), L("", "adc src", "5r"),
           L("", "clc"), L("", "adc tmp"), L("", "clc"), L("", "adc tmp"),
           L("", "and #63", "5r + 2f"),
           L("", "tay"), L("", "lda sine,y"), L("", "sta src+1"),
           L("", "txa"), L("", "asl"), L("", "clc"), L("", "adc src", "3r"),
           L("", "clc"), L("", "adc tmp"), L("", "and #63", "3r + f"),
           L("", "tay"), L("", "lda sine,y"), L("", "clc"), L("", "adc src+1"),
           L("", "sta ybuf,x"), L("", "dex"), L("", "bpl -")]
    for r in range(PL_ROWS):
        row = PL_ROW + r
        out += [L("", f"lda ybuf+{r}", f"row {row}: y(r) into its ADC"),
                L("", f"sta .y{r}+1"),
                L("", "ldx #39"), L("", "clc"),
                L(f".c{r}", "lda xbuf,x"), L(f".y{r}", "adc #0", "y(r), written above"),
                L("", "tay"), L("", "lda shade,y"),
                L("", f"sta SCREEN+{40 * row},x"), L("", "dex"), L("", f"bpl .c{r}")]
    out += [L("plasmaed", "rts")]
    return out


def kernel(name):
    G24.STD["pal"] = {"lines": STD["lines"], "cycles": STD["cycles"]}
    line0 = STABLE[name]
    t0 = line0 * STD["cycles"] + G22.fixed_at(G22.SLIDE)
    k = G30.Kernel("pal", t0, bad_lines=True)
    k.m.vic[0x11] = CTRL_ON
    if name in ("edge", "late"):
        for ln, v in plan(fld_starts()).items():
            k.code.append(f"; line {ln}")
            k.emit(f"lda #${v:02x}", f"YSCROLL {v & 7}")
            if name == "edge":
                k.at("sta CTRL1", ln, 63, "cycle 63: the line's last", what="d011")
            else:
                k.at("sta CTRL1", ln + 1, 1, f"cycle 1 of line {ln + 1}: one late",
                     what="d011")
            k.m.vic[0x11] = v
    else:
        for i in range(TT_LINES + 1):
            ln = TT_FIRST + i
            k.code.append(f"; line {ln}" + (", a bad line" if (ln - 3) % 8 == 0 else ""))
            if i < TT_LINES:
                k.emit(f"lda mtab+{i}", "this line's character set...")
                k.emit(f"ldx xtab+{i}", "...and its XSCROLL")
            else:
                k.emit(f"lda #${memptr(CHARSETS[0]):02x}", "the text again: set 0...")
                k.emit(f"ldx #${CTRL2:02x}", "...XSCROLL 0")
            k.at("sta MEMPTR", ln, MEMPTR_CYCLE, f"cycle {MEMPTR_CYCLE}", what="d018")
            k.at("stx CTRL2", ln, XSCROLL_CYCLE, f"cycle {XSCROLL_CYCLE}", what="d016")
    return k


def kirq(name):
    k = kernel(name)
    out = ["", f"; ---- the kernel's interrupt: line {STABLE[name]}",
           "!align 255, 0",
           L("kirq", "+stable za, zx", f"the handler's first instructions: cycle "
             f"{G22.fixed_at(G22.SLIDE) + 1}")]
    out += k.code
    out += arm("birq", FRAME_LINE, "the frame's interrupt next")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldx zx"), L("", "lda za"), L("kout", "rti")]
    return out, k


# --------------------------------------------------------------------------- the screens

def centred(scr, col, r, text, colour, c0=None):
    c0 = (40 - len(text)) // 2 if c0 is None else c0
    for i, ch in enumerate(text):
        scr[40 * r + c0 + i] = ORDER.index(ch)
        col[40 * r + c0 + i] = colour


def screen_bytes(name):
    scr = bytearray(1000)
    col = bytearray([1] * 1000)
    if name in ("fld", "edge", "late"):
        for r, t in fld_text().items():
            centred(scr, col, r, t, [1, 7, 3, 13][r % 4], c0=2)
    elif name == "bounce":
        blocks = logo_blocks()
        for r in range(4):
            for c in range(LOGO_COLS):
                scr[40 * r + LOGO_COL + c] = BLOCK + blocks[r][c]
                col[40 * r + LOGO_COL + c] = LOGO_COLOURS[r]
        for r, t in BOUNCE_TEXT.items():
            centred(scr, col, r, t, 1 if r < 20 else 3)
    elif name == "techtech":
        for r in range(4):
            for c in range(TT_COLS):
                scr[40 * (TT_ROW + r) + TT_COL + c] = TT_CODE + r * TT_COLS + c
                col[40 * (TT_ROW + r) + TT_COL + c] = TT_COLOURS[r]
        for r, t in TT_TEXT.items():
            centred(scr, col, r, t, 1 if r < 20 else 15)
    elif name == "dycp":
        for c in range(40):
            for j in range(DY_ROWS):
                scr[40 * (DY_ROW + j) + c] = DY_CODE + 5 * c + j
                col[40 * (DY_ROW + j) + c] = DY_COLOURS[c % len(DY_COLOURS)]
        for r, t in DY_TEXT_ROWS.items():
            centred(scr, col, r, t, 1 if r < 20 else 15)
    elif name == "plasma":
        for y in range(PL_ROWS):
            for c in range(40):
                scr[40 * (PL_ROW + y) + c] = SHADE_CODE
                col[40 * (PL_ROW + y) + c] = PL_COLOURS[y]
        for r, t in PL_TEXT.items():
            centred(scr, col, r, t, 1 if r < 8 else 15)
    return bytes(scr), bytes(col)


def charset_bytes(name):
    """{address: bytes}: the character sets in place"""
    if name == "techtech":
        return dict(zip(CHARSETS, tt_charsets()))
    extra = {}
    if name == "bounce":
        extra = {BLOCK + b: block_bytes(b) for b in range(16)}
    elif name == "plasma":
        extra = {SHADE_CODE + k: shade_bytes(k) for k in range(16)}
    cs = text_charset(extra)
    assert cs[IDLE - CHARSET] == 0
    return {CHARSET: bytes(cs)}


def tables(name):
    scr, col = screen_bytes(name)
    out = ["", "; ---- the tables"]
    if name == "fld":
        p = plan(fld_starts())
        out += ["!align 255, 0"]
        out += byte_rows("table", [p[ln] for ln in sorted(p)],
                         comment=f"$D011 for lines {FIRST}-{max(p)}")
    if name == "bounce":
        p = plan([BOUNCE_LAST], last=BOUNCE_LAST)
        out += ["!align 255, 0",
                L("table", f"!fill {BOUNCE_LAST - FIRST + 1}, 0",
                  f"$D011 for lines {FIRST}-{BOUNCE_LAST}, the next frame's")]
        out += byte_rows("plain", [p[ln] for ln in sorted(p)],
                         comment="the same, when no row of the logo starts")
        out += byte_rows("heights", heights(), comment="n: 64 frames a bounce")
    if name == "techtech":
        out += ["!align 255, 0",
                L("mtab", f"!fill {TT_LINES}, ${memptr(CHARSETS[0]):02x}",
                  "each line's $D018, the next frame's"),
                L("xtab", f"!fill {TT_LINES}, ${CTRL2:02x}", "...and its $D016")]
        out += byte_rows("msets", [tt_regs(s)[0] for s in TT_WAVE],
                         comment="the wave: the set...")
        out += byte_rows("xsets", [tt_regs(s)[1] for s in TT_WAVE],
                         comment="...and XSCROLL")
    if name == "dycp":
        out += byte_rows("wave", DY_WAVE, comment="the letters' heights, 0-32")
        out += [L("oldy", "!fill 40, 0", "each column's height now")]
        out += byte_rows("stlo", [dy_strip(c) & 0xFF for c in range(40)],
                         comment="each column's first byte")
        out += byte_rows("sthi", [dy_strip(c) >> 8 for c in range(40)])
        g = [CODE_GLYPHS + 8 * ORDER.index(ch) for ch in DY_TEXT]
        out += byte_rows("glo", [a & 0xFF for a in g], comment="each column's letter")
        out += byte_rows("ghi", [a >> 8 for a in g])
    if name == "plasma":
        out += ["!align 255, 0"]
        out += byte_rows("shade", shade_table(), comment="the sum's character")
        out += byte_rows("sine", PL_SINE, comment="64 steps, 0-63")
        out += [L("xbuf", "!fill 40, 0", "x(c)"), L("ybuf", f"!fill {PL_ROWS}, 0", "y(r)")]
    out += byte_rows("screen", list(scr), 20, "the screen, 1,000 bytes")
    out += byte_rows("colours", list(col), 20, "Color RAM, 1,000 bytes")
    return out


CODE_GLYPHS = 0x7000            # dycp.asm: the letters' bytes, for the CPU to copy


def data(name):
    out = []
    if name == "dycp":
        out += ["", f"* = ${CODE_GLYPHS:04x}",
                L("glyphs", '!binary "letters.bin"', "the 44 letters, eight bytes each")]
    for a in sorted(charset_bytes(name)):
        out += ["", f"* = ${a:04x}",
                L("", f'!binary "{charset_file(name, a)}"',
                  "a character set" if name == "techtech" else "the characters")]
    return out


def charset_file(name, a):
    if name == "techtech":
        return f"tt{CHARSETS.index(a)}.bin"
    return f"{name}cs.bin"


def source(name):
    out = head(name)
    out += setup(name)
    out += main_loop(name)
    if name == "bounce":
        out += prep_code()
    if name == "techtech":
        out += tech_code()
    if name == "dycp":
        out += dycp_code()
    if name == "plasma":
        out += plasma_code()
    k = None
    if name in POLLED:
        out += fldirq(name)
    if name in STABLE:
        kc, k = kirq(name)
        out += kc
    out += birq(name)
    out += [L("nmi", "rti", "RESTORE: back at once")]
    out += tables(name)
    if name in STABLE:
        out += ["", "+stable_code"]
    out += data(name)
    return "\n".join(out) + "\n", k


KERNELS = {}


def sources():
    out = {}
    for n in PROGRAMS:
        text, k = source(n)
        long = [x for x in text.splitlines() if len(x) > WIDTH]
        assert not long, (n, long[:3])
        out[f"{n}.asm"] = text
        if k is not None:
            KERNELS[n] = k
    return out


def binaries():
    out = {"letters.bin": bytes(text_charset())[:8 * len(ORDER)]}
    for n in PROGRAMS:
        for a, b in charset_bytes(n).items():
            out[charset_file(n, a)] = b
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    shutil.copy(os.path.join(ROOT, "ch22", "stable.inc"), os.path.join(HERE, "stable.inc"))
    for f, b in binaries().items():
        open(os.path.join(HERE, f), "wb").write(b)
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
