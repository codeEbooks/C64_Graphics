#!/usr/bin/env python3
"""genB.py -- the sources of appendix B, "Timing tables for PAL and NTSC".

    python3 genB.py

Then ACME, for each source: acme -f cbm -l alone.lbl -o alone.prg alone.asm
(capB.py finds `reads`, `sled` and `pass` in the .lbl)

Six programs, two for each of three layouts of the sprites, which let
VICE's CPU history show which cycles of a line the processor loses, on
every chip. Each one:

  * reads RASTER 192 times from line 24, LDA RASTER twice and BIT $02, 11
    cycles a group: 11 shares no factor with 63, 64 or 65, so the reads fall
    on every cycle of a line and show the clock at which a line begins;
  * turns the eight sprites on, in its layout, and runs a sled of 6,000
    NOPs from line FIRST to below the last bad line. A NOP reads in both its
    cycles, so the processor stops in every cycle in which the VIC-II holds
    BA low, and in no other: the clocks at which the NOPs begin show each
    cycle it lost. The screen is the KERNAL's: 25 rows, YSCROLL 3, a bad
    line every eighth line from 51 to 243.

alone.asm, stairs.asm and alternate.asm have two NOPs, four cycles, between
the wait for line FIRST and the sled; alone3.asm, stairs3.asm and
alternate3.asm have BIT $02, three cycles: every NOP of the sled one cycle
earlier. A halt can begin on a NOP's first cycle or on its second; the two
programs of a layout see each edge of BA from both sides.

The layouts: each sprite alone, 22 lines below the one before (ALONE);
sprite 0 on line 52 and one more on each line after it, skipping the bad
lines, so that the lines hold sprite 0, then 0 and 1, up to all eight
(STAIRS); the even sprites on one band and the odd ones on another
(ALTERNATE).
"""
import json
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vicline as V             # noqa: E402

WIDTH = 82                      # no line of a source is wider: the book's listings
FIRST = 44                      # the sled starts on this line: no sprite, no bad line
RFIRST = 24                     # the reads of RASTER start here: below the sprites
GROUPS = 96                     # LDA RASTER twice and BIT $02: 11 cycles a group,
READS = 2 * GROUPS              # and 11 shares no factor with 63, 64 or 65: the
                                # reads fall on every cycle of a line, on every chip
GROUP_CYCLES = 4 + 4 + 3
NOPS = 6000                     # 12,000 cycles and what the chip takes: to line 250+
BLOCK = 13                      # the sprites' 63 bytes at $0340: what they hold
                                # does not matter, only that the chip reads them
LAYOUTS = [("alone", [50 + 22 * n for n in range(8)]),
           ("stairs", [52, 53, 54, 55, 56, 60, 61, 62]),
           ("alternate", [50 if n % 2 == 0 else 80 for n in range(8)])]
X = [24 + 32 * n for n in range(8)]  # side by side in the window
WHAT = {"alone": "each alone, 22 lines below the one before",
        "stairs": "one more on each line from 52, past the bad lines, to all eight",
        "alternate": "the even ones on one band, the odd ones on another"}
LEAD = {4: ["nop", "nop"], 3: ["bit $02"]}  # what stands between the wait and the sled
CYCLES = {4: "four", 3: "three"}
assert all(len(ys) == 8 for _n, ys in LAYOUTS)


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def head(name, what):
    out = textwrap.wrap(f"{name}.asm -- appendix B: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    return out + ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']


def sled(layout, lead):
    """layout: a name of LAYOUTS; lead: 4 or 3, the cycles between the wait
    and the sled"""
    name = layout if lead == 4 else f"{layout}3"
    ys = dict(LAYOUTS)[layout]
    out = head(name, f"the cycles a line takes from the processor, seen by a sled "
               f"of NOPs: the sprites {WHAT[layout]}; {CYCLES[lead]} cycles between "
               "the wait and the sled")
    out += [L("FIRST", f"= {FIRST}", "the sled starts on this line"),
            L("RFIRST", f"= {RFIRST}", "the reads of RASTER start on this line"),
            "",
            L("start", "sei", "nothing may interrupt the sleds"),
            L("rwait", "lda RASTER"),
            L("", "cmp #RFIRST"),
            L("", "bne rwait"),
            L("", "bit CTRL1"),
            L("", "bmi rwait"),
            L("", "jsr reads", f"{READS} reads of the line register"),
            L("", "jsr pass"),
            L("", "ldx #15"),
            L("place", "lda xy,x", "the eight sprites' X and Y"),
            L("", "sta SP0X,x"),
            L("", "dex"),
            L("", "bpl place"),
            L("", "ldx #7"),
            L("ptr", f"lda #{BLOCK}", "every sprite's data at $0340"),
            L("", "sta SCREEN + $3f8,x"),
            L("", "dex"),
            L("", "bpl ptr"),
            L("", "lda #0"),
            L("", "sta MSIGX"),
            L("", "lda #$ff"),
            L("", "sta SPENA", "all eight on"),
            L("wait", "lda RASTER", "line FIRST, not FIRST + 256"),
            L("", "cmp #FIRST"),
            L("", "bne wait"),
            L("", "bit CTRL1"),
            L("", "bmi wait")]
    out += [L("", ins, f"{CYCLES[lead]} cycles" if k == 0 else "")
            for k, ins in enumerate(LEAD[lead])]
    out += [L("", "jsr sled"),
            L("", "jsr pass"),
            L("", "cli"),
            L("done", "jmp done"),
            L("pass", "rts", "capB.py reads the CPU history here"),
            L("xy", "!byte " + ", ".join(f"{x}, {y}" for x, y in zip(X[:4], ys[:4])),
              "X and Y, sprites 0-3"),
            L("", "!byte " + ", ".join(f"{x}, {y}" for x, y in zip(X[4:], ys[4:])),
              "sprites 4-7"),
            L("", "!align 255, 0"),
            L("reads", f"!for .k, 1, {GROUPS} {{ lda RASTER : lda RASTER : bit $02 }}"),
            L("", "rts"),
            L("", "!align 255, 0", "the sled on a page of its own"),
            L("sled", f"!fill {NOPS}, $ea", f"{NOPS} NOPs: every cycle a read"),
            L("", "rts")]
    return "\n".join(out) + "\n"


PROGRAMS = {}
for _layout, _ys in LAYOUTS:
    for _lead in (4, 3):
        PROGRAMS[_layout if _lead == 4 else f"{_layout}3"] = \
            (lambda a, b: lambda: sled(a, b))(_layout, _lead)


# ---- timing.inc and tables.asm: the tables for a program that runs anywhere

# detect.inc's numbers (chapter 25): the entries of every table, in this order
DETECT = ["6569", "6567R8", "6567R56A", "6572"]
RESULT = 0xC000                 # tables.asm copies the chip's entries here
WINDOW = "window_11_pal"        # measB.json's frame: 25 rows, 40 columns


def meas():
    return json.load(open(os.path.join(HERE, "measB.json")))


def rows(m):
    """the timing of each chip of DETECT, from measB.json"""
    by = {t["chip"]: t for t in m["timings"].values()}
    return [by[c] for c in DETECT]


def window(m):
    return m["frame"]["window"][WINDOW]["lines"]


# name, what it holds, bytes, the value from a timing (and the window's lines)
TABLES = [("tmline", "lines a frame", 2, lambda t, w: t["lines"]),
          ("tmlast", "the last line", 2, lambda t, w: t["lines"] - 1),
          ("tmcycles", "cycles a line", 1, lambda t, w: t["cycles"]),
          ("tmoff", "cycles a frame: the screen off", 2,
           lambda t, w: t["budget"]["the screen off"]),
          ("tmon", "the screen on, no sprites", 2,
           lambda t, w: t["budget"]["the screen on"]),
          ("tmeight", "the screen on, eight sprites", 2,
           lambda t, w: t["budget"]["eight sprites"]),
          ("tmout", "the lines outside the window", 2,
           lambda t, w: (t["lines"] - (w[1] - w[0] + 1)) * t["cycles"]),
          ("tmfbad", "cycles a line leaves: a bad line", 1, lambda t, w: t["free"]["bad"]),
          ("tmf8", "the eight sprites", 1, lambda t, w: t["free"]["eight"]),
          ("tmfboth", "a bad line and the eight", 1, lambda t, w: t["free"]["both"])]


def same(rs, f):
    """a number every chip shares"""
    vals = {f(t) for t in rs}
    assert len(vals) == 1, vals
    return vals.pop()


def first_cycles(t):
    """the first cycle each sprite takes, 0 to 7, counted from 1"""
    return [t["sprites"][str(n)][0] for n in range(8)]


def timing_inc():
    m = meas()
    rs = rows(m)
    w = window(m)
    out = textwrap.wrap(
        "timing.inc -- appendix B: the timing tables, for a program that runs on "
        "any of the four timings. Made by genB.py from measB.json, the numbers the "
        "appendix measured on VICE's seven machines. Every table has four entries, "
        f"in detect.inc's order: the {', the '.join(DETECT[:-1])} and the "
        f"{DETECT[-1]}; X is the number detect returns in A (chapter 25).",
        78, initial_indent="; ", subsequent_indent="; ")
    out += [";",
            ';   !source "timing.inc"   anywhere: it holds only symbols and tables',
            ";   lda tmcycles,x         the cycles of a line, with X from detect",
            ";   lda tmlinelo,x         two-byte numbers: a table of low bytes...",
            ";   lda tmlinehi,x         ...and one of high bytes",
            ";   tmsprite + 8 * X       eight bytes for each chip"]
    out += [L("BAD_FIRST", f"= ${V.BAD_FIRST:02x}", "a bad line falls only from this line..."),
            L("BAD_LAST", f"= ${V.BAD_LAST:02x}", "...to this one"),
            L("WIN_FIRST", f"= {w[0]}", "the window's first line, 25 rows..."),
            L("WIN_LAST", f"= {w[1]}", "...and its last"),
            L("BAD_COST", f"= {same(rs, lambda t: t['cost']['bad'])}",
              "cycles a bad line takes from the processor"),
            L("SPRITE_COST", f"= {same(rs, lambda t: t['sprite'])}",
              "cycles a sprite alone takes, on each line"),
            L("SPRITE_LINES", f"= {same(rs, lambda t: t['sprite_lines'])}",
              "the lines it takes them on"),
            L("BAD_LINES", f"= {same(rs, lambda t: t['bad_lines'])}",
              "bad lines in a frame: YSCROLL 3, 25 rows")]
    def T(label, ins, comment=""):
        """a line of a table: wider columns than L's, for the longer labels"""
        s = f"{label:<10}{ins}"
        return f"{s:<48}; {comment}" if comment else s
    for name, what, size, f in TABLES:
        vals = [f(t, w) for t in rs]
        assert all(0 <= v < 256 ** size for v in vals), (name, vals)
        if size == 1:
            out.append(T(name, "!byte " + ", ".join(str(v) for v in vals), what))
        else:
            out.append(T(name + "lo", "!byte " + ", ".join(f"<{v}" for v in vals), what))
            out.append(T(name + "hi", "!byte " + ", ".join(f">{v}" for v in vals)))
    out.append("; the first cycle each sprite takes, sprites 0 to 7, cycles from 1")
    for k, t in enumerate(rs):
        out.append(T("tmsprite" if k == 0 else "",
                     "!byte " + ", ".join(str(c) for c in first_cycles(t)),
                     f"the {DETECT[k]}"))
    return "\n".join(out) + "\n"


def result_layout():
    """what tables.asm leaves at RESULT: (name, byte) for each byte"""
    out = [("chip", 0)]
    for name, _what, size, _f in TABLES:
        out += [(name, b) for b in range(size)]
    out += [(f"sprite{n}", 0) for n in range(8)]
    return out


def expected(m=None):
    """the bytes tables.prg must leave on each chip of DETECT"""
    m = m or meas()
    w = window(m)
    out = {}
    for k, t in enumerate(rows(m)):
        b = [k]
        for _name, _what, size, f in TABLES:
            v = f(t, w)
            b += [(v >> (8 * i)) & 255 for i in range(size)]
        out[DETECT[k]] = bytes(b + first_cycles(t))
    return out


def tables():
    out = head("tables", "detect.inc names the chip, and the program copies its "
               "entry of every table of timing.inc to RESULT, where capB.py reads it")
    out += [L("RESULT", f"= ${RESULT:04x}", "free RAM"),
            "",
            L("start", "sei", "detect wants the interrupts off"),
            L("", "lda #0", "and no sprites"),
            L("", "sta SPENA"),
            L("", "jsr detect", "A: the chip, 0-3"),
            L("", "sta RESULT"),
            L("", "tax")]
    at = 1
    for name, _what, size, _f in TABLES:
        for part in (["lo", "hi"] if size == 2 else [""]):
            out += [L("", f"lda {name}{part},x"),
                    L("", f"sta RESULT + {at}")]
            at += 1
    out += [L("", "txa", "eight bytes a chip"),
            L("", "asl"),
            L("", "asl"),
            L("", "asl"),
            L("", "tax"),
            L("", "ldy #0"),
            L("copy", "lda tmsprite,x"),
            L("", f"sta RESULT + {at},y"),
            L("", "inx"),
            L("", "iny"),
            L("", "cpy #8"),
            L("", "bne copy"),
            L("done", "nop", "capB.py reads RESULT here"),
            L("idle", "jmp idle"),
            '!source "detect.inc"',
            '!source "timing.inc"']
    assert at + 8 == len(result_layout())
    return "\n".join(out) + "\n"


def sources():
    out = {"timing.inc": timing_inc(), "tables.asm": tables()}
    for n, f in PROGRAMS.items():
        text = f()
        long = [x for x in text.splitlines() if len(x) > WIDTH]
        assert not long, (n, long[:3])
        out[f"{n}.asm"] = text
    for n, text in out.items():
        long = [x for x in text.splitlines() if len(x) > WIDTH]
        assert not long, (n, long[:3])
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    shutil.copy(os.path.join(ROOT, "ch25", "detect.inc"), os.path.join(HERE, "detect.inc"))
    for f, text in sources().items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(text)
    print(len(PROGRAMS) + 1, "sources and timing.inc")


if __name__ == "__main__":
    main()
