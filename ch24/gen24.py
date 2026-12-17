#!/usr/bin/env python3
"""gen24.py -- the sources of chapter 24, "Opening the borders: top, bottom,
and sides".

    python3 gen24.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The border is light grey, the
background white, the screen empty; eight solid grey sprites stand round the
window, most of them where the border covers them (SPRITES below). Each
program opens a little more of the border and shows what comes out.

    closed.asm      the eight sprites and nothing else: the border as it is
    topbottom.asm   24 rows in line 249, 25 again in line 252: the top and
                    bottom border open
    early.asm       the same, 24 rows written in line 247: the border closes
                    early (Where it breaks)
    late.asm        ... and in line 251: too late, nothing opens
    ghost.asm       topbottom.asm with a byte a line written to $3FFF, the
                    byte the chip shows where it has nothing else to show
    ghostecm.asm    the same with ECM on: the byte comes from $39FF
    sidecycle.asm   38 columns written in cycle 53, 54 ... 59, sixteen lines
                    each: one cycle opens the side border (Where it breaks)
    sidetext.asm    the side border open over the text window, bad lines and
                    all
    sides.asm       the side border open with the eight sprites on: the
                    counts change from line to line
    sidesta.asm     sides.asm's loop counted as if no sprite were there
    open.asm        everything open, every line of the frame, eight sprites
    xedge.asm       sides.asm with seven sprites at X 344, 346 ... 356: from
                    which X a sprite starts a line early
    sidecycle65, sidecycle64, open65, open64
                    sidecycle.asm and open.asm (without sprites) for the
                    6567R8 and the 6567R56A

The programs that must write in one cycle use chapter 22's stable.inc (a
copy is in this folder) or chapter 23's sync, which stable.inc holds. Their
lines are written out one by one: for every line, kernel() asks sim6502.py
(chapter 23) when each instruction's write lands, with the sprites and bad
lines of that line, and pads with NOPs until it lands where it must.
model24.py and VICE check the result.
"""
import os
import shutil
import sys
import tempfile
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch23"))
sys.path.insert(0, os.path.join(ROOT, "ch22"))
import gen23 as G23             # noqa: E402
import gen22 as G22             # noqa: E402
import sim6502 as S             # noqa: E402

STD = {"pal": S.PAL, "ntsc": S.NTSC, "ntscold": S.NTSC_OLD}
CHIP = G22.CHIP
INC = {"pal": "stable.inc", "ntsc": "stable65.inc", "ntscold": "stable64.inc"}

BORDER_COLOUR = 15              # light grey
SPRITE_COLOUR = 12              # grey
SPRITE_BLOCK = 13               # $0340, all 63 bytes $ff
# $D011: RST8 ECM BMM DEN RSEL YSCROLL. YSCROLL 3 as after power-on
ROWS25, ROWS24 = 0x1B, 0x13     # screen on: 25 rows, 24 rows
ROWS25_OFF, ROWS24_OFF = 0x0B, 0x03   # the same with DEN off
ECM = 0x40
OPEN_LINE = 249                 # 24 rows written in this line (248-250 work)
SHUT_LINE = 252                 # 25 rows again in this one (after 251)
CSEL0, CSEL1 = 0x00, 0x08       # $D016: 38 columns, 40 columns (XSCROLL 0)
SIDE_CYCLE = 56                 # the side border opens with a write in this cycle
DEN_ON_LINE, DEN_OFF_LINE = 50, 52    # open.asm and the side programs: DEN on only here
EVENT = 49                      # the side programs' raster interrupt
GHOST = 0x3FFF                  # the byte the chip reads in its idle state...
GHOST_ECM = 0x39FF              # ...and with ECM on
GHOST_AT = 60                   # ghost.asm writes it in this cycle: no g-access then
GHOST_FIRST = 251               # the first line of ghost.asm's table
TOP_GHOST = 0x18                # what ghost.asm leaves there for the rest of the frame
BANDS = list(range(53, 60))     # sidecycle.asm: the cycles tried
BAND_LINES = 16
BAND_FIRST = 53
SIDE_FIRST, SIDE_LAST = 51, 250 # the side programs open these lines (the window)

# the eight sprites: (X, Y). Debug photographs: column X + 112 (X < $188),
# row Y + 1 (chapter 22)
SPRITES = [(60, 20),            # 0: top border; and again in lines 277-297 (Y + 256)
           (200, 240),          # 1: across the bottom edge
           (280, 40),           # 2: across the top edge
           (4, 120),            # 3: across the left edge
           (340, 120),          # 4: across the right edge
           (0x1F7, 160),        # 5: X $1F7, one pixel left of X 0: in the left border
           (0x1F8, 160),        # 6: X $1F8: never drawn (chapter 14)
           (350, 10)]           # 7: the top right corner


# xedge.asm: sprites 1-7 in the open right border, two pixels apart, one
# above the other, to find the X from which a sprite comes a line early.
# Sprite 0, whose bytes the chip fetches in cycles 58-59, while the right
# border goes by, stays in the window. The ghost byte $FF: the window black
XEDGE = [(100, 230)] + [(344 + 2 * n, 56 + 24 * n) for n in range(7)]
XEDGE_GHOST = 0xFF


def sprites_of(name):
    if name == "xedge":
        return XEDGE
    kind = PROGRAMS[name][2]
    if kind in ("plain", "sides", "sidesta") or (kind == "open" and PROGRAMS[name][1] == "pal"):
        return SPRITES
    return []


def L(label, ins="", comment=""):
    return G22.L(label, ins, comment)


def head(name, what, std, inc=False):
    s = STD[std]
    out = textwrap.wrap(f"{name}.asm -- chapter 24: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += [f"; Counted for the {CHIP[std]}: {s['cycles']} cycles a line, "
            f"{s['lines']} lines a frame.",
            "!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']
    if inc:
        out += [f'!source "{INC[std]}"' + " " * (24 - len(INC[std])) +
                "; chapter 22's routine: symbols and macros"]
    out += [L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            L("za", "= $30", "the handler keeps A here..."),
            L("zx", "= $31", "...and X")]
    return out


def setup(sprites, ghost=0, table=None):
    table = table or SPRITES
    out = [L("start", "sei", "no interrupts from the processor's side..."),
           L("", "lda #$7f", "...nor from the CIAs"),
           L("", "sta CIA1ICR"), L("", "sta $dd0d"),
           L("", "lda CIA1ICR", "forget any that were waiting"), L("", "lda $dd0d"),
           L("", "lda #0", "no sprites, for now"), L("", "sta SPENA"),
           L("", "lda #BORDER_COLOUR", "a light grey border round..."),
           L("", "sta BORDER"),
           L("", "lda #1", "...a white background"),
           L("", "sta BACKGROUND"),
           L("", "lda #$20", "an empty screen: spaces"),
           L("", "ldx #0"),
           L("-", "sta SCREEN,x"), L("", "sta SCREEN+$100,x"),
           L("", "sta SCREEN+$200,x"), L("", "sta SCREEN+$2e8,x"),
           L("", "inx"), L("", "bne -"),
           L("", f"lda #${ROWS25:02x}", "screen on, 25 rows, YSCROLL 3"),
           L("", "sta CTRL1"),
           L("", "lda #$15", "the screen at $0400, the ROM's set"),
           L("", "sta MEMPTR"),
           L("", f"lda #${ghost:02x}", "the ghost byte: what the idle chip shows"),
           L("", "sta $3fff")]
    if sprites:
        msb = sum(1 << n for n, (x, _y) in enumerate(table) if x > 255)
        out += [L("", "ldx #15", "the eight sprites' places, from the table")]
        out += [L("-", "lda places,x"), L("", "sta SP0X,x"), L("", "dex"), L("", "bpl -"),
                L("", f"lda #%{msb:08b}", "the ninth bits of X"),
                L("", "sta MSIGX"),
                L("", "ldx #7", "all of them from block 13, $0340..."),
                L("-", f"lda #{SPRITE_BLOCK}"), L("", "sta SCREEN+$3f8,x"),
                L("", f"lda #{SPRITE_COLOUR}", "...in grey"), L("", "sta SP0COL,x"),
                L("", "dex"), L("", "bpl -"),
                L("", "lda #$ff", "and block 13 solid"),
                L("", "ldx #62"),
                L("-", "sta $0340,x"), L("", "dex"), L("", "bpl -")]
    out += [L("", "lda #$35", "the KERNAL and BASIC out, the I/O in"),
            L("", "sta $01"),
            L("", "lda #<nmi", "RESTORE: nothing"),
            L("", "sta $fffa"), L("", "lda #>nmi"), L("", "sta $fffb")]
    return out


def places(table=None):
    vals = []
    for x, y in table or SPRITES:
        vals += [x & 0xFF, y]
    return ["places  !byte " + ", ".join(str(v) for v in vals[:8]),
            "        !byte " + ", ".join(str(v) for v in vals[8:]) +
            "   ; X (low eight bits) and Y of each"]


def sprites_on():
    return [L("", "lda #$ff", "the sprites on"), L("", "sta SPENA")]


def irq_on(line):
    return [L("", "lda #<irq", "the processor jumps through $FFFE"),
            L("", "sta $fffe"), L("", "lda #>irq"), L("", "sta $ffff"),
            L("", f"lda #{line}", "the interrupt's line, below 256"),
            L("", "sta RASTER"),
            L("", "lda #1", "bit 0: the raster interrupt..."),
            L("", "sta IMR", "...on"),
            L("", "sta IRR", "nothing waiting"),
            L("", "cli", "the processor listens")]


def hold():
    return [L("hold", "jmp hold", "the main program: nothing")]


# --------------------------------------------------------------------------- the kernel

def pad_patterns(n):
    """the cycle patterns of pad(n): JMP * + 3 for an odd count, then NOPs"""
    assert n == 0 or n >= 2, n
    out = []
    if n % 2:
        out.append("RRR")
        n -= 3
    return out + ["RR"] * (n // 2)


def pad(n, comment=None):
    """n cycles: JMP * + 3 for an odd count, then NOPs, as one !fill"""
    out = []
    if n % 2:
        out.append(L("", "jmp * + 3", "3 cycles"))
        n -= 3
    k = n // 2
    if k == 1:
        out.append(L("", "nop", "2 cycles"))
    elif k:
        out.append(L("", f"!fill {k}, $ea", f"{k} NOPs: {2 * k} cycles"))
    if comment and out:
        out[0] = L("", out[0].split(";")[0].strip(), comment)
    return out


PATTERN = {"sta": "RRRW", "stx": "RRRW", "sty": "RRRW", "dec": "RRRDWW",
           "inc": "RRRDWW", "lda": "RD", "ldx": "RD", "ldy": "RD", "jmp": "RRR"}


class Kernel:
    """a run of instructions placed by sim6502's clock. t0: the time
    (cycles from line 0, cycle 1) of the first instruction's first cycle"""

    def __init__(self, std, t0, sprites=False, bad_lines=False, table=None):
        with tempfile.NamedTemporaryFile(suffix=".prg", delete=False) as f:
            f.write(bytes([0, 0x10, 0xEA]))
        self.m = S.Machine(f.name, std=STD[std])
        os.unlink(f.name)
        self.m.vic[0x11] = ROWS25 if bad_lines else ROWS25_OFF
        self.m.den30 = bad_lines
        if sprites:
            self.m.vic[0x15] = 0xFF
            for n, (x, y) in enumerate(table or SPRITES):
                self.m.vic[2 * n], self.m.vic[2 * n + 1] = x & 0xFF, y
        self.cyc = STD[std]["cycles"]
        self.t0 = self.m.t = t0
        self.code = []
        self.writes = []                # (line, cycle from 1, what)

    def where(self, t):
        return self.m.where(t)

    def _try(self, pats):
        t, writes = self.m.t, []
        for p in pats:
            self.m.cycles(p, io_write=lambda tt: writes.append(tt))
        end = self.m.t
        self.m.t = t
        return writes, end

    def emit(self, ins, comment="", what=None):
        """one instruction, now"""
        pat = PATTERN[ins.split()[0]]
        w, end = self._try([pat])
        self.m.t = end
        if what is not None:
            self.writes.append((*self.where(w[-1]), what))
        self.code.append(L("", ins, comment))
        return w

    def at(self, ins, line, cycle, comment="", what=None):
        """pad, then the instruction, so that its write lands in `cycle`
        (from 1) of `line`"""
        pat = PATTERN[ins.split()[0]]
        want = line * self.cyc + cycle - 1
        want += ((self.m.t - want) // self.m.frame + 1) * self.m.frame \
            if want < self.m.t else 0
        # without a stall the write would come n cycles after the pad's start
        # plus the instruction's own: start there, and pad less while it is late
        n0 = want - self.m.t - (len(pat) - 1)
        assert n0 >= 0, f"{ins}: line {line}, cycle {cycle} has gone"
        for n in [m for m in range(n0, -1, -1) if m != 1]:
            w, end = self._try(pad_patterns(n) + [pat])
            if w[-1] < want:
                break
            if w[-1] == want:
                self.code += pad(n)
                self.m.t = end
                self.writes.append((line, cycle, what))
                self.code.append(L("", ins, comment))
                return n
        raise AssertionError(f"{ins} cannot write in line {line}, cycle {cycle}")

    def until(self, t, ins="jmp", comment=""):
        """pad, then JMP, so that the next instruction starts at time t"""
        for n in [0] + list(range(2, 400)):
            _w, end = self._try(pad_patterns(n) + ["RRR"])
            if end == t:
                self.code += pad(n)
                self.m.t = end
                self.code.append(L("", ins, comment))
                return n
            if end > t:
                break
        raise AssertionError("the loop cannot close")


def side_lines(k, lines, how, extra=None):
    """open the side border on each of `lines`: `how` is "sta" (STA and STX)
    or "dec" (DEC and INC $D016). extra: {line: [(instruction, cycle, comment)]}"""
    extra = extra or {}
    for ln in lines:
        k.code.append(f"; line {ln}")
        for ins, cyc, comment in extra.get(ln, []):
            if ins.startswith("lda"):
                k.emit(ins, comment)
            else:
                k.at(ins, ln, cyc, comment, what=ins)
        if how == "sta":
            k.at("sta CTRL2", ln, SIDE_CYCLE, f"38 columns: cycle {SIDE_CYCLE}", what="csel0")
            k.emit("stx CTRL2", "40 again", what="csel1")
        else:
            k.at("dec CTRL2", ln, SIDE_CYCLE, f"38 columns: cycle {SIDE_CYCLE}", what="csel0")
            k.emit("inc CTRL2", "40 again", what="csel1")


def ctrl1(value, cycle, comment):
    return [(f"lda #${value:02x}", None, ""), ("sta CTRL1", cycle, comment)]


def den_dance(off=ROWS25_OFF, on=ROWS25):
    """DEN on only in lines DEN_ON_LINE to DEN_OFF_LINE - 1: line 51 opens the
    window, line 48 never sees DEN, so no bad lines"""
    return {DEN_ON_LINE: ctrl1(on, 30, "DEN on: line 51 opens the window..."),
            DEN_OFF_LINE: ctrl1(off, 30, "...and off: no bad lines, ever")}


def den_writes(k, keep_a=None):
    """the DEN dance in a kernel. keep_a: A's value to load again after"""
    for ln, todo in sorted(den_dance().items()):
        k.code.append(f"; line {ln}")
        for ins, cy, comment in todo:
            if ins.startswith("lda"):
                k.emit(ins, comment)
            else:
                k.at(ins, ln, cy, comment, what="ctrl1")
        if keep_a is not None:
            k.emit(f"lda #${keep_a:02x}", "A: 38 columns again")


def tail():
    return [L("", "lda #1", "acknowledged"),
            L("", "sta IRR"),
            L("", "ldx zx"),
            L("", "lda za"),
            L("back", "rti"),
            L("nmi", "rti", "RESTORE: back at once")]


# --------------------------------------------------------------------------- programs

def prog_plain(name, what, irq_line):
    """closed, topbottom, early, late: plain raster interrupts, no stable
    timing: the top and bottom border care about the line, not the cycle"""
    out = head(name, what, "pal") + setup(True)
    out += sprites_on()
    if irq_line is not None:
        out += irq_on(irq_line)
    out += hold()
    if irq_line is not None:
        out += ["", "; ---- the handlers: two interrupts a frame",
                L("irq", "sta za", "3: A kept"),
                L("", f"lda #${ROWS24:02x}", "24 rows: the bottom compare moves to 247..."),
                L("", "sta CTRL1", f"...and line {irq_line} is past it"
                  if irq_line > 247 else "...and this is line 247"),
                L("", "lda #<irq2", "the next interrupt: irq2..."),
                L("", "sta $fffe"),
                L("", f"lda #{SHUT_LINE}", f"...in line {SHUT_LINE}"),
                L("", "sta RASTER"),
                L("", "jmp out"),
                L("irq2", "sta za", "3: A kept"),
                L("", f"lda #${ROWS25:02x}", "25 rows again, past line 251"),
                L("", "sta CTRL1"),
                L("", "lda #<irq", "and back to irq..."),
                L("", "sta $fffe"),
                L("", f"lda #{irq_line}", f"...in line {irq_line}"),
                L("", "sta RASTER"),
                L("out", "lda #1", "acknowledged"),
                L("", "sta IRR"),
                L("", "lda za"),
                L("back", "rti"),
                "!if >irq != >irq2 { !error \"irq and irq2 must share $FFFF\" }"]
    out += [L("nmi", "rti", "RESTORE: back at once")]
    out += places()
    return out


def prog_ghost(name, what, ecm=False):
    out = head(name, what, "pal", inc=True)
    tab = ghost_table()
    addr = "$39ff" if ecm else "$3fff"
    out += setup(False, ghost=0xFF if ecm else 0)
    if ecm:
        out += [L("", f"lda #${TOP_GHOST:02x}", "ECM: the chip reads $39FF instead"),
                L("", "sta $39ff"),
                L("", f"lda #${ROWS25 | ECM:02x}", "screen on, ECM on, 25 rows"),
                L("", "sta CTRL1")]
    out += [L("", "jsr stable_init", "timer A started, in step with the lines")]
    out += irq_on(OPEN_LINE) + hold()
    t0 = OPEN_LINE * 63 + G22.fixed_at(G22.SLIDE)
    k = Kernel("pal", t0)
    rows24 = ROWS24 | (ECM if ecm else 0)
    rows25 = ROWS25 | (ECM if ecm else 0)
    k.emit(f"lda #${rows24:02x}", "24 rows: line 251 is no longer the bottom")
    k.emit("sta CTRL1", what="rows24")
    for i, v in enumerate(tab + [TOP_GHOST]):
        line = GHOST_FIRST + i - 1
        if line == SHUT_LINE:
            k.emit(f"lda #${rows25:02x}", "25 rows again")
            k.at("sta CTRL1", line, 30, what="rows25")
        k.emit(f"lda #${v:02x}", f"%{v:08b}: line {line + 1}" if i < len(tab)
               else "and for the rest of the frame")
        k.at(f"sta {addr}", line, GHOST_AT, what="ghost")
    out += ["", "!align 255, 0, $ea", "; ---- the handler",
            L("irq", "+stable za, zx", "the handler's first instructions: cycle 42")]
    out += k.code + tail() + ["", "+stable_code"]
    return out


GLYPHS = [  # eight shapes, eight lines each: the ghost byte line by line
    [0xFF, 0x81, 0x81, 0x81, 0x81, 0x81, 0x81, 0xFF],      # a box
    [0x18, 0x3C, 0x7E, 0xFF, 0xFF, 0x7E, 0x3C, 0x18],      # a diamond
    [0xAA, 0x55, 0xAA, 0x55, 0xAA, 0x55, 0xAA, 0x55],      # a chequer
    [0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01],      # a slope
    [0x10, 0x30, 0x7F, 0xFF, 0x7F, 0x30, 0x10, 0x00],      # an arrow
    [0x00, 0x00, 0xFF, 0x00, 0x00, 0xFF, 0x00, 0x00]]      # two lines


def ghost_table():
    return [v for g in GLYPHS for v in g]


def prog_sidecycle(name, what, std):
    out = head(name, what, std, inc=True) + setup(False)
    out += [L("", "jsr stable_init", "timer A started, in step with the lines")]
    out += irq_on(EVENT) + hold()
    cyc = STD[std]["cycles"]
    t0 = EVENT * cyc + G22.fixed_at(G22.SLIDE)
    k = Kernel(std, t0)
    k.emit(f"lda #${CSEL0:02x}", "A: 38 columns")
    k.emit(f"ldx #${CSEL1:02x}", "X: 40 columns")
    den_writes(k, keep_a=CSEL0)
    for i, c in enumerate(BANDS):
        for ln in range(BAND_FIRST + i * BAND_LINES, BAND_FIRST + (i + 1) * BAND_LINES):
            k.code.append(f"; line {ln}")
            k.at("sta CTRL2", ln, c, f"38 columns: cycle {c}", what="csel0")
            k.emit("stx CTRL2", "40 again", what="csel1")
    out += ["", "!align 255, 0, $ea", "; ---- the handler",
            L("irq", "+stable za, zx", "the handler's first instructions: cycle 42")]
    out += k.code + tail() + ["", "+stable_code"]
    return out, k


def prog_sides(name, what, how, sprites=True, bad_lines=False, naive=False, table=None,
               ghost=0):
    out = head(name, what, "pal", inc=True) + setup(sprites, ghost=ghost, table=table)
    out += [L("", "jsr stable_init", "timer A started, in step with the lines")]
    if sprites:
        out += sprites_on()
    out += irq_on(EVENT) + hold()
    t0 = EVENT * 63 + G22.fixed_at(G22.SLIDE)
    k = Kernel("pal", t0, sprites=sprites and not naive, bad_lines=bad_lines, table=table)
    if how == "sta":
        k.emit(f"lda #${CSEL0:02x}", "A: 38 columns")
        k.emit(f"ldx #${CSEL1:02x}", "X: 40 columns")
    if not bad_lines:
        k.code.append(f"; line {DEN_ON_LINE}")
        k.emit(f"lda #${ROWS25:02x}", "DEN on: line 51 opens the window")
        k.at("sta CTRL1", DEN_ON_LINE, 30, what="ctrl1")
        if how == "sta":
            k.emit(f"lda #${CSEL0:02x}", "A: 38 columns again")
    if naive:
        # one loop of 63 cycles a turn, counted for free lines
        n = SIDE_LAST - SIDE_FIRST + 1
        k.emit(f"ldy #{n}", f"{n} lines")
        k.code.append(f"; line {SIDE_FIRST} on: the loop")
        k.at("sta CTRL2", SIDE_FIRST, SIDE_CYCLE, "38 columns: cycle 56 on a free line",
             what="csel0")
        k.code[-1] = L("loop", "sta CTRL2", "38 columns: cycle 56 on a free line")
        k.emit("stx CTRL2", "40 again", what="csel1")
        k.code += pad(63 - 4 - 4 - 2 - 3, "63 cycles a turn, if no sprite takes any")
        k.code += [L("", "dey"), L("", "bne loop"),
                   "!if >loop != >* { !error \"the loop crosses a page\" }"]
    else:
        side_lines(k, range(SIDE_FIRST, SIDE_LAST + 1), how)
    if not bad_lines:
        k.emit(f"lda #${ROWS25_OFF:02x}", "DEN off until line 50: no bad lines, ever")
        k.emit("sta CTRL1", what="ctrl1")
    out += ["", "!align 255, 0, $ea", "; ---- the handler",
            L("irq", "+stable za, zx", "the handler's first instructions: cycle 42")]
    out += k.code + tail() + ["", "+stable_code"]
    if sprites:
        out += places(table)
    return out, k


def prog_open(name, what, std, sprites):
    """every line of the frame: sync once, then a loop exactly one frame long"""
    s = STD[std]
    out = head(name, what, std, inc=True) + setup(sprites)
    out += [L("", "jsr sync", f"line {G23.TOPLINE}, cycle {G23.SYNC_RETURNS}")]
    t0 = G23.TOPLINE * s["cycles"] + G23.SYNC_RETURNS - 1
    k = Kernel(std, t0, sprites=sprites)
    k.code.append(f"; line {G23.TOPLINE}: once")
    k.emit(f"lda #${ROWS25_OFF:02x}", "DEN off before line 48: no bad lines")
    k.emit("sta CTRL1", what="ctrl1")
    if sprites:
        k.emit("lda #$ff", "the sprites on")
        k.emit("sta SPENA")
    start = k.m.t
    k.code.append(L("frame", "", f"line {k.where(start)[0]}, cycle {k.where(start)[1]}: "
                    "every frame from here"))
    extra = den_dance()
    extra[OPEN_LINE] = ctrl1(ROWS24_OFF, 30, "24 rows: line 251 is not the bottom")
    extra[SHUT_LINE] = ctrl1(ROWS25_OFF, 30, "25 rows again")
    order = list(range(G23.TOPLINE, s["lines"])) + list(range(0, G23.TOPLINE))
    side_lines(k, order, "dec", extra)
    k.until(start + k.m.frame, "jmp frame", "one frame exactly")
    out += ["", "; ---- the frame: no branch in it, so no page to keep to"]
    out += k.code + [L("nmi", "rti", "RESTORE: back at once"), "", "+stable_code"]
    if sprites:
        out += places()
    return out, k


PROGRAMS = {
    # name: (what, standard, kind)
    "closed": ("eight sprites round the window, and the border as it is", "pal", "plain"),
    "topbottom": ("24 rows in line 249, 25 in line 252: the top and bottom border open",
                  "pal", "plain"),
    "early": ("24 rows written in line 247: the border closes early", "pal", "plain"),
    "late": ("24 rows written in line 251: too late, the border stays", "pal", "plain"),
    "ghost": ("the top and bottom border open, and a byte a line in $3FFF", "pal", "ghost"),
    "ghostecm": ("ghost.asm with ECM on: the byte comes from $39FF", "pal", "ghostecm"),
    "sidecycle": ("38 columns written in cycles 53 to 59, sixteen lines each", "pal",
                  "sidecycle"),
    "sidetext": ("the side border open over the text window, bad lines and all", "pal",
                 "sidetext"),
    "sides": ("the side border open with the eight sprites on", "pal", "sides"),
    "sidesta": ("sides.asm's loop counted as if no sprite were there", "pal", "sidesta"),
    "open": ("every border open on every line, with the eight sprites", "pal", "open"),
    "xedge": ("the side border open, and seven sprites at X 344 to 356, one above the "
              "other", "pal", "xedge"),
    "sidecycle65": ("sidecycle.asm for the 6567R8", "ntsc", "sidecycle"),
    "sidecycle64": ("sidecycle.asm for the 6567R56A", "ntscold", "sidecycle"),
    "open65": ("open.asm without sprites, for the 6567R8", "ntsc", "open"),
    "open64": ("open.asm without sprites, for the 6567R56A", "ntscold", "open"),
}

KERNELS = {}


def source(name):
    what, std, kind = PROGRAMS[name]
    G23._n[0] = 0
    k = None
    if kind == "plain":
        line = {"closed": None, "topbottom": OPEN_LINE, "early": 247, "late": 251}[name]
        out = prog_plain(name, what, line)
    elif kind in ("ghost", "ghostecm"):
        out = prog_ghost(name, what, ecm=kind == "ghostecm")
    elif kind == "sidecycle":
        out, k = prog_sidecycle(name, what, std)
    elif kind == "sidetext":
        out, k = prog_sides(name, what, "sta", sprites=False, bad_lines=True)
    elif kind == "sides":
        out, k = prog_sides(name, what, "dec")
    elif kind == "sidesta":
        out, k = prog_sides(name, what, "sta", naive=True)
    elif kind == "xedge":
        out, k = prog_sides(name, what, "dec", table=XEDGE, ghost=XEDGE_GHOST)
    elif kind == "open":
        out, k = prog_open(name, what, std, sprites=std == "pal")
    if k is not None:
        KERNELS[name] = k
    return "\n".join(out) + "\n"


def sources():
    return {f"{n}.asm": source(n) for n in PROGRAMS}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for inc in INC.values():
        shutil.copy(os.path.join(ROOT, "ch22", inc), os.path.join(HERE, inc))
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
