#!/usr/bin/env python3
"""gen35.py -- the sources of chapter 35, "More colours: sprite overlays,
interlace, and mixed modes".

    python3 gen35.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand, and neither is its data. The
planet is chapter 34's, as chapter 13's mcconv.py converted it (planet.koa);
the letters are chapter 30's font.txt, drawn round their edge; every other
picture is drawn here, a pixel at a time, and kept in Koala's layout. The
programs:

    overlay.asm     the planet in bank 1, as chapter 13's viewer shows it, and
                    one row of eight hires sprites over it: MORE COLOURS, each
                    letter drawn by its outline, one pixel wide
    rows.asm        the planet and four rows of the eight sprites, one logo of
                    192 x 84 pixels: at the last line of each row an interrupt
                    swaps the screen, and with it the eight pointers, then
                    moves the eight sprites down
    early.asm       rows.asm with each swap one line early
    interlace.asm   two Koala pictures, in bank 0 and bank 2, shown in turn:
                    the frame's interrupt flips $DD00. Seven bands, one for
                    each pair of colours of equal luminance
    flicker.asm     interlace.asm with seven pairs whose luminance differs
                    (Where it breaks)
    mixed.asm       one picture in three modes: the planet in multicolour
                    bitmap in rows 0-15, a caption in hires bitmap in rows
                    16-18, text from the character ROM in rows 19-24. Two
                    interrupts change the mode in the border before the row
    dither.asm      a gradient three ways: the nine luminances in bands; the
                    same with a dither between neighbours; and each pair of
                    equal luminance dithered from one colour to the other

Every program counts its frames in `frames` ($02).
"""
import os
import shutil
import sys
import textwrap

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch22", "ch23", "ch24", "ch30", "ch34"):
    sys.path.insert(0, os.path.join(ROOT, d))
import gen22 as G22             # noqa: E402
import gen24 as G24             # noqa: E402
import gen30 as G30             # noqa: E402
import gen34 as G34             # noqa: E402
import meas as M                # noqa: E402
import mcconv as MC             # noqa: E402

L = G30.L
WIDTH = G30.WIDTH
byte_rows = G30.byte_rows
STD = {"lines": 312, "cycles": 63, "chip": "6569"}

# --------------------------------------------------------------------------- the memory

CODE = 0x1000                   # in banks 0 and 2 the chip sees the character ROM here
KOALA = MC.LOAD                 # $6000: Koala's own load address, kept in the file
FILE = {0: 0x2000, 1: 0x6000, 2: 0xA000}      # where each bank's picture is put
BANK_BITS = {0: 0b11, 1: 0b10, 2: 0b01}         # $DD00's two low bits, inverted
SCREEN_AT = {0: 0x0400, 1: 0x4000, 2: 0x8400}   # the screen each bank's picture uses
SCREENS = [0x4000 + 0x400 * r for r in range(4)]  # rows.asm: one screen for each row
SHAPES = 0x5000                 # the 32 shapes of the logo, 64 bytes each: $5000-$57FF
ROM_CHARS = 0x1000              # mixed.asm's text: the character ROM, as bank 0 sees it


def offsets(addr):
    """a Koala file loaded at addr: its bitmap, screen, colours and background"""
    return (addr + MC.BITMAP, addr + MC.SCREEN, addr + MC.COLOUR, addr + MC.BACK)


def memptr(screen, base, bitmap_or_chars):
    """$D018 for a screen and a bitmap (or a character set) in the bank at base"""
    return ((screen - base) // 0x400) << 4 | ((bitmap_or_chars - base) // 0x400)


BANK_BASE = {0: 0x0000, 1: 0x4000, 2: 0x8000}
for b in FILE:
    assert FILE[b] - BANK_BASE[b] == 0x2000, b       # the bitmap at the bank's $2000
assert memptr(SCREEN_AT[0], 0, FILE[0]) == memptr(SCREEN_AT[2], 0x8000, FILE[2]) == 0x18
assert memptr(SCREENS[0], 0x4000, FILE[1]) == 0x08
TEXT_PTR = memptr(SCREEN_AT[0], 0, ROM_CHARS)       # $14: the same screen, the ROM's letters
assert TEXT_PTR == 0x14

CTRL_OFF, CTRL_BITMAP, CTRL_TEXT = 0x2B, 0x3B, 0x1B  # bitmap off; bitmap on; text on
CTRL2_MC, CTRL2_HIRES = 0x18, 0x08
BORDER_COLOUR = 11              # dark grey: the window shows in the photographs
FRAME_LINE = 251                # the frame's interrupt
TOP = 51                        # the window's first line, YSCROLL 3

ZP = dict(frames=0x02, vbank=0x03, za=0x04, zx=0x05, zy=0x06)
ZP_NOTES = dict(frames="one more each frame", vbank="what $DD00 was last given",
                za="a handler keeps A here...", zx="...X here...", zy="...and Y here")

# --------------------------------------------------------------------------- the sprites

LOGO_W = 192                    # eight sprites side by side
OVER_TEXT, OVER_SCALE = "MORE COLOURS", 2
ROWS_TEXT, ROWS_SCALE = ("SPRITES", "OVER A", "BITMAP"), 3
ROWS = 4                        # rows.asm: four rows of 21 lines, 84 in all
ROW_H = 21
LOGO_X = 96                     # the left sprite's X: the logo's middle over the planet's
OVER_Y = 130                    # overlay.asm: the row's Y (its first line is 131)
ROWS_Y = 104                    # rows.asm: row 0's Y; row r's is 104 + 21 r
SPRITE_COLOUR = 1               # white
YS = [ROWS_Y + ROW_H * r for r in range(ROWS)]
bad = lambda ln: TOP <= ln <= 247 and (ln - TOP) % 8 == 0      # noqa: E731
assert not any(bad(y) or bad(y - 1) for y in YS[1:]), "a swap in a bad line"


def outline(mask):
    """the pixels next to the mask, the eight around each, not in it"""
    h, w = mask.shape
    p = np.pad(mask, 1)
    near = np.zeros_like(mask)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
    return near & ~mask


def letters(text, scale, width):
    """a line of letters from font.txt, each pixel scale x scale, drawn by
    their outline: (8 scale) lines of width pixels, centred"""
    font = G30.font()
    cell = 8 * scale
    assert len(text) * cell <= width, text
    mask = np.zeros((cell, width), bool)
    x0 = (width - len(text) * cell) // 2
    for i, ch in enumerate(text):
        g = np.array(font[ch], bool).repeat(scale, 0).repeat(scale, 1)
        mask[:, x0 + i * cell + 1:x0 + (i + 1) * cell] |= g[:, :cell - 1]
    m = np.zeros((cell + 2, width), bool)
    m[1:cell + 1] = mask
    return outline(m)


def overlay_logo():
    """overlay.asm: 192 x 21"""
    out = np.zeros((ROW_H, LOGO_W), bool)
    t = letters(OVER_TEXT, OVER_SCALE, LOGO_W)
    top = (ROW_H - t.shape[0]) // 2
    out[top:top + t.shape[0]] = t
    return out


def rows_logo():
    """rows.asm: 192 x 84, three lines of letters"""
    out = np.zeros((ROWS * ROW_H, LOGO_W), bool)
    lines = [letters(t, ROWS_SCALE, LOGO_W) for t in ROWS_TEXT]
    h = sum(x.shape[0] for x in lines)
    gap = (out.shape[0] - h) // (len(lines) + 1)
    y = gap
    for x in lines:
        out[y:y + x.shape[0]] = x
        y += x.shape[0] + gap
    return out


def shapes(logo):
    """the logo cut into sprites: row by row, eight a row, 64 bytes each"""
    out = bytearray()
    for r in range(logo.shape[0] // ROW_H):
        for k in range(LOGO_W // 24):
            part = logo[ROW_H * r:ROW_H * (r + 1), 24 * k:24 * (k + 1)]
            out += np.packbits(part, axis=1).tobytes() + b"\0"
    return bytes(out)


def sprite_x(k):
    return LOGO_X + 24 * k


MSB = sum(1 << k for k in range(8) if sprite_x(k) > 255)

# --------------------------------------------------------------------------- the pictures

PAIRS = [(6, 9), (2, 11), (4, 8), (12, 14), (5, 10), (3, 15), (7, 13)]
FLICKER = [(9, 8), (6, 14), (11, 12), (2, 10), (5, 13), (12, 15), (15, 1)]
RAMP = [0, 6, 11, 4, 14, 5, 3, 7, 1]            # one colour for each of the nine greys
assert all(M.GREY[a] == M.GREY[b] for a, b in PAIRS)
assert all(M.GREY[a] < M.GREY[b] for a, b in FLICKER)
assert [M.GREY[c] for c in RAMP] == sorted(set(M.GREY))
BAYER2 = np.array([[0, 2], [3, 1]])             # a 2 x 2 ordered dither, in quarters


def encode(idx, bg, colram=None):
    """a 160 x 200 picture of colour numbers -> Koala bytes. Each cell's
    colours other than the background go to the screen's two nybbles (pairs
    01 and 10); a third, if there is one, to Color RAM (pair 11). colram
    fixes Color RAM cell by cell (two pictures shown in turn share it)"""
    bitmap, screen, colour = bytearray(8000), bytearray(1000), bytearray(1000)
    for n in range(1000):
        r, c = divmod(n, 40)
        cell = idx[8 * r:8 * r + 8, 4 * c:4 * c + 4]
        own = sorted({int(v) for v in cell.ravel()} - {bg})
        cr = bg if colram is None else colram[n]
        if colram is None and len(own) == 3:
            cr = own[2]
        rest = [v for v in own if v != cr]
        assert len(rest) <= 2, (r, c, own)
        rest += [bg] * (2 - len(rest))
        slot = {bg: 0, rest[0]: 1, rest[1]: 2}
        if cr != bg:
            slot[cr] = 3
        screen[n] = rest[0] << 4 | rest[1]
        colour[n] = cr
        for line in range(8):
            v = 0
            for x in range(4):
                v = v << 2 | slot[int(cell[line, x])]
            bitmap[8 * n + line] = v
    data = bytes([KOALA & 255, KOALA >> 8]) + bytes(bitmap) + bytes(screen) + bytes(colour) \
        + bytes([bg])
    assert len(data) == MC.SIZE and (MC.decode(data) == idx).all()
    return data


def planet_koala():
    return G34.conversions()["koala"][0]["koala"]


BAND_H, BAND_TOP = 24, 16       # interlace.asm: seven bands of 24 lines from line 16
BLOCKS = (4, 52, 100, 148)      # three blocks of 48 wide pixels: first, second, in turn


def chart(pairs, frame):
    """interlace.asm and flicker.asm: frame 0 or 1. Each band: the first colour,
    the second, then the two in turn, one in each frame"""
    idx = np.zeros((200, 160), np.uint8)
    for k, (a, b) in enumerate(pairs):
        ys = slice(BAND_TOP + BAND_H * k, BAND_TOP + BAND_H * k + BAND_H - 4)
        for blk, c in zip(range(3), (a, b, (a, b)[frame])):
            idx[ys, BLOCKS[blk]:BLOCKS[blk + 1] - 4] = c
    return idx


# dither.asm: three panels, in wide pixels
PANEL_A, PANEL_B, PANEL_C = (0, 48), (56, 104), (112, 160)
STEPS = 4 * (len(RAMP) - 1) + 1                  # 33: every quarter between neighbours
PAIR_H, PAIR_TOP, PAIR_STEPS = 24, 16, 5


def dither_indices():
    idx = np.zeros((200, 160), np.uint8)
    ys, xs = np.mgrid[0:200, 0:160]
    # A: the nine colours in bands
    level = (ys * len(RAMP)) // 200
    a = np.array(RAMP)[level]
    idx[:, PANEL_A[0]:PANEL_A[1]] = a[:, PANEL_A[0]:PANEL_A[1]]
    # B: 33 steps, each a quarter of the way to the next colour
    step = (ys * STEPS) // 200
    lv, q = step // 4, step % 4
    up = BAYER2[ys % 2, xs % 2] < q
    b = np.array(RAMP + [RAMP[-1]])[lv + up]
    idx[:, PANEL_B[0]:PANEL_B[1]] = b[:, PANEL_B[0]:PANEL_B[1]]
    # C: each pair, from one colour to the other in five steps, left to right
    w = (PANEL_C[1] - PANEL_C[0]) // PAIR_STEPS
    for k, (p, s) in enumerate(PAIRS):
        y0 = PAIR_TOP + PAIR_H * k
        for y in range(y0, y0 + PAIR_H - 4):
            for x in range(PANEL_C[0], PANEL_C[0] + w * PAIR_STEPS):
                qq = (x - PANEL_C[0]) // w
                idx[y, x] = s if BAYER2[y % 2, x % 2] < qq else p
    return idx


# mixed.asm: the bands
MC_ROWS, HIRES_ROWS, TEXT_ROWS = range(0, 16), range(16, 19), range(19, 25)
CAPTION = "MIXED MODES DOWN THE SCREEN"
TEXT = ["", "ROWS 0-15   MULTICOLOUR BITMAP", "ROWS 16-18  HIRES BITMAP",
        "ROWS 19-24  TEXT, FROM THE ROM", "", "ONE PICTURE, THREE MODES"]
TEXT_COLOURS = [1, 15, 15, 15, 1, 7]
CAPTION_INK, CAPTION_PAPER = 1, 6               # white on blue
TEXT_PAPER = 0                                  # the text's background: black
LINE_INK = [7, 13, 3, 14, 10, 15]               # the wave's colours, cell by cell


def screen_code(ch):
    """the character ROM's codes for upper-case letters, digits and punctuation"""
    if "A" <= ch <= "Z":
        return ord(ch) - 64
    return ord(ch)


def rom():
    import vicmem
    return vicmem.rom("chargen")


def mixed_koala():
    """the planet's Koala file with rows 16-24 given over to the other two
    modes: a hires caption (bitmap and screen) and text (screen and Color RAM)"""
    k = bytearray(planet_koala())
    b = 2
    chars = rom()
    # the caption: a ruler, the words, a wave: one pixel wide, eight to a byte
    bits = np.zeros((24, 320), bool)
    for x in range(0, 320, 4):
        bits[0:2 if x % 32 else 6, x] = True
    x0 = (320 - 8 * len(CAPTION)) // 2
    for i, ch in enumerate(CAPTION):
        g = chars[8 * screen_code(ch):8 * screen_code(ch) + 8]
        for yy in range(8):
            for xx in range(8):
                bits[8 + yy, x0 + 8 * i + xx] = bool(g[yy] >> (7 - xx) & 1)
    for x in range(320):
        y = 20 + round(2.5 * np.sin(2 * np.pi * x / 40))
        bits[y, x] = True
    for r in HIRES_ROWS:
        for c in range(40):
            n = 40 * r + c
            for line in range(8):
                byte = np.packbits(bits[8 * (r - 16) + line, 8 * c:8 * c + 8])[0]
                k[b + MC.BITMAP + 8 * n + line] = int(byte)
            ink = LINE_INK[c * len(LINE_INK) // 40] if r == HIRES_ROWS[-1] else CAPTION_INK
            k[b + MC.SCREEN + n] = ink << 4 | CAPTION_PAPER
            k[b + MC.COLOUR + n] = 0
    for i, r in enumerate(TEXT_ROWS):
        t = TEXT[i].ljust(40)
        for c in range(40):
            n = 40 * r + c
            k[b + MC.SCREEN + n] = screen_code(t[c]) if t[c] != " " else 32
            k[b + MC.COLOUR + n] = TEXT_COLOURS[i]
        for line in range(8 * 40):
            k[b + MC.BITMAP + 320 * r + line] = 0
    return bytes(k)


# --------------------------------------------------------------------------- the programs

PROGRAMS = {
    "overlay": "the planet of chapter 34 in bank 1, as chapter 13's viewer shows it, and "
               "one row of eight hires sprites over it: MORE COLOURS, each letter drawn "
               "by its outline",
    "rows": "the planet and four rows of the eight sprites, one logo of 192 by 84 "
            "pixels: in the last line of each row an interrupt swaps the screen, and "
            "with it the eight pointers, then moves the eight sprites down",
    "early": "rows.asm with each swap one line early",
    "interlace": "two Koala pictures, in bank 0 and bank 2, shown in turn: the frame's "
                 "interrupt flips $DD00. Seven bands, one for each pair of colours of "
                 "equal luminance",
    "flicker": "interlace.asm with seven pairs whose luminance differs",
    "mixed": "one picture in three modes: the planet in multicolour bitmap in rows "
             "0-15, a caption in hires bitmap in rows 16-18, text from the character "
             "ROM in rows 19-24; two interrupts change the mode in the border",
    "dither": "a gradient three ways: the nine luminances in bands, the same with a "
              "dither between neighbours, and each pair of equal luminance dithered "
              "from one colour to the other",
}
# name: (the pictures, by bank; the sprites; multicolour)
SETUP = {"overlay": ({1: "planet"}, "overlay"), "rows": ({1: "planet"}, "rows"),
         "early": ({1: "planet"}, "rows"),
         "interlace": ({0: "interlace_a", 2: "interlace_b"}, None),
         "flicker": ({0: "flicker_a", 2: "flicker_b"}, None),
         "mixed": ({0: "mixed"}, None), "dither": ({0: "dither"}, None)}
assert set(SETUP) == set(PROGRAMS)
SWAP_EARLY = {"rows": 0, "early": 1}            # lines before the row's last
MIXED_LINES = {"hires": TOP + 8 * HIRES_ROWS[0] - 1, "text": TOP + 8 * TEXT_ROWS[0] - 1}
MIXED_CYCLE = 57                # the earliest handler's first store: in the right border
assert not any(bad(v) for v in MIXED_LINES.values())


def pictures(name):
    return SETUP[name][0]


def sprites(name):
    return SETUP[name][1]


def head(name):
    out = textwrap.wrap(f"{name}.asm -- chapter 35: {PROGRAMS[name]}", 78,
                        initial_indent="; ", subsequent_indent="; ")
    out += [f"; Counted for the {STD['chip']}: {STD['cycles']} cycles a line, "
            f"{STD['lines']} lines a frame.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "dark grey")]
    for k in ZP:
        if k == "zy" and name != "mixed":
            continue
        out.append(L(k, f"= ${ZP[k]:02x}", ZP_NOTES[k]))
    return out


def count():
    return [L("", "inc frames", "one frame more"),
            L("dump0", "nop", "the monitor takes the RAM..."),
            L("dump1", "nop", "...saves $0000-$BFFF..."),
            L("dump2", "nop", "...takes the I/O..."),
            L("dump3", "nop", "...and saves $D000-$DBFF")]


def copy_koala(addr, screen, colours=True):
    """chapter 13's viewer: the screen and Color RAM from the Koala file"""
    _bm, scr, col, back = offsets(addr)
    out = [L("", "ldx #0", f"the screen{' and Color RAM' if colours else ''}, from "
             f"the file at ${addr:04x}")]
    first = True
    for off in (0, 0x100, 0x200, 0x2E8):
        out += [L("-" if first else "", f"lda ${scr + off:04x},x"),
                L("", f"sta ${screen + off:04x},x")]
        if colours:
            out += [L("", f"lda ${col + off:04x},x"), L("", f"sta COLRAM+${off:03x},x")]
        first = False
    out += [L("", "inx"), L("", "bne -")]
    if colours:
        out += [L("", f"lda ${back:04x}", "the background"), L("", "sta BACKGROUND")]
    return out


def first_irq(name):
    if sprites(name):
        return "frame", FRAME_LINE
    return "frame", FRAME_LINE


def setup(name):
    pics = pictures(name)
    bank0 = min(pics)
    out = [L("", "* = $0810"),
           L("start", "jmp setup", f"the program is at ${CODE:04x}"),
           "", f"* = ${CODE:04x}",
           L("setup", "sei", "no interrupts from the processor's side..."),
           L("", "lda #$7f", "...nor from the CIAs"),
           L("", "sta CIA1ICR"), L("", "sta $dd0d"),
           L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
           L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
           L("", "sta $01"),
           L("", "lda #<nmi", "RESTORE: nothing"),
           L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb"),
           L("", f"lda #${CTRL_OFF:02x}", "the screen off while it is set up"),
           L("", "sta CTRL1"),
           L("", "lda #BORDER_COLOUR"), L("", "sta BORDER")]
    for b in sorted(pics):
        if b == 1 and sprites(name):
            for r in range(ROWS if sprites(name) == "rows" else 1):
                out += copy_koala(FILE[b], SCREENS[r], colours=(r == 0))
        else:
            out += copy_koala(FILE[b], SCREEN_AT[b], colours=(b == bank0))
    out += [L("", "lda CIA2PRA", "the VIC-II's bank..."),
            L("", "and #%11111100"),
            L("", f"ora #%{BANK_BITS[bank0]:08b}",
              f"...{bank0}: ${BANK_BASE[bank0]:04x}-${BANK_BASE[bank0] + 0x3FFF:04x}"),
            L("", "sta CIA2PRA"), L("", "sta vbank", "kept, for the monitor")]
    ptr = memptr(SCREEN_AT[bank0] if bank0 != 1 else SCREENS[0], BANK_BASE[bank0], FILE[bank0])
    out += [L("", f"lda #${ptr:02x}", "the screen and the bitmap"), L("", "sta MEMPTR"),
            L("", f"lda #${CTRL2_MC:02x}", "multicolour, 40 columns, XSCROLL 0"),
            L("", "sta CTRL2")]
    out += setup_sprites(name)
    out += [L("", "lda #0"), L("", "sta frames"),
            L("", f"lda #${CTRL_BITMAP:02x}", "the bitmap on: 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    lab, line = first_irq(name)
    out += G30.arm(lab, line, "the first interrupt")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens"),
            "", "; ---- the main program: nothing; the picture stands still",
            L("main", "jmp main")]
    return out


def setup_sprites(name):
    s = sprites(name)
    if not s:
        return [L("", "lda #0", "no sprites"), L("", "sta SPENA")]
    first = SHAPES // 64 - 0x100        # the shapes' blocks, in bank 1
    out = []
    for r in range(ROWS if s == "rows" else 1):
        out += [L("", "ldx #7", f"screen {r}'s eight pointers: row {r}'s shapes"),
                L("-", f"txa"), L("", "clc"), L("", f"adc #${first + 8 * r:02x}"),
                L("", f"sta ${SCREENS[r] + 0x3F8:04x},x"), L("", "dex"), L("", "bpl -")]
    out += [L("", "ldx #14", "the eight X, from the table"),
            L("-", "lda xs,x"), L("", "sta SP0X,x"), L("", "dex"), L("", "dex"),
            L("", "bpl -"),
            L("", f"lda #%{MSB:08b}", "the ninth bits of X"), L("", "sta MSIGX"),
            L("", f"lda #{SPRITE_COLOUR}", "every sprite white"),
            L("", "ldx #7"), L("-", "sta SP0COL,x"), L("", "dex"), L("", "bpl -"),
            L("", "lda #0", "hires, not expanded, in front"),
            L("", "sta SPMC"), L("", "sta SPEXPX"), L("", "sta SPEXPY"), L("", "sta SPPRIO")]
    out += set_y(OVER_Y if s == "overlay" else YS[0])
    out += [L("", "lda #$ff", "all eight on"), L("", "sta SPENA")]
    return out


def set_y(y, note=""):
    out = [L("", f"lda #{y}", note or f"the eight sprites' Y: {y}")]
    out += [L("", f"sta SP0Y+{2 * k}") for k in range(8)]
    return out


def frame_irq(name):
    pics = pictures(name)
    out = ["", f"; ---- the frame's interrupt, line {FRAME_LINE}",
           L("frame", "sta za"), L("", "stx zx")]
    if name == "mixed":
        out += [L("", f"lda #${CTRL_BITMAP:02x}", "rows 0-15: the bitmap..."),
                L("", "sta CTRL1"),
                L("", f"lda #${CTRL2_MC:02x}", "...in multicolour..."), L("", "sta CTRL2"),
                L("", f"lda #${memptr(SCREEN_AT[0], 0, FILE[0]):02x}",
                  "...from $2000, colours from $0400"),
                L("", "sta MEMPTR"),
                L("", f"lda ${offsets(FILE[0])[3]:04x}", "...on the planet's background"),
                L("", "sta BACKGROUND")]
    if len(pics) == 2:
        out += [L("", "lda vbank", "the other picture: bank 0 <-> bank 2"),
                L("", "eor #%00000010"), L("", "sta CIA2PRA"), L("", "sta vbank")]
    if sprites(name) == "rows":
        out += [L("", f"lda #${memptr(SCREENS[0], 0x4000, FILE[1]):02x}",
                  "screen 0: row 0's pointers")] + [L("", "sta MEMPTR")]
        out += set_y(YS[0], f"row 0's Y: {YS[0]}")
    out += count()
    nxt, line = next_irq(name, "frame")
    out += G30.arm(nxt, line, "the next interrupt")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldx zx"), L("", "lda za"), L("fout", "rti")]
    return out


def next_irq(name, after):
    """the interrupt after the one labelled `after`: (label, line)"""
    if sprites(name) == "rows":
        e = SWAP_EARLY[name]
        chain = [("frame", FRAME_LINE), ("move0", YS[0] + 2)] + \
            [(f"swap{r}", YS[r] - e) for r in range(1, ROWS)]
    elif name == "mixed":
        chain = [("frame", FRAME_LINE), ("hires", MIXED_LINES["hires"]),
                 ("text", MIXED_LINES["text"])]
    else:
        chain = [("frame", FRAME_LINE)]
    labs = [c[0] for c in chain]
    return chain[(labs.index(after) + 1) % len(chain)]


def rows_irqs(name):
    e = SWAP_EARLY[name]
    out = ["", f"; ---- row 0 has started (line {YS[0] + 1}): its Y can go",
           L("move0", "sta za")]
    out += set_y(YS[1], f"row 1's Y: {YS[1]}")
    nxt, line = next_irq(name, "move0")
    out += G30.arm(nxt, line) + [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
                                 L("", "lda za"), L("m0out", "rti")]
    for r in range(1, ROWS):
        ptr = memptr(SCREENS[r], 0x4000, FILE[1])
        when = f"line {YS[r] - e}: " + ("one line early" if e else f"row {r - 1}'s last")
        out += ["", f"; ---- {when}",
                L(f"swap{r}", "sta za"),
                L("", f"lda #${ptr:02x}", f"screen {r}: row {r}'s eight pointers"),
                L("", "sta MEMPTR", "the swap")]
        if r + 1 < ROWS:
            out += [L("-", "lda RASTER", f"wait for line {YS[r] + 1}: row {r} has "
                      "started"),
                    L("", f"cmp #{YS[r] + 1}", "(or a later one: a bad line with eight"),
                    L("", "bcc -", "sprites leaves no time to read it)")]
            out += set_y(YS[r + 1], f"row {r + 1}'s Y: {YS[r + 1]}")
        nxt, line = next_irq(name, f"swap{r}")
        out += G30.arm(nxt, line) + [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
                                     L("", "lda za"), L(f"s{r}out", "rti")]
    return out


def mixed_kernel(label, line, stores):
    """an interrupt whose stores land in the right border of `line`, from
    MIXED_CYCLE on, if the handler starts as early as it can"""
    G24.STD["pal"] = {"lines": STD["lines"], "cycles": STD["cycles"]}
    t0 = line * STD["cycles"] + G22.FIRST_AT + 3 + 3 + 3     # after the three below
    k = G30.Kernel("pal", t0, bad_lines=True)
    k.m.vic[0x11] = CTRL_BITMAP
    k.code += [L("", "sta za", "3 cycles: A kept..."), L("", "stx zx", "3: ...X..."),
               L("", "sty zy", "3: ...and Y")]
    regs = ("a", "x", "y")
    for (reg, v, note), r in zip(stores, regs):
        k.emit(f"ld{r} #${v:02x}", note)
    c = MIXED_CYCLE
    for (reg, _v, _n), r in zip(stores, regs):
        ln, cy = divmod(line * STD["cycles"] + c - 1, STD["cycles"])
        note = f"cycle {cy + 1}" if ln == line else f"line {ln}, cycle {cy + 1}"
        k.at(f"st{r} {reg}", ln, cy + 1, note, what=reg)
        c += 4
    out = ["", f"; ---- line {line}, the last before row "
           f"{(line + 1 - TOP) // 8}: the mode, in the right border",
           L(label, "")] + k.code
    nxt, ln = next_irq("mixed", label)
    out += G30.arm(nxt, ln)
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldy zy"), L("", "ldx zx"), L("", "lda za"), L(f"{label}out", "rti")]
    return out, k


KERNELS = {}


def source(name):
    out = head(name)
    out += setup(name)
    if sprites(name):
        out += ["", "; the eight X, low eight bits, each with a byte for its Y",
                L("xs", "!byte " + ", ".join(f"${sprite_x(k) & 255:02x}, 0"
                                             for k in range(8)))]
    out += frame_irq(name)
    if sprites(name) == "rows":
        out += rows_irqs(name)
    if name == "mixed":
        a, ka = mixed_kernel("hires", MIXED_LINES["hires"],
                             [("CTRL2", CTRL2_HIRES, "no multicolour from row 16")])
        b, kb = mixed_kernel("text", MIXED_LINES["text"],
                             [("CTRL1", CTRL_TEXT, "text from row 19..."),
                              ("MEMPTR", TEXT_PTR, "...its letters from the ROM..."),
                              ("BACKGROUND", TEXT_PAPER, "...on black")])
        out += a + b
        KERNELS[name] = (ka, kb)
    out += [L("nmi", "rti", "RESTORE: back at once")]
    out += data(name)
    text = "\n".join(out) + "\n"
    return text


def data(name):
    out = []
    for b, pic in sorted(pictures(name).items()):
        out += ["", f"; ---- {pic}.koa, a Koala file, in bank {b}: the bitmap in place",
                f"* = ${FILE[b]:04x}",
                L("", f'!binary "{pic}.koa",,2', "without its load address")]
    if sprites(name):
        n = ROWS if sprites(name) == "rows" else 1
        out += ["", f"; ---- the logo's {8 * n} shapes, 64 bytes each",
                f"* = ${SHAPES:04x}",
                L("", f'!binary "{sprites(name)}_shapes.bin"')]
    return out


def sources():
    out = {}
    for n in PROGRAMS:
        text = source(n)
        long = [x for x in text.splitlines() if len(x) > WIDTH]
        assert not long, (n, long[:3])
        out[f"{n}.asm"] = text
    return out


def binaries():
    out = {"planet.koa": planet_koala(), "mixed.koa": mixed_koala(),
           "dither.koa": encode(dither_indices(), 0)}
    for pic, pairs in (("interlace", PAIRS), ("flicker", FLICKER)):
        a = encode(chart(pairs, 0), 0, colram=[0] * 1000)
        b = encode(chart(pairs, 1), 0, colram=[0] * 1000)
        out[f"{pic}_a.koa"], out[f"{pic}_b.koa"] = a, b
    out["overlay_shapes.bin"] = shapes(overlay_logo())
    out["rows_shapes.bin"] = shapes(rows_logo())
    assert len(out["rows_shapes.bin"]) == 64 * 8 * ROWS
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for f, b in binaries().items():
        open(os.path.join(HERE, f), "wb").write(b)
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
