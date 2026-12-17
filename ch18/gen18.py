#!/usr/bin/env python3
"""gen18.py -- the sources of chapter 18, "How far BASIC can go: POKEs per
frame, TI, and where it stops".

    python3 gen18.py

Then petcat and ACME:

    petcat -w2 -o forms_bas.prg -- forms.bas     (and so on for each .bas)
    acme -f cbm -o clear.prg clear.asm

No source of this chapter is written by hand. Every BASIC program ends its
work with five POKEs into five bytes that nothing else uses, $CFF0-$CFF4:
the marks. (Not zero page: the KERNAL clears it at power-on, and the monitor
would see those stores too.) The monitor watches them, and saves the RAM at the
first, Color RAM at the third, the VIC-II's registers at the fourth and CIA
2's ports at the fifth, as the `done` labels of the machine-code chapters
do. The programs:

    forms.bas    18.1: an empty FOR loop, then a hundred POKEs in four forms
                 (numbers, variables, an integer variable for the value,
                 variables made late; an integer cannot hold 53280); each
                 loop timed with TI, and the five counts printed
    glide.bas    18.2: a sprite moved one pixel by each turn of a FOR loop,
                 as fast as BASIC goes
    synced.bas   the same loop with two WAITs on bit 7 of $D011: one step
                 a frame, in the lower border
    chars.bas    a character moved along a row: two POKEs a step
    bitmap.bas   18.3: chapter 11's bitmap from BASIC: the colours, the
                 clear, a line through 2^, a line through a table; each
                 timed with TI and kept in a variable
    frame.bas    18.4: a bar in the border, after two WAITs: once a frame
    bar.bas      Where it breaks: a bar on line 100, waited for with PEEK
    mixed.bas    18.5: the clear in machine code, read from DATA and called
                 with SYS; the lines as before
    clear.asm    the machine code of mixed.bas: chapter 11's clear, at $C000

After forms.bas every POKE that repeats takes variables, as 18.1 advises.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "ch08"))
sys.path.insert(0, os.path.join(ROOT, "ch11"))
import gen08 as G8              # noqa: E402
import gen11 as G11             # noqa: E402

V = 53248                       # the VIC-II
BORDER = 53280
MARKS = [0xCFF0 + k for k in range(5)]   # $CFF0-$CFF4: nothing else stores there, and
                                         # the KERNAL's test of the RAM stops at $A000
HUNDRED = 100

# --- 18.1 ---------------------------------------------------------------------------------
# the four forms of the same POKE, and what each loop is called on the screen
FORMS = [("empty", "", "an empty loop"),
         ("numbers", "poke 53280,1", "poke 53280,1"),
         ("variables", "poke b,c", "poke b,c"),
         ("integers", "poke b,c%", "poke b,c%"),
         ("late", "poke z1,z2", "poke z1,z2")]
FILLERS = ["a", "d", "e", "f", "g", "h", "j", "k", "l", "m",
           "n", "o", "p", "q", "r", "s", "u", "w", "x", "y"]

# --- 18.2 ---------------------------------------------------------------------------------
BLOCK = 13                      # the sprite's shape: block 13, $0340, the cassette buffer
SPRITE_Y = 120                  # rows on lines 121-141
X_FIRST, X_LAST = 24, 255
ROW = 10                        # chars.bas: the row the ball runs along
BALL = 81                       # the screen code of a ball
SPACE = 32

# --- 18.3 ---------------------------------------------------------------------------------
INK = 16                        # white ink, black paper: $10
BITMAP = 8192
LINE_A = ((0, 0), (319, 199))   # through 2^
LINE_B = ((0, 199), (319, 0))   # through a table

# --- 18.4 and Where it breaks ---------------------------------------------------------------
WHITE = 1                       # the bar: the brightest grey in print
RASTER_HIGH = 53265             # $D011: bit 7 is bit 8 of the raster line
RASTER = 53266                  # $D012
BAR_LINE = 100

# --- the machine code of 18.5 ---------------------------------------------------------------
ML_AT = 0xC000


def marks(n):
    return f"{n} " + ":".join(f"poke {a},0" for a in MARKS)


def program(name, what, rows, hold=True):
    """numbered lines: 10 the REM, then 20, 30...; the marks, and a GOTO
    that holds the picture, if hold"""
    out = [f"10 rem {name}.bas -- chapter 18: {what}"]
    n = 20
    for r in rows:
        out.append(f"{n} {r}")
        n += 10
    if hold:
        out.append(marks(n))
        out.append(f"{n + 10} goto {n + 10}")
    return out


def text(rows):
    return "\n".join(rows) + "\n"


def forms_bas():
    rows = ["i=0:t=0:b=53280:c=1:c%=1",
            ":".join(f"{v}=0" for v in FILLERS[:10]),
            ":".join(f"{v}=0" for v in FILLERS[10:]),
            "z1=53280:z2=1"]
    for k, (_n, form, _s) in enumerate(FORMS):
        body = f"{form}:" if form else ""
        rows.append(f"t=ti:for i=1 to {HUNDRED}:{body}next:r{k}=ti-t")
    rows.append(f'print chr$(147)"forms.bas: {HUNDRED} of each, in jiffies"')
    for k, (_n, _f, shown) in enumerate(FORMS):
        rows.append(f'print "{shown:<15}";r{k}')
    return text(program("forms", "what a poke costs, form by form", rows))


def sprite_rows():
    return [f"v={V}:x=0:d={RASTER_HIGH}:h=128:for i={64 * BLOCK} to {64 * BLOCK + 62}:"
            "poke i,255:next",
            f"poke 2040,{BLOCK}:poke v+39,1:poke v+1,{SPRITE_Y}:poke v,{X_FIRST}:"
            "poke v+16,0:poke v+21,1"]


def glide_bas():
    rows = program("glide", "a sprite moved by a loop, as fast as basic goes",
                   sprite_rows(), hold=False)
    n = 20 + 10 * 2
    rows.append(marks(n))
    rows.append(f"{n + 10} for x={X_FIRST} to {X_LAST}:poke v,x:next:goto {n + 10}")
    return text(rows)


def synced_bas():
    rows = program("synced", "the same loop, a step a frame", sprite_rows(), hold=False)
    n = 20 + 10 * 2
    rows.append(marks(n))
    rows.append(f"{n + 10} for x={X_FIRST} to {X_LAST}:wait d,h:poke v,x:wait d,h,h:next:"
                f"goto {n + 10}")
    return text(rows)


def chars_bas():
    s = 1024 + 40 * ROW
    rows = program("chars", "a character moved along a row, two pokes a step",
                   [f"print chr$(147):s={s}:c=0:o={BALL}:e={SPACE}"], hold=False)
    rows.append(marks(30))
    rows.append("40 for c=0 to 38:poke s+c+1,o:poke s+c,e:next:poke s+39,e:goto 40")
    return text(rows)


def colours_rows():
    return [f"poke 53280,11:for i=1024 to 2023:poke i,{INK}:next"]


def bitmap_on():
    return "poke 53272,24:poke 53265,59"


def lines_rows():
    (ax0, ay0), (ax1, ay1) = LINE_A
    (bx0, by0), (bx1, by1) = LINE_B
    assert ax0 == bx0 == 0 and ax1 == bx1 == 319 and ay0 == by1 == 0 and ay1 == by0 == 199
    return ["t=ti:for x=0 to 319:y=int(x*199/319)",
            f"a={BITMAP}+(y and 248)*40+(x and 504)+(y and 7)",
            "poke a,peek(a) or 2^(7-(x and 7)):next:t2=ti-t",
            "dim p(7):for i=0 to 7:p(i)=2^(7-i):next",
            "t=ti:for x=0 to 319:y=199-int(x*199/319)",
            f"a={BITMAP}+(y and 248)*40+(x and 504)+(y and 7)",
            "poke a,peek(a) or p(x and 7):next:t3=ti-t"]


def bitmap_bas():
    rows = (colours_rows() + [bitmap_on(),
                              f"t=ti:for i={BITMAP} to {BITMAP + 7999}:poke i,0:next:t1=ti-t"]
            + lines_rows())
    return text(program("bitmap", "chapter 11's picture from basic", rows))


def clear_asm():
    L = ["; clear.asm -- chapter 18: chapter 11's clear, at $C000, for mixed.bas.",
         "; gen18.py turns its bytes into the DATA lines of mixed.bas; SYS 49152",
         "; clears the bitmap at $2000. It changes A and X, and nothing else.",
         "", "        * = $c000"]
    L += G11.clear_routine("clear", G11.BITMAP).strip("\n").splitlines()
    return "\n".join(L) + "\n"


def clear_bytes():
    """the bytes ACME makes of clear.asm, without the load address"""
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "clear.asm")
        out = os.path.join(td, "clear.prg")
        open(src, "w").write(clear_asm())
        subprocess.run(["acme", "-f", "cbm", "-o", out, src], check=True)
        data = open(out, "rb").read()
    assert data[:2] == bytes([ML_AT & 255, ML_AT >> 8])
    return list(data[2:])


def mixed_bas():
    code = clear_bytes()
    rows = colours_rows() + [
        f"t=ti:for i=0 to {len(code) - 1}:read d:poke {ML_AT}+i,d:next:t0=ti-t",
        bitmap_on(),
        f"t=ti:sys {ML_AT}:t1=ti-t"] + lines_rows()
    out = program("mixed", "the clear in machine code, from data", rows)
    for k in range(0, len(code), 16):
        out.append(f"{1000 + 10 * (k // 16)} data " + ",".join(str(b) for b in code[k:k + 16]))
    return text(out)


def frame_bas():
    rows = program("frame", "a bar after two waits: once a frame",
                   [f"print chr$(147):b={BORDER}:d={RASTER_HIGH}:h=128:r={WHITE}:k=0:poke b,k"], hold=False)
    rows.append(marks(30))
    rows.append("40 wait d,h:wait d,h,h")
    rows.append("50 poke b,r:poke b,k:goto 40")
    return text(rows)


def bar_bas():
    rows = program("bar", f"a bar on line {BAR_LINE}, waited for with peek",
                   [f"print chr$(147):b={BORDER}:d={RASTER}:l={BAR_LINE}:r={WHITE}:k=0:poke b,k"], hold=False)
    rows.append(marks(30))
    rows.append("40 if peek(d)<>l then 40")
    rows.append("50 poke b,r:poke b,k:goto 40")
    return text(rows)


BASIC = ["forms", "glide", "synced", "chars", "bitmap", "frame", "bar", "mixed"]
PROGRAMS = ["clear"]            # assembled by ACME


def sources():
    out = {"forms.bas": forms_bas(), "glide.bas": glide_bas(), "synced.bas": synced_bas(),
           "chars.bas": chars_bas(), "bitmap.bas": bitmap_bas(), "mixed.bas": mixed_bas(),
           "frame.bas": frame_bas(), "bar.bas": bar_bas(), "clear.asm": clear_asm()}
    for name, src in out.items():
        if name.endswith(".bas"):
            for line in src.splitlines():
                assert len(line) <= 80, (name, line)
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
