#!/usr/bin/env python3
"""genD.py -- the source of appendix D, "Colour tables".

    python3 genD.py

Then ACME: acme -f cbm -l grid.lbl -o grid.prg grid.asm

One program, which shows every pair of the sixteen colours:

    grid.asm    a bitmap in hires mode (chapter 11), in which every cell of
                8 x 8 pixels has two colours of its own. Sixteen rows and
                sixteen columns of cells, two cells wide each: in row a and
                column b, the colours a and b on alternate dots, the pattern
                that mixes two colours (chapter 7). Down the diagonal, where
                a = b, each colour is alone. The numbers of the rows and the
                columns are copied from the character ROM, in white; a
                column's number stands upright, the tens over the units.

capD.py photographs it on the seven VIC-IIs, with VICE's own model of each
chip, in colour and with the colour turned off: the diagonal gives each
chip's sixteen colours and their greys, and every other cell says whether
its two colours become one grey (a flat cell) or stay two.
"""
import os
import shutil
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

WIDTH = 82                      # no line of a source is wider: the book's listings
ROW0, COL0 = 6, 5               # the grid's top-left cell, in rows and columns
CELLS = 2                       # each pair is two cells wide
EVEN, ODD = 0xAA, 0x55          # alternate dots: the first pixel foreground
LABEL = 0x10                    # the numbers: white on black
PROGRAMS = ["grid"]
# where the numbers go: over each column, the tens above the units, and left
# of each row
LABEL_ROW = ROW0 - 3
LABEL_COL = COL0 - 3


def digits(n):
    """the screen codes of a number, two places, right-aligned"""
    s = f"{n:>2}"
    return [0x20 if ch == " " else 0x30 + int(ch) for ch in s]


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def grid():
    out = textwrap.wrap("grid.asm -- appendix D: the sixteen colours two by two, "
                        "on alternate dots, in a hires bitmap; down the diagonal "
                        "each colour alone", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("ROW0", f"= {ROW0}", "the grid's first row..."),
            L("COL0", f"= {COL0}", "...and its first column"),
            L("scr", "= $fb", "the colour byte of a cell, two bytes"),
            L("bmp", "= $fd", "its eight bytes of bitmap, two bytes"),
            L("rom", "= $f7", "a glyph in the character ROM, two bytes"),
            "",
            L("start", "sei", "no cursor writing into the colours"),
            L("", "lda #$7f"),
            L("", "sta CIA1ICR"),
            L("", "lda #0", "black border, no sprites"),
            L("", "sta BORDER"),
            L("", "sta SPENA"),
            L("", "tay", "the bitmap, $2000-$3fff: all 0"),
            L("", "sta bmp"),
            L("", "ldx #$20"),
            L("", "stx bmp+1"),
            L("-", "sta (bmp),y"),
            L("", "iny"),
            L("", "bne -"),
            L("", "inc bmp+1"),
            L("", "dex"),
            L("", "bne -"),
            L("-", "sta SCREEN,y", "every cell black on black"),
            L("", "sta SCREEN+$100,y"),
            L("", "sta SCREEN+$200,y"),
            L("", "sta SCREEN+$300,y"),
            L("", "iny"),
            L("", "bne -"),
            L("", "lda #$3b", "bitmap mode, screen on, 25 rows"),
            L("", "sta CTRL1"),
            L("", "lda #$08", "40 columns, hires"),
            L("", "sta CTRL2"),
            L("", "lda #$18", "colours at $0400, bitmap at $2000"),
            L("", "sta MEMPTR"),
            L("", "ldx #0", "X: a colour, 0-15"),
            L("label", f"lda #ROW0-{ROW0 - LABEL_ROW}", "its number over its column,"),
            L("", "sta row", "the tens above the units..."),
            L("", "txa"),
            L("", "asl", "COL0 + 2X (the carry is clear)"),
            L("", "adc #COL0"),
            L("", "sta col"),
            L("", "jsr locate"),
            L("", "lda tens,x"),
            L("", "jsr glyph"),
            L("", "inc row"),
            L("", "jsr locate"),
            L("", "lda ones,x"),
            L("", "jsr glyph"),
            L("", "txa", "...and left of its row"),
            L("", "clc"),
            L("", "adc #ROW0"),
            L("", "sta row"),
            L("", f"lda #COL0-{COL0 - LABEL_COL}"),
            L("", "sta col"),
            L("", "jsr locate"),
            L("", "lda tens,x"),
            L("", "jsr glyph"),
            L("", "lda ones,x"),
            L("", "jsr glyph"),
            L("", "inx"),
            L("", "cpx #16"),
            L("", "bne label"),
            L("", "lda #ROW0", "the grid, row by row"),
            L("", "sta row"),
            L("", "ldx #0", "X: the row a, the background"),
            L("grow", "stx back"),
            L("", "lda #COL0"),
            L("", "sta col"),
            L("", "jsr locate"),
            L("", "lda #0", "the column b, times 16: the foreground"),
            L("", "sta fore"),
            L("gcell", "lda fore", "the colour byte: b in the high nybble,"),
            L("", "ora back", "a in the low"),
            L("", "sta pair"),
            L("", "jsr paint", "two cells of the same pair"),
            L("", "jsr paint"),
            L("", "lda fore", "the next column"),
            L("", "clc"),
            L("", "adc #$10"),
            L("", "sta fore"),
            L("", "bcc gcell", "after $F0 the carry: 16 done"),
            L("", "inc row"),
            L("", "inx"),
            L("", "cpx #16"),
            L("", "bne grow"),
            L("done", "nop"),
            L("idle", "jmp idle"),
            "",
            "; paint: the cell at scr/bmp gets the colour byte `pair` and alternate",
            "; dots, then scr and bmp move one cell right",
            L("paint", "ldy #0"),
            L("", "lda pair"),
            L("", "sta (scr),y"),
            L("", "ldy #7"),
            L("-", f"lda #${ODD:02x}", "lines 7, 5, 3, 1: the second pixel first"),
            L("", "sta (bmp),y"),
            L("", "dey"),
            L("", f"lda #${EVEN:02x}", "lines 6, 4, 2, 0: the first pixel first"),
            L("", "sta (bmp),y"),
            L("", "dey"),
            L("", "bpl -"),
            L("step", "inc scr"),
            L("", "bne +"),
            L("", "inc scr+1"),
            L("+", "clc"),
            L("", "lda bmp"),
            L("", "adc #8"),
            L("", "sta bmp"),
            L("", "bcc +"),
            L("", "inc bmp+1"),
            L("+", "rts"),
            "",
            "; glyph: the screen code in A, copied from the character ROM into the",
            "; cell at scr/bmp, white on black; then one cell right",
            L("glyph", "pha", "its 8 bytes are at $d000 + 8 times A"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "clc"),
            L("", "adc #$d0"),
            L("", "sta rom+1"),
            L("", "pla"),
            L("", "asl"),
            L("", "asl"),
            L("", "asl"),
            L("", "sta rom"),
            L("", "lda #$33", "the character ROM in, at $d000"),
            L("", "sta $01"),
            L("", "ldy #7"),
            L("-", "lda (rom),y"),
            L("", "sta (bmp),y"),
            L("", "dey"),
            L("", "bpl -"),
            L("", "lda #$37", "the I/O back"),
            L("", "sta $01"),
            L("", "iny"),
            L("", f"lda #${LABEL:02x}", "white on black"),
            L("", "sta (scr),y"),
            L("", "jmp step"),
            "",
            "; locate: scr and bmp of the cell in row `row`, column `col`",
            L("locate", "ldy row"),
            L("", "clc"),
            L("", "lda scr_lo,y"),
            L("", "adc col"),
            L("", "sta scr"),
            L("", "lda scr_hi,y"),
            L("", "adc #0"),
            L("", "sta scr+1"),
            L("", "lda col", "col times 8 is up to 312: two bytes"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "sta bmp+1"),
            L("", "lda col"),
            L("", "asl"),
            L("", "asl"),
            L("", "asl"),
            L("", "clc"),
            L("", "adc bmp_lo,y"),
            L("", "sta bmp"),
            L("", "lda bmp_hi,y"),
            L("", "adc bmp+1"),
            L("", "sta bmp+1"),
            L("", "rts"),
            "",
            L("row", "!byte 0"),
            L("col", "!byte 0"),
            L("back", "!byte 0"),
            L("fore", "!byte 0"),
            L("pair", "!byte 0"),
            L("tens", "!byte " + ", ".join(f"${digits(n)[0]:02x}" for n in range(8))),
            L("", "!byte " + ", ".join(f"${digits(n)[0]:02x}" for n in range(8, 16))),
            L("ones", "!byte " + ", ".join(f"${digits(n)[1]:02x}" for n in range(8))),
            L("", "!byte " + ", ".join(f"${digits(n)[1]:02x}" for n in range(8, 16))),
            L("scr_lo", "!for r, 0, 24 { !byte <(SCREEN + r * 40) }"),
            L("scr_hi", "!for r, 0, 24 { !byte >(SCREEN + r * 40) }"),
            L("bmp_lo", "!for r, 0, 24 { !byte <($2000 + r * 320) }"),
            L("bmp_hi", "!for r, 0, 24 { !byte >($2000 + r * 320) }"),
            L("last", "", "the program's last byte is the one before"),
            '!if last > $2000 { !error "the program runs into the bitmap" }']
    return "\n".join(out) + "\n"


SOURCES = {"grid": grid}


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
