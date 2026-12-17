#!/usr/bin/env python3
"""gen37.py -- the sources of chapter 37, "Inside the VIC-II: one raster line,
rebuilt".

    python3 gen37.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

Two programs, each a question to the chip whose answer the model of the line
(tools/vicline.py) must give first:

    ghost.asm       the bottom border open (chapter 24), and in each of its
                    lines 252-287 one store of $FF to $3FFF, the byte the chip
                    reads in its idle state, one cycle later than in the line
                    before (cycles 12-47); a store of 0 in cycle 57 clears it
                    for the next line. Each of the line's 40 reads shows where
                    it falls against the store: one column, one cycle
    lightpen.asm    a hires bitmap, and in each frame one falling edge on the
                    light pen's line, from CIA 1 (port B, bit 4: the fire
                    button of joystick port 1), one cycle later than in the
                    frame before: 64 frames, 64 cycles, lines 101-102. The
                    program keeps $D013 and $D014 for each, makes a second
                    edge in the same frame and keeps $D013 again, then draws
                    the 64 values of $D013 and of $D014 as bars

Both are timed by chapter 22's stable raster. Every program counts its
frames in `frames` ($02).
"""
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("tools", "ch22", "ch24", "ch30"):
    sys.path.insert(0, os.path.join(ROOT, d))
import gen22 as G22             # noqa: E402
import gen24 as G24             # noqa: E402
import gen30 as G30             # noqa: E402
import vicline as VL            # noqa: E402

L = G30.L
WIDTH = G30.WIDTH
STD = {"lines": 312, "cycles": 63, "chip": "6569"}
CHIP = VL.Chip("6569")

CODE = 0x1000
BORDER_COLOUR = 11              # dark grey
ZP = dict(frames=0x02, zy=0x03, za=0x04, zx=0x05)
ZP_NOTES = dict(frames="one more each frame", zy="lightpen.asm's handler keeps Y here",
                za="the stable handler keeps A here...", zx="...and X here")

# --------------------------------------------------------------------------- ghost.asm

GHOST = 0x3FFF                  # the idle state's byte (no ECM)
GHOST_LINE = 244                # the interrupt: not a bad line, before line 249
CLOSE_LINE = 249                # RSEL 0 here: the bottom comparison, 247, is past
STAIR = range(252, 288)         # the lines with a store: the photograph's last 36
STAIR_FIRST = 12                # line 252's store; one cycle later each line
CLEAR_CYCLE = 57                # the store of 0: after the line's last read (55)
OPEN_LINE = 288                 # RSEL 1 again, below the photograph
RSEL_CYCLE = 30
INK, PAPER = 0xFE, 0x00          # seven pixels of ink and a gap: one column
CTRL_ON, CTRL_RSEL0 = 0x1B, 0x13
PAPER_COLOUR = 1                # white
TEXT_PTR = 0x14                 # the screen at $0400, the character ROM's letters


def stair_cycle(line):
    return STAIR_FIRST + (line - STAIR[0])


assert stair_cycle(STAIR[-1]) < VL.G_ACCESS[-1]           # every line shows its step
assert all(not VL.BAD_FIRST <= ln <= VL.BAD_LAST or (ln - 51) % 8
           for ln in (GHOST_LINE,))                       # not a bad line
assert VL.BOTTOM[0] < CLOSE_LINE < VL.BOTTOM[1]

# --------------------------------------------------------------------------- lightpen.asm

CIA1PRB, CIA1DDRB = 0xDC01, 0xDC03
PB4 = 0x10                      # the light pen's line: 0 = an edge
PEN_LINE = 100                  # the interrupt
FIRST = (101, 32)               # frame count 0 (and 64, 128...): the edge's store
DELAYS = 64                     # one cycle later each frame, 64 frames round
SLIDE_N = DELAYS                # CMP #$C9 bytes: d + 3 cycles for d = 0..63
BAR_X0 = 32                     # bitmap: bar k at X 32 + 4k, three pixels wide
BAR_PITCH = 4
BAND_X = 140                    # the bottom line of $D013's bars: LPX / 2 tall
BAND_Y = 190                    # ...of $D014's: 8 + 16 (LPY - 101) tall
Y_BASE, Y_STEP, Y_MIN = FIRST[0], 16, 8
BASELINES = (BAND_X + 2, BAND_Y + 2)
WAIT = DELAYS + 2               # the main program draws after this frame
BITMAP, SCREEN = 0x2000, 0x0400
TABLES = 0x0C00                 # tab_x, tab_y, tab_2: 64 bytes each
INK_PAPER = 0x01                # black ink on white paper
CTRL_BITMAP, CTRL_BITMAP_OFF = 0x3B, 0x2B
BITMAP_PTR = 0x18               # screen $0400, bitmap $2000
ENTRY_CYCLES = 3 + 4 + 4 + 2    # LDX zp, LDA abs,X, STA abs, LDA #
JMP_CYCLES, STA_CYCLES = 3, 4


def slide_cycles(d):
    """the CMP slide (N bytes $C9, then $C5 $EA) entered N - d bytes in"""
    return d + 3


def pad_cycles():
    """the pause after LDA #$EF that puts frame 0's edge in FIRST's cycle"""
    start = PEN_LINE * STD["cycles"] + G22.fixed_at(G22.SLIDE) + 1   # cycle from 1
    store = start + ENTRY_CYCLES + JMP_CYCLES + slide_cycles(0) + STA_CYCLES - 1
    want = FIRST[0] * STD["cycles"] + FIRST[1]
    return want - store


def edge_at(d):
    """(line, cycle) of delay d's store to port B, as the monitor prints it"""
    t = FIRST[0] * STD["cycles"] + FIRST[1] - 1 + d
    return divmod(t, STD["cycles"])[0], t % STD["cycles"] + 1


PAD = pad_cycles()
assert PAD >= 2, PAD
for _d in range(DELAYS):           # no bad line, no sprite: the processor runs free
    _ln, _c = edge_at(_d)
    assert not (VL.BAD_FIRST <= _ln <= VL.BAD_LAST and (_ln - 51) % 8 == 0), _ln


def bar_heights(lpx, lpy):
    """the two bars the program draws for one delay"""
    return lpx >> 1, Y_MIN + Y_STEP * (lpy - Y_BASE)


def bar_column(k):
    """bitmap: bar k's byte column and the mask of its three pixels"""
    x = BAR_X0 + BAR_PITCH * k
    return x >> 3, 0b11100000 >> (x & 7)


# --------------------------------------------------------------------------- the sources

PROGRAMS = {
    "ghost": "the bottom border open, and in each of lines 252-287 a store of $FF "
             "to $3FFF one cycle later than in the line before; a store of 0 "
             "after the line's last read clears it",
    "lightpen": "a falling edge on the light pen's line from CIA 1, one cycle later "
                "each frame, 64 frames round; $D013 and $D014 kept for each and "
                "drawn as bars",
}


def head(name):
    out = textwrap.wrap(f"{name}.asm -- chapter 37: {PROGRAMS[name]}", 78,
                        initial_indent="; ", subsequent_indent="; ")
    out += [f"; Counted for the {STD['chip']}: {STD['cycles']} cycles a line, "
            f"{STD['lines']} lines a frame.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            '!source "stable.inc"' + " " * 14 + "; chapter 22's routine: symbols and macros",
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "dark grey")]
    if name == "ghost":
        out += [L("GHOST", f"= ${GHOST:04x}", "what the idle state reads")]
    else:
        out += [L("CIA1PRB", f"= ${CIA1PRB:04x}", "CIA 1, port B: bit 4 is the light "
                  "pen's line"),
                L("CIA1DDRB", f"= ${CIA1DDRB:04x}", "...and its direction: 1 = output"),
                L("BITMAP", f"= ${BITMAP:04x}"),
                L("tab_x", f"= ${TABLES:04x}", "$D013 for each delay..."),
                L("tab_y", f"= ${TABLES + 0x40:04x}", "...$D014..."),
                L("tab_2", f"= ${TABLES + 0x80:04x}", "...and $D013 after a second edge"),
                L("done", f"= ${TABLES + 0xC0:04x}", "1: the bars are drawn"),
                L("ptr", "= $06", "the bitmap byte being drawn"),
                L("height", "= $08", "pixels still to draw"),
                L("bottom", "= $09", "the bar's bottom line"),
                L("ysave", "= $0a")]
    for k in ZP:
        if k == "zy" and name != "lightpen":
            continue
        out.append(L(k, f"= ${ZP[k]:02x}", ZP_NOTES[k]))
    return out


def count():
    return [L("", "inc frames", "one frame more"),
            L("dump0", "nop", "the monitor takes the RAM..."),
            L("dump1", "nop", "...saves $0000-$BFFF..."),
            L("dump2", "nop", "...takes the I/O..."),
            L("dump3", "nop", "...and saves $D000-$DBFF")]


def setup_common():
    return [L("", "* = $0810"),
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
            L("", "lda #BORDER_COLOUR"), L("", "sta BORDER"),
            L("", "lda #0", "no sprites"), L("", "sta SPENA")]


def arm_and_go(label, line):
    return G30.arm(label, line, "the first interrupt") + [
        L("", "lda #1", "bit 0: the raster interrupt..."),
        L("", "sta IMR", "...on"),
        L("", "sta IRR", "nothing waiting"),
        L("", "cli", "the processor listens")]


def ghost_setup():
    out = setup_common()
    out += [L("", f"lda #${CTRL_ON & 0xEF:02x}", "the screen off while it is set up"),
            L("", "sta CTRL1"),
            L("", f"lda #{PAPER_COLOUR}", "white paper"), L("", "sta BACKGROUND"),
            L("", "lda #$20", "the screen: spaces"),
            L("", "ldx #0"),
            L("-", "sta SCREEN,x"), L("", "sta SCREEN+$100,x"),
            L("", "sta SCREEN+$200,x"), L("", "sta SCREEN+$2e8,x"),
            L("", "inx"), L("", "bne -"),
            L("", f"lda #${TEXT_PTR:02x}", "the screen at $0400, the ROM's letters"),
            L("", "sta MEMPTR"),
            L("", "lda #$08", "40 columns, XSCROLL 0"), L("", "sta CTRL2"),
            L("", f"lda #${PAPER:02x}", "the idle state's byte: nothing"),
            L("", "sta GHOST"),
            L("", "lda #0"), L("", "sta frames"),
            L("", "jsr stable_init", "timer A in step with the lines (screen off)"),
            L("", f"lda #${CTRL_ON:02x}", "the screen on: 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    out += arm_and_go("girq", GHOST_LINE)
    out += ["", "; ---- the main program: nothing", L("main", "jmp main")]
    return out


def ghost_kernel():
    G24.STD["pal"] = {"lines": STD["lines"], "cycles": STD["cycles"]}
    t0 = GHOST_LINE * STD["cycles"] + G22.fixed_at(G22.SLIDE)
    k = G30.Kernel("pal", t0, bad_lines=True)
    k.m.vic[0x11] = CTRL_ON
    k.emit(f"lda #${CTRL_RSEL0:02x}", "24 rows: RSEL 0...")
    k.at("sta CTRL1", CLOSE_LINE, RSEL_CYCLE, f"...in line {CLOSE_LINE}: the bottom "
         "border never closes", what="d011")
    k.emit(f"ldx #${INK:02x}", "X: seven pixels of ink, one of paper")
    k.emit(f"lda #${PAPER:02x}", "A: none")
    for ln in STAIR:
        c = stair_cycle(ln)
        k.code.append(f"; line {ln}")
        k.at("stx GHOST", ln, c, f"cycle {c}", what="ghost")
        k.at("sta GHOST", ln, CLEAR_CYCLE, f"cycle {CLEAR_CYCLE}: after the last read",
             what="ghost")
    k.emit(f"lda #${CTRL_ON:02x}", "25 rows again...")
    k.at("sta CTRL1", OPEN_LINE, RSEL_CYCLE, f"...in line {OPEN_LINE}", what="d011")
    return k


def ghost_irq():
    k = ghost_kernel()
    out = ["", f"; ---- the interrupt: line {GHOST_LINE}",
           "!align 255, 0",
           L("girq", "+stable za, zx", f"the handler's first instructions: cycle "
             f"{G22.fixed_at(G22.SLIDE) + 1}")]
    out += k.code
    out += count()
    out += G30.arm("girq", GHOST_LINE, "the same line next frame")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldx zx"), L("", "lda za"), L("gout", "rti")]
    return out, k


def lightpen_setup():
    out = setup_common()
    out += [L("", f"lda #${CTRL_BITMAP_OFF:02x}", "the screen off while it is set up"),
            L("", "sta CTRL1"),
            L("", "lda #$ff", "port B: every line high..."),
            L("", "sta CIA1PRB"),
            L("", f"lda #${PB4:02x}", "...and bit 4 an output: the light pen's line"),
            L("", "sta CIA1DDRB"),
            L("", f"lda #${INK_PAPER:02x}", "black ink on white paper..."),
            L("", "ldx #0"),
            L("-", "sta SCREEN,x"), L("", "sta SCREEN+$100,x"),
            L("", "sta SCREEN+$200,x"), L("", "sta SCREEN+$2e8,x"),
            L("", "inx"), L("", "bne -"),
            L("", "lda #<BITMAP", "...and the bitmap empty"), L("", "sta ptr"),
            L("", "lda #>BITMAP"), L("", "sta ptr+1"),
            L("", "lda #0"), L("", "tay"), L("", "ldx #$20", "32 pages"),
            L("-", "sta (ptr),y"), L("", "iny"), L("", "bne -"),
            L("", "inc ptr+1"), L("", "dex"), L("", "bne -"),
            L("", "sta done"), L("", "sta frames"),
            L("", f"lda #${BITMAP_PTR:02x}", "the screen at $0400, the bitmap at $2000"),
            L("", "sta MEMPTR"),
            L("", "lda #$08", "hires, 40 columns, XSCROLL 0"), L("", "sta CTRL2"),
            L("", "jsr stable_init", "timer A in step with the lines (screen off)"),
            L("", f"lda #${CTRL_BITMAP:02x}", "the bitmap on: 25 rows, YSCROLL 3"),
            L("", "sta CTRL1")]
    out += arm_and_go("pirq", PEN_LINE)
    out += ["", f"; ---- the main program: after frame {WAIT}, the bars, once",
            L("main", "lda frames"),
            L("", f"cmp #{WAIT}"),
            L("", "bcc main"),
            L("", "jsr draw"),
            L("", "lda #1", "drawn"), L("", "sta done"),
            L("idle", "jmp idle")]
    return out


def lightpen_irq():
    out = ["", f"; ---- the interrupt: line {PEN_LINE}",
           "!align 255, 0",
           L("pirq", "+stable za, zx", f"the handler's first instructions: cycle "
             f"{G22.fixed_at(G22.SLIDE) + 1}"),
           L("", "ldx frames", "3 cycles: the frame's count..."),
           L("", "lda entry,x", "4: ...picks the entry: delay d = count & 63"),
           L("", "sta jump+1", "4"),
           L("", f"lda #${0xFF ^ PB4:02x}", "2: bit 4 low, for the edge")]
    out += G24.pad(PAD, f"{PAD} cycles: frame 0's edge in line {FIRST[0]}, "
                   f"cycle {FIRST[1]}")
    out += [L("jump", "jmp slide", "3: into the slide"),
            L("slide", f"!fill {SLIDE_N}, $c9", "CMP #$C9...: entered 64 - d bytes in,"),
            L("", "!byte $c5, $ea", "...d + 3 cycles to here"),
            L("edge", "sta CIA1PRB", "the edge: in this instruction's last cycle"),
            "!if >slide != >edge { !error \"the slide crosses a page\" }",
            L("", "sty zy", "Y kept, for the main program"),
            L("", "lda LPX", "the latch: X..."),
            L("", "ldy LPY", "...and the line"),
            L("", "ldx #$ff", "bit 4 high again"),
            L("", "stx CIA1PRB"),
            L("", "pha"),
            L("", "lda frames", "the delay, for the tables"),
            L("", f"and #{DELAYS - 1}"),
            L("", "tax"),
            L("", "pla"),
            L("", "sta tab_x,x"),
            L("", "tya"),
            L("", "sta tab_y,x"),
            L("", f"lda #${0xFF ^ PB4:02x}", "a second edge, in the same frame..."),
            L("again", "sta CIA1PRB"),
            L("", "lda LPX", "...and the latch again"),
            L("", "sta tab_2,x"),
            L("", "lda #$ff"),
            L("", "sta CIA1PRB")]
    out += count()
    out += G30.arm("pirq", PEN_LINE, "the same line next frame")
    out += [L("", "lda #1", "acknowledged"), L("", "sta IRR"),
            L("", "ldy zy"), L("", "ldx zx"), L("", "lda za"), L("pout", "rti")]
    out += ["", "; the slide's entry for each count: 64 - (count & 63) bytes in",
            "!align 255, 0",
            L("entry", f"!for i, 0, 255 {{ !byte <(slide + {SLIDE_N} - (i & {DELAYS - 1})) }}")]
    return out


def draw():
    """the 64 pairs of bars, from the tables"""
    rows = range(200)
    lo = [(y >> 3) * 320 + (y & 7) for y in rows]
    out = ["", "; ---- the bars: for delay k, $D013 / 2 pixels up from line "
           f"{BAND_X} and", f"; {Y_MIN} + {Y_STEP} ($D014 - {Y_BASE}) up from line "
           f"{BAND_Y}, at X {BAR_X0} + {BAR_PITCH}k",
           L("draw", "jsr base", "the two baselines first"),
           L("", "ldx #0", "delay k"),
           L("dbar", "lda tab_x,x"),
           L("", "lsr", "LPX / 2"),
           L("", "sta height"),
           L("", f"lda #{BAND_X}"), L("", "sta bottom"),
           L("", "jsr bar"),
           L("", "lda tab_y,x"),
           L("", "sec"), L("", f"sbc #{Y_BASE}", f"LPY - {Y_BASE}..."),
           L("", "asl"), L("", "asl"), L("", "asl"), L("", "asl", f"...times {Y_STEP}..."),
           L("", "clc"), L("", f"adc #{Y_MIN}", f"...plus {Y_MIN}"),
           L("", "sta height"),
           L("", f"lda #{BAND_Y}"), L("", "sta bottom"),
           L("", "jsr bar"),
           L("", "inx"), L("", f"cpx #{DELAYS}"), L("", "bne dbar"),
           L("", "rts"),
           "",
           "; bar X: `height` pixels, from line `bottom` up",
           L("bar", "ldy bottom"),
           L("-", "lda height"),
           L("", "beq +"),
           L("", "dec height"),
           L("", "lda rowlo,y", "the line's first byte..."),
           L("", "clc"), L("", "adc barlo,x", "...plus the bar's column"),
           L("", "sta ptr"),
           L("", "lda rowhi,y"), L("", "adc barhi,x"), L("", "sta ptr+1"),
           L("", "sty ysave"),
           L("", "ldy #0"),
           L("", "lda (ptr),y"), L("", "ora barmask,x", "three pixels on"),
           L("", "sta (ptr),y"),
           L("", "ldy ysave"),
           L("", "dey", "a line up"),
           L("", "jmp -"),
           L("+", "rts"),
           "",
           L("base", "")] + baselines() + ["",
           "; each bitmap line's first byte, and each bar's column and pixels"]
    out += byte_table("rowlo", [(BITMAP + v) & 255 for v in lo])
    out += byte_table("rowhi", [(BITMAP + v) >> 8 for v in lo])
    cols = [bar_column(k) for k in range(DELAYS)]
    out += byte_table("barlo", [(8 * c) & 255 for c, _m in cols])
    out += byte_table("barhi", [(8 * c) >> 8 for c, _m in cols])
    out += byte_table("barmask", [m for _c, m in cols], binary=True)
    return out


def byte_table(label, values, binary=False):
    per = 6 if binary else 12
    out = []
    for i in range(0, len(values), per):
        part = values[i:i + per]
        text = ", ".join(f"%{v:08b}" if binary else f"${v:02x}" for v in part)
        out.append(L(label if i == 0 else "", f"!byte {text}"))
    return out


def baselines():
    """a line of ink two lines under each band, under the 64 bars: 32 byte
    columns, 8 bytes apart, so that X runs 0, 8 ... 248 and wraps to 0"""
    first, _m = bar_column(0)
    last, _m = bar_column(DELAYS - 1)
    assert 8 * (last - first + 1) == 256
    a, b = (BITMAP + (y >> 3) * 320 + (y & 7) + 8 * first for y in BASELINES)
    return [L("", "ldx #0", f"the baselines: lines {BASELINES[0]} and {BASELINES[1]}"),
            L("-", "lda #$ff"),
            L("", f"sta ${a:04x},x"), L("", f"sta ${b:04x},x"),
            L("", "txa"), L("", "clc"), L("", "adc #8", "the next column"),
            L("", "tax"), L("", "bne -", "32 columns, then X = 0"),
            L("", "rts")]


def source(name):
    out = head(name)
    k = None
    if name == "ghost":
        out += ghost_setup()
        irq, k = ghost_irq()
        out += irq
    else:
        out += lightpen_setup()
        out += lightpen_irq()
        out += draw()
    out += ["", L("nmi", "rti", "RESTORE: back at once"),
            "", "!align 255, 0" + " " * 18 + "; stable_init's loop must not cross a page",
            "+stable_code"]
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


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    shutil.copy(os.path.join(ROOT, "ch22", "stable.inc"), os.path.join(HERE, "stable.inc"))
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
