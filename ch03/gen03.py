#!/usr/bin/env python3
"""gen03.py -- writes the sources of chapter 3, "The graphics lab".

    python3 gen03.py

No source of this chapter is written by hand. It writes:

    lab.asm         the lab's test card: a key of hexadecimal digits, a title,
                    sixteen bars in the sixteen colours with their numbers,
                    and a counter of the frames since RUN, written once a
                    frame when the beam reaches line 250
    lab_text.asm    the same card with its text written by !text instead of
                    !scr: Where it breaks
    where.asm       eight sprites shaped like a corner, at eight chosen
                    places: where a sprite's X and Y fall in a photograph
    monitor.txt     what VICE's monitor is told to do at the label count of
                    lab.prg
    stopwatch.txt   the monitor's stopwatch over the code that counts a frame

Then ACME:

    acme -f cbm -o lab.prg lab.asm          (and so on for each source)
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

HEAD = """\
!cpu 6510
!source "vic.inc"
!source "stub.inc"
"""

# the test card: its colours, and where its text goes (row, column, text)
BORDER_COLOUR, PAPER, INK = 11, 1, 0          # dark grey, white, black
BAR_ROWS = (5, 14)                            # the bars: rows 5 to 14
BAR_COL = 4                                   # 16 bars of 2 columns: 4 to 35
WAIT_LINE = 250                               # the counter is written here
COUNT_AT = (18, 25)                           # its four digits: row 18, columns 25-28
TEXT = [(0, 0, "key", "0123456789abcdef"),
        (2, 12, "title", "the graphics lab"),
        (3, 8, "subtitle", "the test card of chapter 3"),
        (15, BAR_COL, "numbers", "0 1 2 3 4 5 6 7 8 9 a b c d e f "),
        (18, 7, "label", "frames since run:")]

# where.asm: eight corners, each at (X, Y) in the sprites' coordinates, in a
# colour of its own; the corner's top-left pixel is the one measured
WHERE = [(24, 50, 0), (343, 249, 2), (100, 80, 4), (160, 110, 6),
         (255, 140, 8), (256, 170, 9), (200, 200, 11), (300, 215, 14)]
WHERE_BLOCK = 13                              # the shape at $0340
WHERE_BORDER = 12


def count_block():
    """the code that counts a frame and prints the counter: one instruction a
    line. On the first frame the BNE is taken, and INC counter+1 is skipped."""
    row, col = COUNT_AT
    at = f"SCREEN + {row} * 40 + {col}"
    out = [("count", "inc counter", "one more frame"),
           ("", "bne +", ""),
           ("", "inc counter+1", "")]
    for k, byte in enumerate(("counter+1", "counter")):
        out += [("+" if k == 0 else "", f"lda {byte}",
                 "the high byte first" if k == 0 else "then the low byte"),
                ("", "lsr", "its high nybble..."), ("", "lsr", ""), ("", "lsr", ""), ("", "lsr", ""),
                ("", "tax", ""),
                ("", "lda hexdig,x", "...as a digit"),
                ("", f"sta {at} + {2 * k}", ""),
                ("", f"lda {byte}", ""),
                ("", "and #15", "its low nybble"),
                ("", "tax", ""),
                ("", "lda hexdig,x", ""),
                ("", f"sta {at} + {2 * k + 1}", "")]
    return out


def asm_line(label, ins, comment):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def lab(directive="!scr"):
    name = "lab" if directive == "!scr" else "lab_text"
    what = ("the lab's test card." if name == "lab" else
            "the test card with its text written by !text, not !scr.")
    r0, r1 = BAR_ROWS
    out = [f"; {name}.asm -- chapter 3: {what}",
           "; A key of the hexadecimal digits on row 0, for tools/screen.py; sixteen",
           "; bars in the sixteen colours; and the frames counted since RUN, written",
           f"; once a frame when the beam reaches line {WAIT_LINE}.",
           HEAD,
           asm_line("start", "sei", "no interrupts: nothing else runs"),
           asm_line("", "lda #$7f", ""),
           asm_line("", "sta CIA1ICR", ""),
           asm_line("", f"lda #{BORDER_COLOUR}", f"the border {BORDER_COLOUR}, dark grey"),
           asm_line("", "sta BORDER", ""),
           asm_line("", f"lda #{PAPER}", f"the background {PAPER}, white"),
           asm_line("", "sta BACKGROUND", ""),
           asm_line("", "ldx #0", "1,000 cells: spaces, black ink"),
           asm_line("-", "lda #$20", ""),
           *[asm_line("", f"sta SCREEN + ${o:03x},x", "") for o in (0, 0x100, 0x200, 0x2e8)],
           asm_line("", f"lda #{INK}", ""),
           *[asm_line("", f"sta COLRAM + ${o:03x},x", "") for o in (0, 0x100, 0x200, 0x2e8)],
           asm_line("", "inx", ""),
           asm_line("", "bne -", ""),
           asm_line("", "ldx #31", f"the bars: rows {r0}-{r1}, columns {BAR_COL}-{BAR_COL + 31}"),
           asm_line("-", "lda bars,x", "the colour of column x"),
           f"        !for r, {r0}, {r1} {{ sta COLRAM + r * 40 + {BAR_COL},x }}",
           asm_line("", "lda #$a0", "a reversed space: a block of ink"),
           f"        !for r, {r0}, {r1} {{ sta SCREEN + r * 40 + {BAR_COL},x }}",
           asm_line("", "dex", ""),
           asm_line("", "bpl -", "")]
    for row, col, label, text in TEXT:
        data = "hexdig" if label == "key" else f"t_{label}"
        out += [asm_line("", f"ldx #{len(text) - 1}", f"the {label}: row {row}, column {col}"),
                asm_line("-", f"lda {data},x", ""),
                asm_line("", f"sta SCREEN + {row} * 40 + {col},x", ""),
                asm_line("", "dex", ""),
                asm_line("", "bpl -", "")]
    out += [asm_line("", "lda #0", "the counter starts at 0"),
            asm_line("", "sta counter", ""),
            asm_line("", "sta counter+1", ""),
            asm_line("frame", f"lda #{WAIT_LINE}", f"wait for line {WAIT_LINE}"),
            asm_line("-", "cmp RASTER", ""),
            asm_line("", "bne -", "")]
    out += [asm_line(*c) for c in count_block()]
    out += [asm_line("shown", f"lda #{WAIT_LINE}", f"wait for line {WAIT_LINE} to end"),
            asm_line("-", "cmp RASTER", ""),
            asm_line("", "beq -", ""),
            asm_line("", "jmp frame", ""),
            "",
            asm_line("counter", "!word 0", "frames since RUN"),
            asm_line("bars", "!for n, 0, 15 { !byte n, n }", "two columns of each colour"),
            asm_line("hexdig", f'{directive} "0123456789abcdef"', "the digits, and the key")]
    for row, col, label, text in TEXT:
        if label != "key":
            out.append(asm_line(f"t_{label}", f'{directive} "{text}"', ""))
    return "\n".join(out) + "\n"


def where():
    msb = sum(1 << n for n, (x, y, c) in enumerate(WHERE) if x > 255)
    shape = [0xFF, 0xFF, 0xFF] + [0x80, 0, 0] * 20
    out = ["; where.asm -- chapter 3: eight sprites shaped like a corner, each at an",
           "; (X, Y) of its own, in a colour of its own. A photograph says where the",
           "; corner's top-left pixel lands; meas03.py compares it with X and Y.",
           HEAD,
           asm_line("start", "sei", ""),
           asm_line("", f"lda #{WHERE_BORDER}", f"the border {WHERE_BORDER}, grey"),
           asm_line("", "sta BORDER", ""),
           asm_line("", f"lda #{PAPER}", "the background white, the screen empty"),
           asm_line("", "sta BACKGROUND", ""),
           asm_line("", "ldx #0", ""),
           asm_line("", "lda #$20", ""),
           asm_line("-", "sta SCREEN,x", ""),
           asm_line("", "sta SCREEN + $100,x", ""),
           asm_line("", "sta SCREEN + $200,x", ""),
           asm_line("", "sta SCREEN + $2e8,x", ""),
           asm_line("", "inx", ""),
           asm_line("", "bne -", ""),
           asm_line("", "ldx #62", f"the shape, at ${WHERE_BLOCK * 64:04x}: block {WHERE_BLOCK}"),
           asm_line("-", "lda shape,x", ""),
           asm_line("", f"sta {WHERE_BLOCK} * 64,x", ""),
           asm_line("", "dex", ""),
           asm_line("", "bpl -", ""),
           asm_line("", "ldx #7", "the eight: pointer, colour"),
           asm_line("-", f"lda #{WHERE_BLOCK}", ""),
           asm_line("", "sta SCREEN + $3f8,x", ""),
           asm_line("", "lda colours,x", ""),
           asm_line("", "sta SP0COL,x", ""),
           asm_line("", "dex", ""),
           asm_line("", "bpl -", ""),
           asm_line("", "ldx #15", "X and Y, low eight bits"),
           asm_line("-", "lda places,x", ""),
           asm_line("", "sta SP0X,x", ""),
           asm_line("", "dex", ""),
           asm_line("", "bpl -", ""),
           asm_line("", f"lda #%{msb:08b}", "the ninth bit of X"),
           asm_line("", "sta MSIGX", ""),
           asm_line("", "lda #$ff", "all eight on"),
           asm_line("", "sta SPENA", ""),
           asm_line("", "jmp *", ""),
           "",
           "places"]
    for x, y, c in WHERE:
        out.append(asm_line("", f"!byte {x & 0xFF}, {y}", f"X = {x}, Y = {y}"))
    out.append(asm_line("colours", "!byte " + ", ".join(str(c) for x, y, c in WHERE), ""))
    out.append("shape                           ; a corner: the top row and the left column")
    assert len(shape) == 63
    for i in range(0, 63, 21):
        out.append("        !byte " + ", ".join(f"${v:02x}" for v in shape[i:i + 21]))
    return "\n".join(out) + "\n"


STEPS = len(count_block()) - 1                # the first frame skips INC counter+1


def monitor_txt():
    return "r\nio d000\nm 0400 0427\nx\n"


def stopwatch_txt():
    return f"sw reset\nz {STEPS:x}\nsw\nr\nx\n"


PROGRAMS = ["lab", "lab_text", "where"]


def sources():
    return {"lab.asm": lab(), "lab_text.asm": lab("!text"), "where.asm": where(),
            "monitor.txt": monitor_txt(), "stopwatch.txt": stopwatch_txt()}


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, text in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(text)


if __name__ == "__main__":
    main()
