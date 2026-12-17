#!/usr/bin/env python3
"""model_cycles.py -- the cycle instrument, run on paper.

An independent model of what gen_cycles.py's program should report, written
from the rules of Christian Bauer's article on the VIC-II, not from VICE:

  * a PAL frame is 312 lines of 63 cycles; cycle 1 of line 0 is position 0;
  * on a bad line (line $30-$F7, line AND 7 = YSCROLL, here 3) the VIC-II
    needs the bus in cycles 15-54 for its c-accesses;
  * a sprite whose DMA is on needs the bus for two cycles: sprites 0-2 in
    cycles 58-59, 60-61, 62-63 of the line where its DMA runs, sprites 3-7
    in cycles 1-2 ... 9-10 of the line after. The DMA of a sprite with
    Y = Y0 runs for 21 lines, starting in line Y0;
  * BA, the VIC-II's request for the bus, goes low three cycles before it
    needs the bus, and stays low while it needs it;
  * the 6510 stops on any READ cycle while BA is low, and repeats that read
    when BA is high again; a WRITE cycle goes ahead.

The processor's side is the program's own: every block is LDA abs (4 reads,
the timer sampled on the last), STA abs (3 reads, 1 write), BIT zp (3 reads),
26 NOPs (2 reads each). The CIA's timer counts every cycle.

The model does not know where in the frame the first reading fell. It tries
every position in the first eight lines and keeps those that predict every
difference the photograph shows; fit() returns them.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen_cycles as G

LINES, CYC = 312, 63
FRAME = LINES * CYC
YSCROLL = 3


def bus_needed(sprites, sprite_y=G.SPRITE_Y, badlines=True,
               bad_from=15, bad_to=54, sprite0=58, sprite3=1):
    """for every position of the frame: does the VIC-II need the bus?
    bad_from, bad_to, sprite0 and sprite3 are Bauer's cycles; they are
    parameters only so that meas_cycles.py can try other numbers and show
    that they do not fit"""
    need = [False] * FRAME
    def mark(line, cycle):                      # cycle numbered from 1
        need[((line % LINES) * CYC + cycle - 1) % FRAME] = True
    if badlines:
        for line in range(0x30, 0xF8):
            if (line & 7) == YSCROLL:
                for c in range(bad_from, bad_to + 1):
                    mark(line, c)
    for n in range(8):
        if not sprites >> n & 1:
            continue
        for r in range(21):
            line = sprite_y + r
            if n < 3:
                c = sprite0 + 2 * n
                mark(line, c); mark(line, c + 1)
            else:
                c = sprite3 + 2 * (n - 3)
                mark(line + 1, c); mark(line + 1, c + 1)
    return need


def ba_low(need, lead=3):
    """BA is low from `lead` cycles before the bus is needed until it is not"""
    ba = [False] * FRAME
    for p in range(FRAME):
        if need[p]:
            for k in range(lead + 1):
                ba[(p - k) % FRAME] = True
    return ba


# one block of the program: R = read, W = write, T = the read of the timer
BLOCK = "RRRT" + "RRRW" + "RRR" + "RR" * 26
assert len(BLOCK) == 63


def run(ba, start, samples=G.SAMPLES):
    """the positions (in cycles from the first reading) of every timer read,
    the first block's timer read falling at frame position `start`"""
    t = 0                         # cycles since the first reading
    reads = []
    pos = start
    first = True
    for i in range(samples):
        for k, kind in enumerate(BLOCK):
            if first and kind != "T":
                continue          # the model starts at the first reading
            while kind != "W" and ba[pos % FRAME]:
                pos += 1; t += 1  # the processor waits; the timer does not
            if kind == "T":
                reads.append(t)
                first = False
            pos += 1; t += 1
    return [b - a for a, b in zip(reads, reads[1:])]


def fit(measured, sprites, lead=3, search=range(0, 8 * CYC)):
    """every start position whose prediction is the measurement, exactly"""
    ba = ba_low(bus_needed(sprites), lead)
    return [s for s in search if run(ba, s, len(measured) + 1) == measured]


if __name__ == "__main__":
    ba = ba_low(bus_needed(0))
    print(run(ba, 0)[:60])
