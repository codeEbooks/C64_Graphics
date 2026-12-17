#!/usr/bin/env python3
"""genF.py -- the sources of appendix F, "VIC-II graphics from BASIC".

    python3 genF.py

Then petcat, for each program:

    petcat -w2 -o ready_bas.prg -- ready.bas     (and so on)

Five BASIC programs, none written by hand. As in chapter 18, every one ends
its work with five POKEs into $CFF0-$CFF4, the marks, and the monitor saves
the RAM at the first (capF.py). What a program found it leaves in the RAM
from 49152 ($C000) on, where BASIC keeps nothing:

    ready.bas    PEEKs the VIC-II's 47 registers, and a few addresses of the
                 KERNAL's and of the CIAs that BASIC programs POKE, as RUN
                 finds them
    recipes.bas  the recipes of the appendix, one after another: after each,
                 the 47 registers and the same addresses again, 64 bytes a
                 recipe, so that measF.py sees what each one changed
    codes.bas    the 256 screen codes in a grid of 16 by 16, with the
                 numbers of the rows and the columns: capitals and graphics
    codes2.bas   the same with lower case and capitals
    ctrl.bas     what PRINT does with each of the 64 control codes (0-31,
                 128-159), each printed alone from the same state, and the
                 screen code PRINT leaves for every other code, plain and
                 reversed
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

MARKS = [0xCFF0 + k for k in range(5)]   # chapter 18's marks
OUT = 49152                     # where the programs leave what they found
PROGRAMS = ["ready", "recipes", "codes", "codes2", "ctrl"]
SCREEN, COLRAM = 1024, 55296
VIC = 53248
REGS = 47                       # $D000-$D02E
# the addresses beside the VIC-II's that BASIC programs POKE: the port, the
# KERNAL's colour, the page of its screen and its shift lock, sprite 0's
# pointer, and CIA 2's port A and its directions
OTHER = [1, 646, 648, 657, 2040, 56576, 56578]
SNAP = 64                       # recipes.bas: bytes a recipe

# --- recipes: what, the BASIC, and the bits it must change: (address, mask,
# value). Each is tested in this order, the state left by the ones before.
RECIPES = [
    ("the border, colour 2", "poke 53280,2", [(53280, 0x0F, 2)]),
    ("the background, colour 7", "poke 53281,7", [(53281, 0x0F, 7)]),
    ("the colour PRINT writes in, 0", "poke 646,0", [(646, 0xFF, 0)]),
    ("the screen off", "poke 53265,peek(53265) and 239", [(53265, 0x10, 0)]),
    ("the screen on", "poke 53265,peek(53265) or 16", [(53265, 0x10, 0x10)]),
    ("24 rows", "poke 53265,peek(53265) and 247", [(53265, 0x08, 0)]),
    ("25 rows", "poke 53265,peek(53265) or 8", [(53265, 0x08, 0x08)]),
    ("38 columns", "poke 53270,peek(53270) and 247", [(53270, 0x08, 0)]),
    ("40 columns", "poke 53270,peek(53270) or 8", [(53270, 0x08, 0x08)]),
    ("lower case and capitals", "poke 53272,23", [(53272, 0xFE, 22)]),
    ("capitals and graphics", "poke 53272,21", [(53272, 0xFE, 20)]),
    ("multicolour text on", "poke 53270,peek(53270) or 16", [(53270, 0x10, 0x10)]),
    ("multicolour text off", "poke 53270,peek(53270) and 239", [(53270, 0x10, 0)]),
    ("extended background on", "poke 53265,peek(53265) or 64", [(53265, 0x40, 0x40)]),
    ("extended background off", "poke 53265,peek(53265) and 191", [(53265, 0x40, 0)]),
    ("a bitmap at 8192", "poke 53265,peek(53265) or 32:poke 53272,peek(53272) or 8",
     [(53265, 0x20, 0x20), (53272, 0x08, 0x08)]),
    ("text again", "poke 53265,peek(53265) and 223:poke 53272,peek(53272) and 247",
     [(53265, 0x20, 0), (53272, 0x08, 0)]),
    ("characters from RAM at 12288", "poke 53272,(peek(53272) and 240) or 12",
     [(53272, 0x0E, 12)]),
    ("the screen at 3072, for the KERNAL too", "poke 53272,(peek(53272) and 15) or 48:"
     "poke 648,12", [(53272, 0xF0, 48), (648, 0xFF, 12)]),
    ("the screen and the characters as at power-on", "poke 53272,21:poke 648,4",
     [(53272, 0xFE, 20), (648, 0xFF, 4)]),
    ("bank 1, 16384-32767", "poke 56576,(peek(56576) and 252) or 2", [(56576, 0x03, 2)]),
    ("bank 0 again", "poke 56576,(peek(56576) and 252) or 3", [(56576, 0x03, 3)]),
    ("sprite 0's shape from block 13, 832", "poke 2040,13", [(2040, 0xFF, 13)]),
    ("sprite 0 at x 172, y 140", "poke 53248,172:poke 53249,140",
     [(53248, 0xFF, 172), (53249, 0xFF, 140)]),
    ("sprite 0 on", "poke 53269,peek(53269) or 1", [(53269, 0x01, 1)]),
    ("sprite 0's colour, 2", "poke 53287,2", [(53287, 0x0F, 2)]),
    ("sprite 0 past x 255", "poke 53264,peek(53264) or 1", [(53264, 0x01, 1)]),
    ("sprite 0 twice as wide and tall", "poke 53277,peek(53277) or 1:"
     "poke 53271,peek(53271) or 1", [(53277, 0x01, 1), (53271, 0x01, 1)]),
    ("sprite 0 in multicolour", "poke 53276,peek(53276) or 1", [(53276, 0x01, 1)]),
    ("the sprites' two shared colours", "poke 53285,7:poke 53286,8",
     [(53285, 0x0F, 7), (53286, 0x0F, 8)]),
    ("sprite 0 behind the text", "poke 53275,peek(53275) or 1", [(53275, 0x01, 1)]),
    ("sprite 0 off", "poke 53269,peek(53269) and 254", [(53269, 0x01, 0)]),
]

# --- formulas: what, and the BASIC that works it out. measF.py evaluates
# each for every value of $D018, every bank, every pixel, and compares it
# with tools/vicmem.py, the model every chapter's photographs agreed with.
# b is the bank, s the screen, m the bitmap, as the earlier rows set them.
FORMULAS = [
    ("the VIC-II's bank, 0-3", "b=3-(peek(56576) and 3)"),
    ("the screen", "s=16384*b+64*(peek(53272) and 240)"),
    ("the characters", "16384*b+1024*(peek(53272) and 14)"),
    ("the bitmap", "m=16384*b+1024*(peek(53272) and 8)"),
    ("row r, column c of the screen", "s+40*r+c"),
    ("its colour, in Color RAM", "55296+40*r+c"),
    ("sprite n's shape", "16384*b+64*peek(s+1016+n)"),
    ("the byte of pixel x, y", "m+(y and 248)*40+(x and 504)+(y and 7)"),
    ("its bit", "2^(7-(x and 7))"),
    ("multicolour, x from 0 to 159: the byte of x, y", "m+(y and 248)*40+(x and 252)*2+(y and 7)"),
    ("its two bits, for colour k", "k*4^(3-(x and 3))"),
]

# --- the screen codes: the grid's place on the screen
TITLE_ROW, HEAD_ROW, ROW0, COL0, LABEL_COL = 1, 3, 4, 5, 1
INK, PAPER, FRAME = 0, 1, 12    # black on white, a grey border, as chapter 8
SETS = {"codes": (21, "capitals and graphics"), "codes2": (23, "lower case and capitals")}

# --- ctrl.bas
CTRL = list(range(0, 32)) + list(range(128, 160))
# each code is printed twice, on a screen just cleared, from two states:
# capitals, case switch free, reverse off; then lower case, switch locked,
# reverse on. The colour is 16 in both, a value no colour code stores, so
# that every one shows.
START = [[147, 146, 142, 9], [147, 18, 14, 8]]
START_COLOUR = 16
REC = 16                        # bytes a code
ROW, COL = 10, 10               # where the cursor is when a code is printed
FILL = 7                        # letters A-G around it
BEFORE = 3                      # of which left of the cursor: A-C, the cursor on D
# colour, reverse, set, lock, row, column, quote mode, inserts to come
STATE = [646, 199, 53272, 657, 214, 211, 212, 216]
PASS = REC * (len(CTRL) + 1)    # bytes a pass: the codes, then nothing printed
PRINTED = OUT + 2 * 1280        # the screen codes PRINT left, plain then reversed
assert REC == len(STATE) + 1 + FILL
assert OUT + len(START) * PASS <= PRINTED and PRINTED + 512 <= MARKS[0]


def marks(n):
    return f"{n} " + ":".join(f"poke {a},0" for a in MARKS)


def program(name, what, rows):
    """numbered lines: 10 the REM, then 20, 30...; the marks, and a GOTO
    that holds the picture"""
    out = [f"10 rem {name}.bas -- appendix f: {what}"]
    n = 20
    for r in rows:
        out.append(f"{n} {r}")
        n += 10
    out.append(marks(n))
    out.append(f"{n + 10} goto {n + 10}")
    for line in out:
        assert len(line) <= 80, line          # what the screen editor takes
    return "\n".join(out) + "\n"


def ready_bas():
    other = OUT + SNAP
    return program("ready", "what peek finds after run", [
        f"for i=0 to {REGS - 1}:poke {OUT}+i,peek({VIC}+i):next",
        f"for i=0 to {len(OTHER) - 1}:read a:poke {other}+i,peek(a):next",
        "data " + ",".join(str(a) for a in OTHER)])


def recipes_bas():
    rows = [f"dim x({len(OTHER) - 1}):for i=0 to {len(OTHER) - 1}:read x(i):next",
            "data " + ",".join(str(a) for a in OTHER),
            "k=0:gosub 900"]
    for _what, basic, _eff in RECIPES:
        rows.append(f"{basic}:gosub 900")
    src = program("recipes", "the recipes, and what each one changed", rows)
    sub = [f"900 s={OUT}+{SNAP}*k:for i=0 to {REGS - 1}:poke s+i,peek({VIC}+i):next",
           f"910 for i=0 to {len(OTHER) - 1}:poke s+{REGS}+i,peek(x(i)):next:k=k+1:return"]
    for line in sub:
        assert len(line) <= 80, line
    assert len(RECIPES) + 1 <= (MARKS[0] - OUT) // SNAP
    return src + "\n".join(sub) + "\n"


def codes_bas(name):
    value, what = SETS[name]
    head = SCREEN + 40 * HEAD_ROW + COL0
    label = SCREEN + 40 * ROW0 + LABEL_COL
    cell = SCREEN + 40 * ROW0 + COL0
    return program(name, f"the 256 screen codes, {what}", [
        f"poke 53280,{FRAME}:poke 53281,{PAPER}:poke 646,{INK}:poke 53272,{value}",
        'print chr$(147)" screen code = row + column":h$="0123456789abcdef"',
        "for i=0 to 15:d=asc(mid$(h$,i+1,1)) and 63",
        f"poke {head}+2*i,d:poke {label}+40*i,d:poke {label + 1}+40*i,48",
        f"for j=0 to 15:poke {cell}+40*i+2*j,16*i+j:next:next"])


def ctrl_bas():
    at = SCREEN + 40 * ROW + COL - BEFORE
    start = [f"r$({m})=" + "+".join(f"chr$({c})" for c in codes)
             for m, codes in enumerate(START)]
    start[0] = f"dim r$({len(START) - 1}):" + start[0]
    return program("ctrl", "what print does with each code", start + [
        f"for m=0 to {len(START) - 1}:for n=0 to {len(CTRL)}:p=n-96*(n>31)",
        f'poke 212,0:poke 216,0:print r$(m);:poke 646,{START_COLOUR}',
        f"for i=0 to {FILL - 1}:poke {at}+i,i+1:next:poke {SCREEN},1",
        f"poke 781,{ROW}:poke 782,{COL}:poke 783,0:sys 65520",
        f"if n<{len(CTRL)} then print chr$(p);",
        f"a={OUT}+{PASS}*m+{REC}*n:restore:for i=0 to {len(STATE) - 1}:read b",
        "poke a+i,peek(b):next:data " + ",".join(str(x) for x in STATE),
        f"poke a+{len(STATE)},peek({SCREEN}):for i=0 to {FILL - 1}"
        f":poke a+{len(STATE) + 1}+i,peek({at}+i):next:next:next",
        f"s={PRINTED}:for p=32 to 255:if p>127 and p<160 then next",
        f"poke 212,0:print chr$(19)chr$(146)chr$(p);:poke s+p,peek({SCREEN})",
        f"poke 212,0:print chr$(19)chr$(18)chr$(p);:poke s+256+p,peek({SCREEN}):next"])


def sources():
    return {"ready.bas": ready_bas(), "recipes.bas": recipes_bas(),
            "codes.bas": codes_bas("codes"), "codes2.bas": codes_bas("codes2"),
            "ctrl.bas": ctrl_bas()}


def main():
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)
    print(len(PROGRAMS), "programs,", len(RECIPES), "recipes")


if __name__ == "__main__":
    main()
