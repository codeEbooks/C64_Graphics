#!/usr/bin/env python3
"""vicline.py -- chapter 37: one raster line of the VIC-II, rebuilt.

    python3 vicline.py              the 6569's line, cycle by cycle
    python3 vicline.py 6567R8       the bus of another chip's line

The chip as Christian Bauer described it in "The MOS 6567/6569 video
controller (VIC-II) and its application in the Commodore 64" (1996), cycle
by cycle, and nothing else: no VICE, no photograph. Chapters 19 to 35
measured the chip in VICE; chapter 37 asks this model the same questions
and compares the answers (meas37.py).

A line of the 6569 is 63 cycles. In the first half of each cycle (phi1) the
chip reads memory; in the second half (phi2) the bus is the processor's,
unless the chip has taken it: for the 40 character pointers of a bad line
(c-accesses) and for a sprite's data (s-accesses). Three cycles before it
takes phi2 the chip pulls BA low, and the processor stops at its next read.

Cycles are counted from 1, as chapter 21 counts. A store that VICE's monitor
prints in cycle c is seen by the chip from cycle c + 1 (chapter 24): a
store in cycle 63 is seen from cycle 1 of the next line.

The model keeps the chip's counters as Bauer names them: VC and VCBASE (the
position in the video matrix), RC (the line in the character row), VMLI
(the position in the line of 40 pointers), and, for each sprite, MC and
MCBASE. It keeps the border's two flip-flops and the display/idle state.
"""
import sys

# --------------------------------------------------------------------------- the chips

CHIPS = {
    # name: (cycles a line, lines a frame, the cycle of each sprite's pointer)
    "6569": (63, 312, (58, 60, 62, 1, 3, 5, 7, 9)),
    "6567R8": (65, 263, (59, 61, 63, 65, 2, 4, 6, 8)),
    "6567R56A": (64, 262, (59, 61, 63, 1, 3, 5, 7, 9)),
}

X1 = 0x194              # 6569: the X coordinate in the first half of cycle 1
X_WRAP = 0x1F8          # ...it counts 8 a cycle and wraps after $1F7

REFRESH = range(11, 16)         # five refresh reads, phi1
G_ACCESS = range(16, 56)        # 40 reads of graphics data, phi1: column c - 16
C_ACCESS = range(15, 55)        # 40 reads of pointers, phi2: column c - 15
BA_WINDOW = range(12, 55)       # a bad line may pull BA low only in these cycles
BA_LEAD = 3                     # BA low this many cycles before the chip takes phi2
VC_LOAD = 14                    # VCBASE -> VC, VMLI = 0; RC = 0 on a bad line
RC_STEP = 58                    # RC = 7: idle, VC -> VCBASE; display: RC + 1
SPRITE_CHECK = (55, 56)         # a sprite's Y against the line: its DMA starts
SPRITE_SHOW = 58                # MCBASE -> MC; the sprite is shown from here
MCBASE_STEPS = (15, 16)         # MCBASE + 2, then + 1; 63: the DMA stops
EXPAND_FLIP = 55                # Y-expanded: the expansion flip-flop turns over
IRQ_SEQUENCE = 7                # the processor's own cycles before a handler
BAD_FIRST, BAD_LAST = 0x30, 0xF7  # the lines where a bad line can happen
DEN_LINE = 0x30                 # DEN set in any cycle of this line: bad lines on

# Bauer's border: the X a comparison waits for (CSEL 1, CSEL 0) and the
# lines (RSEL 1, RSEL 0)
LEFT_X = {1: 0x18, 0: 0x1F}
RIGHT_X = {1: 0x158, 0: 0x14F}
TOP = {1: 51, 0: 55}
BOTTOM = {1: 251, 0: 247}


def x_at(c):
    """6569: the X coordinate in the first half of cycle c"""
    return (X1 + 8 * (c - 1)) % X_WRAP


def cycle_of_x(x):
    """6569: the cycle whose first half begins the 8 X coordinates holding x"""
    return 1 + (x - X1) % X_WRAP // 8


def acts(x):
    """the cycle in which a comparison with x acts on the registers it reads:
    the cycle after the one that holds x (chapter 24 measured all four)"""
    return cycle_of_x(x) + 1


LEFT = {k: acts(v) for k, v in LEFT_X.items()}
RIGHT = {k: acts(v) for k, v in RIGHT_X.items()}


class Chip:
    def __init__(self, name="6569"):
        self.name = name
        self.cycles, self.lines, self.pointer = CHIPS[name]

    def wrap(self, c):
        """a cycle number from 1 to the line's last"""
        return (c - 1) % self.cycles + 1

    def sprite_reads(self, n):
        """the two cycles of sprite n's reads: p and s in the first,
        s and s in the second"""
        p = self.pointer[n]
        return p, self.wrap(p + 1)

    def sprite_ba(self, n):
        """the cycles in which sprite n's DMA holds BA low"""
        p = self.pointer[n]
        return [self.wrap(p + k) for k in range(-BA_LEAD, 2)]

    def phi1(self, c, dma=()):
        """the chip's read in the first half of cycle c"""
        for n in range(8):
            first, second = self.sprite_reads(n)
            if c == first:
                return f"p{n}"
            if c == second:
                return f"s{n}" if n in dma else "i"
        if c in REFRESH:
            return "r"
        if c in G_ACCESS:
            return "g"
        return "i"

    def phi2(self, c, fetch=False, dma=()):
        """who reads in the second half of cycle c: the chip (c, s) or the
        processor (-)"""
        for n in dma:
            if c in self.sprite_reads(n):
                return f"s{n}"
        if fetch and c in C_ACCESS:
            return "c"
        return "-"

    def ba(self, c, bad_from=None, dma=()):
        """BA low in cycle c? bad_from: the cycle a bad line pulled it low"""
        if bad_from is not None and bad_from <= c <= BA_WINDOW[-1]:
            return True
        return any(c in self.sprite_ba(n) for n in dma)

    def stolen(self, dma=(), bad=False):
        """the cycles of a line in the middle of a sprite (and of a bad line,
        if bad) in which the processor, reading, stands still"""
        return [c for c in range(1, self.cycles + 1)
                if self.ba(c, BA_WINDOW[0] if bad else None, dma)]

    def irq_cycle(self, line):
        """the cycle in which a raster interrupt for `line` pulls IRQ low:
        cycle 1, and in line 0 cycle 2 (Bauer: the compare in line 0 comes
        one cycle late)"""
        return 2 if line == 0 else 1

    def first_handler(self, line, line0=True):
        """the earliest cycle in which a handler's first instruction can
        start: the instruction that ends in the cycle after IRQ is the last,
        then the processor's seven"""
        irq = self.irq_cycle(line) if line0 else 1
        return irq + 1 + IRQ_SEQUENCE + 1

    def window(self):
        """a store of $D018 in these cycles of a row's last line changes all
        eight pointers for the next line: after sprite 7's read in this line,
        before sprite 0's (seen from the cycle after the store)"""
        return self.pointer[7], self.pointer[0] - 1


# --------------------------------------------------------------------------- the line, run

class State:
    """the counters and flip-flops, carried from line to line"""

    def __init__(self, regs=None):
        self.regs = dict(regs or {})
        self.regs.setdefault(0x11, 0x1B)
        self.regs.setdefault(0x16, 0x08)
        self.vc = self.vcbase = self.vmli = 0
        self.rc = 7
        self.display = False
        self.den30 = False
        self.main_border = self.vert_border = True
        self.buffer = [("old", 0)] * 40
        self.dma = set()
        self.mc = [0] * 8
        self.mcbase = [0] * 8
        self.expand = [True] * 8
        self.shown = set()
        self.ram = {}


class Cycle:
    __slots__ = ("line", "c", "x", "phi1", "phi2", "ba", "bad", "events", "read",
                 "border")

    def __init__(self, line, c):
        self.line, self.c = line, c
        self.events = []
        self.read = None


def bad_condition(s, line):
    """Bauer: RASTER in $30-$F7, its low three bits equal to YSCROLL, and DEN
    set in some cycle of line $30"""
    return BAD_FIRST <= line <= BAD_LAST and line & 7 == s.regs[0x11] & 7 and s.den30


def run(chip, first, last, stores=(), state=None):
    """lines first to last. stores: (line, cycle, register, value) as the
    monitor prints them; register $11, $16, $18... of the chip, or an address
    of memory the idle state reads ($3FFF, $39FF). Returns the State, a list
    of Cycle, one for each cycle run, and a list of Line, one for each line"""
    s = state or State()
    pending = sorted(stores)
    k = 0
    out, lines = [], []
    for line in range(first, last + 1):
        ln = line % chip.lines
        if ln == 0:
            s.den30 = False
            s.vcbase = 0
        bad_from = None
        for c in range(1, chip.cycles + 1):
            # the stores printed before this cycle
            while k < len(pending) and (pending[k][0], pending[k][1]) < (line, c):
                _l, _c, reg, v = pending[k]
                if reg >= 0x100:
                    s.ram[reg] = v
                else:
                    s.regs[reg] = v
                k += 1
            cy = Cycle(line, c)
            regs = s.regs
            if ln == DEN_LINE and regs[0x11] & 0x10:
                s.den30 = True
            bad = bad_condition(s, ln)
            cy.bad = bad
            if bad:
                s.display = True
            if c == chip.irq_cycle(ln):
                cy.events.append("raster")
            if c in BA_WINDOW and bad and bad_from is None:
                bad_from = c            # BA falls: the bus is the chip's in 3
            if c == VC_LOAD:
                s.vc, s.vmli = s.vcbase, 0
                cy.events.append("VCBASE->VC")
                if bad:
                    s.rc = 0
                    cy.events.append("RC=0")
            if c in C_ACCESS:
                p = c - C_ACCESS[0]
                if bad:                 # read now: in time, or $FF
                    kind = "ff" if c - bad_from < BA_LEAD else "new"
                    s.buffer[p] = (kind, s.vc if kind == "new" else 0xFF)
                else:                   # not read: the last line's stays
                    s.buffer[p] = ("old", s.buffer[p][1])
            if c in G_ACCESS:
                if s.display:
                    cy.read = ("display", s.vmli, s.rc)
                    s.vmli += 1
                    s.vc = (s.vc + 1) & 0x3FF
                else:
                    a = 0x39FF if regs[0x11] & 0x40 else 0x3FFF
                    cy.read = ("idle", a, s.ram.get(a, 0))
            for n in range(8):          # Y not expanded: the flip-flop stays set
                if not regs.get(0x17, 0) >> n & 1:
                    s.expand[n] = True
            if c in MCBASE_STEPS:
                for n in sorted(s.dma):
                    if s.expand[n]:
                        s.mcbase[n] += 2 if c == MCBASE_STEPS[0] else 1
                    if c == MCBASE_STEPS[1] and s.mcbase[n] == 63:
                        s.dma.discard(n)
                        s.shown.discard(n)
            if c == EXPAND_FLIP:
                for n in s.dma:
                    if regs.get(0x17, 0) >> n & 1:
                        s.expand[n] = not s.expand[n]
            if c in SPRITE_CHECK:
                for n in range(8):
                    on = regs.get(0x15, 0) >> n & 1
                    if on and regs.get(1 + 2 * n, 0) == ln & 0xFF and n not in s.dma:
                        s.dma.add(n)
                        s.mcbase[n] = 0
                        s.expand[n] = not regs.get(0x17, 0) >> n & 1
                        cy.events.append(f"DMA{n}")
            if c == SPRITE_SHOW:
                for n in range(8):
                    s.mc[n] = s.mcbase[n]
                    if n in s.dma and regs.get(1 + 2 * n, 0) == ln & 0xFF:
                        s.shown.add(n)
            if c == RC_STEP:
                if s.rc == 7 and not bad:
                    s.display = False
                if s.rc == 7:
                    s.vcbase = s.vc
                    cy.events.append("VC->VCBASE")
                if s.display:
                    s.rc = (s.rc + 1) & 7
            # the border (Bauer's rules)
            rsel, csel = regs[0x11] >> 3 & 1, regs[0x16] >> 3 & 1
            den = regs[0x11] >> 4 & 1
            if c == RIGHT[csel]:
                s.main_border = True
            if c == LEFT[csel]:
                if ln == BOTTOM[rsel]:
                    s.vert_border = True
                if ln == TOP[rsel] and den:
                    s.vert_border = False
                if not s.vert_border:
                    s.main_border = False
            if c == chip.cycles:
                if ln == BOTTOM[rsel]:
                    s.vert_border = True
                if ln == TOP[rsel] and den:
                    s.vert_border = False
            cy.border = s.main_border
            cy.x = x_at(c) if chip.name == "6569" else None
            cy.phi1 = chip.phi1(c, s.dma)
            cy.phi2 = chip.phi2(c, bad and bad_from is not None, s.dma)
            cy.ba = chip.ba(c, bad_from, s.dma)
            out.append(cy)
        lines.append(Line(line, s, out[-chip.cycles:]))
    return s, out, lines


class Line:
    """what a line did: the 40 pointers' kinds (new, ff, old), RC reset,
    the display state in its g-accesses, whether it read pointers at all,
    whether its border opened, RC and VCBASE at its end"""

    def __init__(self, line, s, cycles):
        self.line = line
        self.kinds = [b[0] for b in s.buffer]
        events = [e for cy in cycles for e in cy.events]
        self.rc_reset = "RC=0" in events
        reads = [cy.read for cy in cycles if cy.read]
        self.display = any(r[0] == "display" for r in reads)
        self.bad = any(cy.bad for cy in cycles)
        self.fetched = any(cy.phi2 == "c" for cy in cycles)
        self.open = not all(cy.border for cy in cycles)
        self.rc, self.vcbase = s.rc, s.vcbase
        self.idle = [r[2] for r in reads if r[0] == "idle"]


def lightpen(chip, line, c):
    """the latch for a falling edge stored by the processor in cycle c of
    line: the chip sees it from the next cycle and copies the X of that
    cycle's first half, halved, and the line"""
    c2, ln = c + 1, line
    if c2 > chip.cycles:
        c2, ln = 1, (line + 1) % chip.lines
    return x_at(c2) // 2, ln & 0xFF


# --------------------------------------------------------------------------- the table

def table(chip):
    """one line in the middle of a bad line and of sprite 0's rows: for each
    cycle (cycle, X, phi1, phi2, BA)"""
    rows = []
    regs = {0x11: 0x1B, 0x15: 0x01, 0x01: 100}
    s = State(regs)
    s.den30 = True
    _s, cyc, _l = run(chip, 99, 101, state=s)
    for cy in cyc:
        if cy.line == 99:
            rows.append((cy.c, cy.x, cy.phi1, cy.phi2, cy.ba, cy.events))
    return rows


def main(argv):
    chip = Chip(argv[0] if argv else "6569")
    if chip.name == "6569":
        for c, x, p1, p2, ba, ev in table(chip):
            print(f"{c:3} ${x:03X} {p1:3} {p2:3} {'BA' if ba else '  '} {' '.join(ev)}")
    else:
        print(chip.name, "sprite pointers:", chip.pointer)
        print("eight sprites take", len(chip.stolen(range(8))), "cycles:",
              chip.stolen(range(8)))


if __name__ == "__main__":
    main(sys.argv[1:])
