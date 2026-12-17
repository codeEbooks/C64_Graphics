#!/usr/bin/env python3
"""gen26.py -- the sources of chapter 26, "Smooth scrolling: eight pixels,
then a copy".

    python3 gen26.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. It writes:

    bands.asm       eight bands of three rows, XSCROLL 0 to 7, in 38 columns:
                    the screen moved by one pixel more in each band
    bands40.asm     the same in 40 columns: what the narrow window hides
    scroller.asm    a line of text that moves one pixel a frame: XSCROLL,
                    and every eighth frame a copy of 39 bytes
    coarse.asm      a whole screen of buildings moving left, one pixel a
                    frame; every eighth frame 975 bytes copied, row by row,
                    with a loop
    unrolled.asm    the same copy written out, one LDA and one STA a byte
    columns.asm     the same copy with the loop the other way round, column by
                    column: the frame shows it (Where it breaks)
    colours.asm     the buildings in colour: the Color RAM copied as well,
                    row by row with the screen
    stuck.asm       the same with the Color RAM left where it is
    wrongway.asm    the screen moving right, copied in the wrong order (Where
                    it breaks)
    rightway.asm    the same, copied from the right, the new column brought in
                    row by row
    vscroll.asm     lines of text moving up, YSCROLL and 24 rows; a grey bar in
                    the border from line 100, which the bad lines move

Every program counts its frames in `frames` ($02); chapter 26's photographs
use the count to save the memory and to watch the stores of one frame.
"""

import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BORDER_COLOUR = 15              # light grey
PAPER, INK = 1, 0               # white, black
BAR = 11                        # dark grey: vscroll's bar

SPACE, BLOCK, HALF, WINDOWS = 0x20, 0xA0, 0x62, 0x66   # screen codes of the ROM's set

# the frame counter and the rest of the zero page
FRAMES, SCROLL, MAPIDX, BAND, MSGIDX = 0x02, 0x03, 0x04, 0x05, 0x06

# bands.asm: XSCROLL k on rows 3k to 3k + 2, written in the last line of the row
# before, in the right border
BAND_ROWS = 3
BAND_LINES = [50 + 8 * BAND_ROWS * k for k in range(8)]
DELAY_BANDS = 6                 # the handler's wait for the right border

# scroller.asm
SCROLL_ROW = 12
SCROLL_ON = 51 + 8 * SCROLL_ROW - 1     # 146: the row's XSCROLL, in this line's border
SCROLL_OFF = SCROLL_ON + 8              # 154: XSCROLL 0 again for row 13
DELAY_SCROLL = 7                # the handlers wait for the right border
DELAY_ON = 6                    # line 146 has two instructions more before its store
MESSAGE = ("smooth scrolling: eight pixels, then a copy. one pixel a frame, "
           "fifty frames a second, and the row moves by a whole character "
           "every eighth frame...   ")

# the buildings: a map of MAP_COLUMNS columns of 25 rows, column after column
MAP_COLUMNS = 64
ROWS = 25
COPY_LINE = 251                 # the frame's interrupt, below the window
WIDTH = 39                      # bytes a row the copy moves: cells 1-39 to 0-38
COLOURS = (0, 11, 12)           # the buildings: black, dark grey, grey

# vscroll.asm
BAR_FROM, BAR_TO = 100, 108     # the bar: border dark grey on lines 100-107
LINE_IMAGES = 64                # rows of text, 40 bytes each, round and round


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def head(name, what):
    out = textwrap.wrap(f"{name}.asm -- chapter 26: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            L("frames", f"= ${FRAMES:02x}", "one more each frame"),
            L("scroll", f"= ${SCROLL:02x}", "XSCROLL or YSCROLL, 0-7")]
    return out


def setup(colour=INK):
    """interrupts off, a white window in a light grey border, an empty screen,
    the ROM's capitals, the KERNAL out of the way"""
    return [L("start", "sei", "no interrupts from the processor's side..."),
            L("", "lda #$7f", "...nor from the CIAs"),
            L("", "sta CIA1ICR"), L("", "sta $dd0d"),
            L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
            L("", "lda #0", "no sprites"), L("", "sta SPENA"),
            L("", "sta frames", "no frames yet"),
            L("", "sta $3fff", "ghost byte: idle lines show the paper"),
            L("", "lda #BORDER_COLOUR", "a light grey border round..."),
            L("", "sta BORDER"),
            L("", f"lda #{PAPER}", "...a white window"),
            L("", "sta BACKGROUND"),
            L("", "ldx #0", "the screen: spaces"),
            L("-", f"lda #${SPACE:02x}"),
            L("", "sta SCREEN,x"), L("", "sta SCREEN+$100,x"),
            L("", "sta SCREEN+$200,x"), L("", "sta SCREEN+$2e8,x"),
            L("", f"lda #{colour}", "and their colour"),
            L("", "sta COLRAM,x"), L("", "sta COLRAM+$100,x"),
            L("", "sta COLRAM+$200,x"), L("", "sta COLRAM+$2e8,x"),
            L("", "inx"), L("", "bne -"),
            L("", "lda #$15", "the screen at $0400, the ROM's capitals"),
            L("", "sta MEMPTR"),
            L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
            L("", "sta $01"),
            L("", "lda #<nmi", "RESTORE: nothing"),
            L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb")]


def go(irq, line, before_cli=()):
    """the first interrupt, then nothing more for the main program"""
    return [L("", f"lda #<{irq}", "the processor jumps through $FFFE"),
            L("", "sta $fffe"), L("", f"lda #>{irq}"), L("", "sta $ffff"),
            L("", f"lda #{line}", "the interrupt's line"),
            L("", "sta RASTER"),
            L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting")] + list(before_cli) + [
            L("", "cli", "the processor listens")]


def hold():
    return [L("hold", "jmp hold", "the main program: nothing"),
            L("nmi", "rti")]


def count():
    """once a frame: the counter, then four places for the monitor to stop
    and save the memory (chapter 26's photographs)"""
    return [L("", "inc frames", "one frame more"),
            L("dump0", "nop", "the monitor takes the RAM..."),
            L("dump1", "nop", "...saves $0000-$07FF..."),
            L("dump2", "nop", "...takes the I/O..."),
            L("dump3", "nop", "...and saves $D000-$DBFF")]


def delay(n, comment="the wait for the right border"):
    return [L("", f"ldx #{n}", comment), L("-", "dex"), L("", "bne -")]


def scr(s):
    """ACME's !scr: lower case letters become the ROM's capitals"""
    return s.lower()


def screen_codes(s):
    out = []
    for ch in s.upper():
        if "A" <= ch <= "Z":
            out.append(ord(ch) - 64)
        elif ch == "@":
            out.append(0)
        else:
            out.append(ord(ch))
    return out


def byte_rows(label, data, per=16, comment=""):
    out = []
    for i in range(0, len(data), per):
        part = ", ".join(f"${b:02x}" for b in data[i:i + per])
        out.append(L(label if i == 0 else "", f"!byte {part}", comment if i == 0 else ""))
    return out


def table_rows(label, half, addr, per):
    out = []
    for i in range(0, len(addr), per):
        out.append(L(label if i == 0 else "",
                     "!byte " + ", ".join(f"{half}({a})" for a in addr[i:i + per])))
    return out


def row(r):
    return f"SCREEN+{40 * r}" if r else "SCREEN"


def crow(r):
    return f"COLRAM+{40 * r}" if r else "COLRAM"


# --------------------------------------------------------------------------- bands

DIGITS = screen_codes("0123456789" * 4)
CHECKER = [BLOCK if c % 2 == 0 else SPACE for c in range(41)]


def ctrl2(csel, x):
    return 0xC0 | (8 if csel else 0) | x


def bands(wide):
    name = "bands40" if wide else "bands"
    what = ("eight bands of three rows, XSCROLL 0 to 7 from top to bottom, in " +
            ("40 columns: the edges the narrow window hides" if wide else
             "38 columns, the window of a program that scrolls"))
    out = head(name, what)
    out += [L("band", f"= ${BAND:02x}", "the band the next interrupt starts"), ""]
    out += setup()
    out += [L("", "ldx #39", "the rows, column by column:")]
    body = []
    for k in range(9):
        body.append(L("-" if k == 0 else "", "lda digits,x",
                      "the column's last digit..." if k == 0 else ""))
        body.append(L("", f"sta {row(3 * k)},x", f"row {3 * k}"))
        if 3 * k + 2 < ROWS:
            body.append(L("", "lda checker,x", "...a block on the even columns..."
                          if k == 0 else ""))
            body.append(L("", f"sta {row(3 * k + 1)},x"))
            body.append(L("", "lda checker+1,x", "...and on the odd ones" if k == 0 else ""))
            body.append(L("", f"sta {row(3 * k + 2)},x"))
    out += body
    out += [L("", "dex"), L("", "bmi +"), L("", "jmp -"),
            L("+", "lda #0", "band 0 first"), L("", "sta band"),
            L("", f"lda #${ctrl2(wide, 0):02x}",
              f"{'40' if wide else '38'} columns, XSCROLL 0"),
            L("", "sta CTRL2"),
            L("", "lda #$1b", "screen on, 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    out += go("irq", BAND_LINES[0])
    out += hold()
    out += ["", "; ---- the handler: one band, in the last line of the row before",
            L("irq", "pha", "A..."), L("", "txa"), L("", "pha", "...and X kept")]
    out += delay(DELAY_BANDS)
    out += [L("", "ldx band"),
            L("", "lda xscrolls,x", "this band's XSCROLL..."),
            L("", "sta CTRL2", "...in the right border"),
            L("", "inx", "the next band"),
            L("", "cpx #8"),
            L("", "bne +"),
            L("", "ldx #0", "the frame's last band: band 0 next")]
    out += count()
    out += [L("+", "stx band"),
            L("", "lda lines,x", "its line"),
            L("", "sta RASTER"),
            L("", "lda #1", "the interrupt answered"),
            L("", "sta IRR"),
            L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti"), ""]
    out += [L("lines", "!byte " + ", ".join(str(n) for n in BAND_LINES),
              "before rows 0, 3, 6...")]
    out += byte_rows("xscrolls", [ctrl2(wide, k) for k in range(8)],
                     comment="$D016 for each band")
    out += byte_rows("digits", DIGITS, per=12)
    out += byte_rows("checker", CHECKER, per=14)
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- scroller

def scroller():
    rr = row(SCROLL_ROW)
    out = head("scroller", "a line of text moving left, one pixel a frame: XSCROLL "
               "on its row only, and a copy of 39 bytes every eighth frame")
    out += [L("msgidx", f"= ${MSGIDX:02x}", "the message's next character"), ""]
    out += setup()
    out += [L("", "ldx #39", "the rows above and below: digits")]
    out += [L("-", "lda digits,x"), L("", f"sta {row(SCROLL_ROW - 1)},x"),
            L("", f"sta {row(SCROLL_ROW + 1)},x"), L("", "dex"), L("", "bpl -"),
            L("", "lda #0", "the message from its start"), L("", "sta msgidx"),
            L("", "lda #7", "XSCROLL 7: the text enters from the right"),
            L("", "sta scroll"),
            L("", f"lda #${ctrl2(False, 0):02x}", "38 columns, XSCROLL 0"),
            L("", "sta CTRL2"),
            L("", "lda #$1b", "screen on, 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    out += go("irqon", SCROLL_ON)
    out += hold()
    out += ["", f"; ---- line {SCROLL_ON}, the row's last line before: its XSCROLL",
            L("irqon", "pha"), L("", "txa"), L("", "pha")]
    out += delay(DELAY_ON)
    out += [L("", "lda scroll", "XSCROLL..."),
            L("", f"ora #${ctrl2(False, 0):02x}", "...in 38 columns..."),
            L("", "sta CTRL2", "...in the right border"),
            L("", "lda #<irqoff", "next: line " + str(SCROLL_OFF)),
            L("", "sta $fffe"), L("", "lda #>irqoff"), L("", "sta $ffff"),
            L("", f"lda #{SCROLL_OFF}"), L("", "sta RASTER"),
            L("", "lda #1", "the interrupt answered"), L("", "sta IRR"),
            L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti")]
    out += ["", f"; ---- line {SCROLL_OFF}, the row's last line: XSCROLL 0 again, then "
            "the next frame's", L("irqoff", "pha"), L("", "txa"), L("", "pha")]
    out += delay(DELAY_SCROLL)
    out += [L("", f"lda #${ctrl2(False, 0):02x}", "XSCROLL 0 for the rows below"),
            L("", "sta CTRL2")]
    out += count()
    out += [L("", "dec scroll", "one pixel further left"),
            L("", "bpl done", "0-7: that is all"),
            L("", "lda #7", "past 0: XSCROLL 7..."),
            L("", "sta scroll"),
            L("copy", "ldx #0", "...and the row a character left"),
            L("-", f"lda {rr}+1,x", "cell x + 1..."),
            L("", f"sta {rr},x", "...to cell x"),
            L("", "inx"),
            L("", f"cpx #{WIDTH}"),
            L("", "bne -"),
            L("", "ldx msgidx", "the next character, into cell 39"),
            L("", "lda message,x"),
            L("", "bne +"),
            L("", "ldx #0", "the end of the message: from the start"),
            L("", "lda message"),
            L("+", f"sta {rr}+39"),
            L("", "inx"),
            L("", "stx msgidx"),
            L("done", "lda #<irqon", f"next: line {SCROLL_ON}"),
            L("", "sta $fffe"), L("", "lda #>irqon"), L("", "sta $ffff"),
            L("", f"lda #{SCROLL_ON}"), L("", "sta RASTER"),
            L("", "lda #1", "the interrupt answered"), L("", "sta IRR"),
            L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti"), ""]
    out += byte_rows("digits", DIGITS, per=12)
    out += [L("message", f'!scr "{MESSAGE[:60]}"')]
    rest = MESSAGE[60:]
    while rest:
        out += [L("", f'!scr "{rest[:60]}"')]
        rest = rest[60:]
    out += [L("", "!byte 0", "the end")]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- the buildings

CLOUDS = [(2, 7, 2), (13, 5, 4), (26, 6, 1), (33, 6, 3), (44, 5, 3), (53, 6, 4)]
CLOUD_COLOUR = 12               # grey


def town():
    """the map: MAP_COLUMNS columns of buildings under clouds, each column 25
    screen codes from the top and 25 colours. Built from fixed lists, so that
    the map is the same every time"""
    plan = [(4, 9, 1), (3, 13, 0), (1, 0, 0), (5, 6, 1), (2, 15, 0), (1, 0, 0),
            (4, 11, 1), (3, 4, 0), (2, 22, 1), (1, 0, 0), (5, 8, 0), (3, 12, 1),
            (1, 0, 0), (4, 5, 1), (2, 10, 0), (3, 24, 0), (1, 0, 0), (4, 7, 0),
            (3, 23, 1), (1, 0, 0), (4, 6, 1), (3, 9, 0), (1, 0, 0), (3, 12, 1)]
    cols, colour = [], []
    for b, (w, h, roof) in enumerate(plan):
        for c in range(w):
            col, cc = [SPACE] * ROWS, [0] * ROWS
            for r in range(ROWS - h, ROWS):
                k = r - (ROWS - h)
                col[r] = BLOCK if k % 2 == 0 else WINDOWS
                cc[r] = COLOURS[b % len(COLOURS)]
            if h and roof:
                col[ROWS - h - 1] = HALF
                cc[ROWS - h - 1] = COLOURS[b % len(COLOURS)]
            cols.append(col)
            colour.append(cc)
    assert len(cols) == MAP_COLUMNS, len(cols)
    for x, w, r in CLOUDS:              # a row of half blocks on a row of blocks
        for c in range(x, x + w):
            assert cols[c][r] == cols[c][r + 1] == SPACE, (x, c)
            cols[c][r + 1], colour[c][r + 1] = BLOCK, CLOUD_COLOUR
            if x < c < x + w - 1:
                cols[c][r], colour[c][r] = HALF, CLOUD_COLOUR
    return cols, colour


def copy_rows_loop():
    out = []
    for r in range(ROWS):
        out += [L("", "ldx #0", f"row {r}"),
                L("-", f"lda {row(r)}+1,x"), L("", f"sta {row(r)},x"),
                L("", "inx"), L("", f"cpx #{WIDTH}"), L("", "bne -")]
    return out


def copy_unrolled(colour=False):
    out = []
    for r in range(ROWS):
        for c in range(WIDTH):
            out += [L("", f"lda {row(r)}+{c + 1}", f"row {r}" if c == 0 else ""),
                    L("", f"sta {row(r)}+{c}" if c else f"sta {row(r)}")]
        if colour:
            for c in range(WIDTH):
                out += [L("", f"lda {crow(r)}+{c + 1}",
                          f"row {r} of the Color RAM" if c == 0 else ""),
                        L("", f"sta {crow(r)}+{c}" if c else f"sta {crow(r)}")]
    return out


def copy_columns():
    out = [L("", "ldx #0", "column x of every row, then column x + 1...")]
    for r in range(ROWS):
        out += [L("-" if r == 0 else "", f"lda {row(r)}+1,x", f"row {r}" if r < 2 else ""),
                L("", f"sta {row(r)},x")]
    out += [L("", "inx"), L("", f"cpx #{WIDTH}"), L("", "beq +"), L("", "jmp -"),
            L("+", "nop", "the last column done")]
    return out


def copy_right():
    """cell x to cell x + 1 from x = 38 down, so that every cell is read before
    it is written; then the map's column into cell 0 of the same row, before
    the next row: the beam finds every row whole"""
    out = [L("", "lda mapidx", "the map's next column, on the left..."),
           L("", "tay"), L("", "lda maplo,y"), L("", "sta $fb"),
           L("", "lda maphi,y"), L("", "sta $fc"),
           L("", "ldy #0", "...its row 0 first")]
    for r in range(ROWS):
        out += [L("", "ldx #38", f"row {r}: cell x to cell x + 1, from the right"),
                L("-", f"lda {row(r)},x"), L("", f"sta {row(r)}+1,x"),
                L("", "dex"), L("", "bpl -"),
                L("", "lda ($fb),y", "the new cell 0"), L("", f"sta {row(r)}")]
        if r < ROWS - 1:
            out += [L("", "iny")]
    return out


def copy_wrong():
    out = []
    for r in range(ROWS):
        out += [L("", "ldx #0", f"row {r}: cell x to cell x + 1, from the left"),
                L("-", f"lda {row(r)},x"), L("", f"sta {row(r)}+1,x"),
                L("", "inx"), L("", f"cpx #{WIDTH}"), L("", "bne -")]
    return out


COARSE = {
    "coarse": ("a town moving left, one pixel a frame; every eighth frame the "
               "screen a character left, 975 bytes copied row by row with a loop",
               "rows", None, "left"),
    "unrolled": ("the same, with the copy written out: one LDA and one STA a byte",
                 "unrolled", None, "left"),
    "columns": ("the same copy with the loops the other way round: column by "
                "column down the screen (Where it breaks)", "columns", None, "left"),
    "colours": ("the town in colour: the Color RAM copied with the screen, row by "
                "row, written out", "unrolled", "copy", "left"),
    "stuck": ("the town in colour, the screen copied and the Color RAM left where "
              "it is", "unrolled", "stuck", "left"),
    "wrongway": ("the town moving right, the copy made from the left: every cell "
                 "takes the one before it (Where it breaks)", "wrong", None, "right"),
    "rightway": ("the town moving right, the copy made from the right, and the "
                 "map's new column brought into cell 0 row by row", "right", None,
                 "right"),
}


def column_routine(label, colour):
    """X: the screen's column; A: the map's column. With colour, its 25
    colours too, which follow its codes in the map"""
    out = ["", f"; ---- one column of the map into column X of the screen"
           + (", with its colours" if colour else ""),
           L(label, "tay", "the map's column..."),
           L("", "lda maplo,y", "...where its 25 codes are"),
           L("", "sta $fb"), L("", "lda maphi,y"), L("", "sta $fc")]
    if colour:
        out += [L("", "lda maplo,y", "...and its colours"),
                L("", "clc"), L("", f"adc #<{ROWS * MAP_COLUMNS}"), L("", "sta $fd"),
                L("", "lda maphi,y"), L("", f"adc #>{ROWS * MAP_COLUMNS}"), L("", "sta $fe")]
    out += [L("", "ldy #0")]
    for r in range(ROWS):
        out += [L("", "lda ($fb),y", "row 0, from the top" if r == 0 else ""),
                L("", f"sta {row(r)},x")]
        if colour:
            out += [L("", "lda ($fd),y"), L("", f"sta {crow(r)},x")]
        if r < ROWS - 1:
            out += [L("", "iny")]
    out += [L("", "rts")]
    return out


def coarse(name):
    what, how, colour, way = COARSE[name]
    cols, colour_of = town()
    out = head(name, what)
    out += [L("mapidx", f"= ${MAPIDX:02x}", "the map's next column"), ""]
    out += setup()
    first = "colinit" if colour == "stuck" else "column"
    out += [L("", "ldx #0", "the first 40 columns of the map"),
            L("-", "txa", "map column x..."),
            L("", f"jsr {first}", "...into screen column x" +
              (", colours too" if colour else "")),
            L("", "inx"), L("", "cpx #40"), L("", "bne -")]
    if way == "left":
        out += [L("", "lda #40", "the map's next column: 40"), L("", "sta mapidx"),
                L("", "lda #7", "XSCROLL 7"), L("", "sta scroll")]
    else:
        out += [L("", f"lda #{MAP_COLUMNS - 1}",
                  f"the map's next column: {MAP_COLUMNS - 1}, on the left"),
                L("", "sta mapidx"),
                L("", "lda #0", "XSCROLL 0"), L("", "sta scroll")]
    out += [L("", "ora #$c0", "38 columns"),
            L("", "sta CTRL2"),
            L("", "lda #$1b", "screen on, 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    out += go("irq", COPY_LINE)
    out += hold()
    out += ["", f"; ---- line {COPY_LINE}, below the window: once a frame",
            L("irq", "pha"), L("", "txa"), L("", "pha"), L("", "tya"), L("", "pha"),
            L("", "lda #1", "the interrupt answered"), L("", "sta IRR")]
    out += count()
    if way == "left":
        out += [L("", "dec scroll", "one pixel further left"),
                L("", "bmi +", "past 0: the coarse step"),
                L("", "jmp fine"),
                L("+", "lda #7", "XSCROLL 7..."),
                L("", "sta scroll")]
    else:
        out += [L("", "inc scroll", "one pixel further right"),
                L("", "lda scroll"),
                L("", "cmp #8"),
                L("", "bcs +", "past 7: the coarse step"),
                L("", "jmp fine"),
                L("+", "lda #0", "XSCROLL 0..."),
                L("", "sta scroll")]
    out += [L("", "ora #$c0"), L("", "sta CTRL2", "...for the next frame")]
    body = {"rows": copy_rows_loop, "unrolled": lambda: copy_unrolled(colour == "copy"),
            "columns": copy_columns, "wrong": copy_wrong, "right": copy_right}[how]()
    out += [L("copy", "", "the screen a character " + ("left" if way == "left"
                                                           else "right"))]
    out += body
    if way == "left":
        out += [L("copied", "lda mapidx", "the map's next column..."),
                L("", "ldx #39", "...into the screen's column 39"),
                L("", "jsr column"),
                L("", "inc mapidx"),
                L("", "lda mapidx"),
                L("", f"and #{MAP_COLUMNS - 1}", "round the map"),
                L("", "sta mapidx")]
    elif how == "right":
        out += [L("copied", "dec mapidx", "the map's column before"),
                L("", "lda mapidx"),
                L("", f"and #{MAP_COLUMNS - 1}", "round the map"),
                L("", "sta mapidx")]
    else:
        out += [L("copied", "lda mapidx", "the map's next column, leftwards..."),
                L("", "ldx #0", "...into the screen's column 0"),
                L("", "jsr column"),
                L("", "dec mapidx"),
                L("", "lda mapidx"),
                L("", f"and #{MAP_COLUMNS - 1}", "round the map"),
                L("", "sta mapidx")]
    out += [L("", "jmp out"),
            L("fine", "lda scroll", "no copy: XSCROLL only"),
            L("", "ora #$c0"), L("", "sta CTRL2"),
            L("out", "pla"), L("", "tay"), L("", "pla"), L("", "tax"), L("", "pla"),
            L("", "rti")]
    out += column_routine("column", colour == "copy")
    if colour == "stuck":
        out += column_routine("colinit", True)
    out += ["", "; ---- the map: 64 columns of 25 codes, from the top; at $4000, past",
            "; the ghost byte at $3FFF that the program sets to 0",
            "!if * > $3fff { !error \"the code reaches the ghost byte\" }",
            L("", "* = $4000")]
    addr = [f"map+{ROWS * k}" if k else "map" for k in range(MAP_COLUMNS)]
    out += table_rows("maplo", "<", addr, 5) + table_rows("maphi", ">", addr, 5)
    for k, col in enumerate(cols):
        out += byte_rows("map" if k == 0 else "", col, per=13)
    if colour:
        out += ["; ---- the colours, column after column, right after the codes"]
        for k, cc in enumerate(colour_of):
            out += byte_rows("", cc, per=13)
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- vscroll

def line_images():
    """the rows of text that come up from below: LINE nn and a block that
    moves along"""
    out = []
    for n in range(LINE_IMAGES):
        r = [SPACE] * 40
        t = screen_codes(f"LINE {n:02d}")
        r[1:1 + len(t)] = t
        r[12 + (n * 7) % 27] = BLOCK
        out.append(r)
    return out


def vscroll():
    imgs = line_images()
    out = head("vscroll", "lines of text moving up, one pixel a frame: YSCROLL, 24 "
               "rows, and a copy of 960 bytes every eighth frame; a grey bar in the "
               f"border from line {BAR_FROM}, which the bad lines move")
    out += [L("BAR", f"= {BAR}", "dark grey"),
            L("lineidx", f"= ${MAPIDX:02x}", "the next row of text to come in"), ""]
    out += setup()
    out += [L("", "ldx #0", "rows 0-24: lines 0-24"),
            L("-", "txa"), L("", "jsr newrow", "line x into row 24..."),
            L("", "cpx #24"), L("", "beq +"), L("", "jsr up", "...and up a row, but the last"),
            L("", "inx"), L("", "jmp -"),
            L("+", "lda #25", "the next line: 25"), L("", "sta lineidx"),
            L("", "lda #7", "YSCROLL 7"), L("", "sta scroll"),
            L("", "lda #$17", "screen on, 24 rows, YSCROLL 7"),
            L("", "sta CTRL1"),
            L("", "lda #$c8", "40 columns"), L("", "sta CTRL2")]
    out += go("irqbar", BAR_FROM, [L("", "lda #BAR", "A and X wait for the bar's "
                                     "two handlers"), L("", "ldx #BORDER_COLOUR")])
    out += hold()
    out += ["", f"; ---- line {BAR_FROM}: the bar's first store, before anything else",
            L("irqbar", "sta BORDER", "A is BAR: the main program keeps it"),
            L("", "pha"),
            L("", "lda #<irqend", f"next: line {BAR_TO}"),
            L("", "sta $fffe"), L("", "lda #>irqend"), L("", "sta $ffff"),
            L("", f"lda #{BAR_TO}"), L("", "sta RASTER"),
            L("", "lda #1", "the interrupt answered"), L("", "sta IRR"),
            L("", "pla"), L("", "rti"),
            "", f"; ---- line {BAR_TO}: the bar ends",
            L("irqend", "stx BORDER", "X is the border's colour"),
            L("", "pha"),
            L("", "lda #<irq", f"next: line {COPY_LINE}"),
            L("", "sta $fffe"), L("", "lda #>irq"), L("", "sta $ffff"),
            L("", f"lda #{COPY_LINE}"), L("", "sta RASTER"),
            L("", "lda #1", "the interrupt answered"), L("", "sta IRR"),
            L("", "pla"), L("", "rti"),
            "", f"; ---- line {COPY_LINE}, below the window: YSCROLL, and every eighth "
            "frame the copy",
            L("irq", "pha"), L("", "txa"), L("", "pha"), L("", "tya"), L("", "pha"),
            L("", "lda #<irqbar", f"next: line {BAR_FROM}"),
            L("", "sta $fffe"), L("", "lda #>irqbar"), L("", "sta $ffff"),
            L("", f"lda #{BAR_FROM}"), L("", "sta RASTER"),
            L("", "lda #1", "the interrupt answered"), L("", "sta IRR")]
    out += count()
    out += [L("", "dec scroll", "one line further up"),
            L("", "bmi +", "past 0: the coarse step"),
            L("", "jmp fine"),
            L("+", "lda #7", "YSCROLL 7..."),
            L("", "sta scroll"),
            L("", "ora #$10", "...screen on, 24 rows"),
            L("", "sta CTRL1", "...for the next frame"),
            L("copy", "jsr up", "the screen a row up"),
            L("", "lda lineidx", "the next line into row 24"),
            L("", "jsr newrow"),
            L("copied", "inc lineidx"),
            L("", "lda lineidx"),
            L("", f"and #{LINE_IMAGES - 1}"),
            L("", "sta lineidx"),
            L("", "jmp out"),
            L("fine", "lda scroll", "no copy: YSCROLL only"),
            L("", "ora #$10"), L("", "sta CTRL1"),
            L("out", "pla"), L("", "tay"), L("", "pla"), L("", "tax"), L("", "pla"),
            L("", "rti"),
            "", "; ---- rows 1-24 to rows 0-23, written out"]
    up = [L("up", f"lda {row(1)}", "row 1 to row 0")]
    first = True
    for r in range(ROWS - 1):
        for c in range(40):
            if first:
                up += [L("", f"sta {row(0)}")]
                first = False
                continue
            up += [L("", f"lda {row(r + 1)}+{c}" if c else f"lda {row(r + 1)}",
                     f"row {r + 1} to row {r}" if c == 0 else ""),
                   L("", f"sta {row(r)}+{c}" if c else f"sta {row(r)}")]
    out += up + [L("", "rts")]
    out += ["", "; ---- text line A into row 24",
            L("newrow", "tay", "the line..."),
            L("", "lda imglo,y", "...where its 40 codes are"),
            L("", "sta $fb"), L("", "lda imghi,y"), L("", "sta $fc"),
            L("", "ldy #39"),
            L("-", "lda ($fb),y"), L("", f"sta {row(24)},y"),
            L("", "dey"), L("", "bpl -"), L("", "rts"), ""]
    addr = [f"images+{40 * k}" if k else "images" for k in range(LINE_IMAGES)]
    out += table_rows("imglo", "<", addr, 4) + table_rows("imghi", ">", addr, 4)
    for k, im in enumerate(imgs):
        out += byte_rows("images" if k == 0 else "", im, per=14)
    return "\n".join(out) + "\n"


PROGRAMS = ["bands", "bands40", "scroller", "coarse", "unrolled", "columns", "colours",
            "stuck", "wrongway", "rightway", "vscroll"]


def source(name):
    if name in ("bands", "bands40"):
        return bands(name == "bands40")
    if name == "scroller":
        return scroller()
    if name in COARSE:
        return coarse(name)
    if name == "vscroll":
        return vscroll()
    raise KeyError(name)


def sources():
    return {f"{n}.asm": source(n) for n in PROGRAMS}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for f, text_ in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text_)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
