#!/usr/bin/env python3
"""genC.py -- the source of appendix C, "Memory maps and $D018 values".

    python3 genC.py

Then ACME: acme -f cbm -l looks.lbl -o looks.prg looks.asm (capC.py finds
`pass` and `done` in looks.lbl)

One program, which shows every value of $D018 in every bank:

    looks.asm   first it fills the RAM with bytes that never repeat in the
                same order: from $0400 to $FFFF, the program's own pages left
                as they are, each byte the next of a 16-bit shift register.
                The RAM under the I/O is filled too, with the 6510 port at
                $34. No kilobyte of the 64 then holds what another holds, so
                a screen or a set read from the wrong place cannot draw the
                right picture. The Color RAM is all white, the background
                black. Then, in each of the four banks, the 256 values of X:
                0-127 in text mode, 128-255 in bitmap mode, $D018 = X times 2
                (the screen X / 8 AND 15, the set X AND 7; in bitmap mode the
                same bits, of which only bit 3 should count). Each value is
                left on for one whole frame and more; at `pass`, at the top
                of the frame after it, capC.py asks VICE's binary monitor for
                the picture.

Between the fill and `done` the program writes only to the chip and to CIA
2: no RAM changes, no stack, no zero page. What the monitor saves once is
what the chip saw at every pass.
"""
import os
import shutil
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

WIDTH = 82                      # no line of a source is wider: the book's listings
FIRST_PAGE = 0x04               # the fill starts here: the zero page, the stack and
                                # the KERNAL's own pages are left alone
SEED = 0xACE1                   # the shift register's first state: any but 0
TAPS = 0x2D                     # x^16 + x^5 + x^3 + x^2 + 1: 65,535 states
TEXT, BITMAP = 0x1B, 0x3B       # $D011: screen on, 25 rows, YSCROLL 3; and BMM
BANK_BITS = [3, 2, 1, 0]        # $DD00 bits 0-1 for banks 0-3: inverted
BORDER_COLOUR = 15              # light grey round a black window
INK = 1                         # white: the Color RAM, every cell
PROGRAMS = ["looks"]


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def looks():
    out = textwrap.wrap("looks.asm -- appendix C: every value of $D018, in text and in "
                        "bitmap mode, in each of the four banks, over RAM that never "
                        "repeats itself", 78, initial_indent="; ", subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey"),
            L("lfsr", "= $fb", "the shift register, two bytes"),
            L("ptr", "= $fd", "where the fill is, two bytes"),
            "",
            L("start", "sei", "no interrupts from the processor's side..."),
            L("", "lda #$7f", "...nor from the CIAs"),
            L("", "sta CIA1ICR"),
            L("", "sta $dd0d"),
            L("", "lda #0", "no sprites"),
            L("", "sta SPENA"),
            L("", f"lda #<${SEED:04x}", "the register's first state"),
            L("", "sta lfsr"),
            L("", f"lda #>${SEED:04x}"),
            L("", "sta lfsr+1"),
            L("", "lda #$34", "all RAM: the bytes under the I/O too"),
            L("", "sta $01"),
            L("", "lda #0"),
            L("", "sta ptr"),
            L("", "tay"),
            L("", f"lda #${FIRST_PAGE:02x}"),
            L("", "sta ptr+1"),
            L("page", "lda ptr+1"),
            L("", "cmp #>stub_end", "the program's pages, from the stub..."),
            L("", "bcc byte"),
            L("", "cmp #(>last) + 1", "...to its last byte: left alone"),
            L("", "bcc next"),
            L("byte", "asl lfsr", "the next state: shift left..."),
            L("", "rol lfsr+1"),
            L("", "bcc +"),
            L("", "lda lfsr", "...and, if a 1 fell out, the taps"),
            L("", f"eor #${TAPS:02x}"),
            L("", "sta lfsr"),
            L("+", "lda lfsr"),
            L("", "sta (ptr),y"),
            L("", "iny"),
            L("", "bne byte"),
            L("next", "inc ptr+1"),
            L("", "bne page", "to $FFFF"),
            L("", "lda #$37", "the I/O back"),
            L("", "sta $01"),
            L("", f"lda #{INK}", "white ink in every cell"),
            L("-", "sta COLRAM,y"),
            L("", "sta COLRAM+$100,y"),
            L("", "sta COLRAM+$200,y"),
            L("", "sta COLRAM+$300,y"),
            L("", "iny"),
            L("", "bne -"),
            L("", "lda #BORDER_COLOUR"),
            L("", "sta BORDER"),
            L("", "lda #0", "a black background"),
            L("", "sta BACKGROUND"),
            L("", "ldy #0", "Y: the bank"),
            L("bank", "lda CIA2PRA", "the other six bits as they are"),
            L("", "and #%11111100"),
            L("", "ora bits,y"),
            L("", "sta CIA2PRA"),
            L("", "ldx #0", "X: the value"),
            L("value", "txa", "0-127 text, 128-255 bitmap:"),
            L("", "and #$80"),
            L("", "lsr"),
            L("", "lsr"),
            L("", f"ora #${TEXT:02x}", f"${TEXT:02X} or ${BITMAP:02X}"),
            L("", "sta CTRL1"),
            L("", "txa"),
            L("", "asl", "$D018: X times 2, bit 7 of X dropped"),
            L("", "sta MEMPTR"),
            L("-", "bit CTRL1", "line 256 or below..."),
            L("", "bpl -"),
            L("-", "bit CTRL1", "...then line 0: a frame begins..."),
            L("", "bmi -"),
            L("-", "bit CTRL1"),
            L("", "bpl -"),
            L("-", "bit CTRL1", "...and is drawn whole with the value"),
            L("", "bmi -"),
            L("pass", "nop", "capC.py takes the picture here"),
            L("", "inx"),
            L("", "bne value"),
            L("", "iny"),
            L("", "cpy #4"),
            L("", "bne bank"),
            L("done", "nop"),
            L("idle", "jmp idle"),
            L("bits", "!byte " + ", ".join(str(b) for b in BANK_BITS),
              "$DD00 for banks 0-3: inverted"),
            L("last", "", "the program's last byte is the one before")]
    return "\n".join(out) + "\n"


SOURCES = {"looks": looks}


def sources():
    out = {}
    for n, f in SOURCES.items():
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
