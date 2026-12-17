#!/usr/bin/env python3
"""gen05.py -- writes the sources of chapter 5, "The frame, measured".

    python3 gen05.py

No source of this chapter is written by hand. Every program but the last
four is an instrument: it measures, and prints what it measured on the
screen, in hexadecimal, under a key that tools/screen.py reads back.

    raster.asm          reads the line in three reads, $D011 / $D012 / $D011,
                        a quarter of a million times; prints a map of the lines
                        it saw, and how often each order of two reads was wrong
    vernier.asm         reads $D012 every 64 cycles, with the screen off: the
                        line it reads moves on by one, except once in a while
    lock_P.asm          starts CIA 1's timer A with a period of P cycles and
                        reads $D012 every time it runs out: P = the frame, one
                        cycle less, one more, on each of the three chips
    tod.asm             counts the frames in a minute of the clock of day,
                        CIA 1's TOD, which counts the mains, not the VIC-II
    window_RC.asm       a checkerboard of 40 x 25 cells with RSEL = R, CSEL = C
    covered.asm         sprites under the border, and what $D01E and $D01F say
                        about them
    den_*.asm           the cycle instrument of instr/, with DEN on, off,
                        cleared in line 100, set in line 100
    screen_*.asm        the last two, for ever: what the screen shows
    box*.asm            a frame drawn round the screen: Where it breaks

Then ACME: acme -f cbm -o NAME.prg NAME.asm
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

HEAD = """\
!cpu 6510
!source "vic.inc"
!source "stub.inc"
"""

# the three chips, by the name vicecap.py gives their machines: lines and
# cycles of a line, from chapter 1 (and measured again here)
CHIPS = {"pal": (312, 63), "ntsc": (263, 65), "ntscold": (262, 64)}
CHIP_NAME = {"pal": "6569", "ntsc": "6567R8", "ntscold": "6567R56A"}

# raster.asm: how many times it reads the line (a multiple of 65,536)
RASTER_READS = 8 * 65536
# vernier.asm: blocks of 64 cycles, one read of $D012 each
VERNIER_BLOCK, VERNIER_BLOCKS = 64, 320
# lock_P.asm: the line where the timer starts, and how many frames it reads
LOCK_LINE, LOCK_FRAMES = 100, 256
LOCKS = {chip: [l * c - 1, l * c, l * c + 1] for chip, (l, c) in CHIPS.items()}
# tod.asm: frames counted in TOD_MINUTES minutes of the clock of day
TOD_MINUTES = 1
# the cycle instrument: as in instr/, blocks of 63 cycles
SAMPLES = 320
DEN_LINE = 100                     # den_cleared / den_set change DEN here
DEN_ON_LINE, DEN_OFF_LINE = 30, 100   # screen_*: the two writes of every frame
# the colours of the photographs that are not reports
BORDER_GREY, INK, PAPER = 12, 1, 0
# covered.asm: the sprites, as (X, Y, what it is for)
SPRITES = [(336, 120, "under the right border, over column 39"),
           (100, 246, "under the bottom border, over row 24"),
           (200, 252, "under the bottom border, over sprite 3"),
           (200, 252, "under the bottom border, over sprite 2"),
           (160, 70, "in the window, over the text"),
           (240, 70, "in the window, over sprite 6"),
           (248, 70, "in the window, over sprite 5"),
           (0, 140, "under the left border, over nothing")]
COVERED_COLOURS = [2, 5, 7, 8, 3, 13, 10, 4]   # one each: red, green, yellow, orange...
# box*.asm: the screen codes of the frame (the graphics of the upper-case set)
BOX = {"tl": 0x70, "tr": 0x6E, "bl": 0x6D, "br": 0x7D, "h": 0x40, "v": 0x5D}
BOXES = {"box": (25, 40, 1, 1, 3, 0),          # rows, columns, RSEL, CSEL, YSCROLL, XSCROLL
         "box_small": (25, 40, 0, 0, 3, 0),
         "box_fit": (24, 38, 0, 0, 7, 7)}


def asm_line(label, ins, comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def A(*rows):
    """rows of (label, instruction[, comment]) -> lines"""
    return [asm_line(*(r if len(r) == 3 else (*r, ""))) for r in rows]


# --- pieces every report uses ------------------------------------------------
KEY_TEXT = "0123456789abcdef"          # then a space, a reverse space, '.', 'x'
READ_KEY = "0123456789ABCDEF #.X"      # what tools/screen.py reads them as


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


def set_ptrs(src, dst_row, dst_col, count):
    """the arguments of hexout: (src), the screen cell, the number of bytes"""
    dst = f"SCREEN+{40 * dst_row + dst_col}"
    return A(("", f"lda #<({src})", ""), ("", "sta $fb"), ("", f"lda #>({src})"), ("", "sta $fc"),
             ("", f"lda #<({dst})"), ("", "sta $fd"), ("", f"lda #>({dst})"), ("", "sta $fe"),
             ("", f"lda #<{count}"), ("", "sta $02"), ("", f"lda #>{count}"), ("", "sta $03"),
             ("", "jsr hexout"))


ROUTINES = """
; ---- page: the screen of a report. Black on white, a grey border, every
; ---- cell a space, and on row 0 the key that tools/screen.py reads
page    lda #0
        sta SPENA
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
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
        ldx #keyend-key-1       ; row 0: the key
-       lda key,x
        sta SCREEN,x
        dex
        bpl -
        rts

; ---- hexout: ($02/$03) bytes from ($fb/$fc) as two hexadecimal digits
; ---- each, one after the other from the cell ($fd/$fe): 20 to a row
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

key                             ; the key: these characters, in this order
hexdig  !scr "0123456789abcdef"
        !byte $20, $a0          ; a space, a reverse space
        !scr ".x"
keyend
"""


# --- 5.1 raster.asm ----------------------------------------------------------
def raster_asm():
    out = ["; raster.asm -- chapter 5: reading the line, in two halves.",
           "; RASTER ($D012) holds the low eight bits of the line, bit 7 of CTRL1",
           "; ($D011) the ninth. The program reads CTRL1, RASTER, CTRL1, over and",
           "; over. When the two reads of CTRL1 agree, the line is known. When they",
           "; do not, the line changed in between: from 255 to 256, or from the",
           "; last line to 0. RASTER then tells which side of the change it was",
           "; read on (a new line has low bits 0), and so which of the two orders",
           "; of two reads, RASTER then CTRL1 or CTRL1 then RASTER, would have been",
           "; wrong. It counts the four cases, and keeps a map of the 512 values a",
           "; line could have: the lines it saw, and any value RASTER then CTRL1",
           "; gave that is no line at all.",
           HEAD,
           "truelo  = $4000                 ; 256 flags: line n seen (n < 256)",
           "truehi  = $4100                 ; 256 flags: line 256 + n seen",
           "naivelo = $4200                 ; the same for the value RASTER then CTRL1 gave",
           "naivehi = $4300",
           "cnt     = $4400                 ; counters, high byte first:",
           "reads   = cnt                   ;   3 bytes: the readings",
           "up_old  = cnt+3                 ;   2: 255 -> 256, RASTER read before",
           "up_new  = cnt+5                 ;   2: 255 -> 256, RASTER read after",
           "end_old = cnt+7                 ;   2: last line -> 0, RASTER read before",
           "end_new = cnt+9                 ;   2: last line -> 0, RASTER read after",
           "after   = $fa                   ; the second read of CTRL1",
           "seed    = $f9                   ; the shift register: never 0",
           ""]
    out += quiet()
    out += A(("", "lda #1"),
             ("", "sta seed"),
             ("", "ldx #0", "every flag and counter to 0"),
             ("", "txa"),
             ("-", "sta truelo,x"),
             ("", "sta truehi,x"),
             ("", "sta naivelo,x"),
             ("", "sta naivehi,x"),
             ("", "sta cnt,x"),
             ("", "inx"),
             ("", "bne -"),
             ("loop", "ldx CTRL1", "the ninth bit, before"),
             ("", "ldy RASTER", "the low eight bits"),
             ("", "lda CTRL1", "the ninth bit, after"),
             ("", "sta after"),
             ("", "bmi n_hi", "the value RASTER then CTRL1 gives: Y and this bit"),
             ("", "lda #1"),
             ("", "sta naivelo,y"),
             ("", "jmp n_done"),
             ("n_hi", "lda #1"),
             ("", "sta naivehi,y"),
             ("n_done", "txa"),
             ("", "eor after", "bit 7: did the ninth bit change in between?"),
             ("", "bmi moved"),
             ("same", "txa", "no: the line is Y and this bit"),
             ("", "bmi t_hi"),
             ("t_lo", "lda #1"),
             ("", "sta truelo,y"),
             ("", "jmp counted"),
             ("t_hi", "lda #1"),
             ("", "sta truehi,y"),
             ("", "jmp counted"),
             ("moved", "lda after", "yes: which change, and which side of it?"),
             ("", "bmi up", "the bit went 0 -> 1: line 255 -> 256"),
             ("", "cpy #0", "1 -> 0: the last line -> line 0"),
             ("", "beq +"),
             ("", "ldx #end_old-cnt+1", "RASTER before: the line was Y, ninth bit 1"),
             ("", "jsr bump"),
             ("", "jmp t_hi"),
             ("+", "ldx #end_new-cnt+1", "RASTER after: the line is 0"),
             ("", "jsr bump"),
             ("", "jmp t_lo"),
             ("up", "cpy #0"),
             ("", "beq +"),
             ("", "ldx #up_old-cnt+1", "RASTER before: the line was 255"),
             ("", "jsr bump"),
             ("", "jmp t_lo"),
             ("+", "ldx #up_new-cnt+1", "RASTER after: the line is 256"),
             ("", "jsr bump"),
             ("", "jmp t_hi"),
             ("counted", "inc reads+2", "one more reading"),
             ("", "bne dither"),
             ("", "inc reads+1"),
             ("", "bne dither"),
             ("", "inc reads"),
             ("", "lda reads"),
             ("", f"cmp #{RASTER_READS >> 16}", f"{RASTER_READS:,} readings"),
             ("", "beq report"),
             ("dither", "lda seed", "a wait of 1-8 turns of DEX/BPL, drawn from a"),
             ("", "asl", "shift register that repeats only every 255"),
             ("", "bcc +", "draws: the readings fall all over the line"),
             ("", "eor #$1d"),
             ("+", "sta seed"),
             ("", "and #7"),
             ("", "tax"),
             ("-", "dex"),
             ("", "bpl -"),
             ("", "jmp loop"),
             ("bump", "inc cnt,x", "a two-byte counter: X is its low byte"),
             ("", "bne +"),
             ("", "dex"),
             ("", "inc cnt,x"),
             ("+", "rts"),
             ("report", "jsr page", "the report"))
    # the map: rows 2-17, 32 values to a row, the row's first value on the left
    out += ["; the map: 16 rows of 32 values; on the left, the first of the row",
            *A(("", "lda #<(SCREEN+80)", "($fd): the row's first cell"),
               ("", "sta $fd"),
               ("", "lda #>(SCREEN+80)"),
               ("", "sta $fe"),
               ("", "ldx #0", "X: the value, low eight bits"),
               ("", "lda #0"),
               ("", "sta $02", "$02: the ninth bit (0 or 1)"),
               ("mrow", "lda $02", "the label: three hex digits"),
               ("", "tay"),
               ("", "lda hexdig,y"),
               ("", "ldy #0"),
               ("", "sta ($fd),y"),
               ("", "txa"),
               ("", "lsr"),
               ("", "lsr"),
               ("", "lsr"),
               ("", "lsr"),
               ("", "tay"),
               ("", "lda hexdig,y"),
               ("", "ldy #1"),
               ("", "sta ($fd),y"),
               ("", "txa"),
               ("", "and #$0f"),
               ("", "tay"),
               ("", "lda hexdig,y"),
               ("", "ldy #2"),
               ("", "sta ($fd),y"),
               ("", "ldy #4", "the 32 cells, from column 4"),
               ("mcell", "lda #$2e", "'.': never seen"),
               ("", "sta $03"),
               ("", "lda $02"),
               ("", "bne m_hi"),
               ("", "lda naivelo,x"),
               ("", "beq +"),
               ("", "lda #$18", "'x': only RASTER then CTRL1 gave it"),
               ("", "sta $03"),
               ("+", "lda truelo,x"),
               ("", "jmp m_put"),
               ("m_hi", "lda naivehi,x"),
               ("", "beq +"),
               ("", "lda #$18"),
               ("", "sta $03"),
               ("+", "lda truehi,x"),
               ("m_put", "beq +"),
               ("", "lda #$a0", "a reverse space: a line it saw"),
               ("", "sta $03"),
               ("+", "lda $03"),
               ("", "sta ($fd),y"),
               ("", "inx"),
               ("", "bne +"),
               ("", "inc $02", "past 255: the ninth bit is 1"),
               ("+", "iny"),
               ("", "cpy #36"),
               ("", "bne mcell"),
               ("", "clc", "the next row"),
               ("", "lda $fd"),
               ("", "adc #40"),
               ("", "sta $fd"),
               ("", "bcc +"),
               ("", "inc $fe"),
               ("+", "lda $02"),
               ("", "cmp #2"),
               ("", "bne mrow"))]
    # the counters, each on a row of its own, with a label in letters
    for off, n, row in RASTER_ROWS:
        out += set_ptrs(f"cnt+{off}", row, 30, n)
    out += A(("", "ldx #0", "the labels"),
             ("-", "lda labels,x"),
             ("", "beq done"),
             ("", "sta $fd"),
             ("", "inx"),
             ("", "lda labels,x"),
             ("", "sta $fe"),
             ("", "inx"),
             ("", "ldy #0"),
             ("--", "lda labels,x"),
             ("", "inx"),
             ("", "cmp #$ff"),
             ("", "beq -"),
             ("", "sta ($fd),y"),
             ("", "iny"),
             ("", "jmp --"),
             ("done", "jmp done"))
    out.append(ROUTINES)
    out.append("labels                          ; where, then the letters, then $ff")
    for (off, n, row), text in zip(RASTER_ROWS, RASTER_LABELS):
        out.append(f"        !word SCREEN+{40 * row}")
        out.append(f'        !scr "{text}"')
        out.append("        !byte $ff")
    out.append("        !byte 0")
    return "\n".join(out) + "\n"


# raster.asm's report: (offset in cnt, bytes, row), and the label of each row
RASTER_ROWS = [(0, 3, 19), (3, 2, 20), (5, 2, 21), (7, 2, 22), (9, 2, 23)]
RASTER_LABELS = ["readings", "255 to 256, raster before", "255 to 256, raster after",
                 "end to 0, raster before", "end to 0, raster after"]


# --- 5.2 vernier.asm ---------------------------------------------------------
def vernier_asm():
    nops = (VERNIER_BLOCK - 8) // 2
    out = ["; vernier.asm -- chapter 5: the length of a line, read like a vernier.",
           f"; With the screen off, every block below takes {VERNIER_BLOCK} cycles exactly:",
           "; it reads RASTER and keeps it. If a line were 64 cycles too, every read",
           "; would fall at the same place in its line, and the line would go up by",
           "; one from each block to the next. If a line is shorter, each read falls",
           "; a cycle later in its line than the one before, and once in a while a",
           "; line is skipped; if it is longer, a line is read twice. The number of",
           "; blocks from one skip (or repeat) to the next is the line's length.",
           HEAD,
           "buf     = $4000                 ; one byte for each read",
           "diff    = $4200                 ; the differences, later - earlier",
           ""]
    out += quiet()
    out += A(("", "lda #$0b", "the screen off (DEN 0): the VIC-II takes no cycles"),
             ("", "sta CTRL1"))
    out += new_frame("a whole frame with the screen off...")
    out += new_frame("...and the start of the next")
    out.append(f"; ---- {VERNIER_BLOCKS} blocks of {VERNIER_BLOCK} cycles, no loop")
    for i in range(VERNIER_BLOCKS):
        out += [asm_line("", "lda RASTER", f"block {i}: 4 cycles, the read on the 4th"),
                asm_line("", f"sta buf+{i}", "4"),
                asm_line("", f"!fill {nops}, $ea", f"{nops} NOPs: {2 * nops} cycles")]
    out += ["", "; ---- the report: the differences, in hexadecimal"]
    out += A(("", "ldx #0", "diff[i] = buf[i+1] - buf[i], for 319 pairs"),
             ("-", "lda buf+1,x"),
             ("", "sec"),
             ("", "sbc buf,x"),
             ("", "sta diff,x"),
             ("", "inx"),
             ("", "bne -"),
             ("-", "lda buf+257,x"),
             ("", "sec"),
             ("", "sbc buf+256,x"),
             ("", "sta diff+256,x"),
             ("", "inx"),
             ("", f"cpx #{VERNIER_BLOCKS - 1 - 256}"),
             ("", "bne -"),
             ("", "jsr page"))
    out += set_ptrs("diff", 2, 0, VERNIER_BLOCKS - 1)
    out += A(("", "jmp *"))
    out.append(ROUTINES)
    return "\n".join(out) + "\n"


# --- 5.2 lock_P.asm ----------------------------------------------------------
def lock_asm(period):
    out = [f"; lock_{period}.asm -- chapter 5: a CIA timer with a period of {period:,} cycles.",
           "; Timer A of CIA 1 counts down every cycle of the machine; in continuous",
           "; mode it reloads itself when it runs out, so it runs out every",
           f"; {period:,} cycles exactly. Each time, the program reads RASTER. If the",
           "; frame is that long too, it reads the same line every time; if not, the",
           "; line it reads drifts, a line for every 63 (or 65, or 64) cycles of",
           "; difference added up. The screen is off: the VIC-II takes no cycles.",
           HEAD,
           "TA_LO   = $dc04",
           "TA_HI   = $dc05",
           "TA_CTRL = $dc0e",
           "buf     = $4000",
           f"PERIOD  = {period}",
           ""]
    out += quiet()
    out += A(("", "lda #0", "timer A stopped"),
             ("", "sta TA_CTRL"),
             ("", "lda #<(PERIOD-1)", "the latch: PERIOD-1 ... 0, then again"),
             ("", "sta TA_LO"),
             ("", "lda #>(PERIOD-1)"),
             ("", "sta TA_HI"),
             ("", "lda #$0b", "the screen off"),
             ("", "sta CTRL1"))
    out += new_frame("a whole frame with the screen off")
    out += A(("", f"lda #{LOCK_LINE}", f"wait for line {LOCK_LINE}"),
             ("-", "cmp RASTER"),
             ("", "bne -"),
             ("", "lda #%00010001", "load the latch, start, continuous"),
             ("", "sta TA_CTRL"),
             ("", "lda CIA1ICR", "no flag left from before"),
             ("", "ldx #0"),
             ("wait", "lda CIA1ICR", "bit 0: timer A ran out (reading clears it)"),
             ("", "lsr"),
             ("", "bcc wait"),
             ("", "lda RASTER", "where the beam is"),
             ("", "sta buf,x"),
             ("", "inx"),
             ("", f"bne wait", f"{LOCK_FRAMES} times"),
             ("", "jsr page"))
    out += set_ptrs("buf", 2, 0, LOCK_FRAMES)
    out += A(("", "jmp *"))
    out.append(ROUTINES)
    return "\n".join(out) + "\n"


# --- 5.2 tod.asm -------------------------------------------------------------
def tod_asm():
    out = ["; tod.asm -- chapter 5: frames in a minute of the clock of day.",
           "; CIA 1's TOD counts tenths of a second from the mains, 50 or 60 Hz,",
           "; not from the VIC-II. The program sets it to 0, waits for its first",
           f"; tenth, then counts the frames until it shows {TOD_MINUTES}:00.1: that many",
           "; minutes, to the tick.",
           HEAD,
           "TOD10   = $dc08                 ; tenths",
           "TODSEC  = $dc09",
           "TODMIN  = $dc0a",
           "TODHR   = $dc0b",
           "CRA     = $dc0e                 ; bit 7: the mains is 50 Hz (1) or 60 (0)",
           "CRB     = $dc0f                 ; bit 7: writes set the alarm (1) or the clock",
           "PALFLAG = $02a6                 ; the KERNAL's: 1 on a PAL machine",
           "frames  = $4000                 ; 2 bytes, high first",
           ""]
    out += quiet()
    out += A(("", "lda CRA", "the mains: 50 Hz where the KERNAL found PAL"),
             ("", "and #$7f"),
             ("", "ldx PALFLAG"),
             ("", "beq +"),
             ("", "ora #$80"),
             ("+", "sta CRA"),
             ("", "lda CRB", "writes go to the clock"),
             ("", "and #$7f"),
             ("", "sta CRB"),
             ("", "lda #0", "0:00:00.0 (writing the hours stops the clock,"),
             ("", "sta TODHR", "writing the tenths starts it)"),
             ("", "sta TODMIN"),
             ("", "sta TODSEC"),
             ("", "sta TOD10"),
             ("", "sta frames"),
             ("", "sta frames+1"),
             ("-", "lda TOD10", "wait for the first tenth"),
             ("", "beq -"),
             ("count", "bit CTRL1", "a new frame: the ninth bit goes 1..."),
             ("", "bpl count"),
             ("-", "bit CTRL1", "...then 0"),
             ("", "bmi -"),
             ("", "lda TODMIN", "has the clock got to the end already?"),
             ("", f"cmp #{TOD_MINUTES}", f"{TOD_MINUTES} minute(s)..."),
             ("", "bne +"),
             ("", "lda TOD10", "...and the tenth after it"),
             ("", "bne done", "yes: this frame began after the end"),
             ("+", "inc frames+1", "no: one more frame inside the minute"),
             ("", "bne count"),
             ("", "inc frames"),
             ("", "jmp count"),
             ("done", "jsr page"))
    out += set_ptrs("frames", 2, 0, 2)
    out += A(("", "jmp *"))
    out.append(ROUTINES)
    return "\n".join(out) + "\n"


# --- 5.3 and 5.4: window_RC.asm ----------------------------------------------
def fill_checker(char=0xA0):
    """every cell: a reverse space, white on black and black on white in turn
    (the colour RAM decides); the border grey"""
    return A(("", f"lda #{BORDER_GREY}", "the border grey"),
             ("", "sta BORDER"),
             ("", f"lda #{PAPER}", "the paper black"),
             ("", "sta BACKGROUND"),
             ("", "ldx #0"),
             ("-", f"lda #${char:02x}", "a reverse space in every cell"),
             ("", "sta SCREEN,x"),
             ("", "sta SCREEN+$100,x"),
             ("", "sta SCREEN+$200,x"),
             ("", "sta SCREEN+$2e8,x"),
             ("", "inx"),
             ("", "bne -"),
             ("", "lda #<COLRAM", "the ink: white and black like a chessboard"),
             ("", "sta $fb"),
             ("", "lda #>COLRAM"),
             ("", "sta $fc"),
             ("", "ldx #0", "X: the row"),
             ("crow", "txa"),
             ("", "and #1"),
             ("", "ldy #0"),
             ("ccell", "eor #1", "the other colour"),
             ("", "sta ($fb),y"),
             ("", "iny"),
             ("", "cpy #40"),
             ("", "bne ccell"),
             ("", "clc"),
             ("", "lda $fb"),
             ("", "adc #40"),
             ("", "sta $fb"),
             ("", "bcc +"),
             ("", "inc $fc"),
             ("+", "inx"),
             ("", "cpx #25"),
             ("", "bne crow"))


def window_asm(rsel, csel):
    ctrl1 = 0x10 | (rsel << 3) | 3
    ctrl2 = 0xC0 | (csel << 3)
    out = [f"; window_{rsel}{csel}.asm -- chapter 5: the window with RSEL = {rsel}, CSEL = {csel}.",
           f"; {25 if rsel else 24} rows, {40 if csel else 38} columns. Every cell holds a reverse space,",
           "; white and black like a chessboard, so the border's edges show which",
           "; cells it covers. YSCROLL 3 and XSCROLL 0, as after power-on.",
           HEAD]
    out += A(("start", "sei"))
    out += fill_checker()
    out += A(("", f"lda #${ctrl1:02x}", f"DEN 1, RSEL {rsel}, YSCROLL 3"),
             ("", "sta CTRL1"),
             ("", f"lda #${ctrl2:02x}", f"CSEL {csel}, XSCROLL 0"),
             ("", "sta CTRL2"),
             ("", "jmp *"))
    return "\n".join(out) + "\n"


# --- 5.4 covered.asm ---------------------------------------------------------
def covered_asm():
    out = ["; covered.asm -- chapter 5: what the border covers.",
           "; 24 rows and 38 columns, every cell a reverse space. Eight sprites, each",
           "; a solid 24 x 21 block: some in the window, some under the border, over",
           "; the text there or over each other. After a whole frame the program",
           "; reads the two collision registers and prints them, bit by bit.",
           HEAD,
           "BLOCK   = 13                    ; the shape at 13 * 64 = $0340",
           ""]
    out += A(("start", "sei"))
    out += fill_checker()
    out += A(("", "ldx #62", "the shape: 63 bytes of $ff"),
             ("", "lda #$ff"),
             ("-", "sta BLOCK*64,x"),
             ("", "dex"),
             ("", "bpl -"),
             ("", "ldx #7"),
             ("-", "lda #BLOCK", "every pointer: block 13"),
             ("", "sta SCREEN+$3f8,x"),
             ("", "lda colours,x"),
             ("", "sta SP0COL,x"),
             ("", "dex"),
             ("", "bpl -"),
             ("", "ldx #15", "X and Y of the eight"),
             ("-", "lda places,x"),
             ("", "sta SP0X,x"),
             ("", "dex"),
             ("", "bpl -"),
             ("", f"lda #%{sum(1 << n for n, s in enumerate(SPRITES) if s[0] > 255):08b}", "the ninth bits of X"),
             ("", "sta MSIGX"),
             ("", "ldx #12", "rows 15 and 16, columns 1-13: room for the report"),
             ("-", "lda #$20"),
             ("", "sta SCREEN+601,x"),
             ("", "sta SCREEN+641,x"),
             ("", "lda #1"),
             ("", "sta COLRAM+601,x", "white on black"),
             ("", "sta COLRAM+641,x"),
             ("", "dex"),
             ("", "bpl -"),
             ("", "lda #$30", "a key for the reader of the photograph: 0 and 1"),
             ("", "sta SCREEN+602", "(column 0 is under the border)"),
             ("", "lda #$31"),
             ("", "sta SCREEN+603"),
             ("", "lda #$13", "DEN 1, RSEL 0: 24 rows"),
             ("", "sta CTRL1"),
             ("", "lda #$c0", "CSEL 0: 38 columns"),
             ("", "sta CTRL2"),
             ("", "lda #$ff", "the eight sprites on"),
             ("", "sta SPENA"))
    out += new_frame("a whole frame with the sprites on...")
    out += A(("", "lda SSCOLL", "...forget what it saw (reading clears)"),
             ("", "lda SBCOLL"))
    out += new_frame("one more whole frame")
    out += A(("", "lda SSCOLL", "what that frame saw"),
             ("", "sta $fa"),
             ("", "lda SBCOLL"),
             ("", "sta $f9"),
             ("", "ldy #0", "print both, bit 7 first: '1' or '0'"),
             ("-", "lda #$30"),
             ("", "asl $fa"),
             ("", "adc #0"),
             ("", "sta SCREEN+605,y", "row 15: $D01E"),
             ("", "lda #$30"),
             ("", "asl $f9"),
             ("", "adc #0"),
             ("", "sta SCREEN+645,y", "row 16: $D01F"),
             ("", "iny"),
             ("", "cpy #8"),
             ("", "bne -"),
             ("", "jmp *"))
    out.append("colours !byte " + ", ".join(str(c) for c in COVERED_COLOURS))
    out.append("places                          ; X (low eight bits), Y")
    for n, (x, y, what) in enumerate(SPRITES):
        out.append(f"        !byte {x & 255}, {y}" + " " * (16 - len(f"{x & 255}, {y}")) + f"; {n}: X {x}, {what}")
    return "\n".join(out) + "\n"


# --- 5.6 the instrument with DEN, and the screen with DEN ----------------------
def instrument_asm(name, start_den, change=None):
    """the cycle instrument of instr/gen_cycles.py with no sprites; DEN is
    start_den for the frame measured, and in block `change` (if any) the other"""
    title = {"den_on": "the screen on, as in instr/cycles_none.asm",
             "den_off": "the screen off for the whole frame",
             "den_cleared": f"the screen on at line 48, off from line {DEN_LINE}",
             "den_set": f"the screen off at line 48, on from line {DEN_LINE}"}[name]
    out = [f"; {name}.asm -- chapter 5: the cycle instrument, {title}.",
           "; As in instr/: CIA 1's timer A counts every cycle, and every block below",
           "; is 63 cycles of the processor's; a difference of 63 + k between two",
           "; readings says the VIC-II took k cycles.",
           HEAD,
           "TA_LO   = $dc04",
           "TA_HI   = $dc05",
           "TA_CTRL = $dc0e",
           "buf     = $4000",
           "diff    = $4200",
           ""]
    out += quiet()
    out += A(("", "lda #$ff", "timer A: from $ffff, again and again"),
             ("", "sta TA_LO"),
             ("", "sta TA_HI"),
             ("", "lda #%00010001"),
             ("", "sta TA_CTRL"),
             ("", f"lda #${0x1b if start_den else 0x0b:02x}", f"DEN {start_den} for the frame measured"),
             ("", "sta CTRL1"))
    out += new_frame("a whole frame like that...")
    out += new_frame("...and line 0 of the next")
    out.append(f"; ---- {SAMPLES} blocks of 63 cycles, no loop")
    for i in range(SAMPLES):
        if i == change:
            v = 0x0b if start_den else 0x1b
            out += [asm_line("", "lda TA_LO", f"block {i}: and DEN to {1 - start_den}"),
                    asm_line("", f"sta buf+{i}"),
                    asm_line("", f"lda #${v:02x}", "2"),
                    asm_line("", "sta CTRL1", "4"),
                    asm_line("", "bit $02", "3"),
                    asm_line("", "!fill 23, $ea", "46")]
        else:
            out += [asm_line("", "lda TA_LO", f"block {i}"),
                    asm_line("", f"sta buf+{i}"),
                    asm_line("", "bit $02"),
                    asm_line("", "!fill 26, $ea")]
    out += ["", "; ---- the report: earlier reading - later reading, in hexadecimal"]
    out += A(("", "ldx #0"),
             ("-", "lda buf,x"),
             ("", "sec"),
             ("", "sbc buf+1,x"),
             ("", "sta diff,x"),
             ("", "inx"),
             ("", "bne -"),
             ("-", "lda buf+256,x"),
             ("", "sec"),
             ("", "sbc buf+257,x"),
             ("", "sta diff+256,x"),
             ("", "inx"),
             ("", f"cpx #{SAMPLES - 1 - 256}"),
             ("", "bne -"),
             ("", "jsr page"))
    out += set_ptrs("diff", 2, 0, SAMPLES - 1)
    out += A(("", "jmp *"))
    out.append(ROUTINES)
    return "\n".join(out) + "\n"


# the block in which den_cleared and den_set change DEN: the block that runs
# in line DEN_LINE. With DEN off there are no bad lines and block n runs in
# line n; with it on, the seven bad lines from 51 to 99 have taken about five
# lines' worth of cycles, and block 95 writes in line 100 (meas05.py checks
# both with the model).
DEN_BLOCK = {"den_cleared": DEN_LINE - 5, "den_set": DEN_LINE}
INSTRUMENTS = {"den_on": (1, None), "den_off": (0, None),
               "den_cleared": (1, DEN_BLOCK["den_cleared"]), "den_set": (0, DEN_BLOCK["den_set"])}


def screen_asm(name):
    on, off = (DEN_ON_LINE, DEN_OFF_LINE) if name == "screen_cleared" else (DEN_OFF_LINE, DEN_ON_LINE)
    what = ("on from line 30, off from line 100" if name == "screen_cleared"
            else "off from line 30, on from line 100")
    out = [f"; {name}.asm -- chapter 5: the screen {what}, every frame.",
           "; The cells are the chessboard of window_11.asm.",
           HEAD]
    out += A(("start", "sei"))
    out += fill_checker()
    out += A(("", "lda #$c8"), ("", "sta CTRL2"))
    out += A(("frame", f"lda #{on}", f"line {on}: DEN on"),
             ("-", "cmp RASTER"),
             ("", "bne -"),
             ("", "lda #$1b"),
             ("", "sta CTRL1"),
             ("", f"lda #{off}", f"line {off}: DEN off"),
             ("-", "cmp RASTER"),
             ("", "bne -"),
             ("", "lda #$0b"),
             ("", "sta CTRL1"),
             ("", "jmp frame"))
    return "\n".join(out) + "\n"


# --- Where it breaks: box*.asm -----------------------------------------------
def box_asm(name):
    rows, cols, rsel, csel, ys, xs = BOXES[name]
    ctrl1 = 0x10 | (rsel << 3) | ys
    ctrl2 = 0xC0 | (csel << 3) | xs
    what = {"box": "a frame round the 40 x 25 screen",
            "box_small": "the same frame, the window at 38 x 24",
            "box_fit": "a frame round 38 x 24 cells, the screen scrolled by 7 and 7"}[name]
    out = [f"; {name}.asm -- chapter 5: {what}.",
           f"; The frame is drawn round rows 0-{rows - 1} and columns 0-{cols - 1} with the line",
           "; characters of the upper-case set; RSEL {0}, CSEL {1}, YSCROLL {2}, XSCROLL {3}.".format(rsel, csel, ys, xs),
           HEAD]
    out += A(("start", "sei"),
             ("", "lda #14", "light blue border, blue paper: the colours of power-on"),
             ("", "sta BORDER"),
             ("", "lda #6"),
             ("", "sta BACKGROUND"),
             ("", "ldx #0"),
             ("-", "lda #$20", "spaces everywhere, light blue ink"),
             ("", "sta SCREEN,x"),
             ("", "sta SCREEN+$100,x"),
             ("", "sta SCREEN+$200,x"),
             ("", "sta SCREEN+$2e8,x"),
             ("", "lda #1", "white ink"),
             ("", "sta COLRAM,x"),
             ("", "sta COLRAM+$100,x"),
             ("", "sta COLRAM+$200,x"),
             ("", "sta COLRAM+$2e8,x"),
             ("", "inx"),
             ("", "bne -"),
             ("", f"ldx #{cols - 3}", "the top and bottom edges"),
             ("-", f"lda #${BOX['h']:02x}"),
             ("", "sta SCREEN+1,x"),
             ("", f"sta SCREEN+{40 * (rows - 1) + 1},x"),
             ("", "dex"),
             ("", "bpl -"),
             ("", "lda #<(SCREEN+40)", "the left and right edges"),
             ("", "sta $fb"),
             ("", "lda #>(SCREEN+40)"),
             ("", "sta $fc"),
             ("", f"ldx #{rows - 2}"),
             ("-", "ldy #0"),
             ("", f"lda #${BOX['v']:02x}"),
             ("", "sta ($fb),y"),
             ("", f"ldy #{cols - 1}"),
             ("", "sta ($fb),y"),
             ("", "clc"),
             ("", "lda $fb"),
             ("", "adc #40"),
             ("", "sta $fb"),
             ("", "bcc +"),
             ("", "inc $fc"),
             ("+", "dex"),
             ("", "bne -"),
             ("", f"lda #${BOX['tl']:02x}", "the four corners"),
             ("", "sta SCREEN"),
             ("", f"lda #${BOX['tr']:02x}"),
             ("", f"sta SCREEN+{cols - 1}"),
             ("", f"lda #${BOX['bl']:02x}"),
             ("", f"sta SCREEN+{40 * (rows - 1)}"),
             ("", f"lda #${BOX['br']:02x}"),
             ("", f"sta SCREEN+{40 * (rows - 1) + cols - 1}"),
             ("", f"lda #${ctrl1:02x}", f"RSEL {rsel}, YSCROLL {ys}"),
             ("", "sta CTRL1"),
             ("", f"lda #${ctrl2:02x}", f"CSEL {csel}, XSCROLL {xs}"),
             ("", "sta CTRL2"),
             ("", "jmp *"))
    return "\n".join(out) + "\n"


WINDOWS = [f"window_{r}{c}" for r in (1, 0) for c in (1, 0)]
LOCK_NAMES = [f"lock_{p}" for chip in CHIPS for p in LOCKS[chip]]
PROGRAMS = (["raster", "vernier", *LOCK_NAMES, "tod", *WINDOWS, "covered",
             *INSTRUMENTS, "screen_cleared", "screen_set", *BOXES])


def sources():
    out = {"raster.asm": raster_asm(), "vernier.asm": vernier_asm(), "tod.asm": tod_asm(),
           "covered.asm": covered_asm()}
    for chip in CHIPS:
        for p in LOCKS[chip]:
            out[f"lock_{p}.asm"] = lock_asm(p)
    for w in WINDOWS:
        out[w + ".asm"] = window_asm(int(w[-2]), int(w[-1]))
    for name, (den, change) in INSTRUMENTS.items():
        out[name + ".asm"] = instrument_asm(name, den, change)
    for name in ("screen_cleared", "screen_set"):
        out[name + ".asm"] = screen_asm(name)
    for name in BOXES:
        out[name + ".asm"] = box_asm(name)
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, text in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(text)


if __name__ == "__main__":
    main()
