#!/usr/bin/env python3
"""gen30.py -- the sources of chapter 30, "A demo intro: logo, bars,
scroller, and sprites in the border".

    python3 gen30.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand, and no picture either: the
logo is drawn here, from polygons, into logo.png, and tools/mcconv.py
(chapter 13) converts it as it would any picture; the letters are in
font.txt, which tools/glyphs.py (chapter 9) reads. The song is chapter 31's
song.sid from the repository of "C64 SID Audio", as it is (see
song_LICENCE.txt). The pieces come one at a time, each program the one
before with one more:

    logo.asm        the logo: a multicolour bitmap, ten rows, on black
    bars.asm        bars behind the logo: chapter 22's stable raster at line
                    44, then a kernel that writes the background in cycle 4
                    of each of lines 51-131, from a table the main program
                    draws each frame; text mode from row 10 down
    scroll.asm      the scroller: big letters, four multicolour characters
                    each, moved two pixels a frame with XSCROLL in rows
                    17-18; and three lines of small letters
    border.asm      the bottom border open (chapter 24) and eight sprites in
                    it, letters riding a wave
    intro.asm       the song, played at a fixed point: line 131, after the
                    kernel. The whole intro
    budget.asm      intro.asm with the border painted in a colour for each
                    piece while it runs: the frame's budget, line by line
    intro65.asm     intro.asm for the 6567R8 (NTSC): chapter 22's stable65.inc,
                    the kernel counted in 65-cycle lines, the sprites higher
    wavy.asm        variation 1: the logo waves, XSCROLL written on every
                    line of it too
    cycle.asm       variation 2: the scroller's letters change colour, a
                    colour a column, moving each frame
    twice.asm       variation 3: the sprites' Y below 56: each is drawn
                    twice a frame, in the top border and in the bottom one
    onefile.asm     intro.prg and intro65.prg in one file, packed by
                    tools/pack.py: the machine is named first (chapter 25's
                    detect.inc), then the right one is unpacked and started

Every program counts its frames in `frames` ($02).
"""
import math
import os
import shutil
import subprocess
import sys
import textwrap

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch22", "ch23", "ch24"):
    sys.path.insert(0, os.path.join(ROOT, d))
import gen22 as G22             # noqa: E402
import gen24 as G24             # noqa: E402
import glyphs                   # noqa: E402
import mcconv                   # noqa: E402
import meas as M                # noqa: E402
import sprites as SP            # noqa: E402

# --------------------------------------------------------------------------- the memory

SCREEN = 0x0400                 # the screen: the logo's colours in rows 0-9, text below
MUSIC = 0x1000                  # song.sid's bytes: $1000-$1E27
BITMAP = 0x2000                 # the logo's bitmap, rows 0-9: $2000-$267F
SPRITES_AT = 0x3000             # the sprites' letters, blocks 192-199
CHARSET = 0x3800                # the letters: 176 big characters, 44 small
CODE = 0x4000                   # the program and its tables
MEMPTR_BITMAP = (SCREEN // 0x400) << 4 | (BITMAP // 0x2000) << 3
MEMPTR_TEXT = (SCREEN // 0x400) << 4 | (CHARSET // 0x800) << 1
assert (MEMPTR_BITMAP, MEMPTR_TEXT) == (0x18, 0x1E)
FIRST_BLOCK = SPRITES_AT // 64

# $D011: bitmap mode, screen on, 25 rows, YSCROLL 3; text mode; 24 rows
CTRL_BITMAP, CTRL_TEXT, CTRL_24 = 0x3B, 0x1B, 0x13
CTRL_OFF = 0x0B                 # the screen off: no bad lines while sync counts
CTRL2_MC = 0x10                 # $D016: multicolour, 38 columns, XSCROLL 0

BORDER_COLOUR, PAPER = 11, 0    # dark grey round black
LOGO_ROWS = 10                  # rows 0-9: lines 51-130
FIRST, LAST = 51, 131           # the kernel writes the background for these lines
KERNEL_LINE = 44                # the stable interrupt
WRITE_CYCLE = 4                 # each line's colour, written in its cycle 4: the left
                                # edge of the picture is cycle 13
WAVE_CYCLE = 12                 # wavy.asm: XSCROLL in cycle 12, the last a bad line allows
SCROLL_ROWS = (17, 18)          # the big letters: lines 187-202
SCROLL_ON, SCROLL_OFF = 184, 204   # XSCROLL written in these lines, in empty rows
BORDER_LINE = 249               # 24 rows here: the bottom border does not close
SHUT_LINE = 252                 # 25 rows again from this line
SPEED = 2                       # the scroller's pixels a frame

ZP = dict(frames=0x02, flag=0x03, xs=0x04, txt=0x05, half=0x07, za=0x08, zx=0x09,
          zy=0x0A, tmp=0x0B)
ZP_NOTES = dict(frames="one more each frame", flag="1: the frame's interrupt has run",
                xs="the scroller's XSCROLL, 0-7", txt="the next letter (two bytes)",
                half="0: its left half next, 1: its right half",
                za="the stable handler keeps A here...", zx="...and X here",
                zy="Y, while the song plays", tmp="scratch")

# --------------------------------------------------------------------------- the letters

FONT = os.path.join(HERE, "font.txt")
ORDER = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?-':"
BIG = 0                         # the big letters: codes 0-175, four a letter
SMALL = 4 * len(ORDER)          # the small ones: 176-219
assert SMALL + len(ORDER) <= 255

# the shading of a big letter: each pixel of the eight-by-eight letter becomes
# a multicolour pixel two lines tall. Its upper line is the highlight if the
# pixel above is empty, its lower line the shadow if the pixel below is
# empty; every other line is the letter's body
HIGHLIGHT, BODY, SHADOW = "h", "b", "s"
TEXT_PAIR = {HIGHLIGHT: 1, SHADOW: 2, BODY: 3}       # $D022, $D023, Color RAM
SPRITE_PAIR = {HIGHLIGHT: 1, BODY: 2, SHADOW: 3}     # $D025, the sprite's colour, $D026
HIGHLIGHT_COLOUR, SHADOW_COLOUR, LETTER_COLOUR = 1, 8, 7      # white, orange, yellow
SPRITE_HIGH, SPRITE_SHADOW = 1, 11                             # white, dark grey
SPRITE_COLOURS = [2, 8, 7, 5, 3, 14, 4, 10]
SPRITE_WORD = "SPRITES!"


def font():
    """the 44 letters: {character: 8 rows of 8 booleans}"""
    _first, gl = glyphs.parse_text(open(FONT).read(), FONT)
    assert len(gl) == len(ORDER)
    return {ch: [[bool(b >> (7 - x) & 1) for x in range(8)] for b in g[2]]
            for ch, g in zip(ORDER, gl)}


def shaded(rows):
    """16 lines of 8 multicolour pixels: None, HIGHLIGHT, BODY or SHADOW"""
    out = []
    for r in range(8):
        for half in (0, 1):
            line = []
            for x in range(8):
                if not rows[r][x]:
                    line.append(None)
                elif half == 0 and (r == 0 or not rows[r - 1][x]):
                    line.append(HIGHLIGHT)
                elif half == 1 and (r == 7 or not rows[r + 1][x]):
                    line.append(SHADOW)
                else:
                    line.append(BODY)
            out.append(line)
    return out


def mc_byte(px, pair):
    v = 0
    for p in px:
        v = v << 2 | (pair[p] if p else 0)
    return v


def charset():
    """2,048 bytes: the big letters (top left, top right, bottom left, bottom
    right), then the small ones"""
    f = font()
    out = bytearray(2048)
    for g, ch in enumerate(ORDER):
        lines = shaded(f[ch])
        for q in range(4):
            top, right = q < 2, q % 2
            for y in range(8):
                px = lines[(0 if top else 8) + y][4 * right: 4 * right + 4]
                out[8 * (BIG + 4 * g + q) + y] = mc_byte(px, TEXT_PAIR)
        for y in range(8):
            out[8 * (SMALL + g) + y] = sum(1 << (7 - x) for x in range(8) if f[ch][y][x])
    assert out[-1] == 0             # $3FFF: what the chip shows in the open border
    return bytes(out)


def sprite_rows(ch):
    """21 rows of 12 multicolour pixels: the letter's 16 lines from row 2,
    two pixels in"""
    lines = shaded(font()[ch])
    rows = [[None] * 12 for _ in range(21)]
    for y, line in enumerate(lines):
        rows[2 + y][2:10] = line
    return rows


def sprite_text():
    """the eight letters in tools/sprites.py's multicolour text"""
    sym = {None: ".", HIGHLIGHT: "a", BODY: "#", SHADOW: "b"}
    out = ["; shapes.txt -- chapter 30: the sprites' letters, made by gen30.py from",
           "; font.txt. a: $D025, the highlight; #: the sprite's colour; b: $D026, the",
           "; shadow.", f"shared {SPRITE_HIGH} {SPRITE_SHADOW}", ""]
    for i, ch in enumerate(SPRITE_WORD):
        out.append(f"sprite {FIRST_BLOCK + i} {'exclamation' if ch == '!' else ch} "
                   f"colour {SPRITE_COLOURS[i]}")
        out += ["".join(sym[p] for p in row) for row in sprite_rows(ch)]
        out.append("")
    return "\n".join(out)


def sprite_bytes():
    out = bytearray()
    for ch in SPRITE_WORD:
        for row in sprite_rows(ch):
            for k in range(3):
                out.append(mc_byte(row[4 * k: 4 * k + 4], SPRITE_PAIR))
        out.append(0)
    return bytes(out)


def codes(text):
    return [ORDER.index(c) for c in text]


SCROLL_TEXT = ("HELLO FROM CHAPTER 30 OF C64 VIC-II GRAPHICS. ON THIS SCREEN: A LOGO "
               "IN MULTICOLOUR BITMAP, BARS BEHIND IT, THIS SCROLLER, SPRITES IN THE "
               "OPEN BORDER AND A SONG FROM C64 SID AUDIO. EVERY PIXEL IS PHOTOGRAPHED, "
               "AND PAINTED AGAIN BY THE BOOK'S MODEL.      ")
SMALL_LINES = {12: ("C64 VIC-II GRAPHICS", 1), 14: ("CHAPTER 30: A DEMO INTRO", 3)}
MUSIC_LINE = {21: ("MUSIC FROM C64 SID AUDIO", 5)}

# --------------------------------------------------------------------------- the logo

LOGO_W, LOGO_H = 160, 80        # multicolour pixels: ten rows of 40 cells
LOGO_TOP, LOGO_BOTTOM = 8, 64   # the letters' lines
LOGO_LEFT = 18
# the letters' body, by row of cells: yellow, light red, orange, red
LOGO_BANDS = {1: 7, 2: 7, 3: 10, 4: 10, 5: 8, 6: 8, 7: 2, 8: 2}
LOGO_HIGH, LOGO_SHADE = 1, 6    # the highlight white, the depth blue
DEPTH = [(1, 1), (1, 2), (1, 3), (2, 3), (2, 4)]     # (right, down) copies of the letters


def logo_shapes():
    """the polygons of V I C - I I, in multicolour pixels"""
    t, b = LOGO_TOP, LOGO_BOTTOM

    def rect(x0, y0, x1, y1):
        return [(x0, y0), (x1 - 1, y0), (x1 - 1, y1 - 1), (x0, y1 - 1)]
    x, out = LOGO_LEFT, []
    out.append([(x, t), (x + 9, t), (x + 16, b - 14), (x + 23, t), (x + 32, t),
                (x + 21, b - 1), (x + 11, b - 1)])                          # V
    x += 36
    out.append(rect(x, t, x + 9, b))                                         # I
    x += 13
    out.append([(x + 6, t), (x + 28, t), (x + 28, t + 9), (x + 9, t + 9), (x + 9, b - 9),
                (x + 28, b - 9), (x + 28, b), (x + 6, b), (x, b - 6), (x, t + 6)])   # C
    x += 32
    out.append(rect(x, 30, x + 16, 40))                                      # -
    x += 20
    out.append(rect(x, t, x + 9, b))                                         # I
    x += 13
    out.append(rect(x, t, x + 9, b))                                         # I
    return out


def logo_indices():
    """LOGO_H x LOGO_W colour numbers, 0 where the bars will show"""
    im = Image.new("1", (LOGO_W, LOGO_H), 0)
    d = ImageDraw.Draw(im)
    for p in logo_shapes():
        d.polygon(p, fill=1)
    m = np.array(im, bool)
    depth = np.zeros_like(m)
    for dx, dy in DEPTH:
        depth[dy:, dx:] |= m[:-dy, :-dx]
    depth &= ~m
    up1 = np.zeros_like(m)
    up1[1:] = m[:-1]
    up2 = np.zeros_like(m)
    up2[2:] = m[:-2]
    left = np.zeros_like(m)
    left[:, 1:] = m[:, :-1]
    high = m & (~up1 | ~up2 | ~left)
    out = np.zeros((LOGO_H, LOGO_W), np.uint8)
    out[depth] = LOGO_SHADE
    for y in range(LOGO_H):
        out[y][m[y]] = LOGO_BANDS.get(y // 8, 2)
    out[high] = LOGO_HIGH
    return out


def logo_png(path):
    """the picture, 320 x 200 as any picture: the logo in the top 80 lines,
    each multicolour pixel two pixels wide; the rest black"""
    pal = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in M.PALETTE], np.uint8)
    idx = np.zeros((200, 320), np.uint8)
    idx[:LOGO_H] = np.repeat(logo_indices(), 2, axis=1)
    Image.fromarray(pal[idx]).save(path)


def logo_bytes():
    """(bitmap 3,200 bytes, screen 400, Color RAM 400, mcconv's result)"""
    png = os.path.join(HERE, "logo.png")
    res = mcconv.convert(np.asarray(Image.open(png).convert("RGB")), background=PAPER)
    k = res["koala"][2:]
    return (k[:320 * LOGO_ROWS], k[8000:8000 + 40 * LOGO_ROWS],
            k[9000:9000 + 40 * LOGO_ROWS], res)


# --------------------------------------------------------------------------- the bars

BAR_LINES = LAST - FIRST        # 80 lines of table: lines 51-130
# three bars of 14 lines: blue, purple, green; each from dark to white and back
BAR_COLOURS = [[6, 6, 14, 14, 3, 3, 1, 1, 3, 3, 14, 14, 6, 6],
               [9, 9, 2, 2, 10, 10, 1, 1, 10, 10, 2, 2, 9, 9],
               [11, 11, 5, 5, 13, 13, 1, 1, 13, 13, 5, 5, 11, 11]]
BAR_SPEED = [1, 2, 3]           # steps of the path a frame
BAR_OFFSET = [0, 21, 42]
PATH_LEN = 64
TOPMOST = BAR_LINES - len(BAR_COLOURS[0])          # 66: a bar's highest first line


def bar_path():
    return [round(TOPMOST / 2 + TOPMOST / 2 * math.sin(2 * math.pi * k / PATH_LEN))
            for k in range(PATH_LEN)]


def bars_of(frames):
    """the table the main program draws for count `frames`: 80 colours"""
    t = [0] * BAR_LINES
    path = bar_path()
    for b, cols in enumerate(BAR_COLOURS):
        top = path[(BAR_SPEED[b] * frames + BAR_OFFSET[b]) & (PATH_LEN - 1)]
        t[top: top + len(cols)] = cols
    return t


# --------------------------------------------------------------------------- the sprites

SPRITE_X = [56 + 32 * i for i in range(8)]
WAVE = {"pal": 248, "ntsc": 232, "twice": 14}     # the wave's middle Y
WAVE_AMP = 7
WAVE_LEN = 64
WAVE_STEP = 8                   # the next sprite's place on the wave


def wave(mid):
    return [mid + round(WAVE_AMP * math.sin(2 * math.pi * k / WAVE_LEN))
            for k in range(WAVE_LEN)]


def sprite_ys(frames, mid):
    w = wave(mid)
    return [w[(frames + WAVE_STEP * i) & (WAVE_LEN - 1)] for i in range(8)]


# --------------------------------------------------------------------------- the variations

XWAVE = [round(3.5 + 3.5 * math.sin(2 * math.pi * k / 32)) for k in range(32)]
CYCLE_COLOURS = [7, 5, 3, 6, 4, 2, 0, 1]           # the letters' colours in turn (0-7)

# --------------------------------------------------------------------------- the source

def L(label, ins="", comment=""):
    return G22.L(label, ins, comment)


PATTERN = {"lda#": "RD", "ldx#": "RD", "ldy#": "RD", "lda": "RRRD", "ldx": "RRRD",
           "sta": "RRRW", "stx": "RRRW", "sty": "RRRW", "jmp": "RRR"}


def pattern(ins):
    op, _, arg = ins.partition(" ")
    if arg.strip().startswith("#"):
        return PATTERN[op + "#"]
    return PATTERN[op]


class Kernel(G24.Kernel):
    """chapter 24's Kernel, with loads from tables as well: each line's
    instructions placed by sim6502's clock"""

    def emit(self, ins, comment="", what=None):
        w, end = self._try([pattern(ins)])
        self.m.t = end
        if what is not None:
            self.writes.append((*self.where(w[-1]), what))
        self.code.append(L("", ins, comment))
        return w

    def at(self, ins, line, cycle, comment="", what=None):
        pat = pattern(ins)
        want = line * self.cyc + cycle - 1
        n0 = want - self.m.t - (len(pat) - 1)
        assert n0 >= 0, f"{ins}: line {line}, cycle {cycle} has gone"
        for n in [m for m in range(n0, -1, -1) if m != 1]:
            w, end = self._try(G24.pad_patterns(n) + [pat])
            if w[-1] < want:
                break
            if w[-1] == want:
                self.code += G24.pad(n)
                self.m.t = end
                self.writes.append((line, cycle, what))
                self.code.append(L("", ins, comment))
                return n
        raise AssertionError(f"{ins} cannot write in line {line}, cycle {cycle}")


STD = {"pal": {"lines": 312, "cycles": 63, "inc": "stable.inc", "chip": "6569"},
       "ntsc": {"lines": 263, "cycles": 65, "inc": "stable65.inc", "chip": "6567R8"}}

# name: (what, standard, pieces)
PIECES = ["logo", "bars", "scroll", "border", "music"]
PROGRAMS = {
    "logo": ("the logo: a multicolour bitmap, ten rows, on black", "pal", ["logo"]),
    "bars": ("logo.asm with bars behind it: a stable interrupt at line 44 and a kernel "
             "that writes the background in cycle 4 of lines 51-131", "pal",
             ["logo", "bars"]),
    "scroll": ("bars.asm with the scroller: big letters, two pixels a frame, in rows "
               "17-18, and small letters above it", "pal", ["logo", "bars", "scroll"]),
    "border": ("scroll.asm with the bottom border open and eight sprites riding a wave "
               "in it", "pal", ["logo", "bars", "scroll", "border"]),
    "intro": ("border.asm with the song of C64 SID Audio, played in line 131: the "
              "whole intro", "pal", PIECES),
    "budget": ("intro.asm with the border painted while each piece runs", "pal",
               PIECES + ["budget"]),
    "intro65": ("intro.asm for the 6567R8: 65 cycles a line, 263 lines, the sprites "
                "higher", "ntsc", PIECES),
    "wavy": ("intro.asm with the logo waving: XSCROLL written for every line of it",
             "pal", PIECES + ["wavy"]),
    "cycle": ("intro.asm with the scroller's letters changing colour, a colour a "
              "column", "pal", PIECES + ["cycle"]),
    "twice": ("intro.asm with the sprites' Y below 56: each drawn twice a frame, in "
              "the top border and the bottom one", "pal", PIECES + ["twice"]),
}

BUDGET = {"kernel": 2, "music": 5, "irq": 7, "scroll": 14, "sprites": 4, "bars": 3,
          "cycle": 8}


def head(name, what, std, zp):
    s = STD[std]
    out = textwrap.wrap(f"{name}.asm -- chapter 30: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += [f"; Counted for the {s['chip']}: {s['cycles']} cycles a line, "
            f"{s['lines']} lines a frame.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    if zp:
        out += [f'!source "{s["inc"]}"' + " " * (24 - len(s["inc"])) +
                "; chapter 22's routine: symbols and macros"]
    out += [L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "dark grey"),
            L("PAPER", f"= {PAPER}", "black")]
    for k in ZP:
        out.append(L(k, f"= ${ZP[k]:02x}", ZP_NOTES[k]))
    out += [L("ROW17", f"= ${SCREEN + 40 * SCROLL_ROWS[0]:04x}", "the scroller's rows"),
            L("ROW18", f"= ${SCREEN + 40 * SCROLL_ROWS[1]:04x}")]
    return out


def has(name, piece):
    return piece in PROGRAMS[name][2]


def border_to(name, colour, what=""):
    if not has(name, "budget"):
        return []
    return [L("", f"lda #{colour}", f"budget: {what}" if what else "budget"),
            L("", "sta BORDER")]


def setup(name):
    std = PROGRAMS[name][1]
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
           L("", "lda #0", "no sprites yet"), L("", "sta SPENA"),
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
           L("", f"lda #${CTRL2_MC:02x}", "multicolour, 38 columns, XSCROLL 0"),
           L("", "sta CTRL2"),
           L("", f"lda #{HIGHLIGHT_COLOUR}", "the big letters: the highlight..."),
           L("", "sta BG1"),
           L("", f"lda #{SHADOW_COLOUR}", "...and the shadow"),
           L("", "sta BG2"),
           L("", "lda #0"), L("", "sta frames"), L("", "sta flag")]
    if not has(name, "bars"):
        out += [L("", f"lda #${MEMPTR_BITMAP:02x}", "the screen at $0400, the bitmap at $2000"),
                L("", "sta MEMPTR"),
                L("", f"lda #${CTRL_BITMAP:02x}", "bitmap mode, the screen on"),
                L("", "sta CTRL1")]
        return out
    if has(name, "scroll"):
        out += [L("", "lda #6", "XSCROLL 6: the first step makes it 4"),
                L("", "sta xs"),
                L("", "lda #0", "the left half first"), L("", "sta half"),
                L("", "lda #<text", "the first letter"), L("", "sta txt"),
                L("", "lda #>text"), L("", "sta txt+1")]
    if has(name, "music"):
        out += [L("", "lda #0", "song 0..."),
                L("", "jsr INIT", "...from its start (init names the machine)")]
    out += [L("", f"lda #${MEMPTR_TEXT:02x}", "the screen at $0400, the letters at $3800"),
            L("", "sta MEMPTR"),
            L("", "jsr stable_init", "timer A in step with the lines (screen off)")]
    if has(name, "border"):
        ys = sprite_ys(0, mid_of(name))
        msb = sum(1 << i for i, x in enumerate(SPRITE_X) if x > 255)
        out += [L("", "ldx #7", "the sprites: letters from blocks 192-199")]
        out += [L("-", "txa"), L("", "clc"), L("", f"adc #{FIRST_BLOCK}"),
                L("", "sta SCREEN+$3f8,x"),
                L("", "lda scol,x", "each its own colour"), L("", "sta SP0COL,x"),
                L("", "dex"), L("", "bpl -")]
        out += [L("", "ldx #15", "their places")]
        out += [L("-", "lda places,x"), L("", "sta SP0X,x"), L("", "dex"), L("", "bpl -"),
                L("", f"lda #%{msb:08b}", "the ninth bits of X"), L("", "sta MSIGX"),
                L("", "lda #$ff", "all multicolour"), L("", "sta SPMC"),
                L("", f"lda #{SPRITE_HIGH}", "the highlight, white..."), L("", "sta SPMC0"),
                L("", f"lda #{SPRITE_SHADOW}", "...the shadow, dark grey"),
                L("", "sta SPMC1"),
                L("", "lda #$ff", "the sprites on"), L("", "sta SPENA")]
        del ys
    out += [L("", f"lda #${CTRL_TEXT:02x}", "the screen on: text mode until line 44"),
            L("", "sta CTRL1")]
    out += arm("kirq", KERNEL_LINE, "the first interrupt: the kernel's")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens")]
    return out


def mid_of(name):
    if has(name, "twice"):
        return WAVE["twice"]
    return WAVE[PROGRAMS[name][1]]


def arm(label, line, comment=""):
    return [L("", f"lda #<{label}", comment), L("", "sta $fffe"),
            L("", f"lda #>{label}"), L("", "sta $ffff"),
            L("", f"lda #{line}"), L("", "sta RASTER")]


def count():
    return [L("", "inc frames", "one frame more"),
            L("dump0", "nop", "the monitor takes the RAM..."),
            L("dump1", "nop", "...saves $0000-$3FFF..."),
            L("dump2", "nop", "...takes the I/O..."),
            L("dump3", "nop", "...and saves $D000-$DBFF")]


def logo_main(name):
    """logo.asm: no interrupt; the main program counts the frames at line 251"""
    return [L("main", "lda #251", "line 251..."),
            L("-", "cmp RASTER"), L("", "bne -", "...wait for it")] + count() + [
            L("", "lda #251"),
            L("-", "cmp RASTER", "...and for its end"), L("", "beq -"),
            L("", "jmp main")]


def kernel(name):
    std = PROGRAMS[name][1]
    s = STD[std]
    G24.STD[std] = {"lines": s["lines"], "cycles": s["cycles"]}
    t0 = KERNEL_LINE * s["cycles"] + G22.fixed_at(G22.SLIDE)
    k = Kernel(std, t0, bad_lines=True)
    k.code.append(f"; line {KERNEL_LINE}")
    if has(name, "budget"):                 # counted, so the stores stay in cycle 4
        k.emit(f"lda #{BUDGET['kernel']}", "budget: the kernel")
        k.emit("sta BORDER")
    k.emit(f"lda #${CTRL_BITMAP:02x}", "bitmap mode")
    k.emit("sta CTRL1")
    k.emit(f"lda #${MEMPTR_BITMAP:02x}", "the bitmap at $2000")
    k.emit("sta MEMPTR")
    for ln in range(FIRST, LAST + 1):
        i = ln - FIRST
        k.code.append(f"; line {ln}" + (", a bad line" if (ln - 3) % 8 == 0 else ""))
        if ln < LAST:
            k.emit(f"lda table+{i}", "this line's colour")
        else:
            k.emit("lda #PAPER", "black again")
        k.at("sta BACKGROUND", ln, WRITE_CYCLE, f"cycle {WRITE_CYCLE}", what="d021")
        if has(name, "wavy") and ln < LAST:
            k.emit(f"lda waves+{i}", "XSCROLL for this line")
            k.at("sta CTRL2", ln, WAVE_CYCLE, f"cycle {WAVE_CYCLE}", what="ctrl2")
    if has(name, "wavy"):
        k.emit(f"lda #${CTRL2_MC:02x}", "XSCROLL 0 again")
        k.emit("sta CTRL2")
    k.emit(f"lda #${CTRL_TEXT:02x}", "text mode: row 10 is empty in both")
    k.emit("sta CTRL1")
    k.emit(f"lda #${MEMPTR_TEXT:02x}", "the letters at $3800")
    k.emit("sta MEMPTR")
    return k


def kirq(name):
    k = kernel(name)
    out = ["", "; ---- the kernel's interrupt: line 44 to 131",
           "!align 255, 0", L("kirq", "+stable za, zx",
                              f"the handler's first instructions: cycle "
                              f"{G22.fixed_at(G22.SLIDE) + 1}")]
    out += k.code
    out += [L("", "sty zy")]
    if has(name, "music"):
        out += border_to(name, BUDGET["music"], "the song")
        out += [L("music", "jsr PLAY", "the song: a tick"),
                L("played", "", "")]
    out += border_to(name, BORDER_COLOUR, "back")
    nxt = ("sirq", SCROLL_ON) if has(name, "scroll") else ("birq", BORDER_LINE)
    out += arm(*nxt, "the next interrupt")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldy zy"), L("", "ldx zx"), L("", "lda za"), L("kout", "rti")]
    return out, k


def sirq(name):
    out = ["", "; ---- the scroller's XSCROLL, in row 16, and 0 again in row 19",
           L("sirq", "pha")]
    out += border_to(name, BUDGET["irq"], "an interrupt")
    out += [L("", "lda xs"), L("", f"ora #${CTRL2_MC:02x}", "multicolour, 38 columns"),
            L("", "sta CTRL2")]
    out += border_to(name, BORDER_COLOUR, "back")
    out += arm("eirq", SCROLL_OFF) + [L("", "lda #1"), L("", "sta IRR"), L("", "pla"),
                                      L("", "rti")]
    out += [L("eirq", "pha")]
    out += border_to(name, BUDGET["irq"], "an interrupt")
    out += [L("", f"lda #${CTRL2_MC:02x}", "XSCROLL 0"), L("", "sta CTRL2")]
    out += border_to(name, BORDER_COLOUR, "back")
    out += arm("birq", BORDER_LINE) + [L("", "lda #1"), L("", "sta IRR"), L("", "pla"),
                                       L("", "rti")]
    return out


def birq(name):
    out = ["", f"; ---- the frame's interrupt, line {BORDER_LINE}", L("birq", "pha")]
    out += border_to(name, BUDGET["irq"], "an interrupt")
    if has(name, "border"):
        out += [L("", f"lda #${CTRL_24:02x}", "24 rows: the border stays open"),
                L("", "sta CTRL1")]
    out += count()
    if has(name, "border"):
        out += [L("", f"lda #{SHUT_LINE}"),
                L("-", "cmp RASTER", f"wait for line {SHUT_LINE}"), L("", "bne -"),
                L("", f"lda #${CTRL_TEXT:02x}", "25 rows again, for the next frame"),
                L("", "sta CTRL1")]
    out += [L("", "lda #1", "the main program may go"), L("", "sta flag")]
    out += border_to(name, BORDER_COLOUR, "back")
    out += arm("kirq", KERNEL_LINE) + [L("", "lda #1"), L("", "sta IRR"), L("", "pla"),
                                       L("", "rti")]
    return out


def main_loop(name):
    out = ["", "; ---- the main program: a frame's work, after line "
           f"{SHUT_LINE if has(name, 'border') else BORDER_LINE}",
           L("main", "lda flag", "the frame's interrupt has run?"),
           L("", "beq main"),
           L("", "lda #0"), L("", "sta flag")]
    if has(name, "scroll"):
        out += border_to(name, BUDGET["scroll"], "the scroller")
        out += [L("", "jsr scroll")]
    if has(name, "cycle"):
        out += border_to(name, BUDGET["cycle"], "the colours")
        out += [L("", "jsr recolour")]
    if has(name, "border"):
        out += border_to(name, BUDGET["sprites"], "the sprites")
        out += [L("", "jsr wave")]
    out += border_to(name, BUDGET["bars"], "the bars")
    out += [L("", "jsr bars")]
    if has(name, "wavy"):
        out += [L("", "jsr waving")]
    out += border_to(name, BORDER_COLOUR, "back")
    out += [L("", "jmp main")]
    return out


def bars_code():
    out = ["", "; bars: the table of the next frame's colours, one a line: black, then",
           "; three bars, each where its path is",
           L("bars", "lda #PAPER"), L("", f"ldx #{BAR_LINES - 1}"),
           L("-", "sta table,x"), L("", "dex"), L("", "bpl -")]
    for b in range(3):
        out += [L("", "lda frames", f"bar {b}: the path's step...")]
        if BAR_SPEED[b] == 2:
            out += [L("", "asl", "...two a frame")]
        elif BAR_SPEED[b] == 3:
            out += [L("", "asl", "...three a frame"), L("", "clc"), L("", "adc frames")]
        out += [L("", "clc"), L("", f"adc #{BAR_OFFSET[b]}"),
                L("", f"and #{PATH_LEN - 1}"), L("", "tay"),
                L("", "ldx path,y", "its first line"),
                L("", "ldy #0"),
                L("-", f"lda bar{b},y"), L("", "sta table,x"), L("", "inx"), L("", "iny"),
                L("", f"cpy #{len(BAR_COLOURS[b])}"), L("", "bne -")]
    out += [L("", "rts")]
    return out


def scroll_code():
    return ["", "; scroll: XSCROLL two pixels on; past 0, eight more and every character",
            "; a column on, and a new column at the right: half a big letter",
            L("scroll", "lda xs"), L("", "sec"), L("", f"sbc #{SPEED}"),
            L("", "bmi +", "past 0?"),
            L("", "sta xs"), L("", "rts"),
            L("+", "and #7", "eight more"), L("", "sta xs"),
            L("", "ldx #0"),
            L("-", "lda ROW17+1,x", "both rows a column left"), L("", "sta ROW17,x"),
            L("", "lda ROW18+1,x"), L("", "sta ROW18,x"),
            L("", "inx"), L("", "cpx #39"), L("", "bne -"),
            L("", "ldy #0"),
            L("", "lda (txt),y", "the letter"),
            L("", "bpl +", "$ff: the end of the text..."),
            L("", "lda #<text", "...from the start again"), L("", "sta txt"),
            L("", "lda #>text"), L("", "sta txt+1"),
            L("", "lda (txt),y"),
            L("+", "asl", "four characters a letter"), L("", "asl"),
            L("", "ora half", "the left or the right half"),
            L("", "sta ROW17+39", "the top..."),
            L("", "ora #2"), L("", "sta ROW18+39", "...and the bottom"),
            L("", "lda half"), L("", "eor #1"), L("", "sta half"),
            L("", "bne +", "the right half next: the same letter"),
            L("", "inc txt", "the next letter"), L("", "bne +"), L("", "inc txt+1"),
            L("+", "rts")]


def wave_code(name):
    out = ["", "; wave: each sprite's Y from the wave, eight steps after the one before",
           L("wave", "")]
    for i in range(8):
        out += [L("", "lda frames", f"sprite {i}")]
        if i:
            out += [L("", "clc"), L("", f"adc #{WAVE_STEP * i}")]
        out += [L("", f"and #{WAVE_LEN - 1}"), L("", "tax"), L("", "lda ys,x"),
                L("", f"sta SP0Y+{2 * i}")]
    out += [L("", "rts")]
    return out


def recolour_code():
    return ["", "; recolour: each column of the big letters its own colour, moving one",
            "; column a frame",
            L("recolour", "lda frames"), L("", "sta tmp"),
            L("", "ldx #0"),
            L("-", "lda tmp"), L("", "and #7"), L("", "tay"),
            L("", "lda hues,y"),
            L("", f"sta ${0xD800 + 40 * SCROLL_ROWS[0]:04x},x"),
            L("", f"sta ${0xD800 + 40 * SCROLL_ROWS[1]:04x},x"),
            L("", "inc tmp"), L("", "inx"), L("", "cpx #40"), L("", "bne -"),
            L("", "rts")]


def waving_code():
    return ["", "; waving: each line of the logo its XSCROLL, the wave a step on each frame",
            L("waving", "lda frames"), L("", "sta tmp"),
            L("", "ldx #0"),
            L("-", "lda tmp"), L("", "and #31"), L("", "tay"),
            L("", "lda xwave,y"), L("", f"ora #${CTRL2_MC:02x}"), L("", "sta waves,x"),
            L("", "inc tmp"), L("", "inx"), L("", f"cpx #{BAR_LINES}"), L("", "bne -"),
            L("", "rts")]


WIDTH = 82                      # no line of a source is wider: the book's listings


def byte_rows(label, values, per=16, comment=""):
    """the values in !byte lines no wider than WIDTH, the comment on the line
    above when the first line has no room for it"""
    rows, cur = [], []
    for v in values:
        if cur and len(L("", "!byte " + ", ".join(str(x) for x in cur + [v]))) > WIDTH:
            rows.append(cur)
            cur = []
        cur.append(v)
    rows.append(cur)
    out = []
    first = L(label, "!byte " + ", ".join(str(x) for x in rows[0]), comment)
    if comment and len(first) > WIDTH:
        out.append(f"; {label}: {comment}")
        comment = ""
    for i, r in enumerate(rows):
        out.append(L(label if i == 0 else "", "!byte " + ", ".join(str(x) for x in r),
                     comment if i == 0 else ""))
    assert all(len(x) <= WIDTH for x in out), out
    return out


def screen_bytes(name, logo_screen, logo_colour):
    """the screen and Color RAM copies: the logo's colours in rows 0-9, the
    letters below"""
    scr = bytearray(1000)
    col = bytearray(1000)
    scr[:400] = logo_screen
    col[:400] = logo_colour
    lines = {}
    if has(name, "scroll"):
        lines.update(SMALL_LINES)
        for r in SCROLL_ROWS:
            for c in range(40):
                col[40 * r + c] = 8 + LETTER_COLOUR
    if has(name, "music"):
        lines.update(MUSIC_LINE)
    for r, (text, colour) in lines.items():
        c0 = (40 - len(text)) // 2
        for i, ch in enumerate(text):
            scr[40 * r + c0 + i] = SMALL + ORDER.index(ch)
            col[40 * r + c0 + i] = colour
    return bytes(scr), bytes(col)


def tables(name, logo_screen, logo_colour):
    std = PROGRAMS[name][1]
    scr, col = screen_bytes(name, logo_screen, logo_colour)
    out = ["", "; ---- the tables"]
    if has(name, "bars"):
        out += ["!align 255, 0", L("table", f"!fill {BAR_LINES}, 0",
                                   "the colours of lines 51-130, one a line")]
        if has(name, "wavy"):
            out += [L("waves", f"!fill {BAR_LINES}, {CTRL2_MC}",
                      "the logo's $D016, one a line")]
            out += byte_rows("xwave", XWAVE, comment="XSCROLL, a wave of 32 steps")
        out += byte_rows("path", bar_path(), comment="a bar's first line, 64 steps")
        for b in range(3):
            out += byte_rows(f"bar{b}", BAR_COLOURS[b], comment=f"bar {b}'s colours")
    if has(name, "border"):
        out += byte_rows("ys", wave(mid_of(name)), comment="the sprites' Y, 64 steps")
        vals = []
        for x, y in zip(SPRITE_X, sprite_ys(0, mid_of(name))):
            vals += [x & 0xFF, y]
        out += byte_rows("places", vals, comment="X (low eight bits) and Y of each")
        out += byte_rows("scol", SPRITE_COLOURS, comment="their colours")
    if has(name, "cycle"):
        out += byte_rows("hues", [c + 8 for c in CYCLE_COLOURS],
                         comment="the letters' colours, multicolour")
    if has(name, "scroll"):
        out += byte_rows("text", codes(SCROLL_TEXT) + [255],
                         comment="the scroller's letters, $ff the end")
    out += byte_rows("screen", list(scr), 20, "the screen, 1,000 bytes")
    out += byte_rows("colours", list(col), 20, "Color RAM, 1,000 bytes")
    if has(name, "bars"):
        out += ["", "+stable_code"]
    return out


def data(name):
    """the graphics, in place: the song, the bitmap, the sprites, the letters"""
    out = []
    if has(name, "music"):
        out += ["", f"* = ${MUSIC:04x}",
                L("INIT", f"= ${MUSIC:04x}", "song.sid's init: song A"),
                L("PLAY", f"= ${MUSIC + 0x1B6:04x}", "song.sid's play: a tick"),
                "; C64 SID Audio, chapter 31: song.sid after its header and load address",
                L("", '!binary "song.sid",, $7e')]
    out += ["", f"* = ${BITMAP:04x}",
            L("", '!binary "bitmap.bin"', "the logo's bitmap, rows 0-9")]
    if has(name, "border"):
        out += ["", f"* = ${SPRITES_AT:04x}",
                L("", '!binary "sprites.bin"', f"the sprites' letters: {SPRITE_WORD}")]
    if has(name, "bars"):
        out += ["", f"* = ${CHARSET:04x}",
                L("", '!binary "letters.bin"', "the letters: big, then small")]
    return out


def source(name):
    what, std, _p = PROGRAMS[name]
    G22_reset()
    logo_bin, logo_scr, logo_col, _res = logo_bytes()
    out = head(name, what, std, zp=has(name, "bars"))
    out += setup(name)
    k = None
    if not has(name, "bars"):
        out += logo_main(name)
        out += tables(name, logo_scr, logo_col)
        out += [L("nmi", "rti", "RESTORE: back at once")]
        out += data(name)
        return "\n".join(out) + "\n", None
    out += main_loop(name)
    if has(name, "scroll"):
        out += scroll_code()
    if has(name, "border"):
        out += wave_code(name)
    if has(name, "cycle"):
        out += recolour_code()
    if has(name, "wavy"):
        out += waving_code()
    out += bars_code()
    kc, k = kirq(name)
    out += kc
    if has(name, "scroll"):
        out += sirq(name)
    out += birq(name)
    out += [L("nmi", "rti", "RESTORE: back at once")]
    out += tables(name, logo_scr, logo_col)
    out += data(name)
    return "\n".join(out) + "\n", k


def G22_reset():
    pass


# --------------------------------------------------------------------------- one file

HIGH = 0x6000                   # where onefile.asm moves its packed bytes: above both
PACKED = {"pal": "intro", "ntsc": "intro65"}     # programs, which end below $6000
PZ = dict(src=0x20, dst=0x22, frm=0x24)


def packs():
    """intro.prg and intro65.prg, assembled and packed by tools/pack.py:
    {standard: (the program's bytes, the packed bytes)}"""
    import pack
    out = {}
    for std, name in PACKED.items():
        prg = assemble(name)
        out[std] = (prg, pack.pack(prg[2:]))
        assert prg[:2] == bytes([0x01, 0x08]) and 0x0801 + len(prg) - 2 <= HIGH
    return out


def assemble(name):
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, name + ".prg")
        subprocess.run(["acme", "-f", "cbm", "-o", o, name + ".asm"], cwd=HERE, check=True)
        return open(o, "rb").read()


def onefile():
    what = ("intro.prg and intro65.prg in one file, packed: chapter 25's detect.inc "
            "names the machine, and the right one is unpacked where it belongs and "
            "started")
    out = textwrap.wrap(f"onefile.asm -- chapter 30: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["; The packed bytes are tools/pack.py's: intro.pak and intro65.pak.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("HIGH", f"= ${HIGH:04x}", "the packed bytes and this code are moved here"),
            L("LOAD", "= $0801", "where both programs load"),
            L("START", "= $0810", "...and start")]
    for k, v in PZ.items():
        out.append(L(k, f"= ${v:02x}", {"src": "the packed bytes being read (two bytes)",
                                        "dst": "the byte being written (two bytes)",
                                        "frm": "a copy's first byte (two bytes)"}[k]))
    out += [L("start", "sei", "no interrupts: detect wants none"),
            L("", "lda #<moved", "everything after this code..."), L("", "sta src"),
            L("", "lda #>moved"), L("", "sta src+1"),
            L("", "lda #<HIGH", "...to HIGH, out of the programs' way"), L("", "sta dst"),
            L("", "lda #>HIGH"), L("", "sta dst+1"),
            L("", "ldx #>(moved_end - moved + 255)", "pages"),
            L("", "ldy #0"),
            L("-", "lda (src),y"), L("", "sta (dst),y"), L("", "iny"), L("", "bne -"),
            L("", "inc src+1"), L("", "inc dst+1"), L("", "dex"), L("", "bne -"),
            L("", "jmp go"),
            "", L("moved", ""),
            "!pseudopc HIGH {",
            L("go", "jsr detect", "0: the 6569, 1: the 6567R8 (chapter 25)"),
            L("", "ldx #<pal", "the PAL program..."), L("", "ldy #>pal"),
            L("", "cmp #1"), L("", "bne +"),
            L("", "ldx #<ntsc", "...or the NTSC one"), L("", "ldy #>ntsc"),
            L("+", "stx src"), L("", "sty src+1"),
            L("", "lda #<LOAD"), L("", "sta dst"), L("", "lda #>LOAD"), L("", "sta dst+1"),
            L("unpack", "jsr unpacked", "the program, where it belongs..."),
            L("", "jmp START", "...and started"),
            "",
            "; unpacked: tools/pack.py's pieces, from src to dst, until $ff",
            L("unpacked", "ldy #0"),
            L("piece", "lda (src),y", "the piece's first byte"),
            L("", "jsr nextsrc"),
            L("", "cmp #$ff", "the end?"), L("", "beq done"),
            L("", "cmp #$80", "$00-$7f: bytes as they are"),
            L("", "bcs copy"),
            L("", "tax"), L("", "inx", "n + 1 of them"),
            L("-", "lda (src),y"), L("", "sta (dst),y"),
            L("", "jsr nextsrc"), L("", "jsr nextdst"),
            L("", "dex"), L("", "bne -"),
            L("", "beq piece", "(always)"),
            L("copy", "and #$7f", "$80-$fe: a copy, n - $80 + 3 bytes..."),
            L("", "clc"), L("", "adc #3"), L("", "tax"),
            L("", "lda dst", "...from this many bytes back"),
            L("", "sec"), L("", "sbc (src),y"), L("", "sta frm"),
            L("", "iny"),
            L("", "lda dst+1"), L("", "sbc (src),y"), L("", "sta frm+1"),
            L("", "dey"),
            L("", "jsr nextsrc"), L("", "jsr nextsrc"),
            L("-", "lda (frm),y"), L("", "sta (dst),y"),
            L("", "inc frm"), L("", "bne +"), L("", "inc frm+1"),
            L("+", "jsr nextdst"),
            L("", "dex"), L("", "bne -"),
            L("", "beq piece", "(always)"),
            L("done", "rts"),
            L("nextsrc", "inc src"), L("", "bne +"), L("", "inc src+1"), L("+", "rts"),
            L("nextdst", "inc dst"), L("", "bne +"), L("", "inc dst+1"), L("+", "rts"),
            "",
            '!source "detect.inc"',
            L("pal", '!binary "intro.pak"', "intro.prg, packed"),
            L("ntsc", '!binary "intro65.pak"', "intro65.prg, packed"),
            "}",
            L("moved_end", "")]
    return "\n".join(out) + "\n"


KERNELS = {}


def sources():
    out = {}
    for n in PROGRAMS:
        text, k = source(n)
        assert all(len(x) <= WIDTH for x in text.splitlines()), n
        out[f"{n}.asm"] = text
        if k is not None:
            KERNELS[n] = k
    return out


def binaries():
    """logo.png and its bytes, the letters, the sprites"""
    logo_png(os.path.join(HERE, "logo.png"))
    bm, _s, _c, _res = logo_bytes()
    open(os.path.join(HERE, "bitmap.bin"), "wb").write(bm)
    open(os.path.join(HERE, "letters.bin"), "wb").write(charset())
    open(os.path.join(HERE, "shapes.txt"), "w").write(sprite_text() + "\n")
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sprites.py"), "shapes.txt",
                    "-o", "sprites.bin"], cwd=HERE, check=True)
    assert open(os.path.join(HERE, "sprites.bin"), "rb").read() == sprite_bytes()


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for s in STD.values():
        shutil.copy(os.path.join(ROOT, "ch22", s["inc"]), os.path.join(HERE, s["inc"]))
    shutil.copy(os.path.join(ROOT, "ch25", "detect.inc"), os.path.join(HERE, "detect.inc"))
    binaries()
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    for std, (_prg, packed) in packs().items():
        open(os.path.join(HERE, PACKED[std] + ".pak"), "wb").write(packed)
    text = onefile()
    assert all(len(x) <= WIDTH for x in text.splitlines())
    with open(os.path.join(HERE, "onefile.asm"), "w") as fh:
        fh.write(text)
    print(len(PROGRAMS) + 1, "sources")


if __name__ == "__main__":
    main()
