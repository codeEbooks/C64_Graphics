#!/usr/bin/env python3
"""model21.py -- the meter of chapter 21, run on paper.

The model of instr/model_cycles.py (chapter 3), made general:
any standard, any YSCROLL, the screen on or off, any sprites, and any block
of instructions, given as the pattern of its cycles. It is written from
Christian Bauer's rules for the VIC-II, not from VICE:

  * a frame is LINES lines of CYC cycles; position 0 is cycle 1 of line 0;
  * a bad line is a line from $30 to $F7 whose low three bits equal YSCROLL,
    in a frame where the screen was on (DEN) in line $30; on it the chip
    needs the bus in cycles 15-54;
  * a sprite whose DMA runs needs the bus for two cycles of each of its 21
    lines, sprite n from cycle S0 + 2n of the line on (S0 = 58 on the 6569:
    sprites 0-2 at the end of the line, 3-7 at the start of the next, where
    the count runs on past the line's last cycle). S0 is a parameter: the
    6567R8's 65-cycle line puts its sprites elsewhere, and chapter 21 lets the
    photographs say where;
  * BA goes low three cycles before the chip needs the bus and stays low
    while it does;
  * the 6510 stops on any read while BA is low and goes on when BA is high
    again; a write goes ahead.

A block is a string: R a read, W a write, T the read of the timer. The CIA's
timer counts every cycle, so two readings differ by the cycles between
them, the waiting included.
"""
STANDARDS = {"pal": {"lines": 312, "cycles": 63, "s0": 58},
             "ntsc": {"lines": 263, "cycles": 65, "s0": 59}}
BAD_FROM, BAD_TO, LEAD, ROWS = 15, 54, 3, 21


def bus_needed(std="pal", sprites=0, sprite_y=100, yscroll=3, den=True, s0=None,
               bad_from=BAD_FROM, bad_to=BAD_TO):
    """for every position of the frame: does the VIC-II need the bus?"""
    p = STANDARDS[std]
    lines, cyc = p["lines"], p["cycles"]
    s0 = p["s0"] if s0 is None else s0
    frame = lines * cyc
    need = bytearray(frame)

    def mark(line, cycle):                      # cycle from 1; may run past the line
        need[(line * cyc + cycle - 1) % frame] = 1
    if den:
        for line in range(0x30, 0xF8):
            if line & 7 == yscroll:
                for c in range(bad_from, bad_to + 1):
                    mark(line, c)
    for n in range(8):
        if sprites >> n & 1:
            for r in range(ROWS):
                mark(sprite_y + r, s0 + 2 * n)
                mark(sprite_y + r, s0 + 2 * n + 1)
    return need


def ba_low(need, lead=LEAD):
    """BA is low from `lead` cycles before the bus is needed until it is not"""
    frame = len(need)
    ba = bytearray(frame)
    for q in range(frame):
        if need[q]:
            for k in range(lead + 1):
                ba[(q - k) % frame] = 1
    return ba


def run(ba, block, start, samples):
    """the differences between the timer readings of `samples` blocks, the
    first block's T falling at frame position `start`"""
    frame = len(ba)
    t = start
    reads = []
    first = block.index("T")
    for i in range(samples):
        for k, kind in enumerate(block):
            if i == 0 and k < first:
                continue
            while kind != "W" and ba[t % frame]:
                t += 1                          # the processor waits; the timer does not
            if kind == "T":
                reads.append(t)
            t += 1
    return [b - a for a, b in zip(reads, reads[1:])], reads


def fit(measured, ba, block, search):
    """every start position whose prediction is the measurement, exactly"""
    return [s for s in search if run(ba, block, s, len(measured) + 1)[0] == measured]


def waits(ba, block, start, samples):
    """for each block: (frame position of its T, cycles the processor waited
    in it, and on which lines)"""
    d, reads = run(ba, block, start, samples)
    return d, reads
