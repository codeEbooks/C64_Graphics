#!/usr/bin/env python3
"""gen21.py -- the sources of chapter 21, "Counting cycles: sixty-three per
line, bad lines, and sprite DMA".

    python3 gen21.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The programs:

    cost.asm      nineteen instructions, each between two readings of CIA 1's
                  timer A, with the screen off; the cycles printed
    meter.asm     the instrument of chapter 3 (instr/), with a report that
                  draws: after 320 blocks of 63 cycles (65 on NTSC), each
                  reading the timer once, one bar for each pair of readings,
                  as long in pixels as the cycles the VIC-II took between them
    spr1-spr8, spr02, spr05, ysc0, ysc7, off, writes, ntsc, ntsc8
                  meter.asm with other sprites on (1 to 8, and two with gaps),
                  another YSCROLL (0, 7), the screen off, a block full of
                  writes (writes.asm), or on NTSC (ntsc, ntsc8)
    crooked.asm   Where it breaks: bands of colour eight lines tall, from a
                  delay of 8 x 63 cycles that does not count the bad lines
    level.asm     the same with the screen off: no bad lines, and the bands
                  come out level
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "ch11"))
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402

A, HEAD, quiet, text, say = G8.A, G8.HEAD, G8.quiet, G8.text, G8.say
asm_line = G8.asm_line

# --- the meter ---------------------------------------------------------------------------
SAMPLES = 320
SPRITE_Y, SPRITE_X = 100, 40
BUF = 0x4000                    # one reading a block
REPORT = 0x4200                 # the report's code: above the bitmap and the readings
CYC = {"pal": 63, "ntsc": 65}
ROW0 = 24                       # the bars: lines 24-183 of the bitmap
PER_COLUMN = 160
LEFT_X, RIGHT_X = 24, 184       # each column's bars start here; one pixel a cycle
RULER_Y = 186
TICKS = range(0, 101, 10)
LONG_TICKS = (0, 50, 100)

# the blocks, as instructions and as the model's pattern of cycles:
# R read, W write, T the read of the timer
PLAIN = {"pal": 26, "ntsc": 27}  # NOPs after LDA, STA, BIT
INCS = 8                        # writes.asm: INC zp after the BRK and its RTI


def plain_pattern(std):
    return "RRRT" + "RRRW" + "RRR" + "RR" * PLAIN[std]


BRK_PATTERN = "RRRT" + "RRRW" + "RRWWWRR" + "RRRRRR" + "RRRWW" * INCS + "RR"
assert len(plain_pattern("pal")) == 63 and len(plain_pattern("ntsc")) == 65
assert len(BRK_PATTERN) == 63

# name: (standard, sprites on, YSCROLL, screen on, block, the pre-delay in cycles, title)
METERS = {
    "meter": ("pal", 0x00, 3, True, "plain", 0, "no sprites, yscroll 3"),
    "spr1": ("pal", 0x01, 3, True, "plain", 0, "sprite 0"),
    "spr2": ("pal", 0x03, 3, True, "plain", 0, "sprites 0-1"),
    "spr3": ("pal", 0x07, 3, True, "plain", 0, "sprites 0-2"),
    "spr4": ("pal", 0x0F, 3, True, "plain", 0, "sprites 0-3"),
    "spr5": ("pal", 0x1F, 3, True, "plain", 0, "sprites 0-4"),
    "spr6": ("pal", 0x3F, 3, True, "plain", 0, "sprites 0-5"),
    "spr7": ("pal", 0x7F, 3, True, "plain", 0, "sprites 0-6"),
    "spr8": ("pal", 0xFF, 3, True, "plain", 0, "sprites 0-7"),
    "spr02": ("pal", 0x05, 3, True, "plain", 0, "sprites 0 and 2"),
    "spr05": ("pal", 0x21, 3, True, "plain", 0, "sprites 0 and 5"),
    "ysc0": ("pal", 0x00, 0, True, "plain", 0, "no sprites, yscroll 0"),
    "ysc7": ("pal", 0x00, 7, True, "plain", 0, "no sprites, yscroll 7"),
    "off": ("pal", 0x00, 3, False, "plain", 0, "the screen off"),
    "writes": ("pal", 0x00, 3, True, "brk", 3, "blocks full of writes"),
    "ntsc": ("ntsc", 0x00, 3, True, "plain", 0, "ntsc, no sprites"),
    "ntsc8": ("ntsc", 0xFF, 3, True, "plain", 0, "ntsc, sprites 0-7"),
}


def ctrl1(yscroll, den):
    """$D011 for the measured frame: text mode, 25 rows"""
    return 0x08 | (0x10 if den else 0) | yscroll


def delay(cycles):
    """straight-line code of exactly `cycles` cycles (0, or 2 and more)"""
    assert cycles == 0 or cycles >= 2
    out = []
    if cycles % 2:
        out += A(("", "bit $02", "3 cycles"))
        cycles -= 3
    if cycles:
        out += A(("", f"!fill {cycles // 2}, $ea", f"{cycles // 2} NOP: {cycles} cycles"))
    return out


def block(i, std, kind):
    """block i of the measurement"""
    out = A(("", "lda TA_LO", f"block {i}: the timer, read on the 4th cycle"),
            ("", f"sta buf+{i}"))
    if kind == "plain":
        out += A(("", "bit $02"), ("", f"!fill {PLAIN[std]}, $ea", f"{PLAIN[std]} NOP"))
    else:
        out += A(("", "brk", "7 cycles, three of them writes..."),
                 ("", "!byte $ea", "...and RTI returns past this byte"))
        out += A(*[("", "inc $fb", "5 cycles, the last two writes")] * INCS)
        out += A(("", "nop"))
    return out


METER_ZP = """
; ---- the report's own zero page, above chapter 11's
bp      = $30                   ; the earlier of two readings, $30/$31
colx    = $32                   ; the column's left end: 24 or 184
klen    = $33                   ; the cycles taken: the bar's length
left    = $34                   ; pairs of readings still to draw, $34/$35
tick    = $36                   ; the ruler: the next tick
"""


def ruler_points():
    """(x, y) of every pixel of the two rulers"""
    pts = []
    for x0 in (LEFT_X, RIGHT_X):
        for t in TICKS:
            for dy in range(4 if t in LONG_TICKS else 2):
                pts.append((x0 + t, RULER_Y + dy))
    return pts


def scale_text():
    """under each ruler: 0, 50 and 100, each at the cell of its tick"""
    row = [" "] * 40
    for x0 in (LEFT_X, RIGHT_X):
        for t in LONG_TICKS:
            col = (x0 + t) // 8
            for k, ch in enumerate(str(t)):
                row[col + k] = ch
    return "".join(row).rstrip()


def meter_asm(name):
    std, mask, ys, den, kind, pre, title = METERS[name]
    cyc = CYC[std]
    what = [f"chapter 21: the meter, {title}",
            f"{SAMPLES} blocks of {cyc} cycles, each reading CIA 1's timer A once; then",
            "one bar for each pair of readings, as long in pixels as the cycles",
            f"the VIC-II took between them. Sprites on: %{mask:08b}, at Y = {SPRITE_Y}.",
            f"$D011 = ${ctrl1(ys, den):02x}: YSCROLL {ys}, the screen {'on' if den else 'off'}."]
    L = [f"; {name}.asm -- {what[0]}"] + [f"; {w}" for w in what[1:]]
    L += [HEAD.rstrip("\n"), f"BITMAP  = ${G11.BITMAP:04x}", G11.ZP.strip("\n"),
          METER_ZP.strip("\n"),
          "TA_LO   = $dc04            ; CIA 1 timer A, low byte",
          "TA_HI   = $dc05",
          "TA_CTRL = $dc0e",
          f"buf     = ${BUF:04x}            ; one byte for each reading",
          f"CYC     = {cyc}                ; the cycles of one block", ""]
    L += A(("start", "sei", "no interrupts from the processor's side..."),
           ("", "lda #$7f", "...nor from the CIAs"),
           ("", "sta CIA1ICR"),
           ("", "sta $dd0d"))
    if kind == "brk":
        L += A(("", "lda #$35", "the KERNAL out: BRK finds its vector in RAM"),
               ("", "sta $01"),
               ("", "lda #<brkh"),
               ("", "sta $fffe"),
               ("", "lda #>brkh"),
               ("", "sta $ffff"))
    L += A(("", "lda #$ff", "timer A: from $ffff, again and again"),
           ("", "sta TA_LO"),
           ("", "sta TA_HI"),
           ("", "lda #%00010001", "load the latch, start, continuous, count cycles"),
           ("", "sta TA_CTRL"),
           ("", f"lda #%{mask:08b}", "the sprites on during the measurement"),
           ("", "sta SPENA"),
           ("", "ldx #14", "the eight sprites at the same place"),
           ("-", f"lda #{SPRITE_Y}"),
           ("", "sta SP0Y,x"),
           ("", f"lda #{SPRITE_X}"),
           ("", "sta SP0X,x"),
           ("", "dex"),
           ("", "dex"),
           ("", "bpl -"),
           ("", f"lda #${ctrl1(ys, den):02x}", f"YSCROLL {ys}, the screen "
                                               f"{'on' if den else 'off'}"),
           ("", "sta CTRL1"),
           ("-", "bit CTRL1", "wait for the lower half of the frame..."),
           ("", "bpl -"),
           ("-", "bit CTRL1", "...then for line 0"),
           ("", "bmi -"))
    L += delay(pre)
    L += ["", f"; ---- the measurement: {SAMPLES} blocks of {cyc} cycles, no loop"]
    for i in range(SAMPLES):
        L += block(i, std, kind)
    L += A(("", "jmp report"))
    L += ["", f"* = ${REPORT:04x}", "",
          f"; ---- the report: a bar for each of the {SAMPLES - 1} pairs of readings"]
    L += A(("report", "lda #$37", "the KERNAL and the I/O as at power-on"),
           ("", "sta $01"),
           ("", "lda #0", "the sprites off"),
           ("", "sta SPENA"),
           ("", "lda #$01", "every cell: ink 0 black, paper 1 white"),
           ("", "ldx #12", "the border: 12 grey"),
           ("", "jsr bmon"))
    L += G11.btext_at("t_name", 0, 0) + G11.btext_at("t_what", 1, 0)
    L += G11.btext_at("t_left", 2, 3) + G11.btext_at("t_right", 2, 23)
    L += G11.btext_at("t_scale", 24, 0)
    L += A(("", "lda #<buf", "the first reading"),
           ("", "sta bp"),
           ("", "lda #>buf"),
           ("", "sta bp+1"),
           ("", f"lda #<{SAMPLES - 1}", f"{SAMPLES - 1} pairs"),
           ("", "sta left"),
           ("", f"lda #>{SAMPLES - 1}"),
           ("", "sta left+1"),
           ("", f"lda #{ROW0}", f"the first bar on line {ROW0}..."),
           ("", "sta yy"),
           ("", f"lda #{LEFT_X}", "...of the left column"),
           ("", "sta colx"),
           ("bar", "ldy #0"),
           ("", "lda (bp),y", "the earlier reading..."),
           ("", "sec"),
           ("", "iny"),
           ("", "sbc (bp),y", "...minus the later: the cycles between them"),
           ("", "sec"),
           ("", "sbc #CYC", "minus the block's own: the cycles taken"),
           ("", "beq nobar", "none: no bar"),
           ("", "sta klen"),
           ("", "lda colx", "the bar's left end..."),
           ("", "sta xl"),
           ("", "lda #0"),
           ("", "sta xh"),
           ("", "lda colx", "...and its right end, klen - 1 further on"),
           ("", "clc"),
           ("", "adc klen"),
           ("", "sta xbl"),
           ("", "lda #0"),
           ("", "adc #0"),
           ("", "sta xbh"),
           ("", "lda xbl"),
           ("", "bne +"),
           ("", "dec xbh"),
           ("+", "dec xbl"),
           ("", "jsr span", "chapter 11's span: the bar"),
           ("nobar", "inc bp", "the next pair"),
           ("", "bne +"),
           ("", "inc bp+1"),
           ("+", "inc yy", "the next line..."),
           ("", "lda yy"),
           ("", f"cmp #{ROW0 + PER_COLUMN}", f"...after {PER_COLUMN}, the right column"),
           ("", "bne +"),
           ("", f"lda #{ROW0}"),
           ("", "sta yy"),
           ("", f"lda #{RIGHT_X}"),
           ("", "sta colx"),
           ("+", "lda left", "one pair fewer"),
           ("", "bne +"),
           ("", "dec left+1"),
           ("+", "dec left"),
           ("", "lda left"),
           ("", "ora left+1"),
           ("", "bne bar"))
    pts = ruler_points()
    L += A(("", "ldx #0", f"the rulers: {len(pts)} pixels, a tick every 10 cycles"),
           ("ruler", "stx tick"),
           ("", "lda rx_lo,x"),
           ("", "sta xl"),
           ("", "sta xbl"),
           ("", "lda rx_hi,x"),
           ("", "sta xh"),
           ("", "sta xbh"),
           ("", "lda ry,x"),
           ("", "sta yy"),
           ("", "jsr span"),
           ("", "ldx tick"),
           ("", "inx"),
           ("", f"cpx #{len(pts)}"),
           ("", "bne ruler"))
    L += G11.done11()
    if kind == "brk":
        L += A(("brkh", "rti", "BRK's handler: straight back"))
    L += [""] + G11.byte_table("rx_lo", [x & 0xFF for x, _ in pts])
    L += G11.byte_table("rx_hi", [x >> 8 for x, _ in pts])
    L += G11.byte_table("ry", [y for _, y in pts])
    L += text("t_name", f"{name}.prg: {title}")
    L += text("t_what", f"cycles taken in each block of {cyc}")
    L += text("t_left", f"blocks 0-{PER_COLUMN - 1}")
    L += text("t_right", f"blocks {PER_COLUMN}-{SAMPLES - 2}")
    L += text("t_scale", scale_text())
    return G11.program(L, [G11.BMON, G11.CLEAR, G11.TABLES, G11.SPAN, G11.BTEXT])


# --- 21.1: what an instruction costs ------------------------------------------------------
# (the text on the screen, the code before the first reading, the code timed,
#  the cycles of the 6510's table, Appendix E)
COST = [
    ("nothing", [], [], 0),
    ("nop", [], ["nop"], 2),
    ("lda #$00", [], ["lda #$00"], 2),
    ("lda $02", [], ["lda $02"], 3),
    ("lda $c000", [], ["lda $c000"], 4),
    ("lda $c000,x   x = 1", ["ldx #1"], ["lda $c000,x"], 4),
    ("lda $c0ff,x   x = 1", ["ldx #1"], ["lda $c0ff,x"], 5),
    ("sta $c000,x   x = 1", ["ldx #1"], ["sta $c000,x"], 5),
    ("lda ($fb),y   y = 0", ["ldy #0"], ["lda ($fb),y"], 5),
    ("lda ($fb),y   y = 1", ["ldy #1"], ["lda ($fb),y"], 6),
    ("inc $c000", [], ["inc $c000"], 6),
    ("inc $c000,x   x = 1", ["ldx #1"], ["inc $c000,x"], 7),
    ("bcc, not taken", ["sec"], ["bcc *+2"], 2),
    ("bcs, taken", ["sec"], ["bcs *+2"], 3),
    ("bcs, taken to a new page", ["sec"], "cross", 4),
    ("jmp", [], ["jmp *+3"], 3),
    ("jsr and rts", [], ["jsr sub"], 12),
    ("pha and pla", [], ["pha", "pla"], 7),
    ("sta $d020", [], ["sta $d020"], 4),
]
COST_ROW0, COST_COL = 4, 30
POINTER = 0xC0FF                # ($fb): Y = 1 crosses into $C100


def cost_asm():
    L = ["; cost.asm -- chapter 21: what an instruction costs. Each one runs between",
         "; two readings of CIA 1's timer A, with the screen off and no sprites, so",
         "; that nothing but the instruction comes between them; then the cycles",
         "; are printed, the 8 of the two readings' own instructions taken away"]
    L += [HEAD.rstrip("\n"),
          "TA_LO   = $dc04            ; CIA 1 timer A, low byte",
          "TA_HI   = $dc05",
          "TA_CTRL = $dc0e",
          "t0      = $4000            ; the first reading of each instruction",
          "t1      = $4040            ; the second", ""]
    L += quiet()
    L += A(("", "lda #$0b", "the screen off: no bad lines in the next frame"),
           ("", "sta CTRL1"),
           ("", "lda #$ff", "timer A: from $ffff, again and again"),
           ("", "sta TA_LO"),
           ("", "sta TA_HI"),
           ("", "lda #%00010001", "load the latch, start, continuous, count cycles"),
           ("", "sta TA_CTRL"),
           ("", f"lda #<${POINTER:04x}", "($fb): the address for LDA ($fb),Y"),
           ("", "sta $fb"),
           ("", f"lda #>${POINTER:04x}"),
           ("", "sta $fc"),
           ("-", "bit CTRL1", "wait for the lower half of the frame..."),
           ("", "bpl -"),
           ("-", "bit CTRL1", "...then for line 0..."),
           ("", "bmi -"),
           ("-", "lda RASTER", "...and for line 64, after line $30"),
           ("", "cmp #64"),
           ("", "bcc -"))
    for i, (label, setup, code, _c) in enumerate(COST):
        L += ["", f"; ---- {i}: {label}"]
        L += A(*[("", s) for s in setup])
        if code == "cross":
            L += A(("", "!align $ff, $f6, $ea", "LDA, STA: the BCS lands on $xxfc"))
        L += A(("", "lda TA_LO", "the first reading..."),
               ("", f"sta t0+{i}"))
        if code == "cross":
            L += A(("cross", "bcs far", "taken: from $xxfe to the next page"),
                   ("", "!fill 4, $ea"),
                   ("far", "lda TA_LO"))
            L += ["!if >(cross + 2) = >far { !error \"the branch crosses no page\" }"]
        else:
            L += A(*[("", c) for c in code])
            L += A(("", "lda TA_LO", "...and the second"))
        L += A(("", f"sta t1+{i}"))
    L += ["", "; ---- the report"]
    L += A(("", "jsr page", "black on white, the screen on"))
    L += say("t_title", 0, 1) + say("t_head", 2, 1) + say("t_cyc", 2, COST_COL - 2)
    for i, (label, _s, _c, _n) in enumerate(COST):
        row = COST_ROW0 + i
        L += say(f"t_{i}", row, 1)
        L += A(("", f"ldx #{row}"), ("", f"ldy #{COST_COL}"), ("", "jsr at"),
               ("", f"lda t0+{i}"), ("", "sec"), ("", f"sbc t1+{i}", "the cycles between..."),
               ("", "sec"), ("", "sbc #8", "...less the readings' own 8"),
               ("", "sta $02"), ("", "lda #0"), ("", "sta $03"), ("", "jsr dec16"))
    L += G11.done11()
    L += A(("sub", "rts", "for JSR and RTS"))
    L += text("t_title", "cost.prg: cycles, by cia 1's timer a")
    L += text("t_head", "instruction")
    L += text("t_cyc", "cycles")
    for i, (label, _s, _c, _n) in enumerate(COST):
        L += text(f"t_{i}", label)
    return "\n".join(L) + "\n" + G8.routines(G8.ROWS, G8.PRINT, G8.PAGE)


# --- Where it breaks: a delay that does not count the bad lines ----------------------------
BAND_LINES = 8
BANDS = 34
BAND_COLOURS = [0, 1] * (BANDS // 2)
REST = 12                        # grey after the last band, until the next frame
DELAY_Y = 96                     # the inner loop: 5 x 96 - 1 cycles
BAND_CYCLES = 4 + 4 + 4 + 2 + (5 * DELAY_Y - 1) + 2 + 2 + 2 + 2 + 3
assert BAND_CYCLES == BAND_LINES * 63, BAND_CYCLES


def bands_asm(name, den):
    what = ("a delay calibrated on free lines, with the screen on" if den else
            "the same delay with the screen off")
    L = [f"; {name}.asm -- chapter 21: {what}.",
         f"; From line 0, {BANDS} bands of colour, each {BAND_LINES} lines of 63 cycles long:",
         f"; a store to the border and the background, then a delay that makes {BAND_CYCLES}",
         "; cycles in all, as if every line gave the processor all its 63"]
    L += [HEAD.rstrip("\n")]
    L += quiet()
    L += A(("", "jsr page", "spaces: the window shows the background"),
           ("", f"lda #{REST}"),
           ("", "sta BORDER"),
           ("", "sta BACKGROUND"),
           ("", f"lda #${0x1b if den else 0x0b:02x}", f"the screen {'on' if den else 'off'}"),
           ("", "sta CTRL1"))
    L += G11.done11(hang=False)
    L += A(("frame", "bit CTRL1", "wait for the lower half of the frame..."),
           ("", "bpl frame"),
           ("-", "bit CTRL1", "...then for line 0"),
           ("", "bmi -"),
           ("go", "ldx #0"),
           ("", "jmp band"),
           ("", "!align $ff, 0, $ea", "the loop in one page: no branch crosses one"))
    L += A(("band", "lda colours,x", "4 cycles: the band's colour"),
           ("", "sta BORDER", "4"),
           ("", "sta BACKGROUND", "4"),
           ("", f"ldy #{DELAY_Y}", "2"),
           ("-", "dey", f"5 x {DELAY_Y} - 1 = {5 * DELAY_Y - 1}"),
           ("", "bne -"),
           ("", "nop", "2"),
           ("", "nop", "2"),
           ("", "inx", "2"),
           ("", f"cpx #{BANDS}", "2"),
           ("", "bne band", f"3: {BAND_CYCLES} cycles, {BAND_LINES} lines of 63"),
           ("", f"lda #{REST}", "the rest of the frame grey"),
           ("", "sta BORDER"),
           ("", "sta BACKGROUND"),
           ("", "jmp frame"))
    L += ["!if >band != >* { !error \"the loop leaves its page\" }"]
    L += G11.byte_table("colours", BAND_COLOURS)
    return "\n".join(L) + "\n" + G8.routines(G8.PAGE)


PROGRAMS = ["cost"] + list(METERS) + ["crooked", "level"]


def sources():
    out = {"cost.asm": cost_asm()}
    for name in METERS:
        out[name + ".asm"] = meter_asm(name)
    out["crooked.asm"] = bands_asm("crooked", True)
    out["level.asm"] = bands_asm("level", False)
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
