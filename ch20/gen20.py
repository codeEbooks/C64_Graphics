#!/usr/bin/env python3
"""gen20.py -- the sources of chapter 20, "Split screens: two modes, two
character sets, one frame".

    python3 gen20.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The programs:

    split.asm     20.1: a hires bitmap in rows 0-17 and text in rows 18-24,
                  one screen for both; the handler on line 194, the last
                  line of row 17, waits for the right border and there
                  stores $D011 and $D018; a second interrupt, on line 20,
                  puts the bitmap back
    dirty.asm     20.3: the same handler without its wait: the two stores
                  land in the middle of line 194
    gap.asm       20.3: dirty.asm's handler under a picture whose last row is
                  empty and coloured like the text below it
    sets.asm      20.2: two screens and two character sets: a bold set made
                  from the ROM's for rows 0-11, the ROM's own for rows
                  12-24; one store to $D018, in the border of line 146
    midrow.asm    20.2: the same store on line 150, inside row 12
    short.asm     20.4: a short white bar on 40 lines of the frame, one
                  interrupt each; the main program is a JMP to itself
    long.asm      the same bars, the main program a loop of instructions
                  of two to seven cycles
    panel.asm     20.5: chapter 10's tiles in multicolour above, a panel of
                  hires text below, with its own background, its own set
                  and colours 8-15; the frame skeleton of chapter 19 on
                  line 251 moves a sprite and counts the frames
    cross.asm     20.6: four multicolour sprites across sets.asm's cut, with
                  $D021, $D025 and $D026 changed there
    cross2.asm    the same cut moved inside the row, the three values
                  loaded before the wait
    badcut.asm    Where it breaks: sets.asm with its interrupt on line 147,
                  the bad line of row 12

Every program ends its setting up at `done`, where the monitor saves the
RAM, Color RAM, the VIC-II's registers and CIA 2's ports (chapter 11's
done11), and turns its interrupts on after it.
"""
import os
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _d in ("tools", "ch08", "ch09", "ch10", "ch11", "ch16", "ch19"):
    sys.path.insert(0, os.path.join(ROOT, _d))
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402
import gen19 as G19             # noqa: E402

A, HEAD, quiet, text, say = G8.A, G8.HEAD, G8.quiet, G8.text, G8.say
asm_line = G8.asm_line
done20 = G11.done11

BLACK, WHITE, DGREY, GREY, LGREY = 0, 1, 11, 12, 15


def row_line(row):
    """the first line of a row of the text screen: YSCROLL 3 (chapter 5)"""
    return 51 + 8 * row


def bad_line(line):
    return 51 <= line <= 250 and line & 7 == 3


# --- the cut: where the handler stores, and when --------------------------------------
ENTRY = 13                       # pha txa pha tya pha: A, X and Y saved
ACK = 6                          # lda #1, sta $d019
LOADS = 3 + 4                    # ldx phase, lda table,x: the first value


def wait_cycles(n):
    return 0 if n == 0 else 2 + 5 * n - 1


def first_store(n, two=True):
    """the cycles from the handler's first instruction to the end of its first
    store (the cycle the monitor prints): what cut_handler's code adds up"""
    return ENTRY + ACK + wait_cycles(n) + LOADS + (4 if two else 0) + 4


TOP = 20                         # the second interrupt: the upper border
FIRST_CYCLE = 9                  # chapter 19: a handler's first instruction, $FFFE, at 9-11
BORDER_CYCLE = 57                # the right border's first cycle: pixel 8 x 57 = 456
BA_CYCLE = 12                    # on a bad line the chip stops the processor from here


def wait_for(two):
    """the shortest wait that puts the first store in the right border, when
    the handler starts at its earliest"""
    n = 0
    while FIRST_CYCLE + first_store(n, two) < BORDER_CYCLE:
        n += 1
    return n



# --- 20.1 and 20.3: split, dirty, gap ---------------------------------------------------
PICTURE_ROWS = 18                # the bitmap: rows 0-17, lines 51-194
CUT = row_line(PICTURE_ROWS) - 1  # 194: the last line of the picture
TEXT_BACK = DGREY                # $D021 under the text: hires bitmap mode never uses it
TEXT_INK = LGREY
PICTURE_COLOURS = 0x10           # white ink on black paper
GAP_COLOURS = 0x10 | TEXT_BACK   # gap.asm, row 17: white on the text's dark grey
CTRL1_BITMAP, MEMPTR_BITMAP = G11.CTRL1_BITMAP, G11.MEMPTR_BITMAP     # $3b, $18
CTRL1_TEXT, MEMPTR_TEXT = 0x1B, 0x15                                 # ROM set 1 at $1000
assert not bad_line(CUT) and bad_line(CUT + 1)

SUN = (262, 34, 16)


def picture_lines(bottom):
    """a frame, hills, a road: (x0, y0, x1, y1) for gen11's line"""
    frame = [(0, 0, 319, 0), (319, 0, 319, bottom), (319, bottom, 0, bottom),
             (0, bottom, 0, 0)]
    hills = [(0, 104), (48, 60), (92, 92), (148, 30), (206, 96), (252, 70), (319, 100)]
    ridge = [(*a, *b) for a, b in zip(hills, hills[1:])]
    road = [(150, bottom, 156, 100), (196, bottom, 166, 100)]
    return frame + ridge + road


# rows of text: (label, row, text), printed at column 1
SPLIT_ROWS = [("t1", 19, "split.prg: a bitmap above line 195,"),
              ("t2", 20, "text below it: one screen for both."),
              ("t3", 22, "you stand at the foot of the hills."),
              ("t4", 23, "a road runs north, into the pass.")]
DIRTY_ROWS = [("t1", 19, "dirty.prg: the same two stores,"),
              ("t2", 20, "without the wait: in line 194."),
              ("t3", 22, "you stand at the foot of the hills."),
              ("t4", 23, "a road runs north, into the pass.")]
GAP_ROWS = [("t1", 19, "gap.prg: dirty.prg's handler, and"),
            ("t2", 20, "an empty row at the picture's foot."),
            ("t3", 22, "you stand at the foot of the hills."),
            ("t4", 23, "a road runs north, into the pass.")]

# --- 20.2 and Where it breaks: sets, midrow, badcut ----------------------------------
SCREEN2 = 0x2C00                 # bank 0: $D018 bits 4-7 = 11
BOLD = 0x3000                    # the bold set: $D018 bits 1-3 = 6
SETS_ROW = 12                    # the cut: rows 0-11 above, 12-24 below
MEMPTR_TOP = 0x10 | (BOLD // 0x800) << 1                     # $1c
MEMPTR_LOW = (SCREEN2 // 0x400) << 4 | 0x04 | 0x01           # $b5: ROM set 1
SETS_CUT = row_line(SETS_ROW) - 1                            # 146
MIDROW_CUT = row_line(SETS_ROW) + 3                          # 150: inside row 12
BADCUT = row_line(SETS_ROW)                                  # 147: the bad line itself
assert MEMPTR_TOP == 0x1C and MEMPTR_LOW == 0xB5
assert not bad_line(SETS_CUT) and not bad_line(MIDROW_CUT) and bad_line(BADCUT)
TOP_INK, LOW_INK = WHITE, LGREY
LOW_PART = 40 * (25 - SETS_ROW) // 4         # Color RAM below the cut, in four parts
assert 4 * LOW_PART == 40 * (25 - SETS_ROW) and LOW_PART < 256


SETS_NOTES = {"sets": ["$d018 = $b5 from row 12:", "one store, in the border of",
                       f"line {SETS_CUT}, changes both."],
              "midrow": [f"$d018 = $b5 from line {MIDROW_CUT + 1}: the",
                         "set at once, the screen only",
                         f"at row {SETS_ROW + 1}'s bad line, {row_line(SETS_ROW + 1)}."],
              "badcut": [f"$d018 = $b5 on line {BADCUT}, the",
                         f"bad line: row {SETS_ROW}'s codes are",
                         "read before the store."]}


def screen_rows(n, name):
    """the 25 rows of screen n: every row says where it is; the rows meant to
    be seen carry the text"""
    note = SETS_NOTES[name]
    shown = {1: {1: "the top: screen 1 at $0400,",
                 2: "a bold set at $3000, made from",
                 3: "the rom's own at the start.",
                 5: "$d018 = $1c in rows 0-11."},
             2: {14: "the bottom: screen 2 at $2c00,",
                 15: "the rom's own set, at $1000.",
                 17: note[0], 18: note[1], 19: note[2]}}[n]
    out = []
    for r in range(25):
        if r in shown:
            assert len(shown[r]) <= 39, shown[r]
            s = " " + shown[r]
        else:
            s = f" screen {n}, row {r}"
        out.append(s.ljust(40)[:40])
    return out


# --- 20.4: short, long ------------------------------------------------------------------
BARS = list(range(89, 246, 4))   # lines 8k + 1 and 8k + 5: never a bad line, nor the next
BAR_STEP = 4
assert all(not bad_line(b) and not bad_line(b + 1) for b in BARS)
BAR_COLOUR = WHITE


def head(name, what):
    L = textwrap.wrap(f"{name}.asm -- chapter 20: {' '.join(what)}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    return L + [HEAD.rstrip("\n")]


ZP_ADDR = {"phase": 0x30, "barline": 0x31, "count": 0x32, "frames": 0x33, "xpos": 0x35}

ZP = """
; ---- zero page: the chapter's own, from $30
phase   = $30                   ; which of the handler's lines comes next
barline = $31                   ; short, long: the next bar's line
count   = $32                   ; long: the main program's counter
frames  = $33                   ; panel: frames since the start, 16 bits
xpos    = $35                   ; panel: the sprite's X, 16 bits
"""

for _name, _addr in ZP_ADDR.items():
    assert f"{_name:<8}= ${_addr:02x}" in ZP, _name


def titles(rows):
    L = []
    for label, row, t in rows:
        assert 1 + len(t) <= 40, t
        L += say(label, row, 1)
    return L


def texts(rows):
    L = []
    for label, _row, t in rows:
        L += text(label, t)
    return L


PAINT = """
; ---- paint: every cell of Color RAM in the colour in A
paint   ldx #0
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x       ; $2e8 + 255 = 999
        inx
        bne -
        rts
"""


PRELOAD = 3 + 4 + 3 + 4 + 4 + 2 + 4   # ldx lda pha ldy lda tax pla: the three values


def cut_handler(stores, lines, wait=True, work=None, preload=False):
    """one handler for two lines. stores: [(register, (value at the first
    line, at the second)), ...], one to three; the handler loads the first
    two into A and Y before it stores, and the third between its stores.
    preload: all three into A, Y and X first, then a wait of NOPs, then
    three stores in twelve cycles"""
    assert 1 <= len(stores) <= 3
    tabs = ("first", "second", "third")
    if preload:
        assert len(stores) == 3
        return preload_handler(stores, lines, tabs)
    wait = wait_for(len(stores) > 1) if wait else 0
    last = FIRST_CYCLE + 2 + first_store(wait, len(stores) > 1) + 4 * (len(stores) > 1) \
        + 8 * (len(stores) > 2)
    assert not wait or last < 63 + BA_CYCLE, last      # the latest store, before the bad line
    L = G19.hardware_entry(x=True, y=True)
    L += A(("", "lda #1", "acknowledged"), ("", "sta IRR"))
    if wait:
        L += A(("", f"ldx #{wait}", f"the wait: {wait_cycles(wait)} cycles, into the border"),
               ("-", "dex"), ("", "bne -"))
    L += A(("", "ldx phase", f"0: line {lines[0]}, 1: line {lines[1]}"),
           ("", f"lda {tabs[0]},x", f"the new {stores[0][0]}..."))
    if len(stores) > 1:
        L += A(("", f"ldy {tabs[1]},x", f"...and {stores[1][0]}"))
    L += A(("", f"sta {stores[0][0]}", "the stores"))
    if len(stores) > 1:
        L += A(("", f"sty {stores[1][0]}"))
    if len(stores) > 2:
        L += A(("", f"lda {tabs[2]},x"), ("", f"sta {stores[2][0]}"))
    L += A(("", "txa", "the other line, for next time"), ("", "eor #1"), ("", "sta phase"),
           ("", "tax"), ("", "lda lines,x"), ("", "sta RASTER"))
    if work:
        L += A(("", "txa", f"after line {lines[1]}: the frame's work"), ("", "bne out"),
               ("", f"jsr {work}"))
    L += G19.hardware_exit(x=True, y=True)
    L += A(("nmi", "rti", "RESTORE: back at once"))
    L += [asm_line("lines", f"!byte {lines[0]}, {lines[1]}", "the handler's two lines")]
    for tab, (reg, vals) in zip(tabs, stores):
        L += [asm_line(tab, "!byte " + ", ".join(f"${v:02x}" for v in vals),
                       f"{reg} from each line")]
    return L


def preload_handler(stores, lines, tabs):
    nops = 0
    while FIRST_CYCLE + ENTRY + ACK + PRELOAD + 2 * nops + 4 < BORDER_CYCLE:
        nops += 1
    L = G19.hardware_entry(x=True, y=True)
    L += A(("", "lda #1", "acknowledged"), ("", "sta IRR"),
           ("", "ldx phase", f"0: line {lines[0]}, 1: line {lines[1]}"),
           ("", f"lda {tabs[0]},x", f"the new {stores[0][0]}..."), ("", "pha"),
           ("", f"ldy {tabs[1]},x", f"...{stores[1][0]}..."),
           ("", f"lda {tabs[2]},x", f"...and {stores[2][0]}"), ("", "tax"), ("", "pla"))
    L += A(*[("", "nop", f"the wait: {2 * nops} cycles" if k == 0 else "") for k in range(nops)])
    L += A(("", f"sta {stores[0][0]}", "three stores, twelve cycles"),
           ("", f"sty {stores[1][0]}"), ("", f"stx {stores[2][0]}"),
           ("", "lda phase", "the other line, for next time"), ("", "eor #1"), ("", "sta phase"),
           ("", "tax"), ("", "lda lines,x"), ("", "sta RASTER"))
    L += G19.hardware_exit(x=True, y=True)
    L += A(("nmi", "rti", "RESTORE: back at once"))
    L += [asm_line("lines", f"!byte {lines[0]}, {lines[1]}", "the handler's two lines")]
    for tab, (reg, vals) in zip(tabs, stores):
        L += [asm_line(tab, "!byte " + ", ".join(f"${v:02x}" for v in vals),
                       f"{reg} from each line")]
    return L


def program(L, parts, data=()):
    L = L + list(data) + [G8.routines(*parts).rstrip("\n")]
    return "\n".join(L) + "\n"


# --- 20.1, 20.3: the picture and the text ----------------------------------------------
def picture_program(name, rows, what, wait, gap=False):
    bottom = 8 * PICTURE_ROWS - 1 - (8 if gap else 0)
    L = head(name, what)
    L += [f"BITMAP  = ${G11.BITMAP:04x}", G11.ZP.strip("\n"), ZP.strip("\n")]
    L += G11.start(PICTURE_COLOURS, GREY)
    for x0, y0, x1, y1 in picture_lines(bottom):
        L += G11.line_to(x0, y0, x1, y1)
    cx, cy, r = SUN
    L += A(("", f"lda #<{cx}", f"the sun: ({cx}, {cy}), radius {r}"), ("", "sta cxl"),
           ("", f"lda #>{cx}"), ("", "sta cxh"), ("", f"lda #{cy}"), ("", "sta cy"),
           ("", f"lda #{r}"), ("", "sta rad"), ("", "jsr circle"))
    first = 40 * PICTURE_ROWS
    L += A(("", "lda #$20", f"rows {PICTURE_ROWS}-24 of the screen: spaces"),
           ("", f"ldx #{(1000 - first) // 2}"),
           ("-", f"sta SCREEN+{first - 1},x"), ("", f"sta SCREEN+{first - 1 + (1000 - first) // 2},x"),
           ("", "dex"), ("", "bne -"),
           ("", f"lda #{TEXT_INK}", f"the text's colour: {TEXT_INK}"), ("", "jsr paint"))
    if gap:
        last = 40 * (PICTURE_ROWS - 1)
        L += A(("", "ldx #39", f"row {PICTURE_ROWS - 1}: the colours of the text below it"),
               ("-", f"lda #${GAP_COLOURS:02x}", f"paper {TEXT_BACK}, as $D021"),
               ("", f"sta SCREEN+{last},x"),
               ("", f"lda #{TEXT_BACK}", f"Color RAM {TEXT_BACK}, as $D021"),
               ("", f"sta COLRAM+{last},x"), ("", "dex"), ("", "bpl -"))
    L += A(("", f"lda #{TEXT_BACK}", "the text's background: no bitmap uses it"),
           ("", "sta BACKGROUND"))
    L += titles(rows)
    L += A(("", "lda #0"), ("", "sta phase"))
    L += G19.hardware_hook()
    L += done20(hang=False)
    L += G19.raster_on(CUT)
    L += A(("", "cli", "the processor listens"), ("hold", "jmp hold", "and does nothing else"))
    L += ["", f"; ---- the handler: line {CUT}, text from line {CUT + 1}; line {TOP}, the bitmap"]
    L += cut_handler([("CTRL1", (CTRL1_TEXT, CTRL1_BITMAP)),
                      ("MEMPTR", (MEMPTR_TEXT, MEMPTR_BITMAP))], (CUT, TOP), wait)
    L += texts(rows)
    L += ["", "dot     = plot                  ; every pixel through plot"]
    return program(L, (PAINT, G11.BMON, G11.CLEAR, G11.PLOT, G11.LINE, G11.SPAN, G11.CIRCLE,
                       G11.TABLES, G8.ROWS, G8.PRINT))


def split_asm():
    return picture_program("split", SPLIT_ROWS, [
        f"a hires bitmap in rows 0-{PICTURE_ROWS - 1}, text in rows {PICTURE_ROWS}-24, one",
        "screen for both: the colours of the picture's cells and the codes of",
        f"the text. The handler on line {CUT}, the picture's last, waits until the",
        "beam is in the right border, and there stores $D011 and $D018; on line",
        f"{TOP}, in the upper border, it puts the bitmap back."], True)


def dirty_asm():
    return picture_program("dirty", DIRTY_ROWS, [
        "split.asm without the wait: the handler stores $D011 and $D018 as soon",
        f"as it can, in the middle of line {CUT}."], False)


def gap_asm():
    return picture_program("gap", GAP_ROWS, [
        "dirty.asm's handler, its stores in the middle of line", f"{CUT}, under a",
        f"picture whose last row, {PICTURE_ROWS - 1}, is empty: paper {TEXT_BACK} as $D021,",
        f"and Color RAM {TEXT_BACK}."], False, gap=True)


# --- 20.2: sets, midrow; Where it breaks: badcut -----------------------------------------
BOLDEN = f"""
; ---- bolden: the ROM's set 1, 2 KB, to ${BOLD:04x}, every row ORed with itself
; ---- moved one pixel right: each stroke two pixels wide. The ROM is in
; ---- only while the interrupts are off
bolden  lda #$33                ; the character ROM at $D000, the I/O out
        sta $01
        ldx #0
-       !for p, 0, 7 {{
        lda $d000 + p * $100,x
        lsr                     ; the row moved one pixel right...
        ora $d000 + p * $100,x  ; ...over itself
        sta ${BOLD:04x} + p * $100,x
        }}
        inx
        bne -
        lda #$37                ; the I/O back
        sta $01
        rts
"""

SCREENS = f"""
; ---- screens: the two screens, 1,000 bytes each, from scr1 and scr2
screens ldx #250
-       !for p, 0, 3 {{
        lda scr1 - 1 + p * 250,x
        sta SCREEN - 1 + p * 250,x
        lda scr2 - 1 + p * 250,x
        sta ${SCREEN2:04x} - 1 + p * 250,x
        }}
        dex
        bne -
        rts
"""


def screen_data(label, rows):
    L = [f"{label}"]
    for r in rows:
        L.append(asm_line("", f'!scr "{r}"'))
    return L


def sets_program(name, line, wait, what):
    L = head(name, what)
    L += [ZP.strip("\n")]
    L += quiet()
    L += A(("", "jsr bolden", f"the bold set at ${BOLD:04x}"),
           ("", "jsr screens", "screen 1 at $0400, screen 2 at $2c00"),
           ("", f"lda #{TOP_INK}", f"Color RAM, one for both: rows 0-{SETS_ROW - 1} white"),
           ("", "jsr paint"),
           ("", f"ldx #{LOW_PART}"), ("", f"lda #{LOW_INK}", f"rows {SETS_ROW}-24 light grey"),
           *[("-" if k == 0 else "", f"sta COLRAM+{40 * SETS_ROW - 1 + k * LOW_PART},x")
             for k in range(4)],
           ("", "dex"), ("", "bne -"),
           ("", f"lda #{BLACK}"), ("", "sta BACKGROUND"), ("", f"lda #{GREY}"),
           ("", "sta BORDER"),
           ("", f"lda #${CTRL1_TEXT:02x}", "the screen on: 25 rows, YSCROLL 3"),
           ("", "sta CTRL1"),
           ("", f"lda #${MEMPTR_TOP:02x}", "screen 1, the bold set"), ("", "sta MEMPTR"),
           ("", "lda #0"), ("", "sta phase"))
    L += G19.hardware_hook()
    L += done20(hang=False)
    L += G19.raster_on(line)
    L += A(("", "cli", "the processor listens"), ("hold", "jmp hold", "and does nothing else"))
    L += ["", f"; ---- the handler: line {line}, screen 2 and the ROM's set; line {TOP}, back"]
    L += cut_handler([("MEMPTR", (MEMPTR_LOW, MEMPTR_TOP))], (line, TOP), wait)
    data = ["", "; ---- the two screens: every row says which it is"]
    data += screen_data("scr1", screen_rows(1, name)) + screen_data("scr2", screen_rows(2, name))
    return program(L, (PAINT, BOLDEN, SCREENS), data)


def sets_asm():
    return sets_program("sets", SETS_CUT, True, [
        f"two screens and two character sets: screen 1 at $0400 with a bold set at",
        f"${BOLD:04x}, made from the ROM's, in rows 0-{SETS_ROW - 1}; screen 2 at",
        f"${SCREEN2:04x} with the ROM's own set in rows {SETS_ROW}-24. One store to $D018, in",
        f"the right border of line {SETS_CUT}, changes both; on line {TOP} it changes them",
        "back."])


def midrow_asm():
    return sets_program("midrow", MIDROW_CUT, True, [
        f"sets.asm with its store on line {MIDROW_CUT}, inside row {SETS_ROW}: the set changes",
        "on the next line, the screen only on the next bad line."])


def badcut_asm():
    return sets_program("badcut", BADCUT, False, [
        f"Where it breaks: sets.asm with its interrupt on line {BADCUT}, the bad line of",
        f"row {SETS_ROW}, and no wait: the chip has already read row {SETS_ROW}'s codes",
        "when the store comes."])


# --- 20.4: short, long ------------------------------------------------------------------
SHORT_ROWS = [("t1", 1, f"short.prg: a bar on {len(BARS)} lines, the"),
              ("t2", 2, "main program a jmp to itself")]
LONG_ROWS = [("t1", 1, f"long.prg: a bar on {len(BARS)} lines, the"),
             ("t2", 2, "main program 2 to 7 cycles a step")]


def bars_program(name, rows, main, what):
    L = head(name, what)
    L += [ZP.strip("\n")]
    L += quiet()
    L += A(("", f"lda #{BLACK}"), ("", "sta BACKGROUND"), ("", f"lda #{GREY}"),
           ("", "sta BORDER"), ("", "lda #$20", "a clear screen..."), ("", "ldx #0"),
           ("-", "sta SCREEN,x"), ("", "sta SCREEN+$100,x"), ("", "sta SCREEN+$200,x"),
           ("", "sta SCREEN+$2e8,x"), ("", "inx"), ("", "bne -"),
           ("", f"lda #{LGREY}", "...its letters light grey"), ("", "jsr paint"),
           ("", f"lda #${CTRL1_TEXT:02x}"), ("", "sta CTRL1"),
           ("", f"lda #${MEMPTR_TEXT:02x}"), ("", "sta MEMPTR"))
    L += titles(rows)
    L += A(("", f"lda #{BARS[0]}", "the first bar's line"), ("", "sta barline"),
           ("", "lda #0"), ("", "sta count"))
    L += G19.hardware_hook()
    L += done20(hang=False)
    L += G19.raster_on(BARS[0])
    L += A(("", "cli", "the processor listens"))
    L += main
    L += ["", f"; ---- the handler: a white bar, then the next line, {BAR_STEP} on"]
    L += A(("irq", "pha", "the handler saves A"),
           ("", "lda #1", "acknowledged"), ("", "sta IRR"),
           ("", f"lda #{BAR_COLOUR}", "the bar starts..."), ("", "sta BACKGROUND"),
           ("", f"lda #{BLACK}", "...and ends, six cycles on"), ("", "sta BACKGROUND"),
           ("", "lda barline", "the next line"), ("", "clc"), ("", f"adc #{BAR_STEP}"),
           ("", f"cmp #{BARS[-1] + 1}", f"past {BARS[-1]}..."), ("", "bcc +"),
           ("", f"lda #{BARS[0]}", f"...back to {BARS[0]}"),
           ("+", "sta barline"), ("", "sta RASTER"),
           ("out", "pla"), ("back", "rti"))
    L += A(("nmi", "rti", "RESTORE: back at once"))
    L += texts(rows)
    return program(L, (PAINT, G8.ROWS, G8.PRINT))


def short_asm():
    return bars_program("short", SHORT_ROWS,
                        A(("hold", "jmp hold", "the main program: three cycles, again and again")),
                        [f"an interrupt on {len(BARS)} lines, {BARS[0]} to {BARS[-1]}, {BAR_STEP} apart:",
                         "each handler draws a short white bar and sets the next line. The main",
                         "program is a JMP to itself."])


def long_asm():
    main = A(("hold", "inc count", "the main program: 5 cycles..."),
             ("", "ldx count", "3"), ("", "inc $c000,x", "7"), ("", "nop", "2"),
             ("", "lda $c000,x", "4"), ("", "jmp hold", "3"))
    return bars_program("long", LONG_ROWS, main,
                        ["short.asm with another main program: a loop of instructions of",
                         "two to seven cycles."])


# --- 20.5: panel ---------------------------------------------------------------------------
import gen09 as G9              # noqa: E402
import gen10 as G10             # noqa: E402
import gen16 as G16             # noqa: E402
import glyphs as GL             # noqa: E402

PANEL_ROW = 20                   # the panel: rows 20-24
PANEL_CUT = row_line(PANEL_ROW) - 1                          # 210
FRAME_LINE = 251                 # chapter 19's skeleton: the first line of the lower border
PLAY_ROWS = range(2, 12)         # chapter 9's tile rows that fill rows 0-19
PANEL_BACK, PANEL_INK, PANEL_COUNT = DGREY, LGREY, WHITE
CTRL2_PLAY, CTRL2_PANEL = 0x18, 0x08                         # MCM on, 40 columns / MCM off
MEMPTR_PLAY = G9.MEMPTR_SET                                  # $1c: chapter 9's set at $3000
SHAPES = 0x2000                  # the sprites: block 128 on
BALL_BLOCK, STRIPES_BLOCK = 128, 129
BALL_Y = row_line(16) - 22       # the ball's lowest row on the line above the grass
X_START, X_END = 24, 343
COUNT_AT = (24, 8)               # the frames, printed by dec16: row, column
PANEL_ROWS = [("t1", 21, "panel.prg: hires text, colours 8-15,"),
              ("t2", 22, "its own background, the rom's set."),
              ("t3", 24, "frames")]
assert not bad_line(PANEL_CUT) and bad_line(PANEL_CUT + 1)
assert MEMPTR_PLAY == 0x1C
assert all(not bad_line(x) for x in (FRAME_LINE, FRAME_LINE + 1))


def play_map():
    return [G9.TMAP[r] for r in PLAY_ROWS]


def play_draw():
    rows = len(PLAY_ROWS)
    return A(("draw", "lda #<play", f"{20 * rows} tiles, row after row"), ("", "sta $0a"),
             ("", "lda #>play"), ("", "sta $0b"),
             ("", "lda #0"), ("", "sta $08", "the tile row"),
             ("trow", "lda #0"), ("", "sta $09", "the tile column"),
             ("tcol", "ldy #0"), ("", "lda ($0a),y", "the next tile of the map"),
             ("", "ldx $08"), ("", "ldy $09"), ("", "jsr tile"),
             ("", "inc $0a"), ("", "bne +"), ("", "inc $0b"),
             ("+", "inc $09"), ("", "lda $09"), ("", "cmp #20"), ("", "bne tcol"),
             ("", "inc $08"), ("", "lda $08"), ("", f"cmp #{rows}"), ("", "bne trow"))


def frame_work():
    """the frame's work, on line 251: the frames counted and printed, the
    ball one pixel right"""
    row, col = COUNT_AT
    return A(("frame", "inc frames", "one frame more"), ("", "bne +"), ("", "inc frames+1"),
             ("+", "lda frames"), ("", "sta $02"), ("", "lda frames+1"), ("", "sta $03"),
             ("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", "jsr at"),
             ("", "jsr dec16", "printed in the panel"),
             ("", "inc xpos", "the ball one pixel right"), ("", "bne +"), ("", "inc xpos+1"),
             ("+", "lda xpos+1"), ("", "beq +", "below 256: no wrap"),
             ("", "lda xpos"), ("", f"cmp #<{X_END + 1}"), ("", "bcc +"),
             ("", f"lda #{X_START}", f"past {X_END}: back to {X_START}"), ("", "sta xpos"),
             ("", "lda #0"), ("", "sta xpos+1"),
             ("+", "lda xpos"), ("", "sta SP0X"),
             ("", "lda MSIGX", "the ninth bit of X"), ("", "and #$fe"),
             ("", "ora xpos+1"), ("", "sta MSIGX"), ("", "rts"))


def shapes_text():
    out = ["; shapes.txt -- chapter 20: the ball of chapter 16, block "
           f"{BALL_BLOCK}, and a sprite of three stripes,",
           f"; block {STRIPES_BLOCK}, at ${SHAPES:04x} in bank 0. Drawn by gen20.py, not by hand;",
           "; tools/sprites.py turns it into shapes.bin. The stripes: $D025, its own",
           "; colour and $D026, four pairs each.",
           f"shared {CROSS_TOP[1]} {CROSS_TOP[2]}", "",
           f"sprite {BALL_BLOCK} ball", *G16.ball_rows(), "",
           f"sprite {STRIPES_BLOCK} stripes colour {CROSS_OWN}", *(["aaaa####bbbb"] * 21), ""]
    return "\n".join(out)


def panel_asm():
    L = head("panel", [
        f"chapter 9's hall in chapter 10's multicolour tiles in rows 0-{PANEL_ROW - 1}, and a",
        f"panel of hires text in rows {PANEL_ROW}-24, with its own background, the ROM's set",
        f"and colours 8-15. The handler on line {PANEL_CUT} stores $D016, $D018 and $D021 in",
        f"the border; on line {FRAME_LINE}, chapter 19's frame skeleton, it puts the play area's",
        "back, counts the frame, prints it and moves the ball."])
    L += [f"SHAPES  = ${SHAPES:04x}", "POINTERS = SCREEN + $3f8        ; the sprite pointers",
          ZP.strip("\n")]
    L += quiet()
    L += A(("", "jsr page", "a clear screen"))
    L += G10.copy_and_put("mctiles", G10.MC_FIRST, len(G10.MC_GLYPHS),
                          "our multicolour glyphs over the PETSCII graphics")
    L += G10.multicolour_on(G10.SHARED)
    L += A(("", f"lda #{GREY}", "a grey border"), ("", "sta BORDER"))
    L += play_draw()
    first = 40 * PANEL_ROW
    L += A(("", "ldx #39", f"the panel: a line across row {PANEL_ROW}..."),
           ("-", "lda #$40", "the ROM's horizontal bar"), ("", f"sta SCREEN+{first},x"),
           ("", f"lda #{PANEL_INK}"), ("", f"sta COLRAM+{first},x"),
           ("", "dex"), ("", "bpl -"),
           ("", f"ldx #{40 * (25 - PANEL_ROW - 1) // 2}", "...light grey letters below it"),
           ("-", f"sta COLRAM+{first + 39},x"),
           ("", f"sta COLRAM+{first + 39 + 40 * (25 - PANEL_ROW - 1) // 2},x"),
           ("", "dex"), ("", "bne -"))
    L += titles(PANEL_ROWS)
    row, col = COUNT_AT
    L += A(("", "ldx #5", "the count in white"), ("", f"lda #{PANEL_COUNT}"),
           ("-", f"sta COLRAM+{40 * row + col - 1},x"), ("", "dex"), ("", "bne -"))
    L += A(("", f"lda #{BALL_BLOCK}", f"the ball: block {BALL_BLOCK}, X {X_START}, Y {BALL_Y}"),
           ("", "sta POINTERS"), ("", f"lda #{X_START}"), ("", "sta xpos"), ("", "sta SP0X"),
           ("", "lda #0"), ("", "sta xpos+1"), ("", "sta MSIGX"), ("", "sta frames"),
           ("", "sta frames+1"), ("", "sta phase"),
           ("", f"lda #{BALL_Y}"), ("", "sta SP0Y"), ("", f"lda #{WHITE}"), ("", "sta SP0COL"),
           ("", "lda #1"), ("", "sta SPENA"))
    L += G19.hardware_hook()
    L += done20(hang=False)
    L += G19.raster_on(PANEL_CUT)
    L += A(("", "cli", "the processor listens"), ("hold", "jmp hold", "and does nothing else"))
    L += ["", f"; ---- the handler: line {PANEL_CUT}, the panel from line {PANEL_CUT + 1}; "
          f"line {FRAME_LINE}, the", "; ---- play area again, and the frame's work"]
    L += cut_handler([("CTRL2", (CTRL2_PANEL, CTRL2_PLAY)),
                      ("MEMPTR", (MEMPTR_TEXT, MEMPTR_PLAY)),
                      ("BACKGROUND", (PANEL_BACK, G10.SHARED[0]))],
                     (PANEL_CUT, FRAME_LINE), work="frame")
    L += ["", f"; ---- frame: the work of a frame, from line {FRAME_LINE}"]
    L += frame_work()
    L += texts(PANEL_ROWS)
    L.append(G8.routines(G9.COPYROM, G9.PUT, G9.TILE, G8.PAGE, G8.ROWS, G8.PRINT).rstrip("\n"))
    L += G10.mc_tile_tables()
    L += ["play"] + sum((G9.byte_table("", r) for r in play_map()), [])
    L += [asm_line("mctiles", '!binary "mctiles.bin"',
                   f"{len(G10.MC_GLYPHS)} multicolour glyphs, made by tools/glyphs.py")]
    L += ["", "; ---- the sprites, made by tools/sprites.py from shapes.txt",
          "        * = SHAPES", '        !binary "shapes.bin"']
    return "\n".join(L) + "\n"


# --- 20.6: cross --------------------------------------------------------------------------
CROSS_TOP = (BLACK, LGREY, WHITE)        # $D021, $D025, $D026 above the cut
CROSS_LOW = (DGREY, BLACK, LGREY)        # and below it
CROSS_OWN = GREY
CROSS_CUT = SETS_CUT                     # 146: the last line of row 11
CROSS2_CUT = row_line(SETS_ROW) + 3      # 150: inside row 12, and no bad line after it
CROSS_X = [32, 96, 160, 224]             # four sprites, twice as wide and twice as tall
assert not bad_line(CROSS2_CUT) and not bad_line(CROSS2_CUT + 1)


def cross_rows(name, cut):
    return [("t1", 1, f"{name}.prg: four multicolour sprites"),
            ("t2", 2, f"across a cut on line {cut}: $d021,"),
            ("t3", 3, "$d025 and $d026 change there."),
            ("t4", 21, f"below the cut: background {CROSS_LOW[0]},"),
            ("t5", 22, f"the sprites' shared colours {CROSS_LOW[1]}, {CROSS_LOW[2]}.")]


def cross_asm():
    return cross_program("cross", CROSS_CUT, False, [
        f"{len(CROSS_X)} multicolour sprites across a cut on line {CROSS_CUT}, the last of row",
        f"{SETS_ROW - 1}. The handler stores $D021, $D025 and $D026 there, as panel.asm's does,",
        f"and puts them back on line {TOP}. The sprites, expanded: three stripes,",
        "$D025, their own colour and $D026."])


def cross2_asm():
    return cross_program("cross2", CROSS2_CUT, True, [
        f"cross.asm with its cut on line {CROSS2_CUT}, inside row {SETS_ROW}, where no bad line",
        "follows, and the three values loaded into A, Y and X before the wait."])


def cross_program(name, cut, preload, what):
    rows = cross_rows(name, cut)
    y = cut - 21                         # 21 lines above the cut, 21 below
    L = head(name, what)
    L += [f"SHAPES  = ${SHAPES:04x}", "POINTERS = SCREEN + $3f8        ; the sprite pointers",
          ZP.strip("\n")]
    L += quiet()
    L += A(("", "jsr page", "a clear screen, the ROM's set"),
           ("", f"lda #{CROSS_TOP[0]}"), ("", "sta BACKGROUND"),
           ("", f"lda #{GREY}"), ("", "sta BORDER"),
           ("", f"lda #{LGREY}", "light grey letters"), ("", "jsr paint"))
    L += titles(rows)
    enable = 0
    for n, x in enumerate(CROSS_X):
        L += A(("", f"lda #{STRIPES_BLOCK}", f"sprite {n}: X {x}, Y {y}"),
               ("", f"sta POINTERS+{n}"), ("", f"lda #{x}"), ("", f"sta SP0X+{2 * n}"),
               ("", f"lda #{y}"), ("", f"sta SP0Y+{2 * n}"),
               ("", f"lda #{CROSS_OWN}"), ("", f"sta SP0COL+{n}"))
        enable |= 1 << n
    L += A(("", f"lda #%{enable:08b}", "multicolour and expanded, all four"), ("", "sta SPMC"),
           ("", "sta SPEXPX"), ("", "sta SPEXPY"),
           ("", "sta SPENA"), ("", "lda #0"), ("", "sta MSIGX"),
           ("", f"lda #{CROSS_TOP[1]}"), ("", "sta SPMC0"), ("", f"lda #{CROSS_TOP[2]}"),
           ("", "sta SPMC1"), ("", "lda #0"), ("", "sta phase"))
    L += G19.hardware_hook()
    L += done20(hang=False)
    L += G19.raster_on(cut)
    L += A(("", "cli", "the processor listens"), ("hold", "jmp hold", "and does nothing else"))
    L += ["", f"; ---- the handler: line {cut}, the colours below; line {TOP}, above"]
    L += cut_handler([("BACKGROUND", (CROSS_LOW[0], CROSS_TOP[0])),
                      ("SPMC0", (CROSS_LOW[1], CROSS_TOP[1])),
                      ("SPMC1", (CROSS_LOW[2], CROSS_TOP[2]))], (cut, TOP), preload=preload)
    L += texts(rows)
    L.append(G8.routines(PAINT, G8.PAGE, G8.ROWS, G8.PRINT).rstrip("\n"))
    L += ["", "; ---- the sprites, made by tools/sprites.py from shapes.txt",
          "        * = SHAPES", '        !binary "shapes.bin"']
    return "\n".join(L) + "\n"


PROGRAMS = ["split", "dirty", "gap", "sets", "midrow", "badcut", "short", "long", "panel",
            "cross", "cross2"]


def sources():
    return {name + ".asm": globals()[name + "_asm"]() for name in PROGRAMS}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    with open(os.path.join(HERE, "shapes.txt"), "w") as f:
        f.write(shapes_text())
    tools = os.path.join(ROOT, "tools")
    subprocess.run([sys.executable, os.path.join(tools, "sprites.py"), "shapes.txt", "-o",
                    "shapes.bin"], cwd=HERE, check=True)
    shutil.copy(os.path.join(ROOT, "ch10", "mctiles.txt"), os.path.join(HERE, "mctiles.txt"))
    open(os.path.join(HERE, "mctiles.bin"), "wb").write(GL.to_bytes(G10.MC_GLYPHS))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
