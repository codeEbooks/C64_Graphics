#!/usr/bin/env python3
"""gen13.py -- the pictures, the data and the sources of chapter 13,
"Pictures: conversion, formats, compression, and loading".

    python3 gen13.py

Writes, in this folder:

  sunset.png            the input: an original picture in RGB, 320 x 200,
                        drawn here, a desert at sunset
  sunset_flat.koa       13.1: the book's converter, tools/mcconv.py, each
                        pixel the nearest colour, and its report,
                        sunset_flat_report.txt
  sunset.koa            the same with --dither, and sunset_report.txt
  sunset_fixes.txt      13.2: the cells the report named, fixed by hand...
  sunset_fixed.koa      ...and the picture converted again, with its report,
                        sunset_fixed_report.txt
  landscape.koa         chapter 12's landscape in the Koala format
  sunset_fixed.rle      13.5: the fixed picture packed by tools/rle.py, with
  landscape.rle         a load address: $2000 and $8800
  pictures.d64          13.7: a disk with two pictures, SUNSET (the Koala
                        file) and LANDSCAPE (packed); made with c1541

and the programs:

  flat.asm      13.1: the nearest colours, a Koala file at $6000, shown
                cleanly: the screen off, the colours copied, bank 1, the
                mode on
  sunset.asm    13.1, 13.3, 13.4: the same with the dithered picture
  fixed.asm     13.2: the same, with the picture fixed by hand
  rle.asm       13.5: the packed picture unpacked by unrle, then shown
  fade.asm      13.6: the picture faded to black in five steps
  disk.asm      13.7: both pictures loaded from the disk with the KERNAL's
                LOAD, the first with the screen off, the second while the
                first is on the screen
  broken.asm    Where it breaks: the mode turned on before LOAD, the
                colours copied after it

Every picture a program shows is drawn here as well, by the converter's
decode() and by fade_levels(); meas13.py holds the photographs to them.
"""
import math
import os
import shutil
import subprocess
import sys
import textwrap

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "ch11"))
sys.path.insert(0, os.path.join(ROOT, "ch12"))
import mcconv as MC             # noqa: E402
import rle as R                 # noqa: E402
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402
import gen12 as G12             # noqa: E402

A, asm_line, HEAD, quiet = G8.A, G8.asm_line, G8.HEAD, G8.quiet
done13 = G11.done11
byte_table = G12.byte_table
NAMES = MC.NAMES

# --- the Koala file in memory, and where the VIC-II reads it -------------------------
KOALA = 0x6000                  # the file's load address: the bitmap
KSCREEN = KOALA + MC.SCREEN     # $7f40: the screen bytes in the file
KCOLOUR = KOALA + MC.COLOUR     # $8328: Color RAM in the file
KBACK = KOALA + MC.BACK         # $8710: the background
KEND = KOALA + MC.SIZE - 2      # $8711: the first byte after the file
VSCREEN = 0x4400                # the screen the VIC-II reads: bank 1, $0400 in it
BANK1 = 0b10                    # $DD00 bits 0-1 for $4000-$7fff (inverted)
MEMPTR_KOALA = 0x18             # the screen at $0400 of the bank, the bitmap at $2000
CTRL1_ON, CTRL1_OFF, CTRL2_MC = 0x3B, 0x0B, 0xD8
BORDER = 0

# --- 13.1: the input -------------------------------------------------------------------
W, H, HORIZON = 320, 200, 132
INK = (0, 0, 0)                 # the silhouettes
SKY = [(0, (18, 14, 70)), (40, (60, 40, 120)), (75, (130, 60, 120)), (105, (200, 90, 70)),
       (HORIZON, (245, 175, 90))]
SUN = (206, 112, 30)            # centre x, y and radius, in the input's pixels
STARS = [(22, 8), (56, 20), (100, 5), (140, 27), (170, 12), (250, 9), (286, 30),
         (304, 14), (12, 38), (220, 33), (78, 44), (160, 50)]
BIRDS = [(120, 52), (132, 46), (142, 57)]
CACTI = [(46, 200, 80), (286, 196, 62)]          # x of the trunk, foot, height


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _sky(y):
    for (y0, c0), (y1, c1) in zip(SKY, SKY[1:]):
        if y <= y1:
            return _mix(c0, c1, (y - y0) / (y1 - y0))
    return SKY[-1][1]


def _skyline(x):
    """the top of the mesas at column x, or None"""
    if x < 70:
        return 96 + max(0, x - 55) * 2
    if x < 120:
        return HORIZON - 6 + int(3 * math.sin(x / 5))
    if x < 150:
        return 112 + max(0, 128 - x) * 2
    if x < 175:
        return 112 + (x - 150)
    if x >= 258:
        return 104 + max(0, 272 - x) * 2
    return None


def sunset_rgb():
    """the input picture: 200 x 320 x 3, bytes. Everything is drawn from the
    constants above; nothing is random"""
    img = np.zeros((H, W, 3), float)
    for y in range(HORIZON):
        img[y, :] = _sky(y)
    cx, cy, r = SUN
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - cx, yy - cy)
    t = np.clip(d / r, 0, 1)[..., None]
    disc = (1 - t) * np.array([255, 240, 170]) + t * np.array([250, 190, 90])
    img = np.where((d < r)[..., None] & (yy < HORIZON)[..., None], disc, img)
    for x, y in STARS:
        img[y, x:x + 2] = (220, 220, 230)
    for y in range(HORIZON, H):
        t = (y - HORIZON) / (H - HORIZON)
        base = _mix((70, 40, 40), (170, 110, 60), t)
        for x in range(W):
            crest = math.sin(x / 23 + y / 9) * 0.5 + 0.5
            img[y, x] = _mix(base, (205, 140, 75), 0.35 * crest * t)
    for x in range(W):
        top = _skyline(x)
        if top is not None:
            img[min(top, HORIZON):HORIZON + 1, x] = INK
    for x, foot, height in CACTI:
        top = foot - height
        for x0, y0, x1, y1 in ((x - 4, top, x + 4, foot),
                               (x - 14, top + 30, x - 4, top + 36),
                               (x - 14, top + 14, x - 8, top + 36),
                               (x + 4, top + 44, x + 14, top + 50),
                               (x + 8, top + 24, x + 14, top + 50)):
            img[y0:y1, x0:x1] = INK
    for bx, by in BIRDS:
        for k in range(5):
            img[by + k // 2, bx + k] = INK
            img[by + k // 2, bx - k] = INK
    return img.clip(0, 255).round().astype(np.uint8)


# --- 13.2: the fixes, chosen by hand after reading sunset_report.txt -------------------
# row, column, from, to: in that cell every pixel of the first colour becomes the second
FIXES = [(5, 16, 11, 0), (6, 14, 11, 0), (7, 17, 11, 0), (7, 18, 11, 0)]   # the birds


def fixes_text():
    L = ["# sunset_fixes.txt -- chapter 13: the cells of sunset_report.txt with a colour",
         "# too many, fixed by hand. One a line: row, column, from, to.",
         "# mcconv.py sunset.png sunset_fixed.koa --dither --fixes sunset_fixes.txt"]
    for r, c, a, b in FIXES:
        L.append(f"{r:2d} {c:2d} {a:2d} {b:2d}    # {NAMES[a]} to {NAMES[b]}")
    return "\n".join(L) + "\n"


def koala_of(bitmap, screen, colour, bg):
    return bytes([KOALA & 255, KOALA >> 8]) + bytes(bitmap) + bytes(screen) + bytes(colour) \
        + bytes([bg])


def landscape_koala():
    bm, sc, co, _cells = G12.convert(G12.landscape(), G12.LAND_BG)
    return koala_of(bm, sc, co, G12.LAND_BG)


# --- 13.5 and 13.7: packed files -------------------------------------------------------
PACKED = 0x2000                 # rle.asm: the packed sunset, below $4400
PACKED2 = 0x8800                # disk.asm: the packed landscape, above the Koala file


def packed_file(koala, load):
    return bytes([load & 255, load >> 8]) + R.pack(koala[2:])


# --- 13.6: the fade --------------------------------------------------------------------
# every colour one step darker, down its ramp of chapter 7 (greys 0 11 12 15 1,
# blues 0 6 14 3 1, warm 0 9 2 8 10 7 1, greens 0 11 5 13 1); purple, on none of
# them, goes to blue
FADE = [0, 15, 9, 14, 6, 11, 0, 10, 2, 0, 8, 0, 11, 5, 6, 12]
STEPS = 5                        # after five steps every colour is black
HOLD = 25                        # frames each level stays on the screen
FADE2 = 0xC000                   # the table of screen bytes, built by mkfade


def fade_steps(c):
    n = 0
    while c:
        c, n = FADE[c], n + 1
    return n


def fade_koala(koala, k):
    """the Koala file with every colour k steps darker"""
    def f(c):
        for _i in range(k):
            c = FADE[c]
        return c
    b = bytearray(koala)
    for n in range(1000):
        s = b[2 + MC.SCREEN + n]
        b[2 + MC.SCREEN + n] = f(s >> 4) << 4 | f(s & 15)
        b[2 + MC.COLOUR + n] = f(b[2 + MC.COLOUR + n] & 15)
    b[2 + MC.BACK] = f(b[2 + MC.BACK] & 15)
    return bytes(b)


# --- the sources -----------------------------------------------------------------------
ZP = """
; ---- zero page
src     = $fb                   ; unrle: where it reads, $fb/$fc...
dst     = $fd                   ; ...and where it writes, $fd/$fe
wait    = $02                   ; fade: the frames still to wait...
steps   = $03                   ; ...the steps still to do
hi      = $04                   ; mkfade: the high nybble
"""

KERNAL = """
SETLFS  = $ffba                 ; the KERNAL: file, device, secondary address
SETNAM  = $ffbd                 ; the file's name: A its length, X/Y where it is
LOAD    = $ffd5                 ; A = 0: load; carry set on an error, code in A
"""


def head(name, what, kernal=False):
    """the comment at the top, rewrapped to the book's 82 columns"""
    words = " ".join(w.strip() for w in what)
    L = textwrap.wrap(f"{name}.asm -- chapter 13: {words}", 80,
                      initial_indent="; ", subsequent_indent="; ")
    L += [HEAD.rstrip("\n"),
          f"KOALA   = ${KOALA:04x}                 ; a Koala file: the bitmap...",
          f"KSCREEN = ${KSCREEN:04x}                 ; ...the screen bytes...",
          f"KCOLOUR = ${KCOLOUR:04x}                 ; ...Color RAM...",
          f"KBACK   = ${KBACK:04x}                 ; ...and the background",
          f"VSCREEN = ${VSCREEN:04x}                 ; the screen the VIC-II reads, in bank 1",
          ZP.strip("\n")]
    if kernal:
        L += [KERNAL.strip("\n")]
    return L


SHOW = f"""
; ---- show: the Koala file at $6000 on the screen, cleanly. The screen goes
; ---- off first: the VIC-II reads DEN once a frame, so the frame being drawn
; ---- ends as it began and the next ones are border only. Then the colours,
; ---- the bank and the mode; DEN goes on last, and the picture appears whole
show    lda #${CTRL1_OFF:02x}                ; DEN off
        sta CTRL1
copy    ldx #0                  ; 1,000 screen bytes and 1,000 of Color RAM
cploop  lda KSCREEN,x
        sta VSCREEN,x
        lda KSCREEN+$100,x
        sta VSCREEN+$100,x
        lda KSCREEN+$200,x
        sta VSCREEN+$200,x
        lda KSCREEN+$2e8,x
        sta VSCREEN+$2e8,x
        lda KCOLOUR,x
        sta COLRAM,x
        lda KCOLOUR+$100,x
        sta COLRAM+$100,x
        lda KCOLOUR+$200,x
        sta COLRAM+$200,x
        lda KCOLOUR+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne cploop
copy_end lda KBACK              ; the background
        sta BACKGROUND
        lda CIA2PRA
        and #%11111100
        ora #%{BANK1:08b}              ; bank 1: $4000-$7fff
        sta CIA2PRA
        lda #${MEMPTR_KOALA:02x}                ; the screen at $4400, the bitmap at $6000
        sta MEMPTR
        lda #${CTRL2_MC:02x}                ; MCM on
        sta CTRL2
        lda #${CTRL1_ON:02x}                ; BMM and DEN on
        sta CTRL1
shown   rts
"""

UNRLE = """
; ---- unrle: the packed stream at (src) unpacked to (dst). A control byte c:
; ---- $00-$7f, the next c+1 bytes as they are; $80-$fe, the next byte c-$7e
; ---- times; $ff, the end. Y stays 0; src and dst move one byte at a time
unrle   ldy #0
urnext  lda (src),y             ; the control byte
        inc src
        bne urc1
        inc src+1
urc1    cmp #$ff
        beq urdone
        cmp #$80
        bcs urrun
        tax                     ; $00-$7f: c+1 bytes to copy
        inx
urcopy  lda (src),y
        sta (dst),y
        inc src
        bne urc2
        inc src+1
urc2    inc dst
        bne urc3
        inc dst+1
urc3    dex
        bne urcopy
        beq urnext
urrun   sbc #$7e                ; carry set: c-$7e, 2-128 times...
        tax
        lda (src),y             ; ...this byte
        inc src
        bne urrep
        inc src+1
urrep   sta (dst),y
        inc dst
        bne urc4
        inc dst+1
urc4    dex
        bne urrep
        beq urnext
urdone  rts
"""

MKFADE = f"""
; ---- mkfade: fade2, 256 bytes at ${FADE2:04x}: for every screen byte, both its
; ---- colours one step darker
mkfade  ldx #0
mkloop  txa
        lsr
        lsr
        lsr
        lsr
        tay
        lda fade,y              ; the high nybble's colour, darker...
        asl
        asl
        asl
        asl
        sta hi
        txa
        and #$0f
        tay
        lda fade,y              ; ...and the low one's
        ora hi
        sta fade2,x
        inx
        bne mkloop
        rts
"""

FSTEP = """
; ---- fstep: every colour of the picture one step darker. The screen in four
; ---- parts of 250 bytes, each once: an in-place step must not see a byte twice
fstep   ldx #250
fsloop  ldy VSCREEN-1,x
        lda fade2,y
        sta VSCREEN-1,x
        ldy VSCREEN+249,x
        lda fade2,y
        sta VSCREEN+249,x
        ldy VSCREEN+499,x
        lda fade2,y
        sta VSCREEN+499,x
        ldy VSCREEN+749,x
        lda fade2,y
        sta VSCREEN+749,x
        lda COLRAM-1,x          ; Color RAM has four bits: the rest is noise
        and #$0f
        tay
        lda fade,y
        sta COLRAM-1,x
        lda COLRAM+249,x
        and #$0f
        tay
        lda fade,y
        sta COLRAM+249,x
        lda COLRAM+499,x
        and #$0f
        tay
        lda fade,y
        sta COLRAM+499,x
        lda COLRAM+749,x
        and #$0f
        tay
        lda fade,y
        sta COLRAM+749,x
        dex
        bne fsloop
        lda BACKGROUND          ; and the background
        and #$0f
        tay
        lda fade,y
        sta BACKGROUND
        rts
"""

FRAME = """
; ---- frame: waits for line 251, the lower border, and for its end
frame   lda #251
frw1    cmp RASTER
        bne frw1
frw2    cmp RASTER
        beq frw2
        rts
"""


def picture(name, koa, what):
    L = head(name, what)
    L += quiet()
    L += A(("", f"lda #{BORDER}"), ("", "sta BORDER"), ("", "jsr show"))
    L += done13()
    L += ["", SHOW.strip("\n"), "",
          "; ---- the Koala file, without its two bytes of load address: they say $6000",
          "        * = KOALA", f'        !binary "{koa}",,2']
    return "\n".join(L) + "\n"


def flat_asm():
    return picture("flat", "sunset_flat.koa",
                   ["the picture of tools/mcconv.py, each wide pixel the nearest of the",
                    "sixteen colours: a Koala file, taken in at $6000 and shown cleanly:",
                    "the screen off, the screen bytes copied to $4400 and Color RAM from",
                    "the file, the background set, bank 1 chosen, the multicolour",
                    "bitmap on, and the screen on again."])


def sunset_asm():
    return picture("sunset", "sunset.koa",
                   ["flat.asm with the picture of tools/mcconv.py --dither: the colours",
                    "between two of the sixteen drawn as patterns of both."])


def fixed_asm():
    return picture("fixed", "sunset_fixed.koa",
                   ["sunset.asm with the picture fixed by hand, sunset_fixes.txt, and",
                    "converted again: no cell has a colour too many."])


def set_ptr(name, value):
    return A(("", f"lda #<${value:04x}"), ("", f"sta {name}"),
             ("", f"lda #>${value:04x}"), ("", f"sta {name}+1"))


def rle_asm():
    L = head("rle", ["the fixed picture packed by tools/rle.py, 10,001 bytes in",
                     f"{len(R.pack(fixed_koala()[2:])):,}, taken in at ${PACKED:04x}; unrle",
                     "unpacks it to $6000, with the screen off, and show puts it on the",
                     "screen. The monitor stops at unpack and unpack_end."])
    L += quiet()
    L += A(("", f"lda #{BORDER}"), ("", "sta BORDER"),
           ("", f"lda #${CTRL1_OFF:02x}", "the screen off: no bad lines while unpacking"),
           ("", "sta CTRL1"))
    L += set_ptr("src", PACKED)
    L += set_ptr("dst", KOALA)
    L += A(("unpack", "jsr unrle"), ("unpack_end", "jsr show"))
    L += done13()
    L += ["", UNRLE.strip("\n"), "", SHOW.strip("\n"), "",
          "; ---- the packed picture, without its load address",
          f"        * = ${PACKED:04x}", 'packed  !binary "sunset_fixed.rle",,2']
    return "\n".join(L) + "\n"


def fade_asm():
    L = head("fade", ["the fixed picture faded to black: every colour one step darker",
                      "down its ramp of chapter 7, five times, each level on the",
                      f"screen for {HOLD} frames. The monitor stops at step and stepped."])
    L += [f"fade2   = ${FADE2:04x}                 ; 256 bytes: both nybbles of a screen byte, darker"]
    L += quiet()
    L += A(("", f"lda #{BORDER}"), ("", "sta BORDER"), ("", "jsr mkfade"), ("", "jsr show"),
           ("", f"lda #{STEPS}", f"{STEPS} steps"), ("", "sta steps"),
           ("level", f"lda #{HOLD}", f"each level {HOLD} frames"), ("", "sta wait"),
           ("hold", "jsr frame"), ("", "dec wait"), ("", "bne hold"),
           ("step", "jsr fstep"),
           ("stepped", "dec steps"), ("", "bne level"))
    L += done13()
    L += ["", MKFADE.strip("\n"), "", FSTEP.strip("\n"), "", FRAME.strip("\n"), "",
          "; ---- each colour one step darker: 0-15"]
    L += byte_table("fade", FADE, per=16, decimal=True)
    L += ["", SHOW.strip("\n"), "", "        * = KOALA", '        !binary "sunset_fixed.koa",,2']
    return "\n".join(L) + "\n"


DISK = [("SUNSET", "sunset_fixed.koa"), ("LANDSCAPE", "landscape.rle")]


def load_call(label, name):
    return A(("", f"lda #{len(name)}", f'"{name}"'), ("", f"ldx #<n{name.lower()}"),
             ("", f"ldy #>n{name.lower()}"), ("", "jsr SETNAM"),
             ("", "lda #1", "file 1..."), ("", "ldx #8", "...drive 8..."),
             ("", "ldy #1", "...to the address in the file"), ("", "jsr SETLFS"),
             (label, "lda #0", "load, not verify"), ("", "jsr LOAD"),
             (label + "_end", "bcs fail"))


def names():
    return [asm_line(f"n{n.lower()}", f'!text "{n}"') for n, _f in DISK]


def disk_asm():
    L = head("disk", ["two pictures from the disk pictures.d64 with the KERNAL's LOAD.",
                      "SUNSET, a Koala file, loads with the screen off and is shown;",
                      "LANDSCAPE, packed, loads at $8800 while the sunset is on the",
                      "screen, and is unpacked to $6000 with the screen off. The",
                      "monitor stops at load1, load2, unpack and their ends."], kernal=True)
    L += quiet()
    L += A(("", f"lda #{BORDER}"), ("", "sta BORDER"),
           ("", f"lda #${CTRL1_OFF:02x}", "the screen off for the first file"), ("", "sta CTRL1"))
    L += load_call("load1", DISK[0][0])
    L += A(("", "jsr show"))
    L += load_call("load2", DISK[1][0])
    L += A(("", f"lda #${CTRL1_OFF:02x}", "the screen off to unpack"), ("", "sta CTRL1"))
    L += set_ptr("src", PACKED2)
    L += set_ptr("dst", KOALA)
    L += A(("unpack", "jsr unrle"), ("unpack_end", "jsr show"))
    L += done13()
    L += A(("fail", "sta $02", "an error: its code in $02"), ("", "jmp hang"))
    L += names()
    L += ["", UNRLE.strip("\n"), "", SHOW.strip("\n")]
    return "\n".join(L) + "\n"


def broken_asm():
    L = head("broken", ["Where it breaks. The first half of disk.asm in the wrong order:",
                        "bank 1 and the multicolour bitmap on first, then LOAD, then the",
                        "colours. For the 26 seconds of the load the screen shows the",
                        "bitmap as it arrives, in the colours of whatever is at $4400 and",
                        "in Color RAM. The monitor saves the memory before the load."],
                kernal=True)
    L += quiet()
    L += A(("", f"lda #{BORDER}"), ("", "sta BORDER"),
           ("", "lda CIA2PRA", "bank 1 and the mode on: too early"),
           ("", "and #%11111100"), ("", f"ora #%{BANK1:08b}"), ("", "sta CIA2PRA"),
           ("", f"lda #${MEMPTR_KOALA:02x}"), ("", "sta MEMPTR"),
           ("", f"lda #${CTRL2_MC:02x}"), ("", "sta CTRL2"),
           ("", f"lda #${CTRL1_ON:02x}"), ("", "sta CTRL1"))
    L += done13(hang=False)
    L += load_call("load1", DISK[0][0])
    L += A(("", "jsr show", "the colours, at last"), ("hang", "jmp hang"),
           ("fail", "sta $02"), ("", "jmp hang"))
    L += [asm_line("nsunset", '!text "SUNSET"'), "", SHOW.strip("\n")]
    return "\n".join(L) + "\n"


PROGRAMS = ["flat", "sunset", "fixed", "rle", "fade", "disk", "broken"]


# --- the data --------------------------------------------------------------------------
def convert_sunset(fixes=(), dithered=True):
    return MC.convert(Image.fromarray(sunset_rgb()), None, fixes, dithered=dithered)


_CACHE = {}


def sunset_koala():
    if "sunset" not in _CACHE:
        _CACHE["sunset"] = convert_sunset()
    return _CACHE["sunset"]["koala"]


def flat_koala():
    if "flat" not in _CACHE:
        _CACHE["flat"] = convert_sunset(dithered=False)
    return _CACHE["flat"]["koala"]


def fixed_koala():
    if "fixed" not in _CACHE:
        _CACHE["fixed"] = convert_sunset(FIXES)
    return _CACHE["fixed"]["koala"]


def data():
    flat = convert_sunset(dithered=False)
    a = convert_sunset()
    b = convert_sunset(FIXES)
    _CACHE.update(sunset=a, fixed=b, flat=flat)
    land = landscape_koala()
    return {"sunset_flat.koa": flat["koala"], "sunset_flat_report.txt": MC.report(flat).encode(),
            "sunset.koa": a["koala"], "sunset_report.txt": MC.report(a).encode(),
            "sunset_fixes.txt": fixes_text().encode(),
            "sunset_fixed.koa": b["koala"], "sunset_fixed_report.txt": MC.report(b).encode(),
            "landscape.koa": land,
            "sunset_fixed.rle": packed_file(b["koala"], PACKED),
            "landscape.rle": packed_file(land, PACKED2)}


def sources():
    return {name + ".asm": globals()[name + "_asm"]() for name in PROGRAMS}


def make_disk():
    """pictures.d64 with c1541, which comes with VICE (chapter 3)"""
    c1541 = shutil.which("c1541")
    if not c1541:
        print("c1541 not found: pictures.d64 not made")
        return
    d64 = os.path.join(HERE, "pictures.d64")
    if os.path.exists(d64):
        os.remove(d64)
    cmd = [c1541, "-format", "pictures,13", "d64", d64]
    for name, f in DISK:
        cmd += ["-write", os.path.join(HERE, f), name.lower()]
    subprocess.run(cmd, check=True, capture_output=True)


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    Image.fromarray(sunset_rgb()).save(os.path.join(HERE, "sunset.png"))
    for name, b in data().items():
        open(os.path.join(HERE, name), "wb").write(b)
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)
    make_disk()


if __name__ == "__main__":
    main()
