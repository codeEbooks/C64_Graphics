#!/usr/bin/env python3
"""gen29.py -- the sources of chapter 29, "More than eight sprites:
multiplexing".

    python3 gen29.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The sprites' shapes are
worked out here from circles and lines and written to shapes.txt, which
tools/sprites.py turns into shapes.bin. game.asm is chapter 28's eight.asm,
taken from ../ch28/gen28.py, with the multiplexer added. It writes:

    reuse.asm       four sprites, each used again and again down the frame:
                    one with its new Y 21 lines on, one 20 lines on, one
                    whose Y is written as late as a whole line allows, and
                    one whose Y is written in the very line it must match,
                    later each frame
    mux16.asm       16, 24 and 32 objects on eight sprites: the objects
    mux24.asm       sorted by Y twice a frame, by insertion and by radix,
    mux32.asm       each sprite given to the next object as soon as it is
                    free, the interrupts grouped
    single24.asm    mux24.asm with an interrupt for every object
    crowd.asm       a band where more objects meet than there are sprites:
                    seven sprites shared, walked from the top one frame and
                    from the bottom the next; sprite 7 kept for the player
    zones.asm       32 objects in four zones of eight, no sorting
    game.asm        chapter 28's eight directions and panel, with 16 objects
    lean32.asm      mux32.asm with the insertion sort alone
    hasty.asm       mux24.asm giving each sprite to its next object ten lines
                    too early: the objects come out cut (Where it breaks)

Every program counts its frames in `frames` ($02); chapter 29's photographs
use the count to save the memory and to watch the stores of one frame.
"""

import math
import os
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch28"))
import gen28 as G28             # noqa: E402

SCREEN = 0x0400
SET = 0x2000                    # an empty character set: the window is the background
MEMPTR_MUX = (SCREEN // 0x400) << 4 | (SET // 0x800) << 1
assert MEMPTR_MUX == 0x18
SHAPES_AT = 0x3C00              # blocks 240-244, in bank 0 with every screen of the chapter
FIRST_BLOCK = SHAPES_AT // 64
BORDER_COLOUR, PAPER = 15, 0    # light grey round black
FRAME_LINE = 251                # the frame's interrupt, below every object
CYC = 63

# --------------------------------------------------------------------------- the shapes

SHAPE_NAMES = ["orb", "ring", "diamond", "star", "ship"]


def _shape(name):
    rows = []
    for y in range(21):
        row = ""
        for x in range(24):
            dx, dy = x - 11.5, y - 10
            r2 = dx * dx + dy * dy
            if name == "orb":
                on = r2 <= 9.6 ** 2
            elif name == "ring":
                on = 6.4 ** 2 <= r2 <= 9.6 ** 2
            elif name == "diamond":
                on = abs(dx) / 11.6 + abs(dy) / 10.6 <= 1
            elif name == "star":
                on = r2 <= 10.4 ** 2 and abs(dx) * abs(dy) <= 10
            else:                                   # the player's ship, nose up
                on = (abs(dx) <= (y + 1) * 0.45 and y <= 15) or (y >= 12 and abs(dx) <= 10.5
                                                                  and y <= 17 - abs(dx) // 3)
            row += "#" if on else "."
        rows.append(row)
    return rows


def shapes_text():
    out = ["; shapes.txt -- chapter 29: the objects' shapes, worked out by gen29.py from",
           "; circles and lines; blocks 240-244, $3C00-$3D3F in bank 0. A row is 24",
           "; characters, # for a bit at 1 and . for a bit at 0. tools/sprites.py turns it",
           "; into shapes.bin:", ";     python3 ../tools/sprites.py shapes.txt -o shapes.bin"]
    for k, name in enumerate(SHAPE_NAMES):
        out += ["", f"sprite {FIRST_BLOCK + k} {name}"] + _shape(name)
    return "\n".join(out) + "\n"


SHIP = FIRST_BLOCK + SHAPE_NAMES.index("ship")

# --------------------------------------------------------------------------- the programs

PROGRAMS = {
    "reuse": dict(kind="reuse",
                  what="four sprites used again and again down the frame: sprite 0 "
                       "given a Y 21 lines on, sprite 1 20 lines on, sprite 2 21 lines "
                       "on written a line before it is needed, sprite 3 21 lines on "
                       "written in the line itself, later each frame"),
    "mux16": dict(kind="mux", n=16, sorts=2,
                  what="16 objects on eight sprites: sorted by Y by insertion and by "
                       "radix, each sprite given to the next object as soon as it is "
                       "free, the interrupts grouped"),
    "mux24": dict(kind="mux", n=24, sorts=2,
                  what="24 objects on eight sprites: sorted by Y by insertion and by "
                       "radix, each sprite given to the next object as soon as it is "
                       "free, the interrupts grouped"),
    "mux32": dict(kind="mux", n=32, sorts=2,
                  what="32 objects on eight sprites: sorted by Y by insertion and by "
                       "radix, each sprite given to the next object as soon as it is "
                       "free, the interrupts grouped"),
    "lean32": dict(kind="mux", n=32, sorts=1,
                   what="mux32.asm without the radix sort and the check: the main "
                        "program's pass fits in a frame again"),
    "single24": dict(kind="mux", n=24, sorts=1, group=False,
                     what="mux24.asm with an interrupt for every object, never two "
                          "objects in one interrupt"),
    "crowd": dict(kind="mux", n=18, sorts=1, slots=7, walk="both", motion="crowd",
                  what="eleven objects in one band, seven sprites shared and sprite 7 "
                       "kept for the player: the objects chosen from the top one frame "
                       "and from the bottom the next"),
    "zones": dict(kind="zones",
                  what="32 objects in four zones of eight, each zone's sprites written "
                       "in one interrupt above it: no sorting"),
    "game": dict(kind="game", n=16, sorts=1, motion="game",
                 what="chapter 28's eight.asm, the map in eight directions over a "
                      "panel, with 16 objects on eight sprites; the copy of the "
                      "screen runs with the interrupts on"),
    "hasty": dict(kind="mux", n=24, sorts=1, lineoff=13,
                  what="mux24.asm giving each sprite to its next object ten lines "
                       "too early, while the beam still draws the one before: the "
                       "objects come out cut (Where it breaks)"),
}
LINEOFF = 23                    # an object's interrupt: this far below the Y before it
DEFAULTS = dict(sorts=2, slots=8, walk="up", group=True, lineoff=LINEOFF, motion="free")
for _p in PROGRAMS.values():
    if _p["kind"] in ("mux", "game"):
        for _k, _v in DEFAULTS.items():
            _p.setdefault(_k, _v)

MARGIN = 5                      # lines between an object's interrupt and its Y
GAP = LINEOFF + MARGIN          # a slot's next object: at least this far below
COLOURS = [1, 7, 3, 13, 10, 14, 15, 5, 8, 12, 4]     # the bright ones, on black

# zero page
ZP = dict(frames=0x02, tick=0x20, ready=0x21, cur=0x22, next=0x23, last=0x24, k=0x25,
          yy=0x26, jn=0x27, line=0x28, ob=0x29, msb=0x2A, nacc=0x2B, key=0x2C,
          keyy=0x2D, ii=0x2E, bad=0x2F, turn=0x30, ends=0x32, masks=0x34,
          tmp=0x36, dly=0x38, rec=0x50, wrec=0x52)
ZP_NOTES = dict(frames="one more each frame", tick="1: the frame's interrupt swapped the lists",
                ready="1: the list behind is built", cur="the list the interrupts read: 0 or 1",
                next="the next object's record in it", last="the end of its records",
                k="a place in the sorted order", yy="an object's Y", jn="an object chosen",
                line="its line", ob="an object", msb="$D010, built", nacc="objects chosen",
                key="insertion: the object moved", keyy="its Y", ii="its place",
                bad="places where the two sorts differ", turn="crowd.asm: 0 from the top, "
                "1 from the bottom", dly="reuse.asm: where sprite 3's wait starts",
                ends="each list's end: 8 x its objects", masks="each list's $D015",
                tmp="", rec="the list the interrupts read",
                wrec="the list being built")


def L(label, ins="", comment=""):
    return G28.L(label, ins, comment)


def head(name, what, zp):
    out = textwrap.wrap(f"{name}.asm -- chapter 29: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {BORDER_COLOUR}", "light grey")]
    for k in zp:
        out += [L(k, f"= ${ZP[k]:02x}", ZP_NOTES.get(k, ""))]
    return out


def count():
    return G28.count()


def push():
    return G28.push()


def pull():
    return G28.pull()


def arm(label, line, comment=""):
    return G28.arm(label, line, comment)


def stop_cias():
    return G28.stop_cias()


# --------------------------------------------------------------------------- reuse.asm

REUSE_X = [56, 120, 184, 248]
REUSE_COLOURS = [1, 7, 3, 13]
REUSE_Y0 = [50, 50, 56, 62]
REUSE_GAP = [21, 20, 21, 21]
REUSE_LAST = 228                # no copy below: its last line is 249, above the frame's line
SEPARATION = 3                  # lines between two of reuse.asm's interrupts


def reuse_copies(s):
    """the Ys sprite s is given in a frame, the first at the frame's interrupt"""
    out, y = [], REUSE_Y0[s]
    while y <= REUSE_LAST:
        out.append(y)
        y += REUSE_GAP[s]
    return out


def reuse_events():
    """(line, [(sprite, new Y)], late): each new Y written in a line of its own
    window; sprite 2 a line before the copy, sprite 3 in the copy's line, after
    a wait"""
    fixed, flexible = [], []
    for s in range(4):
        ys = reuse_copies(s)
        for a, b in zip(ys, ys[1:]):
            if s == 2:
                fixed.append((b - 1, s, b, False))
            elif s == 3:
                fixed.append((b, s, b, True))
            else:
                flexible.append((a + 1, b - 1, s, b))
    handlers = {}
    for line, s, y, late in sorted(fixed):
        assert all(abs(line - h) >= SEPARATION for h in handlers), line
        handlers[line] = ([(s, y)], late)
    for lo, hi, s, y in sorted(flexible):
        for h in sorted(handlers):
            if lo <= h <= hi and not handlers[h][1]:
                handlers[h][0].append((s, y))
                break
        else:
            line = next(ln for ln in range(lo, hi + 1)
                        if all(abs(ln - h) >= SEPARATION for h in handlers))
            handlers[line] = ([(s, y)], False)
    return [(ln, handlers[ln][0], handlers[ln][1]) for ln in sorted(handlers)]


def reuse_source():
    p = PROGRAMS["reuse"]
    zp = ["frames", "dly"]
    ev = reuse_events()
    out = head("reuse", p["what"], zp) + [""]
    out += stop_cias()
    out += [L("", "lda #$1b", "screen on, YSCROLL 3; bit 7, the ninth bit"),
            L("", "sta CTRL1", "of the interrupt's line, 0"),
            L("", f"lda #${MEMPTR_MUX:02x}", "SCREEN, and an empty set at $2000"),
            L("", "sta MEMPTR"),
            L("", "lda #BORDER_COLOUR"), L("", "sta BORDER"),
            L("", f"lda #{PAPER}"), L("", "sta BACKGROUND"),
            L("", "lda #0"), L("", "sta frames"),
            L("", "ldx #3", "four sprites, all orbs")]
    out += [L("-", f"lda #{FIRST_BLOCK}"), L("", "sta SCREEN+$3f8,x"),
            L("", "lda colours,x"), L("", "sta SP0COL,x"),
            L("", "txa"), L("", "asl"), L("", "tay"),
            L("", "lda xs,x"), L("", "sta SP0X,y"),
            L("", "lda ys,x"), L("", "sta SP0Y,y"),
            L("", "dex"), L("", "bpl -"),
            L("", "lda #0"), L("", "sta MSIGX"),
            L("", "lda #%00001111"), L("", "sta SPENA")]
    out += arm("irq", FRAME_LINE, "the frame's interrupt")
    out += [L("", "lda #1"), L("", "sta IMR"), L("", "sta IRR"), L("", "cli"),
            L("hold", "jmp hold", "the main program: nothing"), L("nmi", "rti")]
    out += ["", f"; ---- line {FRAME_LINE}: each sprite back to its first Y"]
    out += labelled_push("irq")
    out += count()
    out += [L("", "ldx #3"),
            L("-", "txa"), L("", "asl"), L("", "tay"),
            L("", "lda ys,x"), L("", "sta SP0Y,y"), L("", "dex"), L("", "bpl -"),
            L("", "lda frames", "sprite 3's wait: 11-4 cycles, a cycle less"),
            L("", "and #7", "each frame"), L("", "clc"), L("", "adc #<slide"),
            L("", "sta dly"), L("", "lda #>slide"), L("", "adc #0"), L("", "sta dly+1")]
    out += arm("h1", ev[0][0], "the first new Y")
    out += [L("out", "pla"), L("", "tay"), L("", "pla"), L("", "tax"), L("", "pla"),
            L("", "rti")]
    for k, (line, writes, late) in enumerate(ev):
        nxt = (f"h{k + 2}", ev[k + 1][0]) if k + 1 < len(ev) else ("irq", FRAME_LINE)
        what = ", ".join(f"sprite {s} Y {y}" for s, y in writes)
        out += ["", f"; ---- line {line}: {what}"]
        body = [L(f"h{k + 1}", "pha"), L("", "txa"), L("", "pha")]
        for s, y in writes:
            if late:
                body += [L("", "nop", "wait..."), L("", "nop"), L("", "nop"), L("", "nop"),
                         L("", "jsr wait"),
                         L("", f"lda #{y}"), L(f"late{k + 1}", f"sta SP0Y+{2 * s}",
                                                "...then sprite 3's Y, in its own line")]
            else:
                body += [L("", f"lda #{y}"), L("", f"sta SP0Y+{2 * s}", f"sprite {s}")]
        body += [L("", "lda #1", "the interrupt answered"), L("", "sta IRR")]
        body += arm(nxt[0], nxt[1])
        body += [L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti")]
        out += body
    out += ["", "; ---- 11 - p cycles from byte p of the slide, then back",
            L("wait", "jmp (dly)"),
            L("slide", "!byte $a9, $a9, $a9, $a9, $a9, $a9, $a9, $a9",
              "lda #$a9: two cycles each"),
            L("", "!byte $a5, $ea", "lda $ea: three; or lda #$a5, nop: four"),
            L("", "rts"),
            "", L("xs", "!byte " + ", ".join(str(x) for x in REUSE_X), "each sprite's X"),
            L("ys", "!byte " + ", ".join(str(y) for y in REUSE_Y0), "its first Y"),
            L("colours", "!byte " + ", ".join(str(c) for c in REUSE_COLOURS))]
    out += blank_set() + shapes_data()
    return "\n".join(out) + "\n"


def labelled_push(label):
    return G28.labelled(label, push())


def blank_set():
    return ["", "!if * > $1fff { !error \"the code reaches the character set\" }",
            "; ---- the character set at $2000: empty, so every cell shows the background",
            L("", f"* = ${SET:04x}"), L("", "!fill $800, 0")]


def shapes_data():
    return ["", f"; ---- the shapes, blocks {FIRST_BLOCK}-{FIRST_BLOCK + len(SHAPE_NAMES) - 1}",
            L("", f"* = ${SHAPES_AT:04x}"),
            L("", '!binary "shapes.bin"', ", ".join(SHAPE_NAMES)),
            L("", "!fill $3fff - *, 0"), L("", "!byte 0", "the ghost byte: idle lines black")]


# --------------------------------------------------------------------------- the objects

def _lcg(seed):
    while True:
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        yield seed >> 8


CROWD_BAND = 11                 # crowd.asm: objects 0-10 in the band
CROWD_Y = 112                   # the band's top Y
PLAYER_Y = 116


def objects(p):
    """per object: (Y phase, Y speed, X phase, X speed, shape block, colour)"""
    n = p["n"]
    rnd = _lcg({16: 1616, 24: 2424, 32: 3232, 18: 1818}[n] + (7 if p["kind"] == "game" else 0))
    out = []
    for i in range(n):
        py = (256 * i // n + next(rnd) % 8) & 255
        sy = 1 + next(rnd) % 3
        px = next(rnd) % 256
        sx = 1 + next(rnd) % 2
        if p["motion"] == "crowd" and i < CROWD_BAND:
            py, sy = (23 * i) & 255, 2
            px, sx = (256 * i // CROWD_BAND) & 255, 1
        out.append((py, sy, px, sx, FIRST_BLOCK + i % 4, COLOURS[i % len(COLOURS)]))
    return out


def tables(p):
    """Y and X of each phase 0-255"""
    if p["motion"] == "game":
        y = [round(112 + 62 * math.sin(2 * math.pi * k / 256)) for k in range(256)]
        x = [round(176 + 144 * math.cos(2 * math.pi * k / 256)) for k in range(256)]
    else:
        y = [round(139 + 89 * math.sin(2 * math.pi * k / 256)) for k in range(256)]
        x = [round(172 + 148 * math.cos(2 * math.pi * k / 256)) for k in range(256)]
    band = [CROWD_Y + round(4 + 4 * math.sin(2 * math.pi * k / 256)) for k in range(256)]
    return y, x, band


def byte_rows(label, values, per=16, comment="", width=82):
    """!byte lines of at most per values, each line no wider than width"""
    vals = list(values)
    out = []
    i = 0
    while i < len(vals):
        k = min(per, len(vals) - i)
        while k > 1 and len(L(label if i == 0 else "", "!byte " + ", ".join(
                str(v) for v in vals[i:i + k]), comment if i == 0 else "")) > width:
            k -= 1
        out.append(L(label if i == 0 else "", "!byte " + ", ".join(str(v) for v in
                                                                 vals[i:i + k]),
                     comment if i == 0 else ""))
        i += k
    return out


# --------------------------------------------------------------------------- the multiplexer

def put(screens):
    """one object's record, at (rec),y, into its sprite: y moves on by 8"""
    out = [L("", "iny", "past the line"),
           L("", "lda (rec),y", "2 x the sprite"), L("", "tax"), L("", "iny"),
           L("", "lda (rec),y", "Y first: its line may be near"), L("", "sta SP0Y,x"),
           L("", "iny"),
           L("", "lda (rec),y", "X"), L("", "sta SP0X,x"), L("", "iny"),
           L("", "lda (rec),y", "the ninth bits, all eight"), L("", "sta MSIGX"),
           L("", "iny"),
           L("", "lda (rec),y", "the sprite"), L("", "tax"), L("", "iny"),
           L("", "lda (rec),y", "colour"), L("", "sta SP0COL,x"), L("", "iny"),
           L("", "lda (rec),y", "shape")]
    for k, s in enumerate(screens):
        out += [L("", f"sta {s}+$3f8,x", "" if k else "the pointer" + (
            ", in both screens" if len(screens) > 1 else ""))]
    out += [L("", "iny")]
    return out


def mux_frame(p, screens, after):
    """the frame's part: swap the lists if the one behind is ready, the first
    group of objects, the next interrupt. `after`: where the last object's
    interrupt goes"""
    S = p["slots"]
    out = [L("", "lda ready", "a new list?"), L("", "beq +"),
           L("", "lda #0"), L("", "sta ready"),
           L("", "lda cur", "yes: the interrupts read it from now"), L("", "eor #1"),
           L("", "sta cur"),
           L("", "lda #1", "and the main program builds the next"), L("", "sta tick"),
           L("+", "ldx cur"), L("", "lda listhi,x"), L("", "sta rec+1"),
           L("", "lda ends,x"), L("", "sta last"),
           L("", "lda masks,x", "the sprites in use"), L("", "sta SPENA")]
    if p.get("motion") == "crowd":
        out += [L("", "ldx frames", "the player: sprite 7, X from the frame"),
                L("", "lda playerx,x"), L("", "sta SP0X+14")]
    out += [L("", "ldy #0", f"the first {S} objects, one in each sprite"),
            L("first", "cpy last"), L("", "beq idle", "no more objects")]
    out += [L("", f"cpy #{8 * S}"), L("", "beq firstx")]
    out += put(screens)
    out += [L("", "jmp first"),
            L("firstx", "sty next"),
            L("", "lda (rec),y", "the next object's line"), L("", "sta RASTER"),
            L("", "lda #<mux"), L("", "sta $fffe"), L("", "lda #>mux"), L("", "sta $ffff"),
            L("", "jmp idle")]
    return out


def mux_handler(p, screens, after_label, after_line):
    out = ["", "; ---- an object's sprite is free: its registers; and any object after it",
           "; whose line has come, " + ("in the same interrupt" if p["group"]
                                        else "each in an interrupt of its own")]
    out += G28.labelled("mux", push())
    out += [L("", "ldy next"), L("one", "nop", "an object")]
    out += put(screens)
    out += [L("", "cpy last"), L("", "beq mdone", "the frame's last object")]
    if p["group"]:
        out += [L("", "lda (rec),y", "the next object's line..."),
                L("", "sec"), L("", "sbc #2"), L("", "cmp RASTER"),
                L("", "bcc one", "...is here, or next: now"),
                L("", "adc #1", "carry set: + 2"),
                L("", "sta RASTER", "else its own interrupt")]
    else:
        out += [L("", "lda RASTER", "the next object's line, or two lines on"),
                L("", "clc"), L("", "adc #2"), L("", "sta tmp"),
                L("", "lda (rec),y"), L("", "cmp tmp"), L("", "bcs +"),
                L("", "lda tmp"), L("+", "sta RASTER")]
    out += [L("", "sty next"), L("", "jmp mout"),
            L("mdone", f"lda #<{after_label}", "the frame's last object: then"),
            L("", "sta $fffe"), L("", f"lda #>{after_label}"), L("", "sta $ffff"),
            L("", f"lda #{after_line}"), L("", "sta RASTER")]
    out += G28.labelled("mout", pull())
    return out


def main_loop(p):
    out = ["", "; ---- the main program: a frame's work each time the lists swap",
           L("main", "lda tick"), L("", "beq main"), L("", "lda #0"), L("", "sta tick"),
           L("", "jsr move", "the objects' new places"),
           L("", "jsr isort", "insertion: the order kept from the frame before")]
    if p["sorts"] == 2:
        out += [L("", "jsr rsort", "radix: the same objects again, from nothing"),
                L("", "jsr check", "the two orders, Y by Y")]
    if p["walk"] == "both":
        out += [L("", "lda turn", "from the top one frame, from the bottom the next"),
                L("", "eor #1"), L("", "sta turn"),
                L("", "bne +"), L("", "jsr chooseup"), L("", "jmp ++"),
                L("+", "jsr choosedn"), L("++", "nop")]
    else:
        out += [L("", "jsr chooseup", "the objects that get a sprite")]
    out += [L("", "jsr build", "their records, in the list behind"),
            L("", "lda #1"), L("", "sta ready"), L("", "jmp main")]
    return out


def move_routine(p):
    n = p["n"]
    out = ["", "; ---- each object a step along its two waves",
           L("move", f"ldx #{n - 1}"),
           L("-", "lda py,x"), L("", "clc"), L("", "adc sy,x"), L("", "sta py,x"),
           L("", "tay")]
    if p.get("motion") == "crowd":
        out += [L("", f"cpx #{CROWD_BAND}", "the band's objects: a Y of their own"),
                L("", "bcs +"), L("", "lda bandy,y"), L("", "jmp ++"),
                L("+", "lda ysin,y"), L("++", "sta objy,x")]
    else:
        out += [L("", "lda ysin,y"), L("", "sta objy,x")]
    out += [L("", "lda px,x"), L("", "clc"), L("", "adc sx,x"), L("", "sta px,x"),
            L("", "tay"),
            L("", "lda xlo,y"), L("", "sta objxl,x"), L("", "lda xhi,y"), L("", "sta objxh,x"),
            L("", "dex"), L("", "bpl -"),
            L("moved", "rts")]
    return out


def isort_routine(p):
    n = p["n"]
    return ["", "; ---- insertion sort of order by Y: each object moved up past the ones",
            "; below it, from the order of the frame before, which is nearly right",
            L("isort", "ldx #1"),
            L("inext", "ldy order,x", "the object to place"),
            L("", "sty key"), L("", "lda objy,y"), L("", "sta keyy"), L("", "stx ii"),
            L("ishift", "ldy order-1,x", "the one above it"),
            L("", "lda objy,y"), L("", "cmp keyy"),
            L("", "bcc iplace", "smaller Y: stop"), L("", "beq iplace", "the same: stop"),
            L("", "tya"), L("", "sta order,x", "else it goes down one place"),
            L("", "dex"), L("", "bne ishift"),
            L("iplace", "lda key"), L("", "sta order,x"),
            L("", "ldx ii"), L("", "inx"), L("", f"cpx #{n}"), L("", "bne inext"),
            L("isorted", "rts")]


def rsort_routine(p):
    n = p["n"]
    out = ["", "; ---- radix sort into rorder: by the low four bits of Y into rtmp, then",
           "; by the high four into rorder; each pass counts, adds up, places"]
    for k, (src, dst, digits) in enumerate([("", "rtmp", "low16"), ("rtmp", "rorder", "high16")]):
        lab = "rsort" if k == 0 else "rpass2"
        out += [L(lab, "ldx #15"), L("", "lda #0"),
                L("-", "sta cnt,x"), L("", "dex"), L("", "bpl -"),
                L("", f"ldy #{n - 1}", "count each digit")]
        out += [L("-", "ldx objy,y"), L("", f"lda {digits},x"), L("", "tax"),
                L("", "inc cnt,x"), L("", "dey"), L("", "bpl -")]
        out += [L("", "lda #0", "each digit's first place"), L("", "ldx #0"),
                L("-", "ldy cnt,x"), L("", "sta cnt,x"), L("", "sty tmp"),
                L("", "clc"), L("", "adc tmp"), L("", "inx"), L("", "cpx #16"),
                L("", "bne -"),
                L("", "ldy #0", "each object to its digit's next place")]
        if src:
            out += [L("-", f"ldx {src},y"), L("", "lda objy,x"), L("", "tax"),
                    L("", f"lda {digits},x"), L("", "tax"),
                    L("", "lda cnt,x"), L("", "inc cnt,x"), L("", "tax"),
                    L("", f"lda {src},y"), L("", f"sta {dst},x")]
        else:
            out += [L("-", "ldx objy,y"), L("", f"lda {digits},x"), L("", "tax"),
                    L("", "lda cnt,x"), L("", "inc cnt,x"), L("", "tax"),
                    L("", "tya"), L("", f"sta {dst},x")]
        out += [L("", "iny"), L("", f"cpy #{n}"), L("", "bne -")]
    out += [L("rsorted", "rts")]
    out += ["", "; ---- the two orders, Y by Y: bad counts the places where they differ",
            L("check", "lda #0"), L("", "sta bad"), L("", f"ldx #{n - 1}"),
            L("-", "ldy order,x"), L("", "lda objy,y"), L("", "ldy rorder,x"),
            L("", "cmp objy,y"), L("", "beq +"), L("", "inc bad"),
            L("+", "dex"), L("", "bpl -"), L("checked", "rts")]
    return out


def choose_routines(p):
    n, S = p["n"], p["slots"]
    out = ["", f"; ---- the objects that get a sprite, from the top: an object takes the",
           f"; sprite of the one {S} places before it, if that one is {GAP} lines or more",
           "; above it; acc holds them, top first",
           L("chooseup", "ldx #0", "chosen so far"), L("", "ldy #0", "the place in order"),
           L("cu", "sty k"), L("", "lda order,y"), L("", "sta acc,x"),
           L("", f"cpx #{S}"), L("", "bcc cuyes", f"the first {S}: a sprite each"),
           L("", "tay"), L("", "lda objy,y"), L("", "sta yy"),
           L("", f"ldy acc-{S},x", "the one whose sprite it would take"),
           L("", "lda objy,y"), L("", "clc"), L("", f"adc #{GAP}"),
           L("", "bcs cuno"), L("", "cmp yy"), L("", "beq cuyes"),
           L("", "bcs cuno", "too close: no sprite this frame"),
           L("cuyes", "inx"),
           L("cuno", "ldy k"), L("", "iny"), L("", f"cpy #{n}"), L("", "bne cu"),
           L("", "stx nacc"), L("chosen", "rts")]
    if p["walk"] == "both":
        out += ["", f"; ---- the same from the bottom: an object takes the sprite of the one",
                f"; {S} places below it; acc filled from its end, then moved to its start",
                L("choosedn", f"ldx #{n}", "acc's places x to n-1 are chosen"),
                L("", f"ldy #{n - 1}"),
                L("cd", "sty k"), L("", "lda order,y"), L("", "sta acc-1,x"),
                L("", f"cpx #{n - S + 1}"),
                L("", "bcs cdyes", f"the last {S}: a sprite each"),
                L("", "tay"), L("", "lda objy,y"), L("", "clc"), L("", f"adc #{GAP}"),
                L("", "bcs cdno"), L("", "sta yy"),
                L("", f"ldy acc-1+{S},x", "the one whose sprite it would give up"),
                L("", "lda objy,y"), L("", "cmp yy"), L("", "bcc cdno", "too close"),
                L("cdyes", "dex"),
                L("cdno", "ldy k"), L("", "dey"), L("", "bpl cd"),
                L("", "ldy #0", "to the start of acc"),
                L("-", f"cpx #{n}"), L("", "beq +"),
                L("", "lda acc,x"), L("", "sta acc,y"), L("", "inx"), L("", "iny"),
                L("", "bne -"),
                L("+", "sty nacc"), L("chosendn", "rts")]
    out += ["", "; ---- the records of the chosen objects, top first, in the list behind:",
            "; line, 2 x sprite, Y, X, $D010, sprite, colour, shape",
            L("build", "lda cur", "the list behind"), L("", "eor #1"), L("", "tax"),
            L("", "lda listhi,x"), L("", "sta wrec+1"),
            L("", "lda #0"), L("", "sta wrec"), L("", "sta msb"), L("", "sta jn"),
            L("", "tay"),
            L("bnext", "ldx jn"), L("", "cpx nacc"), L("", "beq bdone"),
            L("", "lda acc,x"), L("", "sta ob"),
            L("", "lda #0", "the first ones need no line"),
            L("", f"cpx #{S}"), L("", "bcc +"),
            L("", f"lda acc-{S},x", "the object before it in its sprite..."),
            L("", "tax"), L("", "lda objy,x"), L("", "clc"),
            L("", f"adc #{p['lineoff']}",
              "...last drawn at Y + 21; a line spare"
              if p["lineoff"] == LINEOFF else "...last drawn at Y + 21; "
              f"{LINEOFF - p['lineoff']} lines too soon"),
            L("+", "sta (wrec),y"), L("", "iny"),
            L("", "ldx jn"), L("", "lda slot2s,x"), L("", "sta (wrec),y"), L("", "iny"),
            L("", "ldx ob"), L("", "lda objy,x"), L("", "sta (wrec),y"), L("", "iny"),
            L("", "lda objxl,x"), L("", "sta (wrec),y"), L("", "iny"),
            L("", "ldx jn", "$D010: this sprite's bit..."),
            L("", "lda msb"), L("", "and andms,x"), L("", "sta msb"),
            L("", "ldx ob"), L("", "lda objxh,x"), L("", "beq +"),
            L("", "ldx jn", "...set if X is 256 or more"),
            L("", "lda orms,x"), L("", "ora msb"), L("", "sta msb"),
            L("+", "lda msb"), L("", "sta (wrec),y"), L("", "iny"),
            L("", "ldx jn"), L("", "lda slots,x"), L("", "sta (wrec),y"), L("", "iny"),
            L("", "ldx ob"), L("", "lda objcol,x"), L("", "sta (wrec),y"), L("", "iny"),
            L("", "lda objptr,x"), L("", "sta (wrec),y"), L("", "iny"),
            L("", "inc jn"), L("", "jmp bnext"),
            L("bdone", "lda cur"), L("", "eor #1"), L("", "tax"),
            L("", "sty ends,x", "8 x the objects"),
            L("", "ldy jn"), L("", f"cpy #{S}"), L("", "bcc +"), L("", f"ldy #{S}"),
            L("+", "lda spenas,y"), L("", "sta masks,x"),
            L("built", "rts")]
    return out


def mux_data(p):
    n, S = p["n"], p["slots"]
    objs = objects(p)
    ysin, xs, band = tables(p)
    player = p.get("motion") == "crowd"
    out = ["", "; ---- the objects: their phases and speeds, made by gen29.py"]
    out += byte_rows("py", [o[0] for o in objs], comment="Y: a phase...")
    out += byte_rows("sy", [o[1] for o in objs], comment="...and how fast it turns")
    out += byte_rows("px", [o[2] for o in objs], comment="X: the same")
    out += byte_rows("sx", [o[3] for o in objs])
    out += byte_rows("objptr", [o[4] for o in objs], comment="shapes")
    out += byte_rows("objcol", [o[5] for o in objs], comment="colours")
    out += [L("objy", f"!fill {n}, 0", "Y, X and the ninth bit of X, each frame"),
            L("objxl", f"!fill {n}, 0"), L("objxh", f"!fill {n}, 0")]
    out += byte_rows("order", range(n), comment="the order by Y, kept")
    out += [L("rorder", f"!fill {n}, 0", "the radix sort's order"),
            L("rtmp", f"!fill {n}, 0", "its first pass"),
            L("cnt", "!fill 16, 0", "its counts, then each digit's next place"),
            L("acc", f"!fill {n}, 0", "the objects chosen")]
    slots = [j % S for j in range(n)]
    out += byte_rows("slots", slots, comment="the sprite of the j-th chosen object")
    out += byte_rows("slot2s", [2 * s for s in slots])
    out += byte_rows("andms", [0xFF ^ (1 << s) for s in slots], comment="its bit in $D010")
    out += byte_rows("orms", [1 << s for s in slots])
    full = (1 << S) - 1 | (0x80 if player else 0)
    out += byte_rows("spenas", [((1 << j) - 1) | (0x80 if player else 0)
                                for j in range(S)] + [full],
                     comment="$D015 for 0-8 objects chosen")
    out += [L("listhi", "!byte >list0, >list1", "the two lists' pages")]
    out += ["", "; ---- tables: Y and X of each phase"]
    out += [L("", "!align 255, 0")]
    out += byte_rows("ysin", ysin)
    out += byte_rows("xlo", [x & 255 for x in xs])
    out += byte_rows("xhi", [x >> 8 for x in xs])
    if player:
        out += byte_rows("bandy", band)
        px_ = [round(150 + 90 * math.sin(2 * math.pi * k / 128)) for k in range(256)]
        assert max(px_) < 256
        out += byte_rows("playerx", px_)
    if p["sorts"] == 2:
        out += byte_rows("low16", [v & 15 for v in range(256)])
        out += byte_rows("high16", [v >> 4 for v in range(256)])
    out += [L("list0", "!fill 256, 0", "the two lists of records"),
            L("list1", "!fill 256, 0")]
    return out


def mux_setup(p, screens):
    S = p["slots"]
    player = p.get("motion") == "crowd"
    out = [L("", "lda #0"), L("", "sta frames"), L("", "sta cur"), L("", "sta ready"),
           L("", "sta ends"), L("", "sta ends+1"),
           L("", "sta MSIGX"), L("", "sta SPENA"),
           L("", "sta rec"), L("", "lda #>list0"), L("", "sta rec+1"),
           L("", "lda #0"), L("", "sta masks"), L("", "sta masks+1"),
           L("", "lda #1", "the main program starts at once"), L("", "sta tick")]
    if p["walk"] == "both":
        out[-2:-2] = [L("", "lda #0"), L("", "sta turn")]
    if player:
        out += [L("", f"lda #{PLAYER_Y}", "sprite 7: the player, never shared"),
                L("", "sta SP0Y+14"), L("", "lda #1"), L("", "sta SP0COL+7"),
                L("", f"lda #{SHIP}")]
        for s in screens:
            out += [L("", f"sta {s}+$3ff")]
        out += [L("", "lda #$80"), L("", "sta masks"), L("", "sta masks+1")]
    return out


def mux_source(name):
    p = PROGRAMS[name]
    screens = ["SCREEN"]
    zp = ["frames", "tick", "ready", "cur", "next", "last", "k", "yy", "jn", "ob", "msb",
          "nacc", "key", "keyy", "ii", "ends", "masks", "tmp", "rec", "wrec"]
    if p["sorts"] == 2:
        zp += ["bad"]
    if p["walk"] == "both":
        zp += ["turn"]
    out = head(name, p["what"], zp) + [L("GAP", f"= {GAP}", "a sprite's next object: this "
                                         "far below, or none")] + [""]
    out += stop_cias()
    out += [L("", "lda #$1b", "screen on, YSCROLL 3; bit 7, the ninth bit"),
            L("", "sta CTRL1", "of the interrupt's line, 0"),
            L("", f"lda #${MEMPTR_MUX:02x}", "SCREEN, and an empty set at $2000"),
            L("", "sta MEMPTR"),
            L("", "lda #BORDER_COLOUR"), L("", "sta BORDER"),
            L("", f"lda #{PAPER}"), L("", "sta BACKGROUND")]
    out += mux_setup(p, screens)
    out += arm("irq", FRAME_LINE, "the frame's interrupt")
    out += [L("", "lda #1"), L("", "sta IMR"), L("", "sta IRR"), L("", "cli"),
            L("", "jmp main")]
    out += main_loop(p)
    out += [L("nmi", "rti")]
    out += ["", f"; ---- line {FRAME_LINE}, below every object: once a frame"]
    out += labelled_push("irq")
    out += count()
    out += mux_frame(p, screens, "irq")
    out += G28.labelled("idle", pull())
    out += mux_handler(p, screens, "irq", FRAME_LINE)
    out += move_routine(p) + isort_routine(p)
    if p["sorts"] == 2:
        out += rsort_routine(p)
    out += choose_routines(p)
    out += mux_data(p)
    out += blank_set() + shapes_data()
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- zones.asm

ZONES = 4
ZONE_TOP = [50 + 50 * z for z in range(ZONES)]
ZONE_RANGE = 21                 # an object's Y: the zone's top and up to 21 lines more
ZONE_LINE = [None] + [ZONE_TOP[z] - 7 for z in range(1, ZONES)]


def zone_objects():
    rnd = _lcg(4444)
    out = []
    for i in range(ZONES * 8):
        out.append((next(rnd) % 256, 1 + next(rnd) % 3, (32 * (i % 8) + next(rnd) % 24) & 255,
                    1 + next(rnd) % 2, FIRST_BLOCK + i % 4, COLOURS[i % len(COLOURS)]))
    return out


def zones_source():
    p = PROGRAMS["zones"]
    n = ZONES * 8
    zp = ["frames", "tick", "tmp"]
    objs = zone_objects()
    _ys, xs, _b = tables(dict(motion="free"))
    zy = [round(ZONE_RANGE / 2 + ZONE_RANGE / 2 * math.sin(2 * math.pi * k / 256))
          for k in range(256)]
    out = head("zones", p["what"], zp) + [""]
    out += stop_cias()
    out += [L("", "lda #$1b", "screen on, YSCROLL 3; bit 7, the ninth bit"),
            L("", "sta CTRL1", "of the interrupt's line, 0"),
            L("", f"lda #${MEMPTR_MUX:02x}", "SCREEN, and an empty set at $2000"),
            L("", "sta MEMPTR"),
            L("", "lda #BORDER_COLOUR"), L("", "sta BORDER"),
            L("", f"lda #{PAPER}"), L("", "sta BACKGROUND"),
            L("", "lda #0"), L("", "sta frames"),
            L("", "lda #$ff", "eight sprites, all the time"), L("", "sta SPENA"),
            L("", "lda #1", "the main program starts at once"), L("", "sta tick")]
    out += arm("irq", FRAME_LINE, "the frame's interrupt")
    out += [L("", "lda #1"), L("", "sta IMR"), L("", "sta IRR"), L("", "cli"),
            "", "; ---- the main program: the objects' next places, once a frame",
            L("main", "lda tick"), L("", "beq main"), L("", "lda #0"), L("", "sta tick"),
            L("", "jsr move"), L("", "jmp main"),
            L("nmi", "rti")]

    def zone_writes(z):
        w = []
        for s in range(8):
            i = 8 * z + s
            w += [L("", f"lda objy+{i}", f"object {i}" if s == 0 else ""),
                  L("", f"sta SP0Y+{2 * s}"),
                  L("", f"lda objxl+{i}"), L("", f"sta SP0X+{2 * s}"),
                  L("", f"lda objcol+{i}"), L("", f"sta SP0COL+{s}"),
                  L("", f"lda objptr+{i}"), L("", f"sta SCREEN+$3f8+{s}")]
        w += [L("", f"lda zmsb+{z}", "the zone's ninth bits"), L("", "sta MSIGX")]
        return w

    out += ["", f"; ---- line {FRAME_LINE}: zone 0's eight objects"]
    out += labelled_push("irq")
    out += count()
    out += zone_writes(0)
    out += arm("z1", ZONE_LINE[1], "zone 1")
    out += G28.labelled("out", pull())
    for z in range(1, ZONES):
        nxt = ("z" + str(z + 1), ZONE_LINE[z + 1]) if z + 1 < ZONES else ("irq", FRAME_LINE)
        out += ["", f"; ---- line {ZONE_LINE[z]}: zone {z}'s eight objects, above line "
                f"{ZONE_TOP[z]}"]
        out += G28.labelled(f"z{z}", push())
        out += zone_writes(z)
        if z == ZONES - 1:
            out += [L("", "lda #1", "the main program: the next frame's places"),
                    L("", "sta tick")]
        out += arm(*nxt)
        out += G28.labelled(f"z{z}x", pull())
    out += ["", "; ---- each object a step along its waves, in its zone; each zone's $D010",
            L("move", f"ldx #{n - 1}"),
            L("-", "lda py,x"), L("", "clc"), L("", "adc sy,x"), L("", "sta py,x"),
            L("", "tay"), L("", "lda zysin,y"), L("", "clc"), L("", "adc ztop,x"),
            L("", "sta objy,x"),
            L("", "lda px,x"), L("", "clc"), L("", "adc sx,x"), L("", "sta px,x"),
            L("", "tay"), L("", "lda xlo,y"), L("", "sta objxl,x"),
            L("", "lda xhi,y"), L("", "sta objxh,x"),
            L("", "dex"), L("", "bpl -"),
            L("", f"ldx #{ZONES - 1}", "the ninth bits"),
            L("--", "txa"), L("", "asl"), L("", "asl"), L("", "asl"), L("", "tay"),
            L("", "lda #0"), L("", "sta tmp"),
            L("", "lda #1"),
            L("-", "pha"), L("", "lda objxh,y"), L("", "beq +"),
            L("", "pla"), L("", "pha"), L("", "ora tmp"), L("", "sta tmp"),
            L("+", "pla"), L("", "iny"), L("", "asl"), L("", "bne -"),
            L("", "lda tmp"), L("", "sta zmsb,x"),
            L("", "dex"), L("", "bpl --"),
            L("moved", "rts")]
    out += ["", "; ---- the objects, made by gen29.py"]
    out += byte_rows("py", [o[0] for o in objs], comment="Y: a phase...")
    out += byte_rows("sy", [o[1] for o in objs], comment="...and how fast it turns")
    out += byte_rows("px", [o[2] for o in objs], comment="X: the same")
    out += byte_rows("sx", [o[3] for o in objs])
    out += byte_rows("ztop", [ZONE_TOP[i // 8] for i in range(n)], comment="its zone's top")
    out += byte_rows("objptr", [o[4] for o in objs], comment="shapes")
    out += byte_rows("objcol", [o[5] for o in objs], comment="colours")
    out += [L("objy", f"!fill {n}, 0"), L("objxl", f"!fill {n}, 0"),
            L("objxh", f"!fill {n}, 0"), L("zmsb", f"!fill {ZONES}, 0")]
    out += [L("", "!align 255, 0")]
    out += byte_rows("zysin", zy, comment=f"0-{ZONE_RANGE} lines")
    out += byte_rows("xlo", [x & 255 for x in xs])
    out += byte_rows("xhi", [x >> 8 for x in xs])
    out += blank_set() + shapes_data()
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- game.asm

GAME_MAX_Y = 175                # an object's last line, 196, above the panel's interrupt


def game_source():
    p = PROGRAMS["game"]
    e = dict(G28.PROGRAMS["eight"])
    screens = ["SCREEN", "SCREEN_B"]
    zp28 = [k for k in G28.ZP]
    zp = ["tick", "ready", "cur", "next", "last", "k", "yy", "jn", "ob", "msb", "nacc", "key",
          "keyy", "ii", "ends", "masks", "rec", "wrec"]
    out = textwrap.wrap(f"game.asm -- chapter 29: {p['what']}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {G28.BORDER_COLOUR}", "light grey"),
            L("SCREEN_B", f"= ${G28.SCREEN_B:04x}", "the second screen; the first is SCREEN"),
            L("MAP", f"= ${G28.MAP_AT:04x}", "the map: 64 x 64 cells, a byte a cell")]
    for k in zp28:
        out += [L(k, f"= ${G28.ZP[k]:02x}", G28.ZP_NOTES.get(k, ""))]
    for k in zp:
        assert ZP[k] not in G28.ZP.values(), k
        out += [L(k, f"= ${ZP[k]:02x}", ZP_NOTES.get(k, ""))]
    out += [L("GAP", f"= {GAP}", "a sprite's next object: this far below, or none"), ""]
    setup = G28.engine_setup("eight", e)
    i = setup.index(L("hold", "jmp hold", "the main program: nothing"))
    j = next(k for k, s in enumerate(setup) if s.startswith(L("", "lda #<irq")))
    out += setup[:j] + mux_setup(p, screens) + setup[j:i] + [L("", "jmp main")] + setup[i + 1:]
    out += main_loop(p)
    # the frame's interrupt: chapter 28's, with the objects' first group before the copy
    out += ["", f"; ---- line {G28.FRAME_LINE}, below the window: once a frame. The copy runs "
            "with the", "; interrupts on, so that the objects' interrupts can come in it"]
    out += G28.labelled("irq", push())
    out += count()
    out += [L("", "inc step", "the octagon: this frame's move"),
            L("", "lda step"), L("", f"and #{G28.LOOP - 1}"), L("", "sta step"),
            L("", "lsr", "16 frames a direction"), L("", "lsr"), L("", "lsr"), L("", "lsr"),
            L("", "tax"),
            L("", "lda dxs,x"), L("", "sta mdx"), L("", "lda dys,x"), L("", "sta mdy"),
            L("", "jsr shift", "XSCROLL, YSCROLL and the map's corner"),
            L("", "lda cdx"), L("", "ora cdy"),
            L("", "beq +", "no coarse step"),
            L("swap", "jsr flip", "a coarse step: the screen behind is ready"),
            L("+", "jsr regs", "the registers for the next frame"),
            L("", "jsr panel", "the camera's X and Y in the panel")]
    frame = mux_frame(p, screens, "cut")
    k = frame.index(L("", "jmp idle"))
    frame[k] = L("", "jmp copy")
    out += frame
    out += [L("idle", f"lda #<cut", "no objects' interrupts: the panel's next"),
            L("", "sta $fffe"), L("", "lda #>cut"), L("", "sta $ffff"),
            L("", f"lda #{G28.CUT_LINE}"), L("", "sta RASTER"),
            L("copy", "cli", "the objects' interrupts may come now"),
            L("", "jsr ahead", "the next frame's move: a step? the copy now")]
    out += G28.labelled("out", pull())
    out += G28.cut_handler("eight", e)
    out += mux_handler(p, screens, "cut", G28.CUT_LINE)
    out += rename_engine(G28.engine_routines("eight", e))
    out += move_routine(p) + isort_routine(p) + choose_routines(p)
    out += mux_data(p)
    data = G28.engine_data(e)
    k = data.index(L("", "!fill $3fff - *, 0"))
    data[k:k + 1] = [L("", f"!fill ${SHAPES_AT:04x} - *, 0"),
                     L("", '!binary "shapes.bin"', ", ".join(SHAPE_NAMES)),
                     L("", "!fill $3fff - *, 0")]
    out += data
    return "\n".join(out) + "\n"


def rename_engine(lines):
    """chapter 28's routine `move` moves the map: here it is `shift`, and
    `moved` its end, `shifted`; `move` moves the objects"""
    out = []
    for s in lines:
        lab, rest = s[:8], s[8:]
        if lab.strip() == "move":
            lab = "shift   "
        elif lab.strip() == "moved":
            lab = "shifted "
        for b in ("beq", "bpl", "bne", "bmi", "jmp"):
            rest = rest.replace(f"{b} moved", f"{b} shifted")
        out.append((lab + rest).rstrip())
    return out


# --------------------------------------------------------------------------- all of them

def source(name):
    kind = PROGRAMS[name]["kind"]
    if kind == "reuse":
        return reuse_source()
    if kind == "zones":
        return zones_source()
    if kind == "game":
        return game_source()
    return mux_source(name)


def sources():
    return {f"{n}.asm": source(n) for n in PROGRAMS}


def binaries():
    with open(os.path.join(HERE, "shapes.txt"), "w") as f:
        f.write(shapes_text())
    tool = os.path.join(ROOT, "tools", "sprites.py")
    subprocess.run([sys.executable, tool, "shapes.txt", "-o", "shapes.bin"], cwd=HERE,
                   check=True)
    for f in ("mctiles.bin", "digits.bin", "panel.bin", "mine.bin", "mctiles.txt",
              "digits.txt", "panel.txt"):
        shutil.copy(os.path.join(ROOT, "ch28", f), os.path.join(HERE, f))


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    binaries()
    for f, text_ in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text_)
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
