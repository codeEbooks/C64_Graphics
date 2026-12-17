#!/usr/bin/env python3
"""gen16.py -- the shapes and the sources of chapter 16, "Movement and
animation: frames, fixed point, and tables".

    python3 gen16.py

No source of this chapter is written by hand, and no shape either: the ball,
the block and the walker's ten frames are drawn here, into shapes.txt, and
tools/sprites.py turns them into shapes.bin. The tables of the programs, a
sine and a path, are computed here too. The programs:

    once.asm     16.1: a ball moves one pixel a frame, from line 251 of the
                 lower border, once the line is over
    again.asm    16.1: the same, waiting only for line 251: it moves again
                 and again while the line lasts
    speeds.asm   16.2: eight balls at eight speeds, 1/8 to 1 pixel a frame,
                 X in fixed point, 16 bits of pixels and 8 of fraction
    gravity.asm  16.2: a ball thrown, falling and bouncing, Y and its speed
                 in fixed point; a dot in the bitmap where it was each frame
    wave.asm     16.3: eight balls in a sine wave, one table of 256 bytes
    orbit.asm    16.3: eight balls along a path of 256 points, three tables
    strip.asm    16.4: eight walkers, each a step ahead of the one before:
                 one sequence of shapes and how long each stays
    stroll.asm   16.4: one walker crossing the screen, one waving: two
                 sequences, one routine
    joy.asm      16.5: joystick 2 moves a ball over the whole window, X in
                 nine bits; the port and the position on the screen
    pace.asm     16.6: sixty pixels a second on every chip: the program
                 counts the lines of the frame and picks its step
    torn.asm     Where it breaks: a tall block moving four pixels a frame,
                 moved while the beam is drawing it
    whole.asm    the same, moved from the lower border

Every picture a program shows is drawn by tools/vicmem.py from the memory
and the registers the monitor saves, and from the steps the program made
before the photographed frame, made again in Python; meas16.py holds the
photographs to it.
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
done16 = G11.done11
CLS, SETX = G14.CLS, G14.SETX

# --- the shapes: bank 0, after the programs ------------------------------------
SHAPES = 0x3000                 # blocks 192-203: shapes.bin
BALL, BLOCK, WALK, STAND, WAVE = 192, 193, 194, 202, 203
WALK_FRAMES = 8                 # blocks 194-201
POINTERS = 0x07F8
BM_BALL = 253                   # the bitmap programs: the ball at $3f40, after the bitmap
GREY = 12                       # the border of every program

BALL_CX, BALL_CY = 11, 10       # the ball's centre, in the sprite
BALL_R = 8.2

# 16.1
ONCE_X, ONCE_Y = 24, 120        # the ball starts at the window's left edge
ONCE_FRAMES = 150

# 16.2: eight speeds, n + 1 eighths of a pixel a frame
SPEED_Y = [52 + 24 * n for n in range(8)]
SPEED_X = 24
SPEED_STEP = [32 * (n + 1) for n in range(8)]          # in 1/256 of a pixel
SPEED_COLOURS = [1, 7, 3, 13, 15, 10, 14, 5]
SPEED_FRAC = ["1/8", "1/4", "3/8", "1/2", "5/8", "3/4", "7/8", "1"]
SPEED_COL = 30
WRAP = 344                      # X from here on is out of the window: back to 0

# 16.2: gravity, in the bitmap's own coordinates (0-319, 0-199)
GX0, GY0 = 8, 186               # the ball's centre at the start: on the floor
GVX = 0x00C0                    # 3/4 of a pixel a frame, to the right
GVY0 = -4 * 256                 # four pixels a frame, up
GRAV = 0x0010                   # 1/16 of a pixel a frame, every frame
FLOOR = GY0                     # the centre never goes below it
GROUND = FLOOR + 9              # the line under the ball
GRIGHT = 308                    # X stops here
GRAV_FRAMES = 450
BM_COLOURS = 0x01               # ink 0 black, paper 1 white
BALL_INK = 2                    # red: dark on white
SPRITE_DX, SPRITE_DY = 24 - BALL_CX, 51 - 1 - BALL_CY   # bitmap -> chip: X + 13, Y + 40

# 16.3
SINE_BASE, SINE_AMP = 130, 48
WAVE_X = [36 + 40 * n for n in range(8)]
WAVE_STEP = 4                   # the phase moves on 4 of 256 a frame: 64 frames a wave
WAVE_GAP = 32                   # each ball 32 places after the one before
WAVE_COLOURS = [1, 7, 3, 13, 15, 10, 14, 5]
PATH_CX, PATH_CY, PATH_AX, PATH_AY = 160, 96, 140, 70   # a figure of eight, bitmap coordinates


def sine_table():
    return [SINE_BASE + round(SINE_AMP * math.sin(2 * math.pi * i / 256)) for i in range(256)]


def path_points():
    """the figure of eight, 256 points: the ball's centre in the bitmap"""
    return [(PATH_CX + round(PATH_AX * math.sin(2 * math.pi * i / 256)),
             PATH_CY + round(PATH_AY * math.sin(4 * math.pi * i / 256))) for i in range(256)]


def path_chip():
    """the same points as the chip's X (nine bits) and Y"""
    return [(x + SPRITE_DX, y + SPRITE_DY) for x, y in path_points()]


# 16.4
DUR = 4                         # frames a walking shape stays
STRIP_X = [36 + 36 * n for n in range(8)]
GROUND_ROW_STRIP, GROUND_ROW_STROLL = 9, 18
STRIP_Y = 51 + 8 * GROUND_ROW_STRIP - 22        # the feet, row 20, on the line above the ground
STROLL_Y = 51 + 8 * GROUND_ROW_STROLL - 22
STROLL_X0 = 24
WAVER_X = 290
GROUND_INK = 11
WAVE_SEQ = [(STAND, 50), (WAVE, 8), (STAND, 8), (WAVE, 8), (STAND, 8), (WAVE, 8)]

# 16.5
JOY_X, JOY_Y = 172, 140         # the middle of the window
JOY_STEP = 2
JOY_LEFT, JOY_RIGHT, JOY_TOP, JOY_BOTTOM = 24, 320, 50, 229   # the ball wholly inside (chapter 14)
JOY_INK, JOY_FIRE_INK = 1, 7

# 16.6: sixty pixels a second
PIXELS_A_SECOND = 60
CHIPS = [("PAL, 6569", 312, 63, 985248), ("NTSC, 6567R8", 263, 65, 1022727),
         ("old NTSC, 6567R56A", 262, 64, 1022727)]


def frames_a_second(lines, cycles, clock):
    return clock / (lines * cycles)


def pace_steps():
    """the step of each chip in 1/256 of a pixel"""
    return [round(256 * PIXELS_A_SECOND / frames_a_second(l, c, k)) for _n, l, c, k in CHIPS]


PACE_Y = (51 + 8 * 8 - 1, 51 + 8 * 14 - 1)     # rows 8-10 and 14-16, under their labels
PACE_X = 24

# Where it breaks
TORN_X, TORN_Y = 24, 100        # a block twice as tall: lines 101-142
TORN_STEP = 4
TORN_LINE = 120                 # torn.asm waits for this line, and its end: the block's middle
WHOLE_LINE = 251


# --- the shapes ---------------------------------------------------------------------
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def draw(segments, discs):
    """a pixel is on if its centre is within a segment's width of it, or in a
    disc; segments are (x0, y0, x1, y1, width)"""
    rows = []
    for y in range(SP.H):
        row = ""
        for x in range(SP.W):
            cx, cy = x + 0.5, y + 0.5
            on = any(math.hypot(cx - dx, cy - dy) <= r for dx, dy, r in discs)
            on = on or any(seg_dist(cx, cy, *s[:4]) <= s[4] for s in segments)
            row += "#" if on else "."
        rows.append(row)
    return rows


def ball_rows():
    rows = []
    for y in range(SP.H):
        rows.append("".join("#" if math.hypot(x - BALL_CX, y - BALL_CY) <= BALL_R
                            and math.hypot(x - 8, y - 7) > 1.5 else "." for x in range(SP.W)))
    return rows


HIP, SHOULDER, HEAD_C = (12.0, 12.0), (12.0, 7.0), (12.0, 2.6)
THIGH, SHIN, FOOT = 4.4, 4.4, 2.2
ARM = 6.5
SWING, BEND, ARM_SWING = 28, 40, 50     # degrees
LIMB, BODY = 0.9, 1.4                   # half widths: limbs 2 pixels, the body 3


def limb(start, length, angle):
    a = math.radians(angle)
    return (start[0] + length * math.sin(a), start[1] + length * math.cos(a))


def figure(legs, arms):
    """legs: two (thigh angle, knee bend); arms: two angles; 0 is straight
    down, positive towards +X, the way the walker goes"""
    segs = [(12.5, 6.0, 12.5, HIP[1], BODY)]
    for a, bend in legs:
        knee = limb(HIP, THIGH, a)
        ankle = limb(knee, SHIN, a - bend)
        segs += [(*HIP, *knee, LIMB), (*knee, *ankle, LIMB),
                 (*ankle, ankle[0] + FOOT, ankle[1], LIMB)]
    for a in arms:
        segs.append((*SHOULDER, *limb(SHOULDER, ARM, a), LIMB))
    return draw(segs, [(*HEAD_C, 2.6)])


def walk_angles(k):
    th = 2 * math.pi * k / WALK_FRAMES
    a = SWING * math.sin(th)
    legs = [(a, BEND * max(0.0, math.cos(th))), (-a, BEND * max(0.0, -math.cos(th)))]
    return legs, [-ARM_SWING / SWING * a, ARM_SWING / SWING * a]


def walk_rows(k):
    return figure(*walk_angles(k))


def stride():
    """how far back the foot on the ground moves in half a cycle, four shapes:
    from +SWING to -SWING with the leg straight"""
    return 2 * (THIGH + SHIN) * math.sin(math.radians(SWING))


def walk_step():
    """the walker's speed, 1/256 of a pixel a frame: the stride in four shapes
    of DUR frames each, so that the foot on the ground stays where it is"""
    return round(256 * stride() / (4 * DUR))


def shapes_text():
    out = ["; shapes.txt -- chapter 16: the shapes of every program, for blocks",
           f"; {BALL}-{WAVE}, ${SHAPES:04x}-${SHAPES + 64 * (WAVE - BALL + 1) - 1:04x} in bank 0. "
           "Drawn by gen16.py, not by",
           "; hand; tools/sprites.py turns them into shapes.bin.", ""]
    items = [(BALL, "ball", ball_rows()), (BLOCK, "block", ["#" * 24] * 21)]
    items += [(WALK + k, f"walk {k}", walk_rows(k)) for k in range(WALK_FRAMES)]
    items += [(STAND, "stand", figure([(0, 0), (0, 0)], [-12, 12])),
              (WAVE, "wave", figure([(0, 0), (0, 0)], [-12, 125]))]
    for block, label, rows in items:
        out.append(f"sprite {block} {label}")
        out += rows
        out.append("")
    return "\n".join(out)


def shapes():
    """{block: 63 bytes}"""
    _f, sp = SP.parse_text(open(os.path.join(HERE, "shapes.txt")).read(), "shapes.txt")
    return {b: d for b, _l, d in sp}


# --- the sources -------------------------------------------------------------
ZP = """
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
ink     = $0b                   ; cls: the colour of every cell
xlo     = $12                   ; sprite 0's X, nine bits (setx, chapter 14)
xhi     = $13
port    = $14                   ; joy: the port, as read
ypos    = $15                   ; joy: Y
phase   = $16                   ; wave, orbit: the place in the table
msb     = $17                   ; the ninth bits, built a sprite at a time
chip    = $18                   ; pace: 0 PAL, 1 NTSC, 2 old NTSC
last    = $19                   ; pace: the low eight bits of the frame's last line
fx      = $20                   ; X of eight sprites: the fractions, $20-$27...
lx      = $28                   ; ...the low eight bits of the pixels, $28-$2f...
hx      = $30                   ; ...and the ninth bit, $30-$37
seq     = $38                   ; animation: each sprite's place in its sequence
tim     = $40                   ; animation: the frames left on each sprite's shape
"""

BM_ZP = """
; ---- zero page of the bitmap programs, after chapter 11's ($02-$29, $fb-$fe)
gxf     = $30                   ; gravity: X, a fraction...
gxl     = $31                   ; ...and 16 bits of pixels
gxh     = $32
gyf     = $33                   ; gravity: Y, a fraction and a pixel
gyl     = $34
vyf     = $35                   ; gravity: the speed in Y, signed: a fraction...
vyl     = $36                   ; ...and pixels
tf      = $37                   ; gravity: a speed for a while
tl      = $38
phase   = $39                   ; orbit: the place on the path
msb     = $3a                   ; orbit: the ninth bits
"""

EQU = f"""
SHAPES  = ${SHAPES:04x}                 ; blocks {BALL}-{WAVE}: ball, block, walker
POINTERS = SCREEN + $3f8        ; ${POINTERS:04x}: the screen kilobyte's last eight bytes
"""


def head(name, what, bitmap=False):
    words = " ".join(w.strip() for w in what)
    L = textwrap.wrap(f"{name}.asm -- chapter 16: {words}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    L += [HEAD.rstrip("\n")]
    if bitmap:
        L += [f"BITMAP  = ${G11.BITMAP:04x}",
              "POINTERS = SCREEN + $3f8        ; the screen kilobyte's last eight bytes",
              G11.ZP.strip("\n"), BM_ZP.strip("\n")]
    else:
        L += [EQU.strip("\n"), ZP.strip("\n")]
    return L


def shape_data():
    return ["", "; ---- the shapes, made by tools/sprites.py from shapes.txt",
            "        * = SHAPES", '        !binary "shapes.bin"']


def frame_routine(label, line, end=True, what=""):
    L = [f"; ---- {label}: waits for line {line}{what}" + (", and for its end" if end else
                                                         ", and not for its end")]
    L += A((label, f"lda #{line}"), (f"{label}w1", "cmp RASTER"), ("", f"bne {label}w1"))
    if end:
        L += A((f"{label}w2", "cmp RASTER"), ("", f"beq {label}w2"))
    L += A(("", "rts"))
    return "\n" + "\n".join(L) + "\n"


FRAME = frame_routine("frame", 251, what=", the lower border")
FRAME1 = frame_routine("frame", 251, end=False, what=", the lower border")


def scene(background=0, border=GREY, ink=1):
    """the colours, the screen cleared, and the screen at $0400 with the
    ROM's first set of glyphs, whatever the machine started with"""
    return G14.scene(background, border, ink) + A(("", "lda #$15", "$0400, ROM set 1"),
                                                 ("", "sta MEMPTR"))


def program(L, parts, shapes=True):
    L = L + [G8.routines(*parts).rstrip("\n")] if parts else L
    if shapes:
        L += shape_data()
    return "\n".join(L) + "\n"


# --- 16.1 ----------------------------------------------------------------------------
def mover(name, once):
    what = (["a ball moves right one pixel a frame: the program waits for line",
             "251, the first of the lower border, and for its end, then moves it",
             "with one instruction."] if once else
            ["once.asm with the frame routine that waits for line 251 and not",
             "for its end: the move is so short that the line is still 251 when",
             "the program comes back to wait, and it moves again, and again."])
    L = head(name, what)
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += A(("", f"lda #{BALL}"), ("", "sta POINTERS"),
           ("", "lda #1"), ("", "sta SP0COL"),
           ("", f"lda #{ONCE_X}", f"X {ONCE_X}, the window's left edge"), ("", "sta SP0X"),
           ("", f"lda #{ONCE_Y}"), ("", "sta SP0Y"),
           ("", "lda #%00000001"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame", "wait..."),
           ("step", "inc SP0X", "...and move: X + 1"),
           ("stepped", "jmp loop"))
    L += ["", *text("title", "once a frame: line 251, then its end" if once
                    else "again and again: line 251, not its end")]
    return program(L, [CLS, FRAME if once else FRAME1, G8.ROWS, G8.PRINT])


# --- 16.2 ----------------------------------------------------------------------------
def speeds_asm():
    L = head("speeds", ["eight balls moving right, at 1/8, 2/8 ... 8/8 of a pixel a frame.",
                        "Each X is three bytes: a fraction, the low eight bits of the",
                        "pixels and the ninth; the step is a fraction and a whole",
                        "number. The carry out of the fraction moves the ball."])
    L += quiet()
    L += scene()
    for n, frac in enumerate(SPEED_FRAC):
        row = (SPEED_Y[n] + 1 + BALL_CY - 51) // 8
        L += say(f"lab{n}", row, SPEED_COL)
    L += A(("", "ldx #7", "eight balls"),
           ("sp0", f"lda #{BALL}"), ("", "sta POINTERS,x"),
           ("", "lda colours,x"), ("", "sta SP0COL,x"),
           ("", "lda #0", "X: no fraction..."), ("", "sta fx,x"),
           ("", f"lda #{SPEED_X}", f"...{SPEED_X} pixels..."), ("", "sta lx,x"),
           ("", "lda #0", "...under 256"), ("", "sta hx,x"),
           ("", "dex"), ("", "bpl sp0"),
           ("", "ldx #15", "Y, and X's low bits, of the eight"),
           ("sp1", "lda places,x"), ("", "sta SP0X,x"),
           ("", "dex"), ("", "bpl sp1"),
           ("", "lda #0"), ("", "sta MSIGX"),
           ("", "lda #%11111111"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "ldx #7", "each ball: X + its step"),
           ("sp2", "clc"),
           ("", "lda fx,x", "the fractions..."),
           ("", "adc stepf,x"),
           ("", "sta fx,x"),
           ("", "lda lx,x", "...the carry, and the whole pixels..."),
           ("", "adc stepi,x"),
           ("", "sta lx,x"),
           ("", "lda hx,x", "...and the carry into the ninth bit"),
           ("", "adc #0"),
           ("", "sta hx,x"),
           ("", "beq sp3", f"from X {WRAP} on, out of the window:"),
           ("", "lda lx,x"),
           ("", f"cmp #<{WRAP}"),
           ("", "bcc sp3"),
           ("", "lda #0", "back to 0"),
           ("", "sta lx,x"),
           ("", "sta hx,x"),
           ("sp3", "dex"),
           ("", "bpl sp2"),
           ("", "ldx #7", "to the chip: X's low bits..."),
           ("", "ldy #14"),
           ("sp4", "lda lx,x"),
           ("", "sta SP0X,y"),
           ("", "lda hx,x", "...and the ninth bits, sprite 7 first"),
           ("", "lsr"),
           ("", "rol msb"),
           ("", "dey"),
           ("", "dey"),
           ("", "dex"),
           ("", "bpl sp4"),
           ("", "lda msb"),
           ("", "sta MSIGX"),
           ("stepped", "jmp loop"))
    L += [""]
    L += [asm_line("stepf", "!byte " + ", ".join(f"${s & 255:02x}" for s in SPEED_STEP),
                   "the steps: fractions...")]
    L += [asm_line("stepi", "!byte " + ", ".join(str(s >> 8) for s in SPEED_STEP),
                   "...and whole pixels")]
    L += G14.xy_table("places", [SPEED_X] * 8, SPEED_Y)
    L += G14.colours_table("colours", SPEED_COLOURS)
    for n, frac in enumerate(SPEED_FRAC):
        L += text(f"lab{n}", f"{frac:>3} ${SPEED_STEP[n]:04x}")
    return program(L, [CLS, FRAME, G8.ROWS, G8.PRINT])


def bm_start():
    """the bitmap on, cleared, the colours; the ball copied behind the bitmap"""
    return quiet() + A(("", f"lda #${BM_COLOURS:02x}", "every cell: ink 0 black, paper 1 white"),
                       ("", f"ldx #{GREY}", f"the border: {GREY}"), ("", "jsr bmon"),
                       ("", "ldx #62", f"the ball into block {BM_BALL}, ${64 * BM_BALL:04x}:"),
                       ("bmb", "lda ball,x", "after the 8,000 bytes of the bitmap, the"),
                       ("", f"sta ${64 * BM_BALL:04x},x", "clear has emptied it"),
                       ("", "dex"), ("", "bpl bmb"))


def bm_parts():
    return [G11.BMON, G11.CLEAR, G11.PLOT, FRAME, G11.TABLES]


def bm_ball():
    return ["", "; ---- the ball, made by tools/sprites.py from shapes.txt: block 192 of shapes.bin",
            asm_line("ball", f'!binary "shapes.bin", 63, {64 * (BALL - 192)}')]


def gravity_asm():
    L = head("gravity", [f"a ball thrown up at {-GVY0 // 256} pixels a frame, moving right at "
                         f"3/4 of a pixel a frame; every frame gravity adds 1/16 of a pixel "
                         "to its speed down. On the floor it bounces back at 7/8 of the "
                         "speed. X and Y and the speed are fixed point, a byte of "
                         "fraction; every frame the bitmap gets a dot where the ball's "
                         "centre is."], bitmap=True)
    L += bm_start()
    L += A(("", "lda #0", f"the ground: line {GROUND}, X 0-319"), ("", "sta xl"), ("", "sta xh"),
           ("", f"lda #{GROUND}"), ("", "sta yy"),
           ("gr1", "jsr plot"),
           ("", "inc xl"), ("", "bne gr2"), ("", "inc xh"),
           ("gr2", "lda xh"), ("", "beq gr1"), ("", "lda xl"), ("", "cmp #<320"),
           ("", "bcc gr1"),
           ("", f"lda #{BM_BALL}"), ("", "sta POINTERS"),
           ("", f"lda #{BALL_INK}"), ("", "sta SP0COL"),
           ("", "lda #0", f"X {GX0}, Y {GY0}, no fractions"), ("", "sta gxf"), ("", "sta gyf"),
           ("", "sta gxh"),
           ("", f"lda #{GX0}"), ("", "sta gxl"),
           ("", f"lda #{GY0}"), ("", "sta gyl"),
           ("", f"lda #<{GVY0 & 0xFFFF}", f"the speed in Y: {GVY0 / 256:g} pixels a frame"),
           ("", "sta vyf"),
           ("", f"lda #>{GVY0 & 0xFFFF}"), ("", "sta vyl"),
           ("", "jsr show", "the ball where it starts"),
           ("", "lda #%00000001"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "lda gxh", f"X: + 3/4, up to {GRIGHT}"),
           ("", "beq gv1"),
           ("", "lda gxl"),
           ("", f"cmp #<{GRIGHT}"),
           ("", "bcs gv2"),
           ("gv1", "clc"),
           ("", "lda gxf"),
           ("", f"adc #${GVX & 255:02x}"),
           ("", "sta gxf"),
           ("", "lda gxl"),
           ("", f"adc #{GVX >> 8}"),
           ("", "sta gxl"),
           ("", "lda gxh"),
           ("", "adc #0"),
           ("", "sta gxh"),
           ("gv2", "clc", f"the speed in Y: + 1/16, gravity"),
           ("", "lda vyf"),
           ("", f"adc #${GRAV & 255:02x}"),
           ("", "sta vyf"),
           ("", "lda vyl"),
           ("", f"adc #{GRAV >> 8}"),
           ("", "sta vyl"),
           ("", "clc", "Y: + the speed, up while it is negative"),
           ("", "lda gyf"),
           ("", "adc vyf"),
           ("", "sta gyf"),
           ("", "lda gyl"),
           ("", "adc vyl"),
           ("", "sta gyl"),
           ("", f"cmp #{FLOOR}", f"below the floor, line {FLOOR}?"),
           ("", "bcc gv3"),
           ("", "lda vyl", "only on the way down"),
           ("", "bmi gv3"),
           ("bounce", f"lda #{FLOOR}", "on the floor..."),
           ("", "sta gyl"),
           ("", "lda #0"),
           ("", "sta gyf"),
           ("", "lda vyl", "...the speed less an eighth of it..."),
           ("", "sta tl"),
           ("", "lda vyf"),
           ("", "sta tf"),
           ("", "lsr tl"), ("", "ror tf"),
           ("", "lsr tl"), ("", "ror tf"),
           ("", "lsr tl"), ("", "ror tf"),
           ("", "sec"),
           ("", "lda vyf"),
           ("", "sbc tf"),
           ("", "sta tf"),
           ("", "lda vyl"),
           ("", "sbc tl"),
           ("", "sta tl"),
           ("", "sec", "...the other way: 0 - it"),
           ("", "lda #0"),
           ("", "sbc tf"),
           ("", "sta vyf"),
           ("", "lda #0"),
           ("", "sbc tl"),
           ("", "sta vyl"),
           ("gv3", "jsr show"),
           ("stepped", "jmp loop"))
    L += ["",
          "; ---- show: a dot at the ball's centre, then the sprite on it: the chip's",
          f"; ---- X is the bitmap's + {SPRITE_DX}, its Y the bitmap's + {SPRITE_DY}",
          *A(("show", "lda gxl"), ("", "sta xl"), ("", "lda gxh"), ("", "sta xh"),
             ("", "lda gyl"), ("", "sta yy"), ("", "jsr plot"),
             ("", "clc"), ("", "lda gxl"), ("", f"adc #{SPRITE_DX}"), ("", "sta SP0X"),
             ("", "lda gxh"), ("", "adc #0"), ("", "sta MSIGX", "only sprite 0 is on"),
             ("", "clc"), ("", "lda gyl"), ("", f"adc #{SPRITE_DY}"), ("", "sta SP0Y"),
             ("", "rts"))]
    L += bm_ball()
    return program(L, bm_parts(), shapes=False)


# --- 16.3 ----------------------------------------------------------------------------
def wave_asm():
    L = head("wave", ["eight balls in a wave: ball n's Y is sine(phase + 32 n), from a",
                      "table of 256 bytes that gen16.py computed; the phase moves on 4",
                      "every frame, a whole wave in 64 frames."])
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += A(("", "ldx #7"),
           ("wv0", f"lda #{BALL}"), ("", "sta POINTERS,x"),
           ("", "lda colours,x"), ("", "sta SP0COL,x"),
           ("", "dex"), ("", "bpl wv0"),
           ("", "ldx #15"),
           ("wv1", "lda places,x", "X, and a first Y"), ("", "sta SP0X,x"),
           ("", "dex"), ("", "bpl wv1"),
           ("", f"lda #%{G14.msb(WAVE_X):08b}", "the ninth bits of X"), ("", "sta MSIGX"),
           ("", "lda #0"), ("", "sta phase"),
           ("", "jsr place"),
           ("", "lda #%11111111"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "lda phase"),
           ("", "clc"),
           ("", f"adc #{WAVE_STEP}"),
           ("", "sta phase"),
           ("", "jsr place"),
           ("stepped", "jmp loop"))
    L += ["", "; ---- place: ball n's Y = sine(phase + 32 n), for the eight; X stays",
          *A(("place", "ldx #14", "2 n: sprite 7 first"),
             ("pl1", "txa"),
             ("", "asl", "2 n x 16 = 32 n"),
             ("", "asl"),
             ("", "asl"),
             ("", "asl"),
             ("", "clc"),
             ("", "adc phase"),
             ("", "tay", "the ball's place in the table"),
             ("", "lda sine,y"),
             ("", "sta SP0Y,x"),
             ("", "dex"),
             ("", "dex"),
             ("", "bpl pl1"),
             ("", "rts"))]
    L += ["", *text("title", "eight balls, one table of 256 bytes")]
    L += G14.xy_table("places", WAVE_X, [SINE_BASE] * 8)
    L += G14.colours_table("colours", WAVE_COLOURS)
    L += ["", f"; ---- sine: {SINE_BASE} + {SINE_AMP} x sin(2 pi i / 256), rounded, "
          "i = 0-255 (gen16.py)"]
    L += G8.byte_rows("sine", sine_table())
    return program(L, [CLS, FRAME, G8.ROWS, G8.PRINT])


def orbit_asm():
    L = head("orbit", ["eight balls on a figure of eight, 256 points 32 apart: X in nine",
                       "bits and Y from three tables that gen16.py computed. First the",
                       "program draws the path, a dot at every point; then every frame",
                       "each ball moves on one point."], bitmap=True)
    L += bm_start()
    L += A(("", "ldx #0", "the path: 256 dots, at the ball's centre"),
           ("ob0", "sec"),
           ("", "lda pxl,x"), ("", f"sbc #{SPRITE_DX}", "the chip's X less "
                                f"{SPRITE_DX}: the bitmap's"), ("", "sta xl"),
           ("", "lda pxh,x"), ("", "sbc #0"), ("", "sta xh"),
           ("", "lda py,x"), ("", f"sbc #{SPRITE_DY}"), ("", "sta yy"),
           ("", "txa"), ("", "pha"),
           ("", "jsr plot"),
           ("", "pla"), ("", "tax"),
           ("", "inx"), ("", "bne ob0"),
           ("", "ldx #7"),
           ("ob1", f"lda #{BM_BALL}"), ("", "sta POINTERS,x"),
           ("", "lda colours,x"), ("", "sta SP0COL,x"),
           ("", "dex"), ("", "bpl ob1"),
           ("", "lda #0"), ("", "sta phase"),
           ("", "jsr place"),
           ("", "lda #%11111111"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "inc phase", "one point on"),
           ("", "jsr place"),
           ("stepped", "jmp loop"))
    L += ["", "; ---- place: ball n at point phase + 32 n of the path, for the eight",
          *A(("place", "ldx #14", "2 n: sprite 7 first"),
             ("pl1", "txa"),
             ("", "asl", "2 n x 16 = 32 n"),
             ("", "asl"),
             ("", "asl"),
             ("", "asl"),
             ("", "clc"),
             ("", "adc phase"),
             ("", "tay", "the ball's point"),
             ("", "lda pxl,y", "X, low eight bits"),
             ("", "sta SP0X,x"),
             ("", "lda py,y", "Y"),
             ("", "sta SP0Y,x"),
             ("", "lda pxh,y", "the ninth bit of X, into msb"),
             ("", "lsr"),
             ("", "rol msb"),
             ("", "dex"),
             ("", "dex"),
             ("", "bpl pl1"),
             ("", "lda msb"),
             ("", "sta MSIGX"),
             ("", "rts"))]
    L += G14.colours_table("colours", [2, 6, 9, 11, 4, 8, 0, 14])
    pts = path_chip()
    L += ["", f"; ---- the path: x = {PATH_CX} + {PATH_AX} sin(2 pi i / 256), "
          f"y = {PATH_CY} + {PATH_AY} sin(4 pi i / 256),",
          f"; ---- i = 0-255, in the bitmap; the tables hold the chip's X and Y "
          f"(+ {SPRITE_DX}, + {SPRITE_DY})"]
    L += G8.byte_rows("pxl", [x & 255 for x, _y in pts])
    L += G8.byte_rows("pxh", [x >> 8 for x, _y in pts])
    L += G8.byte_rows("py", [y for _x, y in pts])
    L += bm_ball()
    return program(L, bm_parts(), shapes=False)


# --- 16.4 ----------------------------------------------------------------------------
def walk_seq():
    return [(WALK + k, DUR) for k in range(WALK_FRAMES)]


ANIMATE = """
; ---- animate: for each sprite whose bit is in `who`, one frame less on its
; ---- shape; when none are left, the next pair of its sequence: a block for
; ---- the pointer and the frames it stays. A block of 0 sends the sprite
; ---- back to the first pair of its sequence, at first,x
animate ldx #7
an1     lda who,x
        beq an3                 ; not animated
        dec tim,x
        bne an3                 ; the same shape a while longer
        ldy seq,x
        iny                     ; the next pair
        iny
        lda seqs,y
        bne an2
        ldy first,x             ; the end: back to the first
an2     tya
        sta seq,x
        lda seqs,y              ; the block...
        sta POINTERS,x
        lda seqs+1,y            ; ...and how long it stays
        sta tim,x
an3     dex
        bpl an1
        rts
"""


def seq_rows(label, pairs, comments, most=4):
    """the pairs, at most `most` to a line, then the 0 that ends them; one
    comment for each line"""
    lines = [pairs[k:k + most] for k in range(0, len(pairs), most)]
    assert len(comments) == len(lines)
    out = []
    for k, (chunk, note) in enumerate(zip(lines, comments)):
        body = ", ".join(f"{b}, {d}" for b, d in chunk)
        end = ", 0" if k == len(lines) - 1 else ""
        out.append(asm_line(label if k == 0 else "", f"!byte {body}{end}", note))
    return out


def ground(row):
    return A(("", "ldx #39", f"the ground: row {row}, reversed spaces in {GROUND_INK}"),
             ("gnd", "lda #160"), ("", f"sta SCREEN+{40 * row},x"),
             ("", f"lda #{GROUND_INK}"), ("", f"sta COLRAM+{40 * row},x"),
             ("", "dex"), ("", "bpl gnd"))


def strip_asm():
    L = head("strip", [f"eight walkers, one sequence: the eight walking shapes, {DUR} frames",
                       "each. Walker n starts at pair n of the sequence, so that the eight",
                       "show the eight shapes at once, each a step ahead of the one",
                       "before, and all walk in place."])
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += ground(GROUND_ROW_STRIP)
    L += A(("", "ldx #7"),
           ("st0", "txa", "walker n: pair n of the sequence..."),
           ("", "asl"),
           ("", "sta seq,x"),
           ("", "tay"),
           ("", "lda seqs,y", "...its block..."),
           ("", "sta POINTERS,x"),
           ("", "lda seqs+1,y", "...and its frames"),
           ("", "sta tim,x"),
           ("", "lda #0", "back to pair 0 at the end"),
           ("", "sta first,x"),
           ("", "lda #1"),
           ("", "sta who,x", "animated"),
           ("", "sta SP0COL,x", "white"),
           ("", "dex"), ("", "bpl st0"),
           ("", "ldx #15"),
           ("st1", "lda places,x"), ("", "sta SP0X,x"),
           ("", "dex"), ("", "bpl st1"),
           ("", f"lda #%{G14.msb(STRIP_X):08b}", "the ninth bits of X"), ("", "sta MSIGX"),
           ("", "lda #%11111111"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "jsr animate"),
           ("stepped", "jmp loop"))
    L += ["", *text("title", "one sequence, eight walkers"), ""]
    L += [asm_line("first", "!fill 8, 0", "each sprite's first pair, as an offset")]
    L += [asm_line("who", "!fill 8, 0", "1: animated")]
    L += seq_rows("seqs", walk_seq(), ["the walk: block, frames", "0: back to the first"])
    L += G14.xy_table("places", STRIP_X, [STRIP_Y] * 8)
    return program(L, [CLS, FRAME, ANIMATE, G8.ROWS, G8.PRINT])


def stroll_asm():
    step = walk_step()
    L = head("stroll", ["a walker crossing the screen and a figure waving: two sequences in",
                        "one table, one routine. The walker moves on "
                        f"${step:04x} of a pixel a frame, its stride",
                        f"over four shapes of {DUR} frames, so that the foot on the "
                        "ground stays where it is."])
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += ground(GROUND_ROW_STROLL)
    n_walk = 2 * len(walk_seq()) + 1
    L += A(("", "lda #0", "sprite 0, the walker: the walk, from its first pair"),
           ("", "sta seq"),
           ("", "sta first"),
           ("", f"lda #{n_walk}", f"sprite 1: the wave, from offset {n_walk}"),
           ("", "sta seq+1"),
           ("", "sta first+1"),
           ("", "ldx #1"),
           ("sr0", "ldy seq,x"),
           ("", "lda seqs,y"), ("", "sta POINTERS,x"),
           ("", "lda seqs+1,y"), ("", "sta tim,x"),
           ("", "lda #1"), ("", "sta who,x"), ("", "sta SP0COL,x"),
           ("", "dex"), ("", "bpl sr0"),
           ("", "lda #0", f"the walker's X: {STROLL_X0}, no fraction"),
           ("", "sta fx"),
           ("", "sta xhi"),
           ("", f"lda #{STROLL_X0}"),
           ("", "sta xlo"),
           ("", "jsr setx"),
           ("", f"lda #{STROLL_Y}"), ("", "sta SP0Y"), ("", "sta SP0Y+2"),
           ("", f"lda #<{WAVER_X}", f"the other at X {WAVER_X}: ninth bit set"),
           ("", "sta SP0X+2"),
           ("", "lda MSIGX"), ("", "ora #%00000010"), ("", "sta MSIGX"),
           ("", "lda #%00000011"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "clc", f"the walker's X + ${step:04x}"),
           ("", "lda fx"),
           ("", f"adc #${step & 255:02x}"),
           ("", "sta fx"),
           ("", "lda xlo"),
           ("", f"adc #{step >> 8}"),
           ("", "sta xlo"),
           ("", "lda xhi"),
           ("", "adc #0"),
           ("", "sta xhi"),
           ("", "beq sr1", f"from {WRAP} on, back to 0"),
           ("", "lda xlo"),
           ("", f"cmp #<{WRAP}"),
           ("", "bcc sr1"),
           ("", "lda #0"),
           ("", "sta xlo"),
           ("", "sta xhi"),
           ("sr1", "jsr setx"),
           ("", "jsr animate"),
           ("stepped", "jmp loop"))
    L += ["", *text("title", "two sequences, one routine"), ""]
    L += [asm_line("first", "!fill 8, 0", "each sprite's first pair, as an offset")]
    L += [asm_line("who", "!fill 8, 0", "1: animated")]
    L += seq_rows("seqs", walk_seq(), ["the walk: block, frames", "0: back to the first"])
    L += seq_rows("", WAVE_SEQ, [f"the wave, from offset {2 * len(walk_seq()) + 1}", ""])
    return program(L, [CLS, FRAME, SETX, ANIMATE, G8.ROWS, G8.PRINT])


# --- 16.5 ----------------------------------------------------------------------------
JOY_LABELS = [("lport", 3, 1, "port 2:    up down left right fire"),
              ("labx", 6, 1, "x:"), ("laby", 7, 1, "y:")]
BIT_COLS = [14, 18, 23, 29, 34]     # under each word: the bit, 1 up, 0 pressed


def joy_asm():
    L = head("joy", ["joystick 2 moves the ball, 2 pixels a frame in eight directions,",
                     "over the whole window and no further: X from 24 to 320, in nine",
                     "bits, Y from 50 to 229. Fire turns it yellow. The port's five",
                     "bits, 0 for pressed, and X and Y are printed every frame."])
    L += quiet()
    L += scene()
    for lab, r, c, _t in JOY_LABELS:
        L += say(lab, r, c)
    L += A(("", f"lda #{BALL}"), ("", "sta POINTERS"),
           ("", f"lda #{JOY_INK}"), ("", "sta SP0COL"),
           ("", f"lda #<{JOY_X}", f"X {JOY_X}, Y {JOY_Y}: the middle"), ("", "sta xlo"),
           ("", f"lda #>{JOY_X}"), ("", "sta xhi"),
           ("", f"lda #{JOY_Y}"), ("", "sta ypos"),
           ("", "jsr setx"), ("", "lda ypos"), ("", "sta SP0Y"),
           ("", "lda #%00000001"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "lda CIA1PRA", "port 2: 0 for each line pressed"),
           ("", "sta port"),
           ("", "lsr", "bit 0, up, into the carry"),
           ("", "bcs jy1"),
           ("", "lda ypos", f"up: Y - {JOY_STEP}, not above {JOY_TOP}"),
           ("", "sec"),
           ("", f"sbc #{JOY_STEP}"),
           ("", f"cmp #{JOY_TOP}"),
           ("", "bcs jy0"),
           ("", f"lda #{JOY_TOP}"),
           ("jy0", "sta ypos"),
           ("jy1", "lda port"),
           ("", "and #%00000010", "bit 1, down"),
           ("", "bne jy3"),
           ("", "lda ypos", f"down: Y + {JOY_STEP}, not below {JOY_BOTTOM}"),
           ("", "clc"),
           ("", f"adc #{JOY_STEP}"),
           ("", f"cmp #{JOY_BOTTOM + 1}"),
           ("", "bcc jy2"),
           ("", f"lda #{JOY_BOTTOM}"),
           ("jy2", "sta ypos"),
           ("jy3", "lda port"),
           ("", "and #%00000100", "bit 2, left"),
           ("", "bne jy5"),
           ("", "sec", f"left: X - {JOY_STEP}, in nine bits..."),
           ("", "lda xlo"),
           ("", f"sbc #{JOY_STEP}"),
           ("", "sta xlo"),
           ("", "lda xhi"),
           ("", "sbc #0"),
           ("", "sta xhi"),
           ("", "bne jy5", f"...not left of {JOY_LEFT}"),
           ("", "lda xlo"),
           ("", f"cmp #{JOY_LEFT}"),
           ("", "bcs jy5"),
           ("", f"lda #{JOY_LEFT}"),
           ("", "sta xlo"),
           ("jy5", "lda port"),
           ("", "and #%00001000", "bit 3, right"),
           ("", "bne jy7"),
           ("", "clc", f"right: X + {JOY_STEP}..."),
           ("", "lda xlo"),
           ("", f"adc #{JOY_STEP}"),
           ("", "sta xlo"),
           ("", "lda xhi"),
           ("", "adc #0"),
           ("", "sta xhi"),
           ("", "beq jy7", f"...not right of {JOY_RIGHT}"),
           ("", "lda xlo"),
           ("", f"cmp #<{JOY_RIGHT + 1}"),
           ("", "bcc jy7"),
           ("", f"lda #<{JOY_RIGHT}"),
           ("", "sta xlo"),
           ("jy7", f"ldx #{JOY_INK}"),
           ("", "lda port"),
           ("", "and #%00010000", "bit 4, fire"),
           ("", "bne jy8"),
           ("", f"ldx #{JOY_FIRE_INK}"),
           ("jy8", "stx SP0COL"),
           ("", "jsr setx", "to the chip"),
           ("", "lda ypos"),
           ("", "sta SP0Y"),
           ("", "jsr bits", "and on the screen"),
           ("stepped", "jmp loop"))
    L += ["", "; ---- bits: the port's five bits under their names, X and Y as numbers",
          *A(("bits", "lda port"),
             ("", "sta msb", "a copy to shift"),
             ("", "ldx #0"),
             ("bt1", "ldy bcols,x", "the column of bit x"),
             ("", "lda #$30", "the screen code of 0..."),
             ("", "lsr msb"),
             ("", "adc #0", "...+ the bit"),
             ("", f"sta SCREEN+{40 * 4},y"),
             ("", "inx"),
             ("", "cpx #5"),
             ("", "bne bt1"),
             ("", "lda xlo"), ("", "sta $02"), ("", "lda xhi"), ("", "sta $03"),
             ("", "ldx #6"), ("", "ldy #4"), ("", "jsr at"), ("", "jsr dec16"),
             ("", "lda ypos"), ("", "sta $02"), ("", "lda #0"), ("", "sta $03"),
             ("", "ldx #7"), ("", "ldy #4"), ("", "jsr at"), ("", "jmp dec16"))]
    L += [""]
    for lab, _r, _c, t in JOY_LABELS:
        L += text(lab, t)
    L += [asm_line("bcols", "!byte " + ", ".join(str(c) for c in BIT_COLS),
                   "under up, down, left, right, fire")]
    return program(L, [CLS, FRAME, SETX, G8.ROWS, G8.PRINT])


# --- 16.6 ----------------------------------------------------------------------------
PACE_LABELS = [("title", 1, 1, f"{PIXELS_A_SECOND} pixels a second, on any chip"),
               ("llines", 3, 1, "lines:"), ("lstep", 4, 1, "step:  $"),
               ("lone", 7, 1, "one pixel a frame"), ("lown", 13, 1, "the chip's own step")]


def pace_asm():
    steps = pace_steps()
    L = head("pace", [f"{PIXELS_A_SECOND} pixels a second on any C64. The program counts "
                      "the lines of",
                      "a frame, 312, 263 or 262, and takes the step for that chip, in",
                      "fixed point; one ball moves one pixel a frame on every chip, the",
                      "other moves its chip's step."])
    L += quiet()
    L += scene()
    for lab, r, c, _t in PACE_LABELS:
        L += say(lab, r, c)
    L += A(("", "jsr lines", "the frame's last line, low eight bits, in last"),
           ("", "ldx #0", "0: PAL, 312 lines, the last $37"),
           ("", "lda last"),
           ("", "cmp #$30"),
           ("", "bcs pc1"),
           ("", "inx", "1: NTSC, 263 lines, the last $06"),
           ("", "cmp #$06"),
           ("", "beq pc1"),
           ("", "inx", "2: the old NTSC, 262 lines, the last $05"),
           ("pc1", "stx chip"),
           ("", "lda stepf,x", "the second ball's step"),
           ("", "sta stepf+4"),
           ("", "lda stepi,x"),
           ("", "sta stepi+4"),
           ("", "ldx #1"),
           ("pc2", f"lda #{BALL}"), ("", "sta POINTERS,x"),
           ("", "lda colours,x"), ("", "sta SP0COL,x"),
           ("", "lda #0"), ("", "sta fx,x"), ("", "sta hx,x"),
           ("", f"lda #{PACE_X}"), ("", "sta lx,x"), ("", "sta SP0X,x"),
           ("", "dex"), ("", "bpl pc2"),
           ("", f"lda #{PACE_Y[0]}"), ("", "sta SP0Y"),
           ("", f"lda #{PACE_Y[1]}"), ("", "sta SP0Y+2"),
           ("", "lda #0"), ("", "sta MSIGX"),
           ("", "jsr shown", "the lines and the step, on the screen"),
           ("", "lda #%00000011"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "ldx #1", "each ball: X + its step"),
           ("pc3", "clc"),
           ("", "lda fx,x"),
           ("", "adc stepf+3,x"),
           ("", "sta fx,x"),
           ("", "lda lx,x"),
           ("", "adc stepi+3,x"),
           ("", "sta lx,x"),
           ("", "lda hx,x"),
           ("", "adc #0"),
           ("", "sta hx,x"),
           ("", "beq pc4", f"from {WRAP} on, back to 0"),
           ("", "lda lx,x"),
           ("", f"cmp #<{WRAP}"),
           ("", "bcc pc4"),
           ("", "lda #0"),
           ("", "sta lx,x"),
           ("", "sta hx,x"),
           ("pc4", "dex"),
           ("", "bpl pc3"),
           ("", "lda lx", "to the chip, two balls"),
           ("", "sta SP0X"),
           ("", "lda lx+1"),
           ("", "sta SP0X+2"),
           ("", "lda hx+1"),
           ("", "asl"),
           ("", "ora hx"),
           ("", "sta MSIGX"),
           ("stepped", "jmp loop"))
    L += ["", "; ---- lines: the highest line of a frame, low eight bits, in last: wait for",
          "; ---- line 256 (bit 7 of CTRL1), then keep the highest until the frame ends",
          *A(("lines", "lda CTRL1"), ("", "bpl lines"),
             ("", "lda #0"), ("", "sta last"),
             ("ln1", "ldx RASTER", "the low eight bits..."),
             ("", "lda CTRL1", "...and bit 8 after them: 0, a new frame"),
             ("", "bpl ln2"),
             ("", "cpx last"),
             ("", "bcc ln1"),
             ("", "stx last"),
             ("", "jmp ln1"),
             ("ln2", "rts")),
          "", "; ---- shown: lines = 256 + last + 1, and the step in hexadecimal",
          *A(("shown", "lda last"), ("", "clc"), ("", "adc #1"), ("", "sta $02"),
             ("", "lda #1"), ("", "sta $03"),
             ("", "ldx #3"), ("", "ldy #8"), ("", "jsr at"), ("", "jsr dec16"),
             ("", "ldx #4"), ("", "ldy #9"), ("", "jsr at"),
             ("", "ldy #0"), ("", "lda stepi+4"), ("", "jsr hex8"),
             ("", "lda stepf+4"), ("", "jmp hex8"))]
    L += ["", "; ---- the steps, in 1/256 of a pixel: PAL, NTSC, old NTSC, then the two "
          "balls'"]
    L += [asm_line("stepf", "!byte " + ", ".join(f"${s & 255:02x}" for s in steps) + ", $00, $00",
                   "fractions")]
    L += [asm_line("stepi", "!byte " + ", ".join(str(s >> 8) for s in steps) + ", 1, 0",
                   "whole pixels")]
    L += G14.colours_table("colours", [1, 7])
    for lab, _r, _c, t in PACE_LABELS:
        L += text(lab, t)
    return program(L, [CLS, FRAME, G8.ROWS, G8.PRINT])


# --- Where it breaks -----------------------------------------------------------------
def block_mover(name, line):
    torn = line != WHOLE_LINE
    what = ([f"a block 24 x 42, expanded in Y, moving right {TORN_STEP} pixels a frame. "
             f"The program moves it from line {line + 1}, the middle of the block: "
             "the upper half is drawn where it was, the lower where it is now."] if torn else
            [f"torn.asm moving the block from line {line + 1}, the lower border: "
             "the beam draws all of it in one place."])
    L = head(name, what)
    L += quiet()
    L += scene()
    L += say("title", 1, 1)
    L += A(("", f"lda #{BLOCK}"), ("", "sta POINTERS"),
           ("", "lda #1"), ("", "sta SP0COL"),
           ("", "lda #%00000001", "twice as tall"), ("", "sta SPEXPY"),
           ("", f"lda #{TORN_X}"), ("", "sta xlo"), ("", "lda #0"), ("", "sta xhi"),
           ("", "jsr setx"),
           ("", f"lda #{TORN_Y}"), ("", "sta SP0Y"),
           ("", "lda #%00000001"), ("", "sta SPENA"))
    L += done16(hang=False)
    L += A(("loop", "jsr frame"),
           ("step", "clc", f"X + {TORN_STEP}, nine bits"),
           ("", "lda xlo"),
           ("", f"adc #{TORN_STEP}"),
           ("", "sta xlo"),
           ("", "lda xhi"),
           ("", "adc #0"),
           ("", "sta xhi"),
           ("", "beq bm1", f"from {WRAP} on, back to 0"),
           ("", "lda xlo"),
           ("", f"cmp #<{WRAP}"),
           ("", "bcc bm1"),
           ("", "lda #0"),
           ("", "sta xlo"),
           ("", "sta xhi"),
           ("bm1", "jsr setx"),
           ("stepped", "jmp loop"))
    L += ["", *text("title", f"moved from line {line + 1}" + (": torn" if torn else
                                                                  ": whole"))]
    where = ", the middle of the block" if torn else ", the lower border"
    return program(L, [CLS, frame_routine("frame", line, what=where), SETX, G8.ROWS, G8.PRINT])


def once_asm():
    return mover("once", True)


def again_asm():
    return mover("again", False)


def torn_asm():
    return block_mover("torn", TORN_LINE)


def whole_asm():
    return block_mover("whole", WHOLE_LINE)


PROGRAMS = ["once", "again", "speeds", "gravity", "wave", "orbit", "strip", "stroll", "joy",
            "pace", "torn", "whole"]


def sources():
    return {name + ".asm": globals()[name + "_asm"]() for name in PROGRAMS}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    with open(os.path.join(HERE, "shapes.txt"), "w") as f:
        f.write(shapes_text())
    tool = os.path.join(ROOT, "tools", "sprites.py")
    subprocess.run([sys.executable, tool, "shapes.txt", "-o", "shapes.bin"], cwd=HERE, check=True)
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
