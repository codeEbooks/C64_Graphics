#!/usr/bin/env python3
"""sim6502.py -- a 6510 on paper, with the VIC-II's claim on the bus.

The book's second instrument (the first is instr/, the cycle instrument). It runs a
program assembled by ACME, instruction by instruction and cycle by cycle,
and says on which line and in which cycle every write to the VIC-II lands.
It is written from two sources and nothing else:

  * the 6502's own timing: how many cycles each instruction takes, which of
    them read and which write, and when a page crossing or a taken branch
    adds one (the standard tables, Appendix E);
  * Christian Bauer's rules for the VIC-II, the same as instr/model_cycles.py:
    a bad line needs the bus in cycles 15-54, BA goes low three cycles
    before, and the 6510 stops on a read while BA is low; a write goes on.

It does not use VICE. A chapter compares what it predicts with what VICE
photographs: if the two agree on every line, the program's timing is
understood, not just observed.

Sprites (chapter 2): a sprite whose DMA is on needs the bus for two cycles
of each of its 21 lines, sprites 0-2 in cycles 58-59, 60-61, 62-63 of the
line, sprites 3-7 in cycles 1-2 ... 9-10 of the next; its DMA starts in the
line whose low eight bits equal its Y. The same rules as
instr/model_cycles.bus_needed, PAL only. A sprite expanded in Y ($D017,
chapter 15) reads every row twice, so its DMA lasts 42 lines.

The $01 port (chapter 9): while bits 0-2 of $01 are 1, 2 or 3, the
processor reads the character ROM at $D000-$DFFF, and its writes there go to
the RAM beneath; otherwise it sees the I/O chips, as before. The ROM is read
from VICE's installation, through vicmem.py, the first time it is needed.

Only what the book's programs use is here: no decimal mode, no interrupts.
"""
import os
import sys

PAL = {"lines": 312, "cycles": 63}
NTSC = {"lines": 263, "cycles": 65}
NTSC_OLD = {"lines": 262, "cycles": 64}

# addressing modes: (bytes, cycle pattern) -- R read, D the read of the
# operand's data (the one an I/O register answers), W write, X an extra read
# on a page crossing
MODES = {
    "imp": (1, "RR"), "acc": (1, "RR"), "imm": (2, "RD"),
    "zp_r": (2, "RRD"), "zp_w": (2, "RRW"), "zp_m": (2, "RRDWW"),
    "abs_r": (3, "RRRD"), "abs_w": (3, "RRRW"), "abs_m": (3, "RRRDWW"),
    "absx_r": (3, "RRRXD"), "absx_w": (3, "RRRRW"), "absx_m": (3, "RRRRDWW"),
    "absy_r": (3, "RRRXD"), "absy_w": (3, "RRRRW"),
    "indy_r": (2, "RRRRXD"), "indy_w": (2, "RRRRRW"),
    "zpx_r": (2, "RRRD"), "zpx_w": (2, "RRRW"),
}

OPS = {}


def op(code, name, mode):
    OPS[code] = (name, mode)


for c, m in ((0xA9, "imm"), (0xA5, "zp_r"), (0xAD, "abs_r"), (0xBD, "absx_r"), (0xB9, "absy_r"),
             (0xB1, "indy_r"), (0xB5, "zpx_r")):
    op(c, "LDA", m)
for c, m in ((0xA2, "imm"), (0xA6, "zp_r"), (0xAE, "abs_r"), (0xBE, "absy_r")):
    op(c, "LDX", m)
for c, m in ((0xA0, "imm"), (0xA4, "zp_r"), (0xAC, "abs_r"), (0xBC, "absx_r")):
    op(c, "LDY", m)
for c, m in ((0x85, "zp_w"), (0x8D, "abs_w"), (0x9D, "absx_w"), (0x99, "absy_w"), (0x91, "indy_w"),
             (0x95, "zpx_w")):
    op(c, "STA", m)
for c, m in ((0x86, "zp_w"), (0x8E, "abs_w")):
    op(c, "STX", m)
for c, m in ((0x84, "zp_w"), (0x8C, "abs_w")):
    op(c, "STY", m)
for c, m in ((0xC9, "imm"), (0xC5, "zp_r"), (0xCD, "abs_r"), (0xDD, "absx_r")):
    op(c, "CMP", m)
for c, m in ((0xE0, "imm"), (0xE4, "zp_r"), (0xEC, "abs_r")):
    op(c, "CPX", m)
for c, m in ((0xC0, "imm"), (0xC4, "zp_r"), (0xCC, "abs_r")):
    op(c, "CPY", m)
for c, m in ((0x29, "imm"), (0x2D, "abs_r"), (0x25, "zp_r")):
    op(c, "AND", m)
for c, m in ((0x09, "imm"), (0x0D, "abs_r"), (0x05, "zp_r")):
    op(c, "ORA", m)
for c, m in ((0x49, "imm"), (0x45, "zp_r")):
    op(c, "EOR", m)
for c, m in ((0x69, "imm"), (0x65, "zp_r"), (0x6D, "abs_r"), (0x7D, "absx_r"), (0x79, "absy_r")):
    op(c, "ADC", m)
for c, m in ((0xE9, "imm"), (0xED, "abs_r"), (0xE5, "zp_r"), (0xFD, "absx_r"), (0xF9, "absy_r")):
    op(c, "SBC", m)
for c, m in ((0x24, "zp_r"), (0x2C, "abs_r")):
    op(c, "BIT", m)
for c, m in ((0xE6, "zp_m"), (0xEE, "abs_m"), (0xFE, "absx_m")):
    op(c, "INC", m)
for c, m in ((0xC6, "zp_m"), (0xCE, "abs_m")):
    op(c, "DEC", m)
for c, n in ((0x06, "ASL"), (0x46, "LSR"), (0x26, "ROL"), (0x66, "ROR")):  # chapter 8
    op(c, n, "zp_m")
for c, n in ((0x0E, "ASL"), (0x4E, "LSR"), (0x2E, "ROL"), (0x6E, "ROR")):  # chapter 9
    op(c, n, "abs_m")
for c, n in ((0x1E, "ASL"), (0x5E, "LSR"), (0x3E, "ROL"), (0x7E, "ROR")):
    op(c, n, "absx_m")
for c, n in ((0x1D, "ORA"), (0x3D, "AND"), (0x5D, "EOR")):
    op(c, n, "absx_r")
for c, n in ((0x19, "ORA"), (0x39, "AND")):
    op(c, n, "absy_r")
op(0x11, "ORA", "indy_r")                                                  # chapter 11
op(0x51, "EOR", "indy_r")                                                  # chapter 12
for c, n, m in ((0xD9, "CMP", "absy_r"), (0xDE, "DEC", "absx_m"),           # chapter 29
                (0x94, "STY", "zpx_w")):
    op(c, n, m)
op(0xF1, "SBC", "indy_r")                                                  # chapter 30
for c, n in ((0xE8, "INX"), (0xC8, "INY"), (0xCA, "DEX"), (0x88, "DEY"), (0xAA, "TAX"),
             (0x8A, "TXA"), (0xA8, "TAY"), (0x98, "TYA"), (0xEA, "NOP"), (0x18, "CLC"),
             (0x38, "SEC"), (0x78, "SEI"), (0x58, "CLI")):
    op(c, n, "imp")
for c, n in ((0x0A, "ASL"), (0x4A, "LSR"), (0x2A, "ROL"), (0x6A, "ROR")):
    op(c, n, "acc")
for c, n in ((0xD0, "BNE"), (0xF0, "BEQ"), (0x10, "BPL"), (0x30, "BMI"), (0x90, "BCC"),
             (0xB0, "BCS")):
    op(c, n, "rel")
op(0x4C, "JMP", "jmp")
op(0x20, "JSR", "jsr")
op(0x60, "RTS", "rts")
op(0x48, "PHA", "pha")
op(0x68, "PLA", "pla")
op(0x08, "PHP", "pha")
op(0x28, "PLP", "pla")

FIXED = {"rel": None, "jmp": (3, "RRR"), "jsr": (3, "RRRWWR"), "rts": (1, "RRRRRR"),
         "pha": (1, "RRW"), "pla": (1, "RRRR")}
_CHARGEN = []


def chargen():
    """the character ROM, 4 KB, read once"""
    if not _CHARGEN:
        import vicmem
        _CHARGEN.append(vicmem.rom("chargen"))
    return _CHARGEN[0]


class Machine:
    """a C64 with its 64 KB of RAM, the VIC-II's registers and its timing"""

    def __init__(self, prg, std=PAL, raster_change=1, yscroll_den=None):
        self.ram = bytearray(65536)
        data = open(prg, "rb").read()
        load = data[0] | data[1] << 8
        self.ram[load:load + len(data) - 2] = data[2:]
        self.lines, self.cyc = std["lines"], std["cycles"]
        self.frame = self.lines * self.cyc
        self.vic = bytearray(64)
        self.vic[0x11] = 0x1B           # after power-on: screen on, 25 rows, YSCROLL 3
        self.vic[0x16] = 0xC8
        self.raster_change = raster_change
        self.a = self.x = self.y = 0
        self.sp = 0xF6
        self.n = self.z = self.c = self.v = 0
        self.i = 1
        self.t = 0                      # cycles since the start of a frame, line 0, cycle 1
        self.writes = []                # (t, address, value) for the VIC-II and the CIAs
        self.den30 = False              # was the screen on in line $30 of this frame?
        self._bad_cache = {}
        self._sprite_key, self._sprite_ba = None, None
        self.waited = {}                # t // cycles per line: cycles the processor waited

    # --- where are we --------------------------------------------------
    def where(self, t=None):
        t = self.t if t is None else t
        p = t % self.frame
        return p // self.cyc, p % self.cyc + 1          # line, cycle from 1

    def raster(self, t):
        line, cycle = self.where(t)
        change = self.raster_change + (1 if line == 0 else 0)
        if cycle < change:
            line = (line - 1) % self.lines
        return line

    def bad_line(self, line, t):
        if line == 0x30:
            self.den30 = bool(self.vic[0x11] & 0x10) or self.den30
        if line == 0:
            self.den30 = False
        return (0x30 <= line <= 0xF7 and (line & 7) == (self.vic[0x11] & 7)
                and (self.den30 or (line == 0x30 and self.vic[0x11] & 0x10)))

    def ba_low(self, t):
        """BA is low from three cycles before the c-accesses of a bad line,
        cycles 15-54, to their end: cycles 12-54; and before and during the
        sprites' accesses"""
        line, cycle = self.where(t)
        if self.vic[0x15] and self.sprite_ba()[t % self.frame]:
            return True
        if self.cyc != 63:
            first, last = 12, 54          # NTSC: the same cycles from the start of the line
        else:
            first, last = 12, 54
        return first <= cycle <= last and self.bad_line(line, t)

    def sprite_ba(self):
        """for every position of the frame, is BA low for a sprite? Worked
        out again whenever $D015 or a sprite's Y changes"""
        key = (self.vic[0x15], self.vic[0x17]) + tuple(self.vic[1:16:2])
        if key == self._sprite_key:
            return self._sprite_ba
        assert self.cyc == 63, "sprites: PAL only"
        need = bytearray(self.frame)

        def mark(line, cycle):            # cycle numbered from 1
            need[((line % self.lines) * self.cyc + cycle - 1) % self.frame] = 1
        for n in range(8):
            if not self.vic[0x15] >> n & 1:
                continue
            y = self.vic[1 + 2 * n]
            rows = 42 if self.vic[0x17] >> n & 1 else 21     # $D017: tall (chapter 15)
            for start in range(y, self.lines, 256):
                for r in range(rows):
                    line = start + r
                    if n < 3:
                        mark(line, 58 + 2 * n); mark(line, 59 + 2 * n)
                    else:
                        mark(line + 1, 1 + 2 * (n - 3)); mark(line + 1, 2 + 2 * (n - 3))
        ba = bytearray(self.frame)
        for p in range(self.frame):
            if need[p]:
                for k in range(4):        # from three cycles before
                    ba[(p - k) % self.frame] = 1
        self._sprite_key, self._sprite_ba = key, ba
        return ba

    # --- memory --------------------------------------------------------
    def rom_in(self):
        """is the character ROM where the I/O chips were? bits 0-2 of $01"""
        return (self.ram[1] & 7) in (1, 2, 3)

    def read(self, addr, t):
        if 0xD000 <= addr <= 0xDFFF and self.rom_in():
            return chargen()[addr - 0xD000]
        if 0xD000 <= addr <= 0xD3FF:
            r = addr & 0x3F
            if r == 0x12:
                return self.raster(t) & 0xFF
            if r == 0x11:
                return (self.vic[0x11] & 0x7F) | (0x80 if self.raster(t) > 255 else 0)
            return self.vic[r]
        if 0xDC00 <= addr <= 0xDDFF:
            return 0
        return self.ram[addr]

    def write(self, addr, value, t):
        value &= 0xFF
        if 0xD000 <= addr <= 0xDFFF and self.rom_in():
            self.ram[addr] = value                         # RAM under the ROM
            return
        if 0xD000 <= addr <= 0xD3FF:
            self.vic[addr & 0x3F] = value
            self.writes.append((t, 0xD000 | (addr & 0x3F), value))
            return
        if 0xDC00 <= addr <= 0xDDFF:
            self.writes.append((t, addr, value))
            return
        if 0xA000 <= addr <= 0xBFFF or addr >= 0xE000:
            self.ram[addr] = value                         # RAM under ROM
            return
        self.ram[addr] = value

    # --- the processor -------------------------------------------------
    def cycles(self, pattern, io_read=None, io_write=None):
        """spend one instruction's cycles: wait on reads while BA is low.
        io_read: a function called at the D cycle with the time; returns the
        value. io_write: called at each W cycle (the last W is the real one)."""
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
            self.t += 1
        return value

    def setnz(self, v):
        v &= 0xFF
        self.n, self.z = v >> 7, int(v == 0)
        return v

    def step(self):
        pc = self.pc
        code = self.ram[pc]
        if code not in OPS:
            raise SystemExit(f"opcode ${code:02X} at ${pc:04X} is not in sim6502.py")
        name, mode = OPS[code]
        lo, hi = self.ram[(pc + 1) & 0xFFFF], self.ram[(pc + 2) & 0xFFFF]
        abs_ = lo | hi << 8
        if mode == "rel":
            taken = {"BNE": not self.z, "BEQ": self.z, "BPL": not self.n, "BMI": self.n,
                     "BCC": not self.c, "BCS": self.c}[name]
            off = lo - 256 if lo > 127 else lo
            nxt = pc + 2
            if taken:
                dest = (nxt + off) & 0xFFFF
                pat = "RRR" + ("R" if (dest & 0xFF00) != (nxt & 0xFF00) else "")
                self.cycles(pat)
                self.pc = dest
            else:
                self.cycles("RR")
                self.pc = nxt
            return
        if mode in FIXED:
            size, pat = FIXED[mode]
            if name == "JMP":
                self.cycles(pat); self.pc = abs_; return
            if name == "JSR":
                ret = pc + 2
                self.cycles(pat)
                self.ram[0x100 + self.sp] = ret >> 8; self.sp = (self.sp - 1) & 0xFF
                self.ram[0x100 + self.sp] = ret & 0xFF; self.sp = (self.sp - 1) & 0xFF
                self.pc = abs_; return
            if name == "RTS":
                self.cycles(pat)
                self.sp = (self.sp + 1) & 0xFF; l_ = self.ram[0x100 + self.sp]
                self.sp = (self.sp + 1) & 0xFF; h_ = self.ram[0x100 + self.sp]
                self.pc = ((h_ << 8 | l_) + 1) & 0xFFFF; return
            if name == "PHA":
                self.cycles(pat); self.ram[0x100 + self.sp] = self.a
                self.sp = (self.sp - 1) & 0xFF; self.pc = pc + 1; return
            if name == "PLA":
                self.cycles(pat); self.sp = (self.sp + 1) & 0xFF
                self.a = self.setnz(self.ram[0x100 + self.sp]); self.pc = pc + 1; return
            if name == "PHP":
                self.cycles(pat)
                self.ram[0x100 + self.sp] = (self.n << 7 | self.v << 6 | 0x30 | self.i << 2
                                             | self.z << 1 | self.c)
                self.sp = (self.sp - 1) & 0xFF; self.pc = pc + 1; return
            if name == "PLP":
                self.cycles(pat); self.sp = (self.sp + 1) & 0xFF
                p_ = self.ram[0x100 + self.sp]
                self.n, self.v, self.i = p_ >> 7, (p_ >> 6) & 1, (p_ >> 2) & 1
                self.z, self.c = (p_ >> 1) & 1, p_ & 1
                self.pc = pc + 1; return
        size, pat = MODES[mode]
        # the effective address, and whether a page is crossed
        ea, cross = None, False
        if mode.startswith("zp_"):
            ea = lo
        elif mode.startswith("zpx"):
            ea = (lo + self.x) & 0xFF
        elif mode.startswith("abs_"):
            ea = abs_
        elif mode.startswith("absx"):
            ea = (abs_ + self.x) & 0xFFFF; cross = (abs_ & 0xFF00) != (ea & 0xFF00)
        elif mode.startswith("absy"):
            ea = (abs_ + self.y) & 0xFFFF; cross = (abs_ & 0xFF00) != (ea & 0xFF00)
        elif mode.startswith("indy"):
            base = self.ram[lo] | self.ram[(lo + 1) & 0xFF] << 8
            ea = (base + self.y) & 0xFFFF; cross = (base & 0xFF00) != (ea & 0xFF00)
        if mode.endswith("_r"):
            pat = pat.replace("X", "R" if cross else "")
        self.pc = (pc + size) & 0xFFFF
        if mode in ("imp", "acc"):
            self.cycles(pat)
            self.implied(name)
            return
        if mode == "imm":
            self.cycles(pat)
            self.alu(name, lo)
            return
        if mode.endswith("_r"):
            v = self.cycles(pat, io_read=lambda t: self.read(ea, t))
            self.alu(name, v)
            return
        if mode.endswith("_w"):
            v = {"STA": self.a, "STX": self.x, "STY": self.y}[name]
            self.cycles(pat, io_write=lambda t: self.write(ea, v, t))
            return
        if mode.endswith("_m"):
            old = self.cycles(pat.replace("WW", ""), io_read=lambda t: self.read(ea, t))
            if name in ("INC", "DEC"):
                new = self.setnz(old + (1 if name == "INC" else -1))
            else:                                              # the shifts, in memory
                c = old >> 7 if name in ("ASL", "ROL") else old & 1
                new = {"ASL": old << 1, "ROL": old << 1 | self.c,
                       "LSR": old >> 1, "ROR": old >> 1 | self.c << 7}[name]
                new = self.setnz(new)
                self.c = c
            self.cycles("W")                                   # the old value, written back
            self.cycles("W", io_write=lambda t: self.write(ea, new, t))
            return
        raise SystemExit(f"{name} {mode}: not handled")

    def implied(self, name):
        if name == "INX": self.x = self.setnz(self.x + 1)
        elif name == "INY": self.y = self.setnz(self.y + 1)
        elif name == "DEX": self.x = self.setnz(self.x - 1)
        elif name == "DEY": self.y = self.setnz(self.y - 1)
        elif name == "TAX": self.x = self.setnz(self.a)
        elif name == "TXA": self.a = self.setnz(self.x)
        elif name == "TAY": self.y = self.setnz(self.a)
        elif name == "TYA": self.a = self.setnz(self.y)
        elif name == "CLC": self.c = 0
        elif name == "SEC": self.c = 1
        elif name == "SEI": self.i = 1
        elif name == "CLI": self.i = 0
        elif name == "ASL": self.c = self.a >> 7; self.a = self.setnz(self.a << 1)
        elif name == "LSR": self.c = self.a & 1; self.a = self.setnz(self.a >> 1)
        elif name == "ROL":
            c = self.a >> 7; self.a = self.setnz(self.a << 1 | self.c); self.c = c
        elif name == "ROR":
            c = self.a & 1; self.a = self.setnz(self.a >> 1 | self.c << 7); self.c = c

    def alu(self, name, v):
        if name == "LDA": self.a = self.setnz(v)
        elif name == "LDX": self.x = self.setnz(v)
        elif name == "LDY": self.y = self.setnz(v)
        elif name in ("CMP", "CPX", "CPY"):
            r = {"CMP": self.a, "CPX": self.x, "CPY": self.y}[name]
            self.c = int(r >= v); self.setnz(r - v)
        elif name == "AND": self.a = self.setnz(self.a & v)
        elif name == "ORA": self.a = self.setnz(self.a | v)
        elif name == "EOR": self.a = self.setnz(self.a ^ v)
        elif name == "ADC":
            s = self.a + v + self.c
            self.v = int(((self.a ^ s) & (v ^ s) & 0x80) != 0)
            self.c = int(s > 255); self.a = self.setnz(s)
        elif name == "SBC":
            s = self.a - v - (1 - self.c)
            self.v = int(((self.a ^ v) & (self.a ^ s) & 0x80) != 0)
            self.c = int(s >= 0); self.a = self.setnz(s)
        elif name == "BIT":
            self.n, self.v, self.z = v >> 7, (v >> 6) & 1, int((self.a & v) == 0)

    def run(self, pc, t0, until):
        """from address pc at time t0 (cycles from a frame's line 0, cycle 1)
        until time `until`"""
        self.pc, self.t = pc, t0
        while self.t < until:
            self.step()
        return self


def border_writes(m, reg=0xD020):
    """the writes to one register: (line, cycle, value), time-ordered"""
    return [(*m.where(t), v, t) for t, a, v in m.writes if a == reg]


if __name__ == "__main__":
    print(len(OPS), "opcodes")
