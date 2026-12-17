#!/usr/bin/env python3
"""gen36.py -- the sources of chapter 36, "Dangerous tricks: VSP, line crunch,
and sprite stretching".

    python3 gen36.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The letters are chapter 30's
(font.txt), as in chapter 33. Each program does one trick:

    vsp.asm         the DMA delay: in line 55 the bad line comes in cycle
                    15 + d instead of 14, and the whole screen below moves d
                    columns to the right; d and XSCROLL change every frame,
                    a pixel a frame, and no byte of the screen is copied.
                    A kernel after chapter 22's stable raster, and a slide
                    of CMP #$C9 that the main program aims at the cycle
    crunch.asm      line crunch: lines 55 to 54 + k each start a bad line and
                    end it before cycle 12; each takes a row away from the
                    screen, k from 0 to 24
    stretch.asm     sprite stretching: eight sprites in a gap that chapter
                    33's FLD opens under row 4; each line writes $D017 twice,
                    and each row of each sprite stays on the screen as many
                    lines as a table says
    vspsafe.asm     the DMA delay of vsp.asm in every frame, from a program
                    that keeps the rule of Linus Akesson's "Safe VSP": in
                    every page it needs, the 32 bytes whose address ends in
                    7 or F hold the same value. NOPs in its code, a blank
                    character in five columns of the screen
    vspbug.asm      the same program without the rule (Where it breaks)

vspsafe.asm and vspbug.asm are run by cap36.py with VICE's emulation of the
VSP crash on (-VICIIvspbug) and a fixed seed; the others with it off, as
VICE starts.

Every program counts its frames in `frames` ($02).
"""
import math
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch22", "ch23", "ch24", "ch30", "ch33"):
    sys.path.insert(0, os.path.join(ROOT, d))
import gen22 as G22             # noqa: E402
import gen24 as G24             # noqa: E402
import gen30 as G30             # noqa: E402
import gen33 as G33             # noqa: E402

L = G30.L
WIDTH = G30.WIDTH
byte_rows = G30.byte_rows
ORDER = G30.ORDER

# --------------------------------------------------------------------------- the memory

SCREEN = 0x0400
CHARSET = 0x3800
CODE = 0x4000
SPRITES = 0x3000                # stretch.asm: the eight sprites, 64 bytes each ($C0-$C7)
IDLE = 0x3FFF                   # what the chip shows where it shows no row: 0, nothing
MEMPTR = (SCREEN // 0x400) << 4 | (CHARSET // 0x800) << 1
assert MEMPTR == 0x1E

CTRL_OFF = 0x0B                 # the screen off while it is filled
ROWS_ON = 0x18                  # 25 rows, the screen on: YSCROLL is added to it
CTRL2 = 0x08                    # 40 columns, XSCROLL 0, no multicolour
BORDER_COLOUR, PAPER = 14, 6    # light blue round blue, as in chapter 33
FRAME_LINE = 251

VSP_LINE = 55                   # the line whose bad line comes late: 55 and 7 = 7
assert VSP_LINE & 7 == 7
WAIT_YSCROLL = 0                # lines 49-54 wait with YSCROLL 0: no line of them matches
VSP_YSCROLL = 7                 # ...and the store of 7 starts the bad line in line 55
FF_CODE = 0xFF                  # the code the chip reads in a late bad line's first three
FIRST_CYCLE = 14                # a store printed in cycle 14 + d moves the screen d columns

ZP = dict(frames=0x02, flag=0x03, za=0x04, zx=0x05, zy=0x06, kk=0x08,
          tmp=0x0A, pos=0x0C, spr=0x10, mask=0x11, cnt=0x12)
ZP_NOTES = dict(frames="one more each frame", flag="1: the frame's interrupt has run",
                za="the handlers keep A here...", zx="...X here...", zy="...and Y here",
                kk="crunch.asm: the rows to take away this frame",
                tmp="scratch", pos="vsp.asm: the pixels moved, 0-319 (two bytes)",
                spr="stretch.asm: the sprite", mask="...its bit clear",
                cnt="...rows to go")
# vspsafe.asm and vspbug.asm keep every variable off the bytes that end in 7
# or F
assert all(a & 7 != 7 for a in ZP.values()) and (ZP["pos"] + 1) & 7 != 7


def memptr():
    return MEMPTR


# --------------------------------------------------------------------------- the letters

BLANK = 0xEA                    # vspsafe.asm: a blank character with the code of NOP


def text_charset(extra=None):
    return G33.text_charset(extra)


def ff_glyph():
    """the character $FF: a checkerboard, so that the three pointers the chip
    reads as $FF show on the screen; its last line, $3FFF, blank: the idle
    state shows that byte"""
    return [0xAA if y % 2 == 0 else 0x55 for y in range(7)] + [0]


def charset_bytes(name):
    extra = {FF_CODE: ff_glyph()}
    if name in ("vspsafe", "vspbug"):
        extra[BLANK] = [0] * 8
    cs = text_charset(extra)
    if name == "vspsafe":           # the comma's tail: every last line blank
        for code in range(256):
            cs[8 * code + 7] = 0
    assert cs[IDLE - CHARSET] == 0
    return {CHARSET: bytes(cs)}


def codes(text):
    return [ORDER.index(c) for c in text]


def put(scr, col, r, c0, text, colour):
    for i, ch in enumerate(text):
        scr[40 * r + c0 + i] = ORDER.index(ch)
        col[40 * r + c0 + i] = colour


# --------------------------------------------------------------------------- vsp.asm

SLIDE_N = 39                    # CMP #$C9 bytes: entry at slide + 39 - d takes d + 3 cycles
VSP_STEP = 1                    # pixels a frame
VSP_COLOURS = [1, 7, 3, 13, 15, 10]


def vsp_split(pos):
    """the pixels moved -> (d, XSCROLL)"""
    return pos >> 3, pos & 7


def vsp_rows():
    """the 25 rows of vsp.asm's screen, 40 characters each: the row's number
    at both ends, so that the row a piece comes from shows"""
    words = ["THE SCREEN MOVES,", "THE BYTES STAY", "A LATE BAD LINE",
             "CYCLE 15 PLUS D", "NO COPY AT ALL", "D COLUMNS RIGHT"]
    out = []
    for r in range(25):
        w = words[r % len(words)]
        s = f"{r:02d} {w}"
        s = s + " " * (40 - len(s) - 3) + f" {r:02d}"
        assert len(s) == 40, s
        out.append(s)
    return out


def vsp_screen():
    scr, col = bytearray(1000), bytearray(1000)
    for r, s in enumerate(vsp_rows()):
        put(scr, col, r, 0, s, VSP_COLOURS[r % len(VSP_COLOURS)])
    return bytes(scr), bytes(col)


# --------------------------------------------------------------------------- crunch.asm

CRUNCH_LINE = VSP_LINE          # the first line that can be crunched: 55
CRUNCH_CYCLE = 8                # each line's store: seen from cycle 9, before BA (12)
CRUNCH_MAX = 24


def crunch_k(count):
    """the rows taken away in the frame after `count`: one more every four
    frames, 0 to 24 and back to 0"""
    return (count >> 2) % (CRUNCH_MAX + 1)


def crunch_rows():
    out = []
    for r in range(25):
        s = f"ROW {r:02d}: " + ("TAKEN AWAY BY " if r % 2 == 0 else "A LINE EACH, ")
        s = s.rstrip() + " " + "LINE CRUNCH"[: 40 - len(s.rstrip()) - 1]
        out.append(s[:40])
    return out


TAIL_TEXT = "24 MORE BYTES"         # $07E8-$07F7: shown when VC passes 1000


def crunch_screen():
    scr, col = bytearray(1000), bytearray(1000)
    cols = [1, 7, 3, 13, 15, 10, 14, 5]
    for r, s in enumerate(crunch_rows()):
        put(scr, col, r, 0, s, cols[r % len(cols)])
    return bytes(scr), bytes(col)


def tail_bytes():
    """the 24 bytes after the screen, $07E8-$07FF: 16 free ones, a text, and
    the eight sprite pointers, 0"""
    t = codes(TAIL_TEXT)
    out = [0] * 24
    out[:len(t)] = t
    return out


# --------------------------------------------------------------------------- stretch.asm

ST_TOP = 51                     # YSCROLL 3: row r starts in line 51 + 8r
ST_ROWS_ABOVE = 5               # rows 0-4 above the gap
ST_GAP = 112                    # FLD: row 5 starts in line 91 + 112 = 203
ST_FIRST = 47                   # the polled loop: lines 47 to ST_LAST
ST_ROW5 = ST_TOP + 8 * ST_ROWS_ABOVE + ST_GAP
ST_LAST = ST_ROW5
SPR_Y = 93                      # $D001...: the sprites' first row is in line 94
SPR_X0 = 88                     # eight sprites side by side, 24 pixels each
SPR_COLOURS = [1, 7, 13, 3, 15, 10, 7, 1]
LOGO = "VIC-II"
H_MIN, H_SPAN = 1, 4            # a row of a sprite stays 1 to 5 lines
WAVE = [H_MIN + round(H_SPAN * (1 + math.sin(2 * math.pi * k / 32)) / 2) for k in range(32)]
assert min(WAVE) == H_MIN and max(WAVE) == H_MIN + H_SPAN
assert SPR_Y + 1 + 21 * max(WAVE) < ST_ROW5


def logo_sprites():
    """eight sprites of 63 bytes: the word, each pixel of the font four wide
    and two high, in sprite rows 2-17; rows 19-20 a bar"""
    f = G30.font()
    px = [[False] * 192 for _ in range(21)]
    for i, ch in enumerate(LOGO):
        for y in range(8):
            for x in range(8):
                if f[ch][y][x]:
                    for dy in range(2):
                        for dx in range(4):
                            px[2 + 2 * y + dy][32 * i + 4 * x + dx] = True
    for y in (19, 20):
        for x in range(4, 188):
            px[y][x] = True
    out = []
    for n in range(8):
        b = bytearray(64)
        for r in range(21):
            for k in range(3):
                b[3 * r + k] = sum(1 << (7 - j) for j in range(8) if px[r][24 * n + 8 * k + j])
        out.append(bytes(b))
    return out


def spr_msb():
    return sum(1 << n for n in range(8) if SPR_X0 + 24 * n > 255)


def heights(n, count):
    """sprite n's 21 rows: how many lines each stays on the screen, in the
    frame after `count`"""
    return [WAVE[(j + 3 * n + count) & 31] for j in range(21)]


def stretch_bits(count):
    """{line: the second $D017 of the line}: bit n clear in the last line but
    one of each row of sprite n (Bauer: the next row comes when the flip-flop
    is set, and only a clear Y expansion bit leaves it set); every other bit
    set. Lines SPR_Y to ST_LAST"""
    out = {ln: 0xFF for ln in range(ST_FIRST, ST_LAST + 1)}
    for n in range(8):
        pos = SPR_Y - 1
        for h in heights(n, count):
            pos += h
            out[pos] &= ~(1 << n) & 0xFF
    return out


def st_plan():
    starts = [ST_TOP + 8 * r for r in range(ST_ROWS_ABOVE)] + [ST_ROW5]
    return G33.plan(starts, first=ST_FIRST, last=ST_LAST)


ST_TEXT = {0: "SPRITE STRETCHING: D017 TWICE A LINE,", 1: "CLEARED, THEN SET",
           2: "AGAIN IF THE ROW MUST STAY.", 3: "EACH ROW OF EACH SPRITE STAYS",
           4: "ONE TO FIVE LINES."}
ST_BELOW = ["THE GAP IS CHAPTER 33'S FLD:", "112 LINES WITHOUT A BAD LINE,",
            "SO THAT EVERY LINE HAS TIME", "FOR ITS TWO STORES.", "", "CHAPTER 36"]


def stretch_screen():
    scr, col = bytearray(1000), bytearray(1000)
    for r, t in ST_TEXT.items():
        put(scr, col, r, (40 - len(t)) // 2, t, 1)
    for i, t in enumerate(ST_BELOW):
        if t:
            put(scr, col, ST_ROWS_ABOVE + i, (40 - len(t)) // 2, t, 7 if i < 4 else 15)
    return bytes(scr), bytes(col)


# --------------------------------------------------------------------------- vspsafe / vspbug

BUG_IRQ = VSP_LINE - 1          # the interrupt: line 54, no stable raster
BUG_DELAY = 12                  # DEX/BNE turns: the store lands well inside line 55
FRAGILE = 7                     # an address is fragile when its three low bits are 1
TEST_PLAIN, TEST_SAFE = 0x8000, 0x9000      # 16 pages each, filled by the program
TEST_PAGES = 16


def fragile(a):
    return a & 7 == FRAGILE


def safe_columns():
    return [c for c in range(40) if fragile(SCREEN + c)]


assert safe_columns() == [7, 15, 23, 31, 39]


BUG_ROWS = {0: ["VSP", "CRASH:", "WHAT", "VICE", "DOES."],
            2: ["EVERY", "PAGE", "HAS 32", "BYTES", "AT XX7"],
            4: ["AND XXF", "THAT", "CAN", "TAKE", "EACH"],
            6: ["OTHER'S", "BITS."],
            8: ["A PAGE", "WHOSE", "32 ARE", "ALL THE", "SAME"],
            10: ["HAS", "NOTHING", "TO LOSE"],
            12: ["THIS", "SCREEN", "KEEPS", "FIVE", "BLANK"],
            14: ["COLUMNS", "FOR", "THEM."],
            22: ["FRAME"]}


def bug_screen(name):
    """the same words in both: five to a row, in the seven columns between
    two fragile ones. vspbug.asm puts letters in the fragile columns too"""
    scr, col = bytearray([0] * 1000), bytearray([1] * 1000)
    for r, words in BUG_ROWS.items():
        for c, word in enumerate(words):
            assert len(word) <= 7, word
            put(scr, col, r, 8 * c, word, [1, 7, 3, 13, 15][r // 2 % 5])
    for r in range(25):
        for c in safe_columns():
            if name == "vspsafe":
                scr[40 * r + c] = BLANK
            else:
                scr[40 * r + c] = ORDER.index(".")
    return bytes(scr), bytes(col)


COUNTER_CELL = 40 * 22 + 8      # vspbug/vspsafe: the frame count, three digits
DIGIT0 = ORDER.index("0")


# --------------------------------------------------------------------------- the programs

STD = {"lines": 312, "cycles": 63, "chip": "6569"}

PROGRAMS = {
    "vsp": "the DMA delay: the bad line of line 55 in cycle 15 + d, the screen "
           "moved d columns and XSCROLL pixels, a pixel a frame, 0 to 319",
    "crunch": "line crunch: lines 55 to 54 + k each end their bad line before it "
              "starts, and take a row away; k from 0 to 24, one more every four frames",
    "stretch": "sprite stretching: eight sprites in a gap of 112 lines opened by "
               "FLD; $D017 written twice a line, each row of each sprite 1 to 5 lines",
    "vspsafe": "vsp.asm's late bad line every frame, from a program whose pages "
               "keep their fragile bytes equal: run with VICE's VSP crash on",
    "vspbug": "vspsafe.asm without the rule: no NOPs in its code, letters in the "
              "fragile columns (Where it breaks)",
}
STABLE = {"vsp": 44, "crunch": 44}
POLLED = ("stretch",)
BUG = ("vspsafe", "vspbug")


def head(name):
    out = textwrap.wrap(f"{name}.asm -- chapter 36: {PROGRAMS[name]}", 78,
                        initial_indent="; ", subsequent_indent="; ")
    out += [f"; Counted for the {STD['chip']}: {STD['cycles']} cycles a line, "
            f"{STD['lines']} lines a frame.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    if name in STABLE:
        out += ['!source "stable.inc"' + " " * 14 + "; chapter 22's routine: symbols and macros"]
    out += [L("BORDER_COLOUR", f"= {BORDER_COLOUR}"), L("PAPER", f"= {PAPER}")]
    for k in ZP:
        out.append(L(k, f"= ${ZP[k]:02x}", ZP_NOTES[k]))
    return out


def arm(label, line, comment=""):
    return G30.arm(label, line, comment)


def count():
    return G30.count()


def first_irq(name):
    if name in POLLED:
        return "fldirq", ST_FIRST - 2
    if name in STABLE:
        return "kirq", STABLE[name]
    if name in BUG:
        return "virq", BUG_IRQ
    return "birq", FRAME_LINE


def screen_of(name):
    if name == "vsp":
        return vsp_screen()
    if name == "crunch":
        return crunch_screen()
    if name == "stretch":
        return stretch_screen()
    return bug_screen(name)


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
           L("", f"lda #${MEMPTR:02x}", f"the screen at $0400, the letters at ${CHARSET:04x}"),
           L("", "sta MEMPTR"),
           L("", f"lda #${CTRL2:02x}", "40 columns, XSCROLL 0"),
           L("", "sta CTRL2"),
           L("", "lda #0"), L("", "sta frames"), L("", "sta flag")]
    if name == "crunch":
        out += [L("", "ldx #23", "the 24 bytes after the screen: a text..."),
                L("-", "lda tail,x"), L("", "sta SCREEN+1000,x"),
                L("", "lda #1", "...in white"), L("", "sta COLRAM+1000,x"),
                L("", "dex"), L("", "bpl -")]
    if name == "vsp":
        out += [L("", "sta pos", "nothing moved yet"), L("", "sta pos+1"),
                L("", f"lda #${CTRL2:02x}"), L("", "sta xsv"),
                L("", f"lda #<slide+{SLIDE_N}", "d = 0"),
                L("", "sta aim+1")]
    if name == "crunch":
        out += [L("", "lda #0", "no row taken away in the first frame"),
                L("", "sta kk")]
    if name == "stretch":
        out += stretch_setup()
    if name in BUG:
        out += bug_setup(name)
    if name in STABLE:
        out += [L("", "jsr stable_init", "timer A in step with the lines (screen off)")]
    on = ROWS_ON | (VSP_YSCROLL if name in ("vsp", "crunch") or name in BUG else 3)
    out += [L("", f"lda #${on:02x}", f"the screen on: 25 rows, YSCROLL {on & 7}"),
            L("", "sta CTRL1")]
    lab, line = first_irq(name)
    out += arm(lab, line, "the first interrupt")
    out += [L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens")]
    return out


def stretch_setup():
    out = [L("", "ldx #7", "the eight sprites: pointers, colours, places"),
           L("-", "txa"), L("", "clc"), L("", f"adc #${SPRITES // 64:02x}"),
           L("", "sta SCREEN+$3f8,x"),
           L("", "lda spcol,x"), L("", "sta SP0COL,x"),
           L("", "dex"), L("", "bpl -"),
           L("", "ldx #14"),
           L("-", "lda spxy,x"), L("", "sta SP0X,x"),
           L("", "lda spxy+1,x"), L("", "sta SP0Y,x"),
           L("", "dex"), L("", "dex"), L("", "bpl -"),
           L("", f"lda #${spr_msb():02x}", "the ninth bits of X"), L("", "sta MSIGX"),
           L("", "lda #$ff", "all eight on, and tall"), L("", "sta SPENA"),
           L("", "sta SPEXPY"),
           L("", "jsr prep", "the table of the first frame")]
    return out


# --------------------------------------------------------------------------- vsp.asm's kernel

ANCHOR_LINE, ANCHOR_CYCLE = VSP_LINE - 1, 50


def vsp_pad():
    """cycles between the anchor's store and the JMP into the slide: the
    store of YSCROLL 7 lands in cycle 14 + d of line 55"""
    jmp, slide_extra, sty = 3, 3, 4
    want = (VSP_LINE * 63 + FIRST_CYCLE - 1) - (ANCHOR_LINE * 63 + ANCHOR_CYCLE - 1)
    return want - jmp - slide_extra - sty


def vsp_kernel():
    G24.STD["pal"] = {"lines": STD["lines"], "cycles": STD["cycles"]}
    t0 = STABLE["vsp"] * STD["cycles"] + G22.fixed_at(G22.SLIDE)
    k = G30.Kernel("pal", t0, bad_lines=True)
    k.m.vic[0x11] = ROWS_ON | VSP_YSCROLL
    k.emit("lda xsv", "this frame's XSCROLL...")
    k.emit("sta CTRL2", "...for all its lines")
    k.code.append(f"; line {ANCHOR_LINE}: YSCROLL {WAIT_YSCROLL}, so that line "
                  f"{VSP_LINE} is no bad line in cycle 14")
    k.emit(f"lda #${ROWS_ON | WAIT_YSCROLL:02x}", f"YSCROLL {WAIT_YSCROLL}")
    k.at("sta CTRL1", ANCHOR_LINE, ANCHOR_CYCLE, f"cycle {ANCHOR_CYCLE}", what="d011")
    k.m.vic[0x11] = ROWS_ON | WAIT_YSCROLL
    return k


def kirq_vsp():
    k = vsp_kernel()
    pad = vsp_pad()
    out = ["", f"; ---- the kernel's interrupt: line {STABLE['vsp']}",
           "!align 255, 0",
           L("kirq", "+stable za, zx", f"the handler's first instructions: cycle "
             f"{G22.fixed_at(G22.SLIDE) + 1}")]
    out += k.code
    out += [f"; then {pad} cycles, the JMP into the slide (3), d + 3 cycles of it, and",
            f"; the store of YSCROLL {VSP_YSCROLL}: in cycle {FIRST_CYCLE} + d of "
            f"line {VSP_LINE}",
            L("", f"ldx #${ROWS_ON | VSP_YSCROLL:02x}", f"YSCROLL {VSP_YSCROLL}: 2 cycles")]
    out += G24.pad(pad - 2)
    out += [L("aim", f"jmp slide+{SLIDE_N}", "the main program writes the low byte"),
            "", "; the slide: CMP #$C9 (2 cycles) for each two bytes; entered at an odd",
            "; place it ends in CMP #$C5, then NOP: every entry is a cycle more than",
            "; the next one",
            "!align 255, 0",
            L("slide", f"!fill {SLIDE_N}, $c9", f"{SLIDE_N} bytes: CMP #$C9..."),
            L("", "!byte $c5, $ea", "...CMP $EA, or CMP #$C5 and NOP"),
            L("vstore", "stx CTRL1", f"YSCROLL {VSP_YSCROLL}: the bad line starts now"),
            L("vsped", "nop", "the chip has the bus: the processor waits here")]
    out += arm("birq", FRAME_LINE, "the frame's interrupt next")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldx zx"), L("", "lda za"), L("kout", "rti")]
    return out, k


def crunch_kernel():
    G24.STD["pal"] = {"lines": STD["lines"], "cycles": STD["cycles"]}
    t0 = STABLE["crunch"] * STD["cycles"] + G22.fixed_at(G22.SLIDE)
    k = G30.Kernel("pal", t0, bad_lines=True)
    k.m.vic[0x11] = ROWS_ON | VSP_YSCROLL
    k.emit(f"lda #${ROWS_ON | VSP_YSCROLL:02x}", f"YSCROLL {VSP_YSCROLL}, as it is")
    k.at("sta CTRL1", CRUNCH_LINE - 1, CRUNCH_ANCHOR, f"cycle {CRUNCH_ANCHOR}: the clock's anchor",
         what="d011")
    return k


CRUNCH_ANCHOR = 40
LOOP_CYCLES = 63


def crunch_pad():
    """cycles between the anchor and LDX #0, so that the loop's first STA
    lands in cycle 8 of line 55"""
    want = (CRUNCH_LINE * 63 + CRUNCH_CYCLE - 1) - ((CRUNCH_LINE - 1) * 63 + CRUNCH_ANCHOR - 1)
    return want - (2 + 3 + 2 + 4 + 4)


def kirq_crunch():
    k = crunch_kernel()
    pad = crunch_pad()
    body = 3 + 2 + 4 + 4 + 2 + 3       # CPX zp, BEQ, LDA abs,x, STA, INX, JMP
    fill = LOOP_CYCLES - body
    out = ["", f"; ---- the kernel's interrupt: line {STABLE['crunch']}",
           "!align 255, 0",
           L("kirq", "+stable za, zx", f"the handler's first instructions: cycle "
             f"{G22.fixed_at(G22.SLIDE) + 1}")]
    out += k.code
    out += G24.pad(pad, f"{pad} cycles: the first STA in cycle {CRUNCH_CYCLE} of line "
                   f"{CRUNCH_LINE}")
    out += [L("", "ldx #0", "rows taken away so far"),
            "; a turn of 63 cycles, a line: in cycle 8 of line 55 + x the YSCROLL of",
            "; the next line, so that this line's bad line ends before it begins",
            L("cloop", "cpx kk", "all of them?"),
            L("", "beq cdone"),
            L("", "lda ytab,x", "the YSCROLL of line 56 + x..."),
            L("cstore", "sta CTRL1", "...in cycle 8 of line 55 + x"),
            L("", "inx")]
    out += G24.pad(fill, f"{fill} cycles: the turn is a line long")
    out += [L("", "jmp cloop"),
            L("cdone", "")]
    out += arm("birq", FRAME_LINE, "the frame's interrupt next")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldx zx"), L("", "lda za"), L("kout", "rti")]
    return out, k


# --------------------------------------------------------------------------- stretch.asm

def fldirq():
    return ["", f"; ---- the gap and the sprites: from line {ST_FIRST} to line {ST_LAST},",
            "; in each line the $D011 of the table (chapter 33's FLD), then $D017",
            "; cleared and written again: a sprite whose bit is set stays on its row",
            "; in the line after next",
            L("fldirq", "pha"), L("", "txa"), L("", "pha"),
            L("", f"ldx #{ST_FIRST}", "the first line"),
            L("-", "cpx RASTER", "has it come?"),
            L("", "bne -"),
            L("", f"lda table-{ST_FIRST},x", "this line's YSCROLL..."),
            L("", "sta CTRL1", "...now, in whatever cycle"),
            L("", "lda #0", "every flip-flop set..."),
            L("sclear", "sta SPEXPY"),
            L("", f"lda bits-{ST_FIRST},x", "...and the rows that stay"),
            L("sset", "sta SPEXPY"),
            L("", "inx", "the next line"),
            L("", f"cpx #{ST_LAST + 1}"),
            L("", "bne -"),
            L("fldout", "lda #1", "the main program may make the next table"),
            L("", "sta flag"),
            L("", "lda #<birq", "the frame's interrupt next"),
            L("", "sta $fffe"), L("", "lda #>birq"), L("", "sta $ffff"),
            L("", f"lda #{FRAME_LINE}"), L("", "sta RASTER"),
            L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti")]


def prep_code():
    """the table of the next frame's second stores: all bits set, then for
    each sprite a clear bit in the last line but one of each row"""
    n = ST_LAST - ST_FIRST + 1
    return ["", "; prep: the second $D017 of each line, for the next frame. For each",
            "; sprite, the place of each row's last line but one: a sum of heights.",
            "; It runs after the gap, from line 204, and ends before line 45",
            L("prep", "ldx #0"), L("", "lda #$ff"),
            L("-", "sta bits,x", "every row stays..."), L("", "inx"),
            L("", f"cpx #{n}"), L("", "bne -"),
            L("", "lda frames", "the count of the frame to come"),
            L("", "clc"), L("", "adc #1"), L("", "sta tmp"),
            L("", "lda #7", "sprite 7 to 0"), L("", "sta spr"),
            L(".spr", "ldy spr"),
            L("", "lda clear,y", "...but the sprite's own bit"), L("", "sta mask"),
            L("", "tya", "the wave's step: 3n + count"),
            L("", "asl"), L("", "adc spr"), L("", "adc tmp"), L("", "and #31"),
            L("", "tay"),
            L("", f"ldx #{SPR_Y - 1 - ST_FIRST}", f"line {SPR_Y - 1}: plus a height, a row's"),
            L("", "lda #21", "21 rows"), L("", "sta cnt"),
            L(".row", "txa"), L("", "clc"),
            L("", "adc wave,y", "...last line but one"),
            L("", "tax"),
            L("", "lda bits,x"), L("", "and mask", "there the sprite's bit is clear"),
            L("", "sta bits,x"),
            L("", "iny", "the next row's height"),
            L("", "dec cnt"), L("", "bne .row"),
            L("", "dec spr"), L("", "bpl .spr"),
            L("prepped", "rts")]


# --------------------------------------------------------------------------- vspsafe / vspbug

def size(ins):
    """the bytes of an instruction as this chapter writes them"""
    op, _, arg = ins.strip().partition(" ")
    arg = arg.strip()
    if op in ("nop", "rti", "rts", "inx", "dex", "iny", "dey", "pha", "pla", "txa", "tax",
              "tya", "tay", "sei", "cli", "clc", "sec"):
        return 1
    if arg.startswith("#") or op in ("bne", "beq", "bpl", "bmi", "bcc", "bcs"):
        return 2
    if arg.split(",")[0] in ZP:
        return 2
    return 3


def firebreaks(lines, org):
    """(label, instruction, comment) from `org` on: a NOP wherever the next
    instruction would cover a fragile byte, so that every byte at xx7 and xxF
    is $EA, and executed as a NOP"""
    out, pc = [], org
    for lab, ins, com in lines:
        n = size(ins)
        while any(fragile(a) for a in range(pc, pc + n)):
            out.append(L("", "nop", f"${pc:04x}: a firebreak") if fragile(pc) else
                       L("", "nop", f"${pc:04x}"))
            pc += 1
        out.append(L(lab, ins, com))
        pc += n
    return out, pc


def bug_handler(name):
    lines = [("virq", "sta za", "A, X and Y kept in zero page: no stack"),
             ("", "stx zx", ""), ("", "sty zy", ""),
             ("", f"lda #${ROWS_ON | WAIT_YSCROLL:02x}", f"line {BUG_IRQ}: YSCROLL {WAIT_YSCROLL}"),
             ("", "sta CTRL1", ""),
             ("", f"ldy #${ROWS_ON | VSP_YSCROLL:02x}", f"YSCROLL {VSP_YSCROLL}, for line {VSP_LINE}"),
             ("", f"ldx #{BUG_DELAY}", "a wait into line 55"),
             ("bwait", "dex", ""), ("", "bne bwait", ""),
             ("bstore", "sty CTRL1", "the bad line, late in line 55"),
             ("", "inc frames", "one frame more"),
             ("dump0", "nop", "the monitor takes the RAM..."),
             ("dump1", "nop", "...and saves it all"),
             ("", "lda frames", "the count on the screen, in hundreds..."),
             ("", f"ldx #{DIGIT0 - 1}", f"...tens and units: codes {DIGIT0}-{DIGIT0 + 9} are 0-9")]
    lines += [("", "sec", ""),
              ("bhund", "inx", ""), ("", "sbc #100", ""), ("", "bcs bhund", ""),
              ("", "adc #100", ""), ("", f"stx SCREEN+{COUNTER_CELL}", ""),
              ("", f"ldx #{DIGIT0 - 1}", ""), ("", "sec", ""),
              ("btens", "inx", ""), ("", "sbc #10", ""), ("", "bcs btens", ""),
              ("", "adc #10", ""), ("", f"stx SCREEN+{COUNTER_CELL + 1}", ""),
              ("", "clc", ""), ("", f"adc #{ORDER.index('0')}", ""),
              ("", f"sta SCREEN+{COUNTER_CELL + 2}", ""),
              ("", "lda #1", "acknowledged"), ("", "sta IRR", ""),
              ("", "ldy zy", ""), ("", "ldx zx", ""), ("", "lda za", ""),
              ("bout", "rti", ""),
              ("main", "jmp main", "nothing else to do")]
    return lines


def bug_setup(name):
    out = ["; the test pages: $8000-$8FFF hold the low byte of their address,",
           "; $9000-$9FFF the same with $EA at every xx7 and xxF",
           L("", "ldx #0")]
    out += [L("-", "txa")]
    for p in range(TEST_PAGES):
        out += [L("", f"sta ${TEST_PLAIN + 256 * p:04x},x")]
    out += [L("", "and #7"), L("", "cmp #7"), L("", "txa"), L("", "bcc +"),
            L("", "lda #$ea"), L("+", "")]
    for p in range(TEST_PAGES):
        out += [L("", f"sta ${TEST_SAFE + 256 * p:04x},x")]
    out += [L("", "inx"), L("", "bne -")]
    if name == "vspsafe":
        out += [L("", "ldx #$07", "zero page and stack: $EA at every xx7 and xxF"),
                L("", "lda #$ea"),
                L("-", "sta $00,x"), L("", "sta $0100,x"),
                L("", "txa"), L("", "clc"), L("", "adc #8"), L("", "tax"),
                L("", "lda #$ea"), L("", "bcc -"),
                L("", "ldx #$07", "page $FF: the handler's high byte at each"),
                L("", "lda #>virq"),
                L("-", "sta $ff00,x"), L("", "txa"), L("", "clc"), L("", "adc #8"),
                L("", "tax"), L("", "lda #>virq"), L("", "bcc -"),
                L("", "lda #$ea", "the 24 bytes after the screen as well"),
                L("", "sta SCREEN+$3ef"), L("", "sta SCREEN+$3f7"), L("", "sta SCREEN+$3ff"),
                L("", "ldx #$fe", "the stack from $01FE down: three bytes at most,"),
                L("", "txs", "never $01F7")]
    out += [L("", "lda #<virq", "the handler, line 54"), L("", "sta $fffe"),
            L("", "lda #>virq"), L("", "sta $ffff")]
    return out


# --------------------------------------------------------------------------- the frame's interrupt

def birq(name):
    nxt, line = first_irq(name)
    out = ["", f"; ---- the frame's interrupt, line {FRAME_LINE}",
           L("birq", "pha")]
    if name in ("vsp", "crunch"):
        out += [L("", f"lda #${ROWS_ON | VSP_YSCROLL:02x}",
                  f"YSCROLL {VSP_YSCROLL}: lines 48-54 match no row"),
                L("", "sta CTRL1")]
    if name in POLLED:
        out += [L("", f"lda #${ROWS_ON | 3:02x}", "YSCROLL 3 again, for the next frame's top"),
                L("", "sta CTRL1")]
    out += count()
    if name not in POLLED:
        out += [L("", "lda #1", "the main program may go"), L("", "sta flag")]
    if nxt != "birq":
        out += arm(nxt, line, "the next interrupt")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "pla"), L("", "rti")]
    return out


WORK = {"vsp": "aimv", "crunch": "aimc", "stretch": "prep"}


def main_loop(name):
    out = ["", "; ---- the main program: a frame's work, after line 251",
           L("main", "lda flag", "the frame's interrupt has run?"),
           L("", "beq main"),
           L("", "lda #0"), L("", "sta flag")]
    if name in WORK:
        out += [L("", f"jsr {WORK[name]}")]
    out += [L("", "jmp main")]
    return out


def aim_vsp():
    """the next frame's d and XSCROLL from pos, a pixel more each frame"""
    return ["", "; aimv: a pixel further, 0-319; d = pos / 8 into the slide's entry,",
            "; pos and 7 into XSCROLL",
            L("aimv", "inc pos"), L("", "bne +"), L("", "inc pos+1"),
            L("+", "lda pos+1"), L("", "beq +", "below 256"),
            L("", "lda pos"), L("", "cmp #64", "320 = 256 + 64"), L("", "bcc +"),
            L("", "lda #0", "back to 0"), L("", "sta pos"), L("", "sta pos+1"),
            L("+", "lda pos"), L("", "and #7"), L("", f"ora #${CTRL2:02x}"),
            L("", "sta xsv", "$D016: XSCROLL"),
            L("", "lda pos+1", "d = pos / 8: the high byte's bit..."),
            L("", "lsr"), L("", "lda pos"), L("", "ror", "...into the low byte's top"),
            L("", "lsr"), L("", "lsr"),
            L("", "sta tmp", "d"),
            L("", f"lda #<slide+{SLIDE_N}", "the entry: slide + 39 - d"),
            L("", "sec"), L("", "sbc tmp"),
            L("", "sta aim+1"),
            L("aimed", "rts"),
            L("xsv", f"!byte ${CTRL2:02x}", "$D016 for the next frame")]


def aim_crunch():
    return ["", "; aimc: the rows to take away next frame, one more every four frames",
            L("aimc", "lda frames"), L("", "lsr"), L("", "lsr"),
            L("-", f"cmp #{CRUNCH_MAX + 1}", "0 to 24..."), L("", "bcc +"),
            L("", f"sbc #{CRUNCH_MAX + 1}"), L("", "jmp -"),
            L("+", "sta kk", "...and again"),
            L("aimed", "rts")]


# --------------------------------------------------------------------------- the tables

def tables(name):
    scr, col = screen_of(name)
    out = ["", "; ---- the tables"]
    if name == "crunch":
        out += ["!align 255, 0"]
        out += byte_rows("ytab", [ROWS_ON | ((CRUNCH_LINE + 1 + x) & 7)
                                  for x in range(CRUNCH_MAX)],
                         comment="the YSCROLL of line 56 + x")
        out += byte_rows("tail", tail_bytes(), comment="$07E8-$07FF")
    if name == "stretch":
        p = st_plan()
        out += ["!align 255, 0"]
        out += byte_rows("table", [p[ln] for ln in sorted(p)],
                         comment=f"$D011 for lines {ST_FIRST}-{ST_LAST}")
        out += [L("bits", f"!fill {ST_LAST - ST_FIRST + 1}, $ff",
                  "the second $D017 of each line, the next frame's")]
        out += byte_rows("wave", WAVE + WAVE, comment="a row's height: 1-5 lines, twice")
        out += byte_rows("clear", [~(1 << n) & 0xFF for n in range(8)],
                         comment="sprite n's bit clear")
        out += byte_rows("spcol", SPR_COLOURS, comment="the sprites' colours")
        xy = []
        for n in range(8):
            xy += [(SPR_X0 + 24 * n) & 0xFF, SPR_Y]
        out += byte_rows("spxy", xy, comment="X and Y")
    out += byte_rows("screen", list(scr), 20, "the screen, 1,000 bytes")
    out += byte_rows("colours", list(col), 20, "Color RAM, 1,000 bytes")
    return out


def data(name):
    out = []
    if name == "stretch":
        out += ["", f"* = ${SPRITES:04x}",
                L("", '!binary "stretch_shapes.bin"', "the eight sprites")]
    out += ["", f"* = ${CHARSET:04x}",
            L("", f'!binary "{name}cs.bin"', "the characters")]
    return out


HANDLER = 0x4800                 # vspsafe.asm, vspbug.asm: the code that runs every frame


def source(name):
    out = head(name)
    out += setup(name)
    k = None
    if name in BUG:
        out += [L("", "jmp main", "the handler's page from here")]
        lines = bug_handler(name)
        out += ["", f"; ---- the handler, line {BUG_IRQ}, and the main program: from "
                f"${HANDLER:04x}", f"* = ${HANDLER:04x}"]
        if name == "vspsafe":
            code, _end = firebreaks(lines, HANDLER)
            out += code
            out += [L("", "!align 255, 0, $ea", "the rest of the page: NOPs")]
        else:
            out += [L(a, b, c) for a, b, c in lines]
        out += [L("nmi", "rti", "RESTORE: back at once")]
        out += tables(name)
        out += data(name)
        return "\n".join(out) + "\n", None
    out += main_loop(name)
    if name == "vsp":
        out += aim_vsp()
    if name == "crunch":
        out += aim_crunch()
    if name == "stretch":
        out += prep_code()
        out += fldirq()
    if name == "vsp":
        kc, k = kirq_vsp()
        out += kc
    if name == "crunch":
        kc, k = kirq_crunch()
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
    out = {}
    for n in PROGRAMS:
        out[f"{n}cs.bin"] = charset_bytes(n)[CHARSET]
    out["stretch_shapes.bin"] = b"".join(logo_sprites())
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
