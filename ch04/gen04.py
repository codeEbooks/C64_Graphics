#!/usr/bin/env python3
"""gen04.py -- writes the sources of chapter 4, "Hello, VIC".

    python3 gen04.py

No source of this chapter is written by hand. It writes:

    hello.bas       four POKEs as a BASIC program: the border, the background,
                    a character, and the character's colour
    hello.asm       the same four writes in machine code
    pokes.bas       two POKEs and a GOTO, as fast as BASIC goes: the border
                    shows what one POKE costs
    sprite.bas      the first sprite, from BASIC: its shape from DATA
    sprite.asm      the same sprite in machine code
    bar.asm         the first raster bar: wait for a line by reading $D012,
                    change the colours, wait for another line, change them back
    bar_irq.asm     the same bar with the interrupts left on
    bar_twice.asm   the bar moved into the top border: Where it breaks
    bar_top.asm     the same bar, waiting for the ninth bit of the line as well
    watch_*.txt     what VICE's monitor is told to watch for cap04.py

Then ACME and petcat:

    acme -f cbm -o hello.prg hello.asm          (and so on for each .asm)
    petcat -w2 -o hello_bas.prg -- hello.bas    (and so on for each .bas)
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

# what the reader types at READY in 4.1, one line at a time
TYPED = ["poke 53280,0", "poke 53281,1", "poke 1024,1"]
# the same question after a clear screen: the cursor's colour red (646 holds
# it), the background black, then CLR, then the letter A: which colour does
# each KERNAL give the cell?
CLEARED = ["poke 646,2", "poke 53281,0", "print chr$(147)", "poke 1024,1"]
# hello: the border black, the background white, the letter A (screen code 1)
# in the top-left cell, and black for that cell in Color RAM
HELLO = [(53280, 0, "BORDER", "the border: black"),
         (53281, 1, "BACKGROUND", "the background: white"),
         (1024, 1, "SCREEN", "the top-left cell: screen code 1, the letter A"),
         (55296, 0, "COLRAM", "its colour, in Color RAM: black")]

# the first sprite: a speech bubble that says HI, 24 x 21 pixels
SHAPE = ["..####################..",
         ".#....................#.",
         "#......................#",
         "#..##....##...######...#",
         "#..##....##...######...#",
         "#..##....##.....##.....#",
         "#..##....##.....##.....#",
         "#..########.....##.....#",
         "#..########.....##.....#",
         "#..##....##.....##.....#",
         "#..##....##.....##.....#",
         "#..##....##...######...#",
         "#..##....##...######...#",
         "#......................#",
         ".#....................#.",
         "..#######...###########.",
         "........#..#............",
         "........#.#.............",
         "........##..............",
         "........#...............",
         "........................"]
SPRITE_BLOCK = 13                  # the shape at 13 * 64 = 832, $0340
SPRITE_X, SPRITE_Y = 172, 140      # sprite 0's place
SPRITE_COLOUR = 1                  # white

# the bar: wait for line TOP, change both colours, wait for BOTTOM, change back
BAR_COLOUR = 1                     # white
BORDER_AT_START, BACKGROUND_AT_START = 14, 6   # light blue and blue, after power-on
TOP, BOTTOM = 150, 170             # in the window: lines 56-255 are seen once a frame
TWICE_TOP, TWICE_BOTTOM = 18, 30   # in the top border: lines 274-286 have the same low bits


def shape_bytes():
    assert len(SHAPE) == 21 and all(len(r) == 24 for r in SHAPE)
    out = []
    for r in SHAPE:
        bits = int(r.replace("#", "1").replace(".", "0"), 2)
        out += [bits >> 16, (bits >> 8) & 255, bits & 255]
    return out


def asm_line(label, ins, comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


# --- BASIC ----------------------------------------------------------------
def hello_bas():
    rows = ["10 rem hello.bas -- chapter 4: four pokes, as a program"]
    rows += [f"{20 + 10 * k} poke {a},{v}" for k, (a, v, _, _) in enumerate(HELLO)]
    return "\n".join(rows) + "\n"


def pokes_bas():
    return ("10 rem pokes.bas -- chapter 4: two pokes and a goto, over and over\n"
            "20 poke 53280,0: poke 53280,1: goto 20\n")


def data_lines(values, first, per=16):
    rows = []
    for k in range(0, len(values), per):
        rows.append(f"{first + 10 * (k // per)} data " + ",".join(str(v) for v in values[k:k + per]))
    return rows


def sprite_bas():
    at = SPRITE_BLOCK * 64
    rows = ["10 rem sprite.bas -- chapter 4: the first sprite, from basic",
            "20 v=53248",
            f"30 for i=0 to 62: read b: poke {at}+i,b: next",
            f"40 poke 2040,{SPRITE_BLOCK}",
            f"50 poke v,{SPRITE_X}: poke v+1,{SPRITE_Y}",
            f"60 poke v+39,{SPRITE_COLOUR}",
            "70 poke v+21,1",
            "80 end"]
    rows += data_lines(shape_bytes(), 100)
    return "\n".join(rows) + "\n"


# --- machine code ---------------------------------------------------------
def hello_asm():
    out = ["; hello.asm -- chapter 4: the four POKEs of hello.bas, in machine code.",
           "; Each is an LDA of the value and an STA to the address.",
           HEAD]
    for k, (a, v, name, what) in enumerate(HELLO):
        out += [asm_line("start" if k == 0 else "", f"lda #{v}", what),
                asm_line("", f"sta {name}", f"${a:04x}, {a}")]
    out.append(asm_line("", "rts", "back to BASIC: READY."))
    return "\n".join(out) + "\n"


def sprite_asm():
    at = SPRITE_BLOCK * 64
    data = shape_bytes()
    out = ["; sprite.asm -- chapter 4: the sprite of sprite.bas, in machine code.",
           HEAD,
           asm_line("start", "ldx #62", f"63 bytes of shape, to ${at:04x}, {at}"),
           asm_line("-", "lda shape,x", ""),
           asm_line("", f"sta ${at:04x},x", ""),
           asm_line("", "dex", ""),
           asm_line("", "bpl -", ""),
           asm_line("", f"lda #{SPRITE_BLOCK}", f"the pointer: block {SPRITE_BLOCK}"),
           asm_line("", "sta SCREEN + $3f8", "$07f8, 2040"),
           asm_line("", f"lda #{SPRITE_X}", "X"),
           asm_line("", "sta SP0X", ""),
           asm_line("", f"lda #{SPRITE_Y}", "Y"),
           asm_line("", "sta SP0Y", ""),
           asm_line("", f"lda #{SPRITE_COLOUR}", "the colour: white"),
           asm_line("", "sta SP0COL", ""),
           asm_line("", "lda #1", "sprite 0 on"),
           asm_line("", "sta SPENA", ""),
           asm_line("", "rts", ""),
           "",
           "shape                           ; 21 rows of 3 bytes"]
    for i in range(0, 63, 9):
        out.append("        !byte " + ", ".join(f"${v:02x}" for v in data[i:i + 9]))
    return "\n".join(out) + "\n"


def wait(label, line, ninth):
    """wait until the beam is on `line`; with `ninth`, also until bit 7 of
    $D011, the ninth bit of the line, is 0. (Not "top": with !cpu 6510, ACME
    takes TOP for the name of an instruction.)"""
    out = [asm_line(label, "lda RASTER", "the line, low eight bits"),
           asm_line("", f"cmp #{line}", ""),
           asm_line("", f"bne {label}", "not yet: read it again")]
    if ninth:
        out += [asm_line("", "bit CTRL1", "bit 7: the ninth bit of the line"),
                asm_line("", f"bmi {label}", f"1: this is line {line} + 256")]
    return out


def bar_asm(name, top, bottom, sei=True, ninth=False):
    what = {"bar": "the first raster bar.",
            "bar_irq": "the bar of bar.asm, with the interrupts left on.",
            "bar_twice": "the bar moved into the top border.",
            "bar_top": "the bar in the top border, with the ninth bit."}[name]
    out = [f"; {name}.asm -- chapter 4: {what}",
           f"; Wait for line {top}, change the border and the background to white,",
           f"; wait for line {bottom}, change them back; and again, for ever.",
           HEAD]
    out.append(asm_line("start", "sei" if sei else "nop",
                        "no interrupts" if sei else "the interrupts stay on"))
    out += wait("bar_on", top, ninth)
    out += [asm_line("", f"lda #{BAR_COLOUR}", "the bar: white"),
            asm_line("", "sta BORDER", ""),
            asm_line("", "sta BACKGROUND", "")]
    out += wait("bar_off", bottom, ninth)
    out += [asm_line("", f"lda #{BORDER_AT_START}", "the colours of power-on"),
            asm_line("", "sta BORDER", ""),
            asm_line("", f"lda #{BACKGROUND_AT_START}", ""),
            asm_line("", "sta BACKGROUND", ""),
            asm_line("", "jmp bar_on", "")]
    return "\n".join(out) + "\n"


BARS = {"bar": (TOP, BOTTOM, True, False), "bar_irq": (TOP, BOTTOM, False, False),
        "bar_twice": (TWICE_TOP, TWICE_BOTTOM, True, False),
        "bar_top": (TWICE_TOP, TWICE_BOTTOM, True, True)}

# what the monitor watches. `watch store` stops the C64 at every write to an
# address, `break exec` every time the processor gets to one: $0810 is where
# every program of the book starts, $EA31 the KERNAL's interrupt routine. At
# each stop VICE prints the line, the cycle and its clock; with no more
# commands to read, the monitor lets the C64 go on.
WATCH = {"hello": ["watch store d020", "watch store d021", "watch store 0400", "watch store d800"],
         "sprite": ["watch store 0340", "watch store 037e", "watch store d015"],
         "pokes": ["watch store d020", "break exec ea31"],
         "bar": ["break exec 0810", "watch store d020", "watch store d021"],
         "bar_irq": ["break exec 0810", "watch store d020", "watch store d021", "break exec ea31"]}


def watch_txt(name):
    return "".join(c + "\n" for c in WATCH[name]) + "x\n"


PROGRAMS = ["hello", "sprite", *BARS]           # assembled by ACME
BASIC = ["hello", "pokes", "sprite"]            # tokenized by petcat: NAME_bas.prg


def sources():
    out = {"hello.bas": hello_bas(), "pokes.bas": pokes_bas(), "sprite.bas": sprite_bas(),
           "hello.asm": hello_asm(), "sprite.asm": sprite_asm()}
    for name, args in BARS.items():
        out[name + ".asm"] = bar_asm(name, *args)
    for name in WATCH:
        out[f"watch_{name}.txt"] = watch_txt(name)
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, text in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(text)


if __name__ == "__main__":
    main()
