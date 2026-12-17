#!/usr/bin/env python3
"""genA.py -- the source of appendix A, "The VIC-II registers, bit by bit".

    python3 genA.py

Then ACME: acme -f cbm -l readback.lbl -o readback.prg readback.asm (capA.py
finds `done` in readback.lbl)

One program, which asks the chip what each of its 64 places gives back:

    readback.asm    first it keeps what the 64 places $D000-$D03F hold when
                    the program starts, after the KERNAL's start-up, and
                    the two ports that choose what the VIC-II sees ($00 and
                    $01 of the 6510, $DD00 and $DD02 of CIA 2). Then each
                    place is written with $00 and read back at once, written
                    with $FF and read back, and given back what it held.
                    Then the 16 copies of the registers in $D000-$D3FF: the
                    border colour written through each copy and read through
                    the first, and the other way round, and the last place of
                    each copy read. Last, the Color RAM: a nybble written to
                    $D800 and read back in the lower border, with two
                    different bytes at $3FFF, the byte the VIC-II reads there
                    in the first half of every idle cycle.

Every access to a register is an absolute LDA or STA, never indexed: STA
abs,X reads the address before it writes it, and a read clears $D01E and
$D01F. The results go to RESULT ($C000), where capA.py reads them through
VICE's binary monitor when the program reaches `done`.
"""
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

WIDTH = 82                      # no line of a source is wider: the book's listings
VIC = 0xD000
PLACES = 64                     # $D000-$D03F: 47 registers and 17 empty places
REGISTERS = 47
COPIES = 16                     # the chip decodes six address bits: $D000-$D3FF
RESULT = 0xC000                 # free RAM, under nothing the program uses
LAYOUT = [("boot", PLACES, "the 64 places as the program found them"),
          ("ports", 4, "$00, $01, $DD00, $DD02 as the program found them"),
          ("read0", PLACES, "each place, written with $00 and read at once"),
          ("readff", PLACES, "each place, written with $FF and read at once"),
          ("copies", COPIES, "copy k written with k, read through $D020"),
          ("back", COPIES, "$D020 written with 15 - k, read through copy k"),
          ("empty", COPIES, "$D03F of copy k, read"),
          ("colour", 4, "$D800, read in the lower border")]
OFFSET = {}
_at = RESULT
for _name, _size, _what in LAYOUT:
    OFFSET[_name] = _at
    _at += _size
RESULT_END = _at
GHOST = 0x3FFF                  # the idle state's byte in bank 0 (no ECM)
GHOSTS = [0xA5, 0x5A, 0xA5, 0x5A]   # put there before each read of $D800
NYBBLES = [0x0F, 0x0F, 0xF0, 0xF0]  # written to $D800 before each read
LINE0 = 252                     # the reads: lines 252-255, the lower border,
                                # no bad line, the chip in its idle state
NOPS = 10                       # 20 cycles: the read falls in cycles 16-55,
                                # where every idle cycle reads $3FFF
assert len(GHOSTS) == len(NYBBLES) == dict((n, s) for n, s, _w in LAYOUT)["colour"]
assert RESULT_END <= 0xC200


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def head(name, what):
    out = textwrap.wrap(f"{name}.asm -- appendix A: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    return out + ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']


def readback():
    out = head("readback", "what each of the VIC-II's 64 places gives back, "
               "written with $00 and with $FF; its 16 copies; the Color RAM's "
               "upper nybble")
    for name, _size, what in LAYOUT:
        out.append(L(name.upper(), f"= ${OFFSET[name]:04x}", what))
    out += [L("GHOST", f"= ${GHOST:04x}", "the byte of the idle state"),
            L("LINE0", f"= {LINE0}", "the first line of the Color RAM's reads"),
            "",
            "!macro probe .r {                ; one place: $00, read; $FF, read; back",
            L("", "lda #$00"),
            L("", "sta .r"),
            L("", "lda .r", "absolute: no read before the write"),
            L("", "sta READ0 + .r - VIC"),
            L("", "lda #$ff"),
            L("", "sta .r"),
            L("", "lda .r"),
            L("", "sta READFF + .r - VIC"),
            L("", "lda BOOT + .r - VIC", "what it held"),
            L("", "sta .r"),
            "}",
            "",
            L("start", "sei", "the KERNAL's interrupt would read $DC0D"),
            L("", "ldx #0"),
            L("keep", "lda VIC,x", "LDA abs,X reads once: no side effect"),
            L("", "sta BOOT,x", "but $D01E and $D01F, cleared"),
            L("", "inx"),
            L("", f"cpx #{PLACES}"),
            L("", "bne keep"),
            L("", "lda $00", "the 6510's port: direction..."),
            L("", "sta PORTS"),
            L("", "lda $01", "...and data"),
            L("", "sta PORTS+1"),
            L("", "lda CIA2PRA", "CIA 2: the bank..."),
            L("", "sta PORTS+2"),
            L("", "lda CIA2PRA+2", "...and the port's direction"),
            L("", "sta PORTS+3"),
            L("", f"!for .p, 0, {PLACES - 1} {{ +probe VIC + .p }}"),
            L("", f"!for .k, 0, {COPIES - 1} {{", "the 16 copies"),
            L("", "lda #.k"),
            L("", "sta BORDER + $40 * .k", "written through copy k..."),
            L("", "lda BORDER", "...read through the first"),
            L("", "sta COPIES + .k"),
            L("", "lda #15 - .k"),
            L("", "sta BORDER", "written through the first..."),
            L("", "lda BORDER + $40 * .k", "...read through copy k"),
            L("", "sta BACK + .k"),
            L("", "lda VIC + $3f + $40 * .k", "the last place of copy k"),
            L("", "sta EMPTY + .k"),
            "}",
            L("", "lda BOOT + BORDER - VIC"),
            L("", "sta BORDER"),
            L("", "ldx #0"),
            L("cram", "lda ghosts,x"),
            L("", "sta GHOST", "what the chip reads in its idle cycles"),
            L("", "lda nybbles,x"),
            L("", "sta COLRAM", "four bits are kept"),
            L("", "txa"),
            L("", "clc"),
            L("", "adc #LINE0", "one line each: 252-255"),
            L("wait", "cmp RASTER"),
            L("", "bne wait"),
            L("", f"!fill {NOPS}, $ea", f"{NOPS} NOPs: the read in cycles 16-55"),
            L("", "lda COLRAM"),
            L("", "sta COLOUR,x"),
            L("", "inx"),
            L("", f"cpx #{len(GHOSTS)}"),
            L("", "bne cram"),
            L("", "cli"),
            L("done", "nop", "capA.py reads RESULT here"),
            L("idle", "jmp idle"),
            L("ghosts", "!byte " + ", ".join(f"${g:02x}" for g in GHOSTS)),
            L("nybbles", "!byte " + ", ".join(f"${n:02x}" for n in NYBBLES))]
    return "\n".join(out) + "\n"


PROGRAMS = {"readback": readback}


def sources():
    out = {}
    for n, f in PROGRAMS.items():
        text = f()
        long = [x for x in text.splitlines() if len(x) > WIDTH]
        assert not long, (n, long[:3])
        out[f"{n}.asm"] = text
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS), "source")


if __name__ == "__main__":
    main()
