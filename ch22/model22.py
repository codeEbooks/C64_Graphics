#!/usr/bin/env python3
"""model22.py -- chapter 22's model: tools/sim6502.py with the two things a
stable raster is made of, the interrupt and CIA 1's timer A.

    import model22; m = model22.Machine22(prg, std); m.run(start, clock, end)

sim6502 (chapter 23) knows the 6510's cycles and the VIC-II's claim on the
bus, but no interrupts. This model adds, from the 6502's own rules and
nothing measured in this chapter except the three constants below:

  * the raster interrupt: the VIC-II sets bit 0 of $D019 at the start of the
    line whose number is in $D012 (and bit 7 of $D011), IRQ_AT cycles after
    the start, one cycle later on line 0 (chapter 19); the line to the
    processor is low while a bit is set both in $D019 and $D01A; a 1
    written to $D019 clears its bit;
  * the processor looks at that line in the cycle before the last one of
    every instruction, even when that cycle is one it spent waiting for BA
    (before the second, for a branch taken without crossing a page); CLI,
    SEI and PLP look before they change the I flag, RTI after.
    If the line is low and I is clear, seven cycles follow -- two reads,
    three writes to the stack (the address, then the flags), two reads of
    the vector at $FFFE -- and the handler starts. A read waits while BA is
    low, a write does not: the same rule as every other cycle;
  * RTI, TSX and TXS, which sim6502 did not need;
  * timer A: a read TIMER_START cycles after the store to $DC0E that starts
    it gives the latch, CYC - 1, and one less every cycle after that, the
    latch again after 0.

What the model records is what the monitor prints: the clock of the first
cycle of every instruction at an address it is asked to watch (with A, as
the monitor shows it), and the clock of every store to the VIC-II and the
CIAs, the write's own cycle counted from 1 (sim6502's time + 1).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import sim6502 as S             # noqa: E402

IRQ_AT = 0          # the raster interrupt: cycles after the line's start (cycle 1)
TIMER_START = 3     # the timer's first reading of its latch, after the store to $DC0E
SEQUENCE = "RRWWWRR"            # the processor's own seven cycles into a handler

OLD_I = (0x58, 0x78, 0x28)      # CLI, SEI, PLP: the interrupt is looked for with the old I


class Machine22(S.Machine):
    def __init__(self, prg, std=S.PAL, irq_at=IRQ_AT, timer_start=TIMER_START,
                 poll_waits=True):
        super().__init__(prg, std=std)
        self.irq_at, self.timer_start, self.poll_waits = irq_at, timer_start, poll_waits
        self.latch = 0                  # $D019, the four sources
        self.enable = 0                 # $D01A
        self.levels = [(-1, 0)]         # (time, the line to the processor: 1 = low, active)
        self.next_line = None           # the time of the next line's start, not looked at yet
        self.ta = [0xFF, 0xFF]          # timer A's latch
        self.ta_started = None          # the time of the store that started it
        self.trace = []                 # the cycles of the instruction in progress
        self.watch = set()              # addresses whose instructions are logged
        self.log = []                   # ("exec", address, clock, A) and ("store", ...)
        self.interrupts = 0

    # --- the raster interrupt ------------------------------------------
    def compare(self):
        return self.vic[0x12] | (self.vic[0x11] & 0x80) << 1

    def line_start(self, t):
        """the first line start at or after time t: (time, line)"""
        f, p = divmod(t, self.frame)
        line = p // self.cyc
        for k in range(3):
            ln = (line + k) % self.lines
            ff = f + (line + k) // self.lines
            at = ff * self.frame + ln * self.cyc + self.irq_at + (1 if ln == 0 else 0)
            if at >= t:
                return at, ln
        raise AssertionError(t)

    def level(self):
        return 1 if self.latch & self.enable & 0x0F else 0

    def set_level(self, t):
        v = self.level()
        if v != self.levels[-1][1]:
            assert t >= self.levels[-1][0]
            self.levels.append((t, v))
            if len(self.levels) > 64:
                del self.levels[:32]

    def process(self, t):
        """every line start up to time t, in order"""
        if self.next_line is None:
            self.next_line = self.line_start(t)
        while self.next_line[0] <= t:
            at, ln = self.next_line
            if ln == self.compare():
                self.latch |= 1
                self.set_level(at)
            self.next_line = self.line_start(at + 1)

    def level_at(self, t):
        self.process(t)
        for when, v in reversed(self.levels):
            if when <= t:
                return v
        raise AssertionError("too old")

    # --- memory ----------------------------------------------------------
    def read(self, addr, t):
        if 0xDC00 <= addr <= 0xDCFF:
            r = addr & 0x0F
            if r in (4, 5) and self.ta_started is not None:
                lat = self.ta[0] | self.ta[1] << 8
                k = (t - self.ta_started - self.timer_start) % (lat + 1)
                assert t - self.ta_started >= self.timer_start, "the timer read too soon"
                v = lat - k
                return v & 0xFF if r == 4 else v >> 8
            return 0
        if 0xD000 <= addr <= 0xD3FF and not self.rom_in() and addr & 0x3F == 0x19:
            self.process(t)
            return self.latch | 0x70 | (0x80 if self.level() else 0)
        if 0xD000 <= addr <= 0xD3FF and not self.rom_in() and addr & 0x3F == 0x1A:
            return self.enable | 0xF0
        return super().read(addr, t)

    def write(self, addr, value, t):
        value &= 0xFF
        self.log.append(("store", addr, t + 1, value))
        if 0xD000 <= addr <= 0xD3FF and not self.rom_in():
            r = addr & 0x3F
            self.process(t)
            if r == 0x19:
                self.latch &= ~value & 0x0F
                self.set_level(t)
            elif r == 0x1A:
                self.enable = value & 0x0F
                self.set_level(t)
            super().write(addr, value, t)
            if r in (0x11, 0x12) and self.enable & 1:
                # a compare written equal to the line in progress would set
                # the latch at once on the real chip: not modelled, not used
                assert self.compare() != self.raster(t), ("compare = this line", t)
            return
        if 0xDC00 <= addr <= 0xDCFF:
            r = addr & 0x0F
            if r in (4, 5):
                self.ta[r - 4] = value
            elif r == 0x0E and value & 1:
                assert value & 0x10 and not value & 0x28, "one-shot or other count: not modelled"
                self.ta_started = t
        super().write(addr, value, t)

    # --- the processor ---------------------------------------------------
    def cycles(self, pattern, io_read=None, io_write=None):
        """sim6502's, and the time of every cycle the processor really spends"""
        value = None
        ws = [i for i, k in enumerate(pattern) if k == "W"]
        for i, k in enumerate(pattern):
            if k != "W":
                while self.ba_low(self.t):
                    k_ = self.t // self.cyc
                    self.waited[k_] = self.waited.get(k_, 0) + 1
                    self.t += 1
            if k == "D" and io_read:
                value = io_read(self.t)
            if k == "W" and io_write and i == ws[-1]:
                io_write(self.t)
            self.trace.append(self.t)
            self.t += 1
        return value

    def push(self, v):
        self.ram[0x100 + self.sp] = v & 0xFF
        self.sp = (self.sp - 1) & 0xFF

    def pull(self):
        self.sp = (self.sp + 1) & 0xFF
        return self.ram[0x100 + self.sp]

    def flags(self):
        return (self.n << 7 | self.v << 6 | 0x20 | self.i << 2 | self.z << 1 | self.c)

    def step(self):
        pc = self.pc
        code = self.ram[pc]
        old_i = self.i
        self.trace = []
        if pc in self.watch:
            self.log.append(("exec", pc, self.t, self.a))
        poll_first = False
        if code == 0x40:                                  # RTI
            self.cycles("RRRRRR")
            p = self.pull()
            self.n, self.v, self.i = p >> 7, (p >> 6) & 1, (p >> 2) & 1
            self.z, self.c = (p >> 1) & 1, p & 1
            lo = self.pull()
            self.pc = lo | self.pull() << 8
            self.log.append(("rti", pc, self.t, self.a))      # the time it ends
        elif code == 0xBA:                                # TSX
            self.cycles("RR")
            self.x = self.setnz(self.sp)
            self.pc = (pc + 1) & 0xFFFF
        elif code == 0x9A:                                # TXS
            self.cycles("RR")
            self.sp = self.x
            self.pc = (pc + 1) & 0xFFFF
        else:
            super().step()
            name, mode = S.OPS[code]
            if mode == "rel" and len(self.trace) == 3:    # taken, no page crossed
                poll_first = True
        i_seen = old_i if code in OLD_I else self.i
        # the cycle before the last one (before the second, for a taken branch
        # that crosses no page): a cycle spent waiting for BA counts
        t_poll = (self.trace[1] if poll_first else self.trace[-1]) - 1
        if not self.poll_waits:                       # the rule moved: the cycle itself
            t_poll = self.trace[0] if poll_first else self.trace[-2]
        if not i_seen and self.level_at(t_poll):
            self.interrupt()

    def interrupt(self):
        self.log.append(("sequence", self.pc, self.t, self.a))  # the time it begins
        self.trace = []
        ret = self.pc
        pats = iter(SEQUENCE)
        self.cycles(next(pats) + next(pats))               # two reads, thrown away
        for v in (ret >> 8, ret & 0xFF, self.flags() & ~0x10):
            self.cycles(next(pats))                        # the stack: no wait on writes
            self.push(v)
        self.i = 1
        self.cycles(next(pats) + next(pats))               # the vector
        self.pc = self.ram[0xFFFE] | self.ram[0xFFFF] << 8
        self.interrupts += 1

    def start(self, pc, clock, a=0, x=0, y=0, sp=0xF6, i=0):
        """the state the monitor printed at `start`"""
        self.pc, self.t = pc, clock
        self.den30 = bool(self.vic[0x11] & 0x10)       # the screen on since power-on
        self.a, self.x, self.y, self.sp, self.i = a, x, y, sp, i
        self.process(clock)
        return self

    def until(self, end):
        self.lost = None                # where a program went astray, if it did
        try:
            while self.t < end:
                self.step()
        except (SystemExit, AssertionError, IndexError) as e:
            self.lost = (self.t, str(e))
        return self
