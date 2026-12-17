#!/usr/bin/env python3
"""gen23.py -- writes the sources of chapter 23, "Raster bars and colour effects".

    python3 gen23.py

No source is written by hand: each is put together here from shared pieces.
The piece every program uses is `sync`, the stable wait of chapter 22: it
returns at the same cycle of the same line every time, without interrupts.

    bars.asm        one colour per line: bars in the border, screen off
    bars_mid.asm    the same loop, writing in the middle of the line
    bars_bad.asm    a table longer than the loop ("Where it breaks")
    moving.asm      three bars on a sine, drawn into a table every frame
    naive.asm       the loop of bars.asm behind text: the bad lines
    behind.asm      bars behind text, with two kinds of line
    full.asm        border and background together: bars across the screen
    inline.asm      colour within a line: 32-pixel stripes, 8-pixel steps
    sky.asm         a sky and a sea for a game screen
    bars_ntsc.asm   bars.asm counted for an NTSC machine (65 cycles, 263 lines)

sky.asm also needs sky_chars.bin, sky_screen.bin and sky_colour.bin, written
here from the drawing in sky_scene(). Then ACME, as for every chapter:

    acme -f cbm -o bars.prg bars.asm      (and so on for each source)
"""
import math
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


class Std:
    """a television standard: cycles in a line, lines in a frame"""

    def __init__(self, name, cyc, lines):
        self.name, self.cyc, self.lines = name, cyc, lines


PAL = Std("PAL", 63, 312)            # the 6569: the book's machine
NTSC = Std("NTSC", 65, 263)          # the 6567R8

SYNCLINE = 248          # sync starts its wait here: no bad line from 248 on
TOPLINE = 40            # ... and returns in this line of the next frame
SYNC_RETURNS = 19       # the cycle in which the instruction after jsr sync starts
WRITE_AT = 4            # where a colour changes: cycle 4 is not on the screen
FIRST_BAD = 51          # the first bad line, with YSCROLL = 3 (chapter 21)

# colours, from chapter 7: ramps that climb in luminance at every step
RAMPS = {"blues": [6, 14, 3, 1], "warm": [9, 2, 8, 10, 7, 1], "greens": [11, 5, 13, 1],
         "greys": [11, 12, 15, 1]}
# light ramps, for bars behind black text: nothing darker than purple
LIGHT = {"blues": [4, 14, 3, 1], "warm": [8, 10, 7, 1], "greens": [12, 5, 13, 1],
         "greys": [12, 15, 1]}


def up_down(r):
    return r + r[-2::-1]


def doubled(r, n=2):
    return [c for c in r for _ in range(n)]


# ---------------------------------------------------------------------------
# delays: an exact number of cycles from instructions that change no register
# the caller needs. `reg` may be "x" or "y": a loop on it is allowed. With
# anonymous=True the labels are ACME's anonymous ones, for use in a macro.

_n = [0]


def label(stem):
    _n[0] += 1
    return f"{stem}{_n[0]}"


def delay(n, reg=None, comment=None, anonymous=False):
    """n cycles, n >= 2 or 0: a loop on `reg` (5 cycles a turn, less 1, plus
    2 to load it) for long delays, then one JMP for an odd count, then NOPs"""
    assert n >= 2 or n == 0, n
    out = []
    if reg and n >= 13:
        k = (n - 1) // 5                  # ldR #k + k turns, the last 4: 5k + 1
        rest = n - (5 * k + 1)
        if rest == 1:
            k -= 1
            rest += 5
        assert 1 <= k <= 255, n
        if anonymous:
            out += [f"        ld{reg} #{k}", f"-       de{reg}", "        bne -"]
        else:
            l_ = label("d")
            out += [f"        ld{reg} #{k}", f"{l_:<8}de{reg}", f"        bne {l_}"]
        n = rest
    if n % 2:
        out += ["        jmp * + 3               ; 3 cycles: to the next instruction"]
        n -= 3
    out += ["        nop"] * (n // 2)
    if comment and out:
        out[0] = f"{out[0].split(';')[0].rstrip():<31} ; {comment}"
    return out


def lines_(code):
    return "\n".join(code)


def labelled(name, code):
    """the label on the first line of a piece of code"""
    return [f"{name:<8}{code[0][8:]}"] + code[1:]


def stmt(code, comment):
    """an instruction and its comment, in the comment column when it fits"""
    return f"{code:<31} ; {comment}" if len(code) < 31 else f"{code}  ; {comment}"


# ---------------------------------------------------------------------------
# the shared pieces

HEAD = """\
!cpu 6510
!source "vic.inc"
!source "stub.inc"
"""


def sync_piece(std=PAL):
    """the stable wait. Returns (rts) in line TOPLINE of the next frame, always
    at the same cycle. Interrupts must be off and sprites off; no bad line
    may fall in the lines it uses, SYNCLINE to the end of the frame and
    0 to TOPLINE."""
    c = std.cyc
    wrap = (std.lines - 256 + TOPLINE) & 0xFF
    out = [f"""\
; ---------------------------------------------------------------------------
; sync: the stable wait (chapter 22), counted for {std.name}: {c} cycles a line,
; {std.lines} lines a frame. Returns in line TOPLINE of the next frame, at the same
; cycle every time. Interrupts off, no sprites, no bad lines from line
; SYNCLINE to the end of the frame, nor from line 0 to TOPLINE.
!align 255, 0
sync    lda #SYNCLINE
-       cmp RASTER              ; wait for the line: up to 6 cycles late
        bne -
        ldx #SYNCLINE + 1       ; the line the next look should see"""]
    out += delay(c - 9, "y", f"the next look comes {c - 1} cycles after this one")
    out += ["""\
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx"""]
    out += delay(c - 12, "y", f"{c - 1} cycles a turn")
    out += [f"""\
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #{wrap}
        tay"""]
    out += labelled("wait", delay(c - 5, "x", f"{c} cycles a turn: one line"))
    out += ["""\
        dey
        bne wait
        rts"""]
    return lines_(out)


def consts(extra=""):
    return f"""\
SYNCLINE = {SYNCLINE}
TOPLINE  = {TOPLINE}
{extra}"""


def lead(line, before, std=PAL, at=WRITE_AT):
    """the delay that puts the first write in cycle `at` of `line`, when
    `before` cycles of other instructions come between the return of sync
    and the write itself (the write is the last cycle of its instruction)"""
    n = (line - TOPLINE) * std.cyc + at - SYNC_RETURNS - before
    assert n == 0 or n >= 2, n
    return n


def table(name, values, end=True):
    out = ["!align 255, 0                   ; a table must not cross a page", name]
    for i in range(0, len(values), 16):
        out.append("        !byte " + ", ".join(str(v) for v in values[i:i + 16]))
    if end:
        out.append(f"{name}_end")
    return lines_(out)


def kernel_check(first, last):
    return f"""\
!if >{first} != >{last} {{
        !error "the loop crosses a page: a branch would take a cycle more" }}"""


def screen_off():
    return """\
        lda #$0b                ; screen off: no window, no bad lines
        sta CTRL1"""


# ---------------------------------------------------------------------------
# 23.1 one colour per line

def bars_table():
    t = []
    for name in ("blues", "warm", "greens", "greys", "blues"):
        t += [0] * 8 + doubled(up_down(RAMPS[name]))
    return t + [0] * 8


def bars(tab, name, what, count=None, std=PAL, at=WRITE_AT, early=True, pad=0):
    """one write a line to the border, from a table. count: a number written
    in the source (bars_bad); None lets ACME count the table"""
    c = std.cyc
    lcount = f"#{count}" if count is not None else "#colours_end - colours"
    first = TOPLINE + 1 if early else TOPLINE
    n = lead(first, 2 + 4 + 3, std, at) if early else 0
    pre = delay(n, "y", f"the first write: line {first}, cycle {at}") if n else []
    where = f"cycle {at}" if early else f"cycle {SYNC_RETURNS + 9}"
    why = "off the screen" if early else "in mid-line"
    return f"""\
; {name}.asm -- chapter 23: {what}
; The screen is off, so the whole frame is border and no line is a bad line.
; Every frame: wait for line TOPLINE with sync, then one line per turn of the
; loop, {c} cycles, writing the border colour from the table `colours`.
{HEAD}
{consts()}
start   sei{chr(10) if pad else ''}{lines_(delay(pad, "y", f"{pad} cycles: a later start (meas23.py)"))}
{screen_off()}
!align 255, 0, $ea              ; the loop must not cross a page
frame   jsr sync                ; line TOPLINE, cycle {SYNC_RETURNS}
        ldx #0                  ; 2
{lines_(pre)}
line    lda colours,x           ; 4
        sta BORDER              ; 4: written in {where}, {why}
{lines_(delay(c - 15, "y", f"{c - 15} cycles: the line is {c}"))}
        inx                     ; 2
{stmt("        cpx " + lcount, "2: the lines of the table")}
        bne line                ; 3
        jmp frame
loop_end

{sync_piece(std)}

{table("colours", tab)}
"""


# ---------------------------------------------------------------------------
# 23.2 bars that move

MOVE_H = 160            # lines 41 to 200
MOVE_SPEED = 2          # steps of the sine in a frame
MOVE_BARS = [("blues", 0), ("warm", 85), ("greens", 170)]    # drawn in this order
PHASE = 0xFB            # zero page: the step of the sine


def move_bar(name):
    return doubled(up_down(RAMPS[name]))


def sine_table():
    top = MOVE_H - max(len(move_bar(n)) for n, _ in MOVE_BARS)
    return [round(top / 2 * (1 + math.sin(2 * math.pi * i / 256))) for i in range(256)]


def moving_frame(phase):
    """what moving.prg shows on lines 41 to 200 in the frame whose PHASE is
    `phase` (the model meas23.py fits to the photographs)"""
    s = sine_table()
    buf = [0] * MOVE_H
    for name, off in MOVE_BARS:
        p = s[(phase + off) & 0xFF]
        b = move_bar(name)
        buf[p:p + len(b)] = b
    return buf


def moving():
    n = lead(TOPLINE + 1, 2 + 4 + 3)
    draws = []
    for i, (name, off) in enumerate(MOVE_BARS):
        draws.append(f"        +draw bar{i}, bar{i}_end - bar{i}, {off:<8}; {name}")
    bars_data = "\n".join(table(f"bar{i}", move_bar(n_)) for i, (n_, _) in enumerate(MOVE_BARS))
    return f"""\
; moving.asm -- chapter 23: three bars that move on a sine.
; The loop of bars.asm shows the table `buf`, and empties it behind itself:
; the 48 cycles it had to spare are enough. In the lines after it, the
; program draws the three bars of the next frame into the empty table, each
; where the sine says, and steps the sine on.
{HEAD}
{consts()}
H        = {MOVE_H}                  ; lines of the effect: 41 to {TOPLINE + MOVE_H}
SPEED    = {MOVE_SPEED}                    ; steps of the sine in a frame
phase    = ${PHASE:02x}                  ; zero page: the step of the sine

!macro draw .bar, .length, .offset {{
        lda phase               ; this bar's step: the frame's, plus an offset
        clc
        adc #.offset
        tay
        lda sine,y              ; the line where the bar begins
        tax
        ldy #0
-       lda .bar,y              ; copy the bar into the table: a bar drawn
        sta buf,x               ; later covers one drawn before
        inx
        iny
        cpy #.length
        bne -
}}

start   sei
{screen_off()}
        lda #0                  ; an empty table to begin with
        ldx #H
-       sta buf - 1,x
        dex
        bne -
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle {SYNC_RETURNS}
        ldx #0                  ; 2
{lines_(delay(n, "y", f"the first write: line {TOPLINE + 1}, cycle {WRITE_AT}"))}
line    lda buf,x               ; 4
        sta BORDER              ; 4: cycle {WRITE_AT}
        lda #0                  ; 2
        sta buf,x               ; 5: the line is shown: empty it
{lines_(delay(41, "y", "41 cycles: the line is 63"))}
        inx                     ; 2
        cpx #H                  ; 2
        bne line                ; 3
loop_end
{chr(10).join(draws)}
        lda phase               ; the next frame: the sine steps on
        clc
        adc #SPEED
        sta phase
drawn   jmp frame

{sync_piece()}

{table("buf", [0] * MOVE_H)}
{table("sine", sine_table(), end=False)}
{bars_data}
"""


# ---------------------------------------------------------------------------
# 23.3 and 23.4 behind text: the screen on, and bad lines in the window

ROWS_FX = 24            # rows of the window under the effect: lines 51 to 242
LINES_FX = 8 * ROWS_FX


def light_table():
    t = []
    order = ["blues", "warm", "greens", "greys"]
    i = 0
    while len(t) < LINES_FX:
        t += doubled(up_down(LIGHT[order[i % 4]]), 3)
        i += 1
    return t[:LINES_FX]


def text_rows():
    out = []
    for r in range(25):
        a = FIRST_BAD + 8 * r
        out.append(f"ROW {r:2d}  LINES {a:3d}-{a + 7:3d}  BAD LINE {a:3d}".ljust(40))
    return out


def fill_text():
    """the text screen: one line per row, in black"""
    # !scr writes a lower-case letter as the screen code of the upper-case one
    rows = "\n".join(f'        !scr "{t.lower()}"' for t in text_rows())
    code = """\
        ldx #0                  ; the screen: 1,000 characters, in black
-       lda text,x
        sta SCREEN,x
        lda text + 250,x
        sta SCREEN + 250,x
        lda text + 500,x
        sta SCREEN + 500,x
        lda text + 750,x
        sta SCREEN + 750,x
        lda #0
        sta COLRAM,x
        sta COLRAM + 250,x
        sta COLRAM + 500,x
        sta COLRAM + 750,x
        inx
        cpx #250
        bne -"""
    return code, "text\n" + rows


def screen_on(ctrl2=0xC8):
    return f"""\
        lda #$1b                ; screen on, 25 rows, YSCROLL 3: the bad lines
        sta CTRL1               ; are 51, 59, 67 ... 243
        lda #${ctrl2:02x}
        sta CTRL2
        lda #0
        sta BORDER
        sta BACKGROUND"""


def naive():
    n = lead(FIRST_BAD, 2 + 4 + 3)
    code, data = fill_text()
    return f"""\
; naive.asm -- chapter 23: the loop of bars.asm, aimed at the background
; colour, with the screen on. It counts 63 cycles a line, and a bad line has
; fewer for the processor.
{HEAD}
{consts()}
start   sei
{code}
{screen_on()}
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle {SYNC_RETURNS}
        ldx #0                  ; 2
{lines_(delay(n, "y", f"the first write: line {FIRST_BAD}, cycle {WRITE_AT}"))}
line    lda colours,x           ; 4
        sta BACKGROUND          ; 4
{lines_(delay(48, "y", "48 cycles: the line is 63"))}
        inx                     ; 2
        cpx #NAIVE_LINES        ; 2
        bne line                ; 3
        jmp frame
loop_end

{sync_piece()}

{table("colours", light_table())}
{data}
"""


NAIVE_LINES = 176       # set so the late loop still ends before SYNCLINE


def behind(both=False):
    """bars behind text. both=True: the border too (full.asm, 23.4)"""
    name = "full" if both else "behind"
    if both:
        writes = ["        sta BORDER              ; 4: cycle 4",
                  "        sta BACKGROUND          ; 4: cycle 8"]
        spent = 14
    else:
        writes = ["        sta BACKGROUND          ; 4: cycle 4"]
        spent = 10
    w = "\n".join(writes)
    if both:
        # the row is too long for a branch back: beq over a jmp, 2 cycles more
        test, after = 7, "beq and jmp, 5"
        close = ("        beq done                ; 2\n        jmp row                 ; 3\n"
                 "done    lda #0                  ; the border black again, from\n"
                 "        sta BORDER              ; cycle 63 of line 242")
    else:
        test, after = 5, "bne, 3"
        close = "        bne row"
    # the bad line: from the cycle after the first write to the next line's
    # first write, the processor runs 7 cycles (5-11), 12 (55-63, 1-3) and
    # the write: 20. inx, the next line's lda and its sta take 10 of them,
    # and the second write 4 more.
    bad_rest = 20 - 10 - (spent - 10)
    n = lead(FIRST_BAD, 2 + 4 + 3)
    code, data = fill_text()
    what = ("border and background together: bars across the whole screen."
            if both else "bars behind text, with two kinds of line.")
    return f"""\
; {name}.asm -- chapter 23: {what}
; The screen is on, and every eighth line is a bad line: the chip takes 43
; cycles of it (12 to 54), and the processor has 20. So the loop is written
; as the screen is: a row of eight lines, one bad and seven normal.
{HEAD}
{consts()}
LINES    = {LINES_FX}                  ; rows 0 to {ROWS_FX - 1}: lines 51 to {FIRST_BAD + LINES_FX - 1}

!macro bad_line {{               ; 20 cycles for the processor, 43 for the chip
        lda colours,x           ; 4
{w}
        inx                     ; 2
{lines_(delay(bad_rest, comment="stopped from cycle 12 to 54"))}
}}

!macro normal_line {{            ; 63 cycles
        lda colours,x           ; 4
{w}
        inx                     ; 2
{lines_(delay(63 - spent, "y", f"{63 - spent}: the line is 63", anonymous=True))}
}}

!macro last_line {{              ; 63 cycles, with the test of the row's end
        lda colours,x           ; 4
{w}
        inx                     ; 2
{lines_(delay(63 - spent - test, "y", f"{63 - spent - test}: the line is 63", anonymous=True))}
        cpx #LINES              ; 2: then {after}
}}

start   sei
{code}
{screen_on()}
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle {SYNC_RETURNS}
        ldx #0                  ; 2
{lines_(delay(n, "y", f"the first write: line {FIRST_BAD}, cycle {WRITE_AT}, a bad line"))}
row     +bad_line               ; the first line of a row of characters
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +last_line
{close}
        jmp frame
loop_end

{sync_piece()}

{table("colours", light_table())}
{data}
"""


# ---------------------------------------------------------------------------
# 23.5 colour within a line

INLINE = (6, 10, 7)             # A, X, Y: blue, light red, yellow
BAND_A, BAND_B, BAND_LINES = 60, 120, 40
COUNT = 0xFB


def inline():
    a, x, y = INLINE
    # band A: the first write in cycle 13 of line 60. From sync's return:
    # lda #, sta zp, (delay), lda #, ldx #, ldy #, then sta's 3 cycles
    n_a = lead(BAND_A, 2 + 3 + 2 + 2 + 2 + 3, at=13)
    # band B: from the cycle after the black write (cycle 9 of line 100) to
    # line 120, cycle 13: lda #, sta zp, (delay), lda #, ldx #, ldy #, then
    # sta's 3 cycles. The delay's loop runs on Y: the colours are loaded after it
    n_b = (BAND_B - (BAND_A + BAND_LINES)) * 63 + 13 - 9 - (2 + 3 + 2 + 2 + 2 + 3)
    stores = []
    for i in range(4):
        stores += ["        sta BORDER              ; 4",
                   "        stx BORDER              ; 4",
                   "        sty BORDER              ; 4"]
    stores[0] = "        sta BORDER              ; 4: the first write, cycle 13"
    st_a = "\n".join(labelled("band_a", stores))
    st_b = "\n".join(labelled("band_b", stores))
    return f"""\
; inline.asm -- chapter 23: colour changes within a line.
; Three colours in A, X and Y, and twelve stores to the border, four cycles
; apart: stripes 32 pixels wide, as many as the screen shows. Band A is a
; loop of 63 cycles: the stripes stand still. Band B is the same loop with
; one cycle more: every line starts one cycle, eight pixels, later.
{HEAD}
{consts()}
count    = ${COUNT:02x}                  ; zero page: lines left in the band

start   sei
{screen_off()}
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle {SYNC_RETURNS}
        lda #{BAND_LINES}                 ; 2
        sta count               ; 3
{lines_(delay(n_a, "y", f"band A: line {BAND_A}, cycle 13"))}
        lda #{a}                  ; 2: three colours
        ldx #{x}                 ; 2
        ldy #{y}                  ; 2
{st_a}
        dec count               ; 5: cycles 58-62
        beq a_done              ; 2, or 3 when it jumps
{lines_(delay(5, comment="63 cycles a turn"))}
        jmp band_a              ; 3
a_done  lda #0                  ; 2
        sta BORDER              ; 4: black from cycle 8, off the screen
        lda #{BAND_LINES}                 ; 2
        sta count               ; 3
{lines_(delay(n_b, "y", f"band B: line {BAND_B}, cycle 13"))}
        lda #{a}                  ; 2: the colours again: the delay
        ldx #{x}                 ; 2  has used Y
        ldy #{y}                  ; 2
{st_b}
        dec count               ; 5
        beq b_done              ; 2, or 3
{lines_(delay(6, comment="64 cycles a turn: one too many"))}
        jmp band_b              ; 3
b_done  lda #0
        sta BORDER
        jmp frame
loop_end

{sync_piece()}
"""


# ---------------------------------------------------------------------------
# 23.6 gradients for games: a sky, hills, a beach and the sea

SKY_ROWS = range(0, 13)         # the sky: rows 0-12 (hills in rows 9-12)
HILL_ROWS = range(9, 13)
BEACH_ROW = 13
SEA_ROWS = range(14, 25)
HILL_SHARED = (13, 11)          # BG1 light green (tops), BG2 dark grey (far hills)
SEA_SHARED = (1, 3)             # BG1 white (foam), BG2 cyan (crests)
CHARS_AT = 0x2000               # the character set: $D018 = $18


def gradient(stops, lengths):
    """bands of colour, each step from one colour to the next made of
    four interleaved lines: a c a c, then the next colour"""
    out = []
    for i, (c, n) in enumerate(zip(stops, lengths)):
        out += [c] * n
        if i + 1 < len(stops):
            d = stops[i + 1]
            out += [d, c, d, c]
    return out


def sky_tables():
    """per line, 51 to 242: the background, and the shared colours written on
    the last line of each row (for the row below it)"""
    sky = gradient([6, 4, 14, 3, 7, 1], [10, 10, 12, 14, 14, 24])   # 104 lines: rows 0-12
    assert len(sky) == 13 * 8, len(sky)
    beach = [7] * 8
    sea = gradient([3, 14, 4, 6], [10, 16, 18, 16])              # 72 lines: rows 14-22, +
    sea = (sea + [6] * 80)[:LINES_FX - len(sky) - len(beach)]
    bg = sky + beach + sea
    s1, s2 = [0] * LINES_FX, [0] * LINES_FX
    for r in range(ROWS_FX):
        nxt = HILL_SHARED if r + 1 <= BEACH_ROW else SEA_SHARED
        for i in range(8 * r, 8 * r + 8):
            s1[i], s2[i] = nxt
    return bg, s1, s2


def sky_scene():
    """the picture in multicolour cells: 160 x 200 pixel pairs, each 0-3
    (0 background, 1 BG1, 2 BG2, 3 the cell's own colour)"""
    W, H = 160, 200
    pix = [[0] * W for _ in range(H)]
    own = [[0] * 40 for _ in range(25)]          # the colour of '3', per cell
    # the sun: yellow, rows 2-6
    cx, cy, r = 112, 34, 9
    for y in range(H):
        for x in range(W):
            if ((x - cx) * 2) ** 2 + (y - cy) ** 2 <= (2 * r) ** 2:
                pix[y][x] = 3
    for row in range(1, 7):
        for col in range(40):
            own[row][col] = 7
    # hills: a far ridge (BG2) and a near one (own colour, green, BG1 on top)
    y0 = HILL_ROWS[0] * 8
    for x in range(W):
        far = y0 + 3 + round(5 + 5 * math.sin(2 * math.pi * (x + 20) / 110)
                             + 2 * math.sin(2 * math.pi * x / 37))
        near = y0 + 14 + round(6 + 6 * math.sin(2 * math.pi * (x + 70) / 140)
                               + 2 * math.sin(2 * math.pi * x / 29))
        for y in range(y0, BEACH_ROW * 8):
            if y >= near:
                pix[y][x] = 1 if y < near + 2 else 3
            elif y >= far:
                pix[y][x] = 2
    for row in HILL_ROWS:
        for col in range(40):
            own[row][col] = 5
    # the beach: sand, the cell's own colour only (its last line must not use
    # BG1 or BG2: they change there)
    for y in range(BEACH_ROW * 8, BEACH_ROW * 8 + 8):
        for x in range(W):
            pix[y][x] = 3
    for col in range(40):
        own[BEACH_ROW][col] = 7
    # the sea: crests, more and longer towards the bottom
    seed = 23
    for row in SEA_ROWS:
        for col in range(40):
            own[row][col] = 6
        k = row - SEA_ROWS[0]
        for line in (2, 6):
            y = row * 8 + line
            x = 0
            while x < W:
                seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
                gap = 6 + (seed >> 8) % max(4, 30 - 2 * k)
                length = 2 + k // 3 + (seed >> 16) % 3
                x += gap
                for i in range(length):
                    if x + i < W:
                        pix[y][x + i] = 1 if i < length // 2 else 2
                        if y + 1 < H and i in range(1, length - 1):
                            pix[y + 1][x + i] = 3
                x += length
    # cells: the character set is built from the cells that occur
    chars, screen = [bytes(8)], []
    for row in range(25):
        for col in range(40):
            cell = []
            for y in range(8):
                b = 0
                for x in range(4):
                    b = b << 2 | pix[row * 8 + y][col * 4 + x]
                cell.append(b)
            cell = bytes(cell)
            if cell not in chars:
                chars.append(cell)
            screen.append(chars.index(cell))
    assert len(chars) <= 256, len(chars)
    colour = [8 | own[r][c] for r in range(25) for c in range(40)]
    return pix, b"".join(chars), bytes(screen), bytes(colour)


def sky():
    bg, s1, s2 = sky_tables()
    n = lead(FIRST_BAD, 2 + 4 + 3)
    spent_last = 4 + 4 + 4 + 4 + 4 + 4 + 2
    return f"""\
; sky.asm -- chapter 23: a sky and a sea for a game screen.
; Multicolour characters. The background colour changes on every line: a sky
; that grows lighter to the hills, a sea that grows darker to the bottom.
; BG1 and BG2, the colours every cell shares, are written on the last line of
; each row for the row below: green and grey for the hills, white and cyan
; for the sea. They change only under the beach, whose last line uses neither.
{HEAD}
{consts()}
LINES    = {LINES_FX}                  ; rows 0 to {ROWS_FX - 1}: lines 51 to {FIRST_BAD + LINES_FX - 1}

!macro bad_line {{               ; 20 cycles for the processor, 43 for the chip
        lda colours,x           ; 4
        sta BACKGROUND          ; 4: cycle 4
        inx                     ; 2
{lines_(delay(10, comment="stopped from cycle 12 to 54"))}
}}

!macro normal_line {{            ; 63 cycles
        lda colours,x           ; 4
        sta BACKGROUND          ; 4: cycle 4
        inx                     ; 2
{lines_(delay(53, "y", "53: the line is 63", anonymous=True))}
}}

!macro last_line {{              ; 63 cycles: the shared colours for the next row
        lda colours,x           ; 4
        sta BACKGROUND          ; 4: cycle 4
        lda shared1,x           ; 4
        sta BG1                 ; 4: cycle 12
        lda shared2,x           ; 4
        sta BG2                 ; 4: cycle 20, on the screen: this line
        inx                     ; 2   must not use BG2 where it changes
{lines_(delay(63 - spent_last - 5, "y", f"{63 - spent_last - 5}: the line is 63", anonymous=True))}
        cpx #LINES              ; 2: then bne, 3
}}

start   sei
        ldx #0                  ; the screen and its colours, from the files
-       lda screen,x
        sta SCREEN,x
        lda screen + 250,x
        sta SCREEN + 250,x
        lda screen + 500,x
        sta SCREEN + 500,x
        lda screen + 750,x
        sta SCREEN + 750,x
        lda colour,x
        sta COLRAM,x
        lda colour + 250,x
        sta COLRAM + 250,x
        lda colour + 500,x
        sta COLRAM + 500,x
        lda colour + 750,x
        sta COLRAM + 750,x
        inx
        cpx #250
        bne -
        lda #$18                ; screen at $0400, characters at ${CHARS_AT:04x}
        sta MEMPTR
{screen_on(0xD8)}
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle {SYNC_RETURNS}
        ldx #0                  ; 2
{lines_(delay(n, "y", f"the first write: line {FIRST_BAD}, cycle {WRITE_AT}, a bad line"))}
row     +bad_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +last_line
        bne row
        jmp frame
loop_end

{sync_piece()}

{table("colours", bg)}
{table("shared1", s1)}
{table("shared2", s2)}
screen  !binary "sky_screen.bin"
colour  !binary "sky_colour.bin"
* = ${CHARS_AT:04x}
        !binary "sky_chars.bin"
"""


# ---------------------------------------------------------------------------

def write(name, text):
    if "\nloop_end\n" in text:
        text = text.rstrip("\n") + "\n\n" + kernel_check("frame", "loop_end") + "\n"
    with open(os.path.join(HERE, name), "w") as f:
        f.write(text)


PROGRAMS = ["bars", "bars_mid", "bars_bad", "moving", "naive", "behind", "full",
            "inline", "sky", "bars_ntsc"]


def bars_bad_table():
    """bars.asm's table with a sixth bar put in before the last black lines"""
    t = bars_table()
    return t[:-8] + doubled(up_down(RAMPS["warm"])) + [0] * 8


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    t = bars_table()
    write("bars.asm", bars(t, "bars", "one colour per line, from a table."))
    write("bars_mid.asm", bars(t, "bars_mid", "the loop of bars.asm without the "
                               "delay before it: it writes in the middle of the line.",
                               early=False))
    write("bars_bad.asm", bars(bars_bad_table(), "bars_bad",
                               "a bar added to the table, and the count of lines "
                               "left as a number.", count=len(t)))
    write("moving.asm", moving())
    write("naive.asm", naive().replace("NAIVE_LINES", str(NAIVE_LINES)))
    write("behind.asm", behind())
    write("full.asm", behind(both=True))
    write("inline.asm", inline())
    _, chars, screen, colour = sky_scene()
    for name, data in (("sky_chars.bin", chars), ("sky_screen.bin", screen),
                       ("sky_colour.bin", colour)):
        with open(os.path.join(HERE, name), "wb") as f:
            f.write(data)
    write("sky.asm", sky())
    write("bars_ntsc.asm", bars(t, "bars_ntsc", "bars.asm counted for NTSC: 65 "
                                "cycles a line, 263 lines a frame.", std=NTSC))


if __name__ == "__main__":
    main()
