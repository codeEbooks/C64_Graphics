#!/usr/bin/env python3
"""model24.py -- chapter 24's processor: chapter 22's model22.py as it is,
with one guard relaxed.

model22 stops when a program writes the raster compare equal to the line in
progress, a case it does not model. The handlers of chapter 24 write $D011
for its RSEL bit in the very line they were called for, which leaves the
compare as it was: the chip sees no new match, and neither does the model.
Only a write that changes the compare to the line in progress still stops it.

And one rule sim6502 did not need: a sprite's DMA starts only in a line whose
low eight bits equal its Y, while the sprite is on (Bauer: cycles 55 and 56).
sim6502 draws each frame's bus as if the sprites had always been on; the
programs of chapters 14 to 22 turned them on before their lines came, so it
made no difference. Here a sprite turned on below its Y is not fetched until
the next frame comes round to that line.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "ch22"))
import model22 as MD            # noqa: E402


class Machine24(MD.Machine22):
    DMA_CHECK = 55      # the cycle, from 1, in which the chip looks at Y

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.enabled_at = [None] * 8    # when each sprite was last turned on
        self._starts = {}

    def starts(self, n):
        """for every position of the frame where sprite n holds BA low, the
        position of the Y check that started its DMA"""
        y = self.vic[1 + 2 * n]
        rows = 42 if self.vic[0x17] >> n & 1 else 21
        key = (n, y, rows)
        if key in self._starts:
            return self._starts[key]
        out = {}
        for start in range(y, self.lines, 256):
            check = start * self.cyc + self.DMA_CHECK - 1
            for r in range(rows):
                line = start + r
                if n < 3:
                    fetch = [(line, 58 + 2 * n), (line, 59 + 2 * n)]
                else:
                    fetch = [(line + 1, 1 + 2 * (n - 3)), (line + 1, 2 + 2 * (n - 3))]
                for ln, c in fetch:
                    p = ln * self.cyc + c - 1
                    for k in range(4):
                        out[(p - k) % self.frame] = check
        self._starts[key] = out
        return out

    def ba_low(self, t):
        recent = [n for n in range(8) if self.enabled_at[n] is not None
                  and t - self.enabled_at[n] < 2 * self.frame]
        if not recent:
            return super().ba_low(t)
        line, cycle = self.where(t)
        if 12 <= cycle <= 54 and self.bad_line(line, t):
            return True
        p = t % self.frame
        for n in range(8):
            if not self.vic[0x15] >> n & 1:
                continue
            check = self.starts(n).get(p)
            if check is None:
                continue
            # the check's time: in this frame, or the last if the DMA ran on
            when = t - p + check if check <= p else t - p - self.frame + check
            if n not in recent or when >= self.enabled_at[n]:
                return True
        return False

    def write(self, addr, value, t):
        r = addr & 0x3F
        if 0xD000 <= addr <= 0xD3FF and not self.rom_in() and r == 0x15:
            for n in range(8):
                if value >> n & 1 and not self.vic[0x15] >> n & 1:
                    self.enabled_at[n] = t
        if 0xD000 <= addr <= 0xD3FF and not self.rom_in() and r in (0x11, 0x12):
            v = value & 0xFF
            new = (v | (self.vic[0x11] & 0x80) << 1 if r == 0x12
                   else self.vic[0x12] | (v & 0x80) << 1)
            if new == self.compare():
                enable, self.enable = self.enable, self.enable & ~1
                try:
                    return super().write(addr, value, t)
                finally:
                    self.enable = enable
        return super().write(addr, value, t)
