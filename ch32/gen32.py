#!/usr/bin/env python3
"""gen32.py -- the sources of chapter 32, "A sprite editor on the C64".

    python3 gen32.py

The editor is one program, written here with its tables: the grid's
glyphs, the rows of the screen, the labels of the panel, the keys and the
routines they call. The programs:

    editor.asm   the editor: a grid of 24 x 21 characters, one a pixel, and
                 the sprite itself beside it, twice; joystick 2 and the
                 keyboard; hires and multicolour, four colours; up to eight
                 frames, animated; the frames saved and loaded with the
                 KERNAL, and the drive's own message on the screen
    mirror.asm   variation 2: the editor with one more key, X, which turns
                 the frame round left to right, a bit or a pair at a time
    source.asm   variation 3: the editor with one more key, W, which writes
                 the frames to the disk as ACME source, !byte lines
    chars.asm    variation 1: the same program made a character editor: a
                 grid of 8 x 8, the character set itself edited, the
                 characters on the screen the preview

The editor's tables are made here and nowhere else; editor32.py, the
editor in Python, imports them, so that the model and the program cannot
disagree about a key or a colour.
"""
import os
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

WIDTH = 82                      # no line of a source is wider: the book's listings

# --- memory: bank 0 -------------------------------------------------------------
SCREEN = 0x0400
COLRAM = 0xD800
FRAMES = 0x3000                 # eight frames of 64 bytes: blocks 192-199
BLOCK0 = FRAMES // 64
NFRAMES = 8
SETUP = FRAMES + 64 * NFRAMES   # $3200: what the file keeps besides the frames
SETTINGS = ["count", "multi", "colour", "shared1", "shared2", "back", "spare1", "spare2"]
SETUP_END = SETUP + len(SETTINGS)               # SAVE's end: one past the last byte
CURSOR = SETUP + 64             # $3240: the cursor's shape, block 201
CURSOR_BLOCK = CURSOR // 64
CHARS = 0x3800                  # the character set: the ROM's, five glyphs changed
MEMPTR_VALUE = (SCREEN // 0x400) << 4 | (CHARS // 0x800) << 1

# --- the screen -----------------------------------------------------------------
GRID_ROW, GRID_COL = 2, 1       # the grid's top-left cell
ROWS, COLS = 21, 24
BOX_ROW, BOX_COL = GRID_ROW - 1, GRID_COL - 1
PANEL = 27                      # the panel's first column
MSG_ROW = 24                    # the message line: help, a name typed, the drive
GRID_X = 24 + 8 * GRID_COL      # the cursor sprite over cell (0, 0)
GRID_Y = 50 + 8 * GRID_ROW
PREVIEW = (24 + 8 * PANEL, 50 + 8 * 12)         # sprite 1: the sprite as it is
BIG = (24 + 8 * (PANEL + 4), 50 + 8 * 12)       # sprite 2: twice as wide and tall

# --- colours --------------------------------------------------------------------
BORDER_COLOUR = 14              # light blue
TEXT_COLOUR = 14
DOT_COLOUR = 14                 # a pixel at 0, in the grid
CURSOR_COLOUR = 7               # yellow
DEFAULTS = dict(count=1, multi=0, colour=1, shared1=0, shared2=12, back=6,
                spare1=0, spare2=0)

# --- the grid's glyphs: screen codes of the ROM set that the editor redraws ------
# (the panel uses letters, digits, signs, the box lines $40 $5d $6d $6e $70 $7d
# and the reversed space $a0; none of $41-$45)
GLYPHS = {
    "dot": (0x41, ["........", "........", "........", "...##...",
                   "...##...", "........", "........", "........"]),
    "full": (0x42, ["#######."] * 7 + ["........"]),
    "wide": (0x43, ["########"] * 7 + ["........"]),
    "dotl": (0x44, ["........", "........", "........", ".......#",
                    ".......#", "........", "........", "........"]),
    "dotr": (0x45, ["........", "........", "........", "#.......",
                    "#.......", "........", "........", "........"]),
}
G = {k: v[0] for k, v in GLYPHS.items()}
# a pair of multicolour bits, two cells: the left cell's glyph and the right's
PAIR_LEFT = [G["dotl"], G["wide"], G["wide"], G["wide"]]
PAIR_RIGHT = [G["dotr"], G["full"], G["full"], G["full"]]
BOX = dict(h=0x40, v=0x5D, tl=0x70, tr=0x6E, bl=0x6D, br=0x7D)
SWATCH = 0xA0                   # a reversed space: a cell all in its colour

# --- input ----------------------------------------------------------------------
IRQ_LINE = 251                  # the interrupt: the lower border; then a pass
DELAY = 12                      # passes a direction is held before it repeats...
RATE = 3                        # ...then a step every RATE passes
SPEED = 8                       # passes each frame of the animation stays
NAME_MAX = 16

# keys: PETSCII code, routine, what it does (the panel's help and the book's table)
KEYS = [
    (0x91, "k_up", "cursor up"), (0x11, "k_down", "cursor down"),
    (0x9D, "k_left", "cursor left"), (0x1D, "k_right", "cursor right"),
    (0x20, "paint", "the pen into the pixel"),
    (0x30, "k_pen", "pen 0"), (0x31, "k_pen", "pen 1"),
    (0x32, "k_pen", "pen 2 (multicolour)"), (0x33, "k_pen", "pen 3 (multicolour)"),
    (0x4D, "k_mode", "hires or multicolour"),
    (0x85, "k_f1", "the sprite's colour"), (0x86, "k_f3", "shared colour 1, $D025"),
    (0x87, "k_f5", "shared colour 2, $D026"), (0x88, "k_f7", "the background"),
    (0x2C, "k_prev", "the frame before"), (0x2E, "k_next", "the frame after"),
    (0x2B, "k_add", "a new frame, a copy of this one"),
    (0x2D, "k_drop", "the last frame dropped"),
    (0x41, "k_anim", "the preview animated, or still"),
    (0x93, "k_clear", "the frame cleared (shift and CLR HOME)"),
    (0x53, "k_save", "save: a name, then RETURN"),
    (0x4C, "k_load", "load: a name, then RETURN"),
]
EXTRA_KEYS = {"mirror": [(0x58, "k_mirror", "the frame turned left to right")],
              "source": [(0x57, "k_write", "the frames written as ACME source")]}
RETURN, STOP, DEL = 0x0D, 0x03, 0x14

# --- the panel ------------------------------------------------------------------
LABELS = [  # row, column, text
    (0, 1, "SPRITE EDITOR"),
    (2, PANEL, "FRAME"), (2, PANEL + 7, "/"),
    (4, PANEL, "PEN"),
    (5, PANEL, "X"), (5, PANEL + 5, "Y"),
    (7, PANEL, "F1 SPRITE"), (8, PANEL, "F3 SHARED 1"),
    (9, PANEL, "F5 SHARED 2"), (10, PANEL, "F7 BACK"),
    (19, PANEL, "ANIM"),
]
SWATCH_COL = 39                 # rows 7-10: the four colours
FIELDS = dict(frame=(2, PANEL + 6), count=(2, PANEL + 8), mode=(3, PANEL),
              pen=(4, PANEL + 4), x=(5, PANEL + 2), y=(5, PANEL + 7),
              anim=(19, PANEL + 5))
MODE_TEXT = ["HIRES", "MULTI"]
ANIM_TEXT = ["OFF", "ON "]
HELP = "M MODE  A ANIM  + - , . FRAMES  S L DISK"
PROMPT = {"S": "SAVE AS: ", "L": "LOAD: "}

# --- zero page ------------------------------------------------------------------
ZP = [  # name, address, what
    ("frames", 0x02, "one more each frame: the interrupt"),
    ("cx", 0x03, "the cursor: its column, 0-23..."),
    ("cy", 0x04, "...and its row, 0-20"),
    ("pen", 0x05, "0-1, or 0-3 in multicolour"),
    ("cur", 0x06, "the frame in the grid, 0-7"),
    ("anim", 0x07, "the preview: 0 still, 1 animated"),
    ("atick", 0x08, "passes before the next picture"),
    ("shown", 0x09, "the frame the animation shows"),
    ("jlast", 0x0A, "the directions held last pass"),
    ("jwait", 0x0B, "passes before the cursor moves again"),
    ("jnow", 0x0C, "the joystick this pass: 1 = pressed"),
    ("mode", 0x0D, "0; or S or L while a name is typed"),
    ("nlen", 0x0E, "the name's length"),
    ("tmp", 0x0F, ""),
    ("step", 0x10, "1, or 2 in multicolour: a pixel's cells"),
    ("row", 0x11, "drawbyte: the row..."),
    ("col", 0x12, "...and the byte, 0-2"),
    ("bits", 0x13, "the byte, shifted out"),
    ("pair", 0x14, "paint: the bit or the pair"),
    ("ptr", 0x15, "a cell of the screen (2 bytes)"),
    ("cptr", 0x17, "...and of Color RAM (2 bytes)"),
    ("data", 0x19, "the frame in the grid (2 bytes)"),
    ("end", 0x1B, "LOAD: one past the last byte (2 bytes)"),
]
Z = {name: addr for name, addr, _w in ZP}
PROMPT["W"] = "WRITE AS: "                      # variation 3
SUFFIX = ",S,W"                                 # ...a sequential file, written

# --- variation 1: the character editor -----------------------------------------
EDIT = 0x2000                   # the set being edited: 256 characters of 8 bytes
CSETUP = EDIT + 8 * 256         # $2800: the same eight settings (the count unused)
C_ROWS = C_COLS = 8
C_PANEL = 12
C_SWATCH_COL = C_PANEL + 12
PV_ROW, PV_COL, PV_WIDE = 13, 4, 32             # the set itself: 8 rows of 32
SPLIT_TOP = 51 + 8 * (PV_ROW - 1) + 1           # inside the empty row above it...
SPLIT_BOTTOM = 51 + 8 * (PV_ROW + 9) + 1        # ...and inside the one below it
EDIT_MEMPTR = (SCREEN // 0x400) << 4 | (EDIT // 0x800) << 1
C_LABELS = [
    (0, 1, "CHARACTER EDITOR"),
    (2, C_PANEL, "CHAR $"),
    (4, C_PANEL, "PEN"),
    (5, C_PANEL, "X"), (5, C_PANEL + 5, "Y"),
    (7, C_PANEL, "F1 COLOUR"), (8, C_PANEL, "F3 SHARED 1"),
    (9, C_PANEL, "F5 SHARED 2"), (10, C_PANEL, "F7 BACK"),
]
C_FIELDS = dict(char=(2, C_PANEL + 6), mode=(3, C_PANEL), pen=(4, C_PANEL + 4),
                x=(5, C_PANEL + 2), y=(5, C_PANEL + 7))
C_HELP = "M MODE  , . + - CHARACTER  S L DISK"
C_KEYS = [k for k in KEYS if k[1] not in ("k_prev", "k_next", "k_add", "k_drop",
                                          "k_anim")] + [
    (0x2C, "k_prev", "the character before"), (0x2E, "k_next", "the character after"),
    (0x2B, "k_below", "the character below in the set: 32 on"),
    (0x2D, "k_above", "the character above: 32 back"),
]
C_ZP = [("ctrl2", 0x1D, "the set's CTRL2: multicolour or not"),
        ("half", 0x1E, "0: the next interrupt is the top of the set")]


class Shape:
    """what the grid edits: a sprite's 24 x 21 pixels, eight of them, or a
    character's 8 x 8, all 256 of the set"""

    def __init__(self, kind, rows, cols, base, size, count, setup, panel, swatch_col,
                 labels, fields, help_text, keys, title):
        self.kind, self.rows, self.cols, self.base = kind, rows, cols, base
        self.size, self.count, self.setup, self.panel = size, count, setup, panel
        self.swatch_col, self.labels, self.fields = swatch_col, labels, fields
        self.help, self.keys, self.title = help_text, keys, title
        self.bpr = cols // 8                        # bytes a row
        self.setup_end = setup + len(SETTINGS)


SPRITE = Shape("sprite", ROWS, COLS, FRAMES, 64, NFRAMES, SETUP, PANEL, SWATCH_COL,
               LABELS, FIELDS, HELP, KEYS, "a sprite editor")
CHAR = Shape("char", C_ROWS, C_COLS, EDIT, 8, 256, CSETUP, C_PANEL, C_SWATCH_COL,
             C_LABELS, C_FIELDS, C_HELP, C_KEYS, "a character editor")


def screen_at(row, col):
    return SCREEN + 40 * row + col


def L(label, ins="", comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def scr(text):
    """ACME's !scr: the screen codes of upper-case text"""
    out = []
    for ch in text:
        c = ord(ch)
        out.append(c - 0x40 if 0x40 <= c < 0x60 else c)
    return out


def petscii_to_screen(c):
    """what the editor does with a byte of a name or of the drive's message"""
    return c - 0x40 if 0x40 <= c < 0x60 else c


def glyph_bytes(rows):
    return [int(r.replace("#", "1").replace(".", "0"), 2) for r in rows]


def head(name, what):
    out = textwrap.wrap(f"{name}.asm -- chapter 32: {what}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    return out + ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"']


def constants(s=SPRITE, extra_zp=()):
    out = [
        L("GETIN", "= $ffe4", "the KERNAL: a key from the buffer, or 0"),
        L("SETLFS", "= $ffba", "file, device, secondary address"),
        L("SETNAM", "= $ffbd", "the name: A its length, X/Y where it is"),
        L("OPEN", "= $ffc0"),
        L("CLOSE", "= $ffc3"),
        L("CHKIN", "= $ffc6", "input from file X"),
        L("CHKOUT", "= $ffc9", "output to file X"),
        L("CLRCHN", "= $ffcc", "the keyboard and the screen again"),
        L("CHRIN", "= $ffcf", "a byte from the input"),
        L("LOAD", "= $ffd5", "A = 0: load; carry set on an error"),
        L("SAVE", "= $ffd8", "A: where the start is; X/Y: the end + 1"),
        L("KIRQ", "= $ea31", "the KERNAL's interrupt: clock, keyboard"),
        L("KEXIT", "= $ea81", "...and its end: Y, X, A back, RTI"),
        L("IRQVEC", "= $0314", "where the KERNAL's IRQ jumps"),
        L("BLNSW", "= $cc", "not 0: the KERNAL's cursor does not blink"),
    ]
    if s.kind == "sprite":
        out += [
            L("FRAMES", f"= ${FRAMES:04x}", f"{NFRAMES} frames of 64 bytes: blocks "
              f"{BLOCK0}-{BLOCK0 + NFRAMES - 1}"),
            L("BLOCK0", f"= {BLOCK0}"),
        ]
    else:
        out += [
            L("EDIT", f"= ${EDIT:04x}", "the set being edited: 256 x 8 bytes"),
            L("PVROW", f"= ${screen_at(PV_ROW, PV_COL):04x}",
              f"the set on the screen: {PV_WIDE} to a row"),
        ]
    out += [
        L("SETUP", f"= ${s.setup:04x}", "saved with the "
          + ("frames" if s.kind == "sprite" else "set") + ": " + ", ".join(SETTINGS[:2])
          + ","),
        L("", "", ", ".join(SETTINGS[2:6]) + ", two spare"),
        L("SETUP_END", f"= ${s.setup_end:04x}"),
        L("CURSOR", f"= ${CURSOR:04x}", f"the cursor's shape: block {CURSOR_BLOCK}"),
        L("CHARS", f"= ${CHARS:04x}", "the ROM's characters, five glyphs changed"),
    ]
    for name, addr, what in ZP + (C_ZP if s.kind == "char" else []) + list(extra_zp):
        out.append(L(name, f"= ${addr:02x}", what))
    return out


def tables(s=SPRITE, extra=()):
    keys = s.keys + list(extra)
    out = ["; ---- tables"]
    out.append(L("glyphs", "", "the grid's five glyphs, " + ", ".join(
        f"${v[0]:02x}" for v in GLYPHS.values())))
    for name, (code, rows) in GLYPHS.items():
        for k, b in enumerate(glyph_bytes(rows)):
            out.append(L("", f"!byte %{b:08b}", f"{name}" if k == 0 else ""))
    out.append(L("rowlo", "", "the grid's rows on the screen"))
    lo = [screen_at(GRID_ROW + r, GRID_COL) & 0xFF for r in range(s.rows)]
    hi = [screen_at(GRID_ROW + r, GRID_COL) >> 8 for r in range(s.rows)]
    out += byte_lines(lo, 7) + [L("rowhi")] + byte_lines(hi, 7)
    out.append(L("rowoff", "", f"a row's first byte: {s.bpr} x row"))
    out += byte_lines([s.bpr * r for r in range(s.rows)], 7)
    out.append(L("eight", "!byte " + ", ".join(str(8 * i) for i in range(s.bpr)),
                 "a byte's first cell in the row"))
    out.append(L("hmask", "!byte $80, $40, $20, $10, $08, $04, $02, $01"))
    out.append(L("pclear", "!byte $3f, $cf, $f3, $fc", "a pair cleared"))
    out.append(L("pshift", "", "pen p in pair k: p shifted to the pair"))
    out += [L("", "!byte " + ", ".join(f"${(p << (6 - 2 * k)):02x}" for k in range(4)),
              f"pen {p}") for p in range(4)]
    out.append(L("lglyph", "!byte " + ", ".join(f"${g:02x}" for g in PAIR_LEFT),
                 "a pair's left cell, by its value"))
    out.append(L("rglyph", "!byte " + ", ".join(f"${g:02x}" for g in PAIR_RIGHT),
                 "...and its right cell"))
    out.append(L("pcol", "!byte 0, 0, 0, 0", "a pair's colour, by its value: regs"))
    out.append(L("defaults", "!byte " + ", ".join(str(DEFAULTS[k]) for k in SETTINGS),
                 "count, hires, colours"))
    out.append(L("keys", "", "the keys, in PETSCII..."))
    out += byte_lines([k for k, _r, _w in keys], 8, hexa=True)
    out.append(L("klo", "", "...and their routines, less one: RTS jumps"))
    for i in range(0, len(keys), 4):
        out.append(L("", "!byte " + ", ".join(f"<({r}-1)" for _k, r, _w in keys[i:i + 4])))
    out.append(L("khi"))
    for i in range(0, len(keys), 4):
        out.append(L("", "!byte " + ", ".join(f">({r}-1)" for _k, r, _w in keys[i:i + 4])))
    out.append(L("NKEYS", f"= {len(keys)}"))
    out.append(L("labels", "", "the panel: where, how long, what; !scr makes"))
    out.append(L("", "", "lower-case letters the letters of the screen"))
    for row, col, text in s.labels:
        out.append(L("", f"!word ${screen_at(row, col):04x}"))
        out.append(L("", f'!byte {len(text)}', ""))
        out.append(L("", f'!scr "{text.lower()}"'))
    out.append(L("", "!word 0"))
    out.append(L("modetx", f'!scr "{(MODE_TEXT[0] + MODE_TEXT[1]).lower()}"', "hires, multi"))
    if s.kind == "sprite":
        out.append(L("animtx", f'!scr "{(ANIM_TEXT[0] + ANIM_TEXT[1]).lower()}"',
                     "off, on"))
    else:
        out.append(L("hexd", '!scr "0123456789abcdef"', "hex digits, as screen codes"))
    out.append(L("help", f'!scr "{s.help.lower()}"'))
    for k, t in PROMPT.items():
        if k != "W" or any(r == "k_write" for _k, r, _w in keys):
            out.append(L(f"pr_{k.lower()}", f'!scr "{t.lower()}"'))
    if any(r == "k_write" for _k, r, _w in keys):
        out.append(L("suffix", f'!text "{SUFFIX}"', "PETSCII's capitals are ASCII's"))
    out.append(L("name", f"!fill {NAME_MAX + len(SUFFIX)}, 0",
                 "the name typed, PETSCII, and room for ,S,W"))
    out.append(L("msgbuf", "!fill 40, $20", "the message line, in screen codes"))
    return out


def byte_lines(values, per, hexa=False):
    f = (lambda v: f"${v:02x}") if hexa else str
    return [L("", "!byte " + ", ".join(f(v) for v in values[i:i + per]))
            for i in range(0, len(values), per)]


def setup_code(s=SPRITE):
    char = s.kind == "char"
    out = [
        L("start", "sei"),
        L("", "lda #$7f", "no interrupts from CIA 1's timer..."),
        L("", "sta $dc0d"),
        L("", "lda $dc0d"),
        L("", "lda #<irq", "...but ours, " + ("twice a frame" if char else "once a frame")),
        L("", "sta IRQVEC"),
        L("", "lda #>irq"),
        L("", "sta IRQVEC+1"),
        L("", f"lda #{SPLIT_TOP if char else IRQ_LINE}"),
        L("", "sta RASTER"),
        L("", "lda #$1b", "text, 25 rows; bit 8 of the line 0"),
        L("", "sta CTRL1"),
        L("", "lda #1"),
        L("", "sta IMR", "the raster interrupt on"),
        L("", "sta IRR"),
        L("", "sta BLNSW", "no cursor of the KERNAL's"),
        L("", "jsr copyset"),
        L("", f"lda #${MEMPTR_VALUE:02x}", "the screen at $0400, the characters at CHARS"),
        L("", "sta MEMPTR"),
        L("", f"lda #{BORDER_COLOUR}"),
        L("", "sta BORDER"),
        L("", "jsr fresh", ("the settings and the state" if char else
                            "one empty frame, hires, the colours")),
        L("", "jsr sprites", "the cursor and " + ("the marker" if char else
                                                  "the two previews")),
        L("", "jsr layout", "the box round the grid, the labels"
          + (", the set" if char else "")),
        L("", "jsr redraw", "the registers, the grid"),
        L("", "cli"),
        L("main", "lda frames", "once a frame..."),
        L("wait", "cmp frames"),
        L("", "beq wait"),
        L("pass", "jsr joy", "...the joystick,"),
        L("", "jsr key", "a key,"),
    ]
    if not char:
        out.append(L("", "jsr animate", "the preview's frame,"))
    out += [
        L("", "jsr show", ("the sprites and the panel" if not char else
                           "the cursor, the marker, the panel")),
        L("idle", "jmp main"),
        "",
    ]
    if not char:
        return out + [
            L("irq", "lda #1"),
            L("", "sta IRR", "acknowledged"),
            L("", "inc frames"),
            L("", "jmp KIRQ", "the KERNAL's clock and keyboard, then RTI"),
        ]
    return out + [
        f"; irq: twice a frame. At line {SPLIT_TOP}, in the empty row above the set,",
        "; the set being edited, multicolour if it is; at line "
        f"{SPLIT_BOTTOM}, below it,",
        "; the editor's own characters again, then the KERNAL and a pass",
        L("irq", "lda #1"),
        L("", "sta IRR", "acknowledged"),
        L("", "lda half"),
        L("", "bne ir_low"),
        L("", f"lda #${EDIT_MEMPTR:02x}", "the top: the set being edited..."),
        L("", "sta MEMPTR"),
        L("", "lda ctrl2", "...in its own mode"),
        L("", "sta CTRL2"),
        L("", f"lda #{SPLIT_BOTTOM}"),
        L("", "sta RASTER"),
        L("", "inc half"),
        L("", "jmp KEXIT"),
        L("ir_low", f"lda #${MEMPTR_VALUE:02x}", "below it: the editor's characters"),
        L("", "sta MEMPTR"),
        L("", "lda #$08", "hires, 40 columns"),
        L("", "sta CTRL2"),
        L("", f"lda #{SPLIT_TOP}"),
        L("", "sta RASTER"),
        L("", "lda #0"),
        L("", "sta half"),
        L("", "inc frames"),
        L("", "jmp KIRQ", "the KERNAL's clock and keyboard, then RTI"),
    ]


def init_code(s=SPRITE):
    char = s.kind == "char"
    out = ["; copyset: the ROM's 256 characters to CHARS"
           + (" and to EDIT" if char else "") + ", then the grid's glyphs",
           L("copyset", "lda #$33", "the character ROM in, the I/O out"),
           L("", "sta $01", "(the interrupts are off)"),
           L("", "ldx #0"),
           L("cs_page", "lda $d000,x")]
    for p in range(8):
        if p:
            out.append(L("", f"lda $d{p}00,x"))
        out.append(L("", f"sta CHARS+${p}00,x"))
        if char:
            out.append(L("", f"sta EDIT+${p}00,x"))
    out += [
        L("", "inx"),
        L("", "bne cs_page"),
        L("", "lda #$37"),
        L("", "sta $01"),
        L("", f"ldx #{8 * len(GLYPHS) - 1}"),
        L("cs_gl", "lda glyphs,x"),
        L("", f"sta CHARS+8*${G['dot']:02x},x"),
        L("", "dex"),
        L("", "bpl cs_gl"),
        L("", "rts"),
        "",
    ]
    if char:
        out += [
            "; fresh: the settings and the state from the start",
            L("fresh", f"ldx #{len(SETTINGS) - 1}"),
        ]
    else:
        out += [
            "; fresh: the frames cleared, the settings and the state from the start",
            L("fresh", "lda #0"),
            L("", "tax"),
            L("fr_clr", "sta FRAMES,x"),
            L("", "sta FRAMES+$100,x"),
            L("", "inx"),
            L("", "bne fr_clr"),
            L("", f"ldx #{len(SETTINGS) - 1}"),
        ]
    out += [
        L("fr_set", "lda defaults,x"),
        L("", "sta SETUP,x"),
        L("", "dex"),
        L("", "bpl fr_set"),
        L("", "lda #0"),
        L("", "sta cx"),
        L("", "sta cy"),
        L("", "sta cur"),
    ]
    if char:
        out.append(L("", "sta half"))
    else:
        out += [L("", "sta anim"), L("", "sta shown")]
    out += [
        L("", "sta jlast"),
        L("", "sta mode"),
        L("", "sta nlen"),
        L("", "lda #1"),
        L("", "sta pen"),
    ]
    if char:
        out += [L("", "lda #$08", "the set hires"), L("", "sta ctrl2")]
    else:
        out.append(L("", "sta atick"))
    out += [L("", "jmp help_msg"), ""]
    if char:
        out += [
            "; sprites: the cursor over the grid, and the marker over the set",
            L("sprites", "lda #%00000011", "the cursor and the marker"),
            L("", "sta SPENA"),
            L("", "lda #0"),
            L("", "sta SPEXPY"),
            L("", "sta SPPRIO", "both in front of the characters"),
            L("", f"lda #{CURSOR_COLOUR}"),
            L("", "sta SP0COL"),
            L("", "sta SP0COL+1"),
        ]
    else:
        out += [
            "; sprites: the cursor's shape and the sprites that never move",
            L("sprites", "lda #%00000111", "the cursor, and the two previews"),
            L("", "sta SPENA"),
            L("", "lda #%00000100", "the big preview twice as tall"),
            L("", "sta SPEXPY"),
            L("", "lda #0", "all in front of the characters"),
            L("", "sta SPPRIO"),
            L("", f"lda #{CURSOR_COLOUR}"),
            L("", "sta SP0COL"),
            L("", f"lda #{PREVIEW[0]}"),
            L("", "sta SP0X+2"),
            L("", f"lda #{PREVIEW[1]}"),
            L("", "sta SP0Y+2"),
            L("", f"lda #{BIG[0] & 0xFF}", f"X = {BIG[0]}: the ninth bit in MSIGX"),
            L("", "sta SP0X+4"),
            L("", f"lda #{BIG[1]}"),
            L("", "sta SP0Y+4"),
            L("", f"lda #%{(BIG[0] >> 8) << 2:08b}"),
            L("", "sta MSIGX"),
        ]
    out += [
        L("", "ldx #63"),
        L("", "lda #0"),
        L("sp_clr", "sta CURSOR,x"),
        L("", "dex"),
        L("", "bpl sp_clr"),
        L("", "lda #$ff", "a box of 8 x 8: the top and bottom rows..."),
        L("", "sta CURSOR"),
        L("", "sta CURSOR+21"),
        L("", "lda #$81", "...and the sides of rows 1-6"),
        L("", "ldx #18"),
        L("sp_side", "sta CURSOR,x"),
        L("", "dex"),
        L("", "dex"),
        L("", "dex"),
        L("", "bne sp_side"),
        L("", "rts"),
        "",
        "; layout: the screen cleared, the box round the grid, the labels"
        + (", the set" if char else ""),
        L("layout", "ldx #0"),
        L("ly_clr", "lda #$20"),
    ]
    for p in range(4):
        out.append(L("", f"sta SCREEN+${p}00,x"))
    out.append(L("", f"lda #{TEXT_COLOUR}"))
    for p in range(4):
        out.append(L("", f"sta COLRAM+${p}00,x"))
    top, bottom = screen_at(BOX_ROW, BOX_COL), screen_at(GRID_ROW + s.rows, BOX_COL)
    out += [
        L("", "inx"),
        L("", "bne ly_clr"),
        L("", f"ldx #{s.cols}", "the box: its top and bottom..."),
        L("", f"lda #${BOX['h']:02x}"),
        L("ly_h", f"sta ${top:04x},x"),
        L("", f"sta ${bottom:04x},x"),
        L("", "dex"),
        L("", "bne ly_h"),
        L("", f"lda #${BOX['tl']:02x}"),
        L("", f"sta ${top:04x}"),
        L("", f"lda #${BOX['tr']:02x}"),
        L("", f"sta ${top + s.cols + 1:04x}"),
        L("", f"lda #${BOX['bl']:02x}"),
        L("", f"sta ${bottom:04x}"),
        L("", f"lda #${BOX['br']:02x}"),
        L("", f"sta ${bottom + s.cols + 1:04x}"),
        L("", f"ldx #{s.rows - 1}", "...and its sides, row by row"),
        L("ly_v", "lda rowlo,x", "the row's first cell, less one: the box"),
        L("", "sec"),
        L("", "sbc #1"),
        L("", "sta ptr"),
        L("", "lda rowhi,x"),
        L("", "sbc #0"),
        L("", "sta ptr+1"),
        L("", f"lda #${BOX['v']:02x}"),
        L("", "ldy #0", "the column left of the grid..."),
        L("", "sta (ptr),y"),
        L("", f"ldy #{s.cols + 1}", "...and the one right of it"),
        L("", "sta (ptr),y"),
        L("", "dex"),
        L("", "bpl ly_v"),
        L("", "ldx #0", "the labels: an address, a length, the text"),
        L("ly_lab", "lda labels,x"),
        L("", "sta ptr"),
        L("", "lda labels+1,x"),
        L("", "beq ly_sw", "the address 0: the end"),
        L("", "sta ptr+1"),
        L("", "lda labels+2,x"),
        L("", "sta tmp"),
        L("", "inx"),
        L("", "inx"),
        L("", "inx"),
        L("", "ldy #0"),
        L("ly_ch", "lda labels,x"),
        L("", "sta (ptr),y"),
        L("", "inx"),
        L("", "iny"),
        L("", "cpy tmp"),
        L("", "bne ly_ch"),
        L("", "beq ly_lab"),
        L("ly_sw", f"lda #${SWATCH:02x}", "the four swatches"),
    ]
    for r in range(4):
        out.append(L("", f"sta ${screen_at(7 + r, s.swatch_col):04x}"))
    if char:
        out += [
            L("", f"ldx #{PV_WIDE - 1}", f"the set: character n in row n / {PV_WIDE}"),
            L("ly_set", "txa"),
        ]
        for r in range(256 // PV_WIDE):
            if r:
                out.append(L("", f"ora #{PV_WIDE * r}"))
            out.append(L("", f"sta PVROW+{40 * r},x"))
            if r < 256 // PV_WIDE - 1:
                out.append(L("", "txa"))
        out += [L("", "dex"), L("", "bpl ly_set")]
    out.append(L("", "rts"))
    return out


def input_code(s=SPRITE, write=False):
    char = s.kind == "char"
    out = [
        "; joy: joystick 2, once a pass. Fire puts the pen into the pixel; a direction",
        f"; moves the cursor at once, again after {DELAY} passes, then every {RATE}",
        L("joy", "lda mode", "while a name is typed, the joystick waits"),
        L("", "bne jy_out"),
        L("jread", "lda CIA1PRA", "port 2: a 0 for each line pressed"),
        L("", "eor #$ff"),
        L("", "and #$1f"),
        L("", "sta jnow", "1 for each line pressed"),
        L("", "and #$10", "fire"),
        L("", "beq jy_dir"),
        L("", "jsr paint"),
        L("jy_dir", "lda jnow"),
        L("", "and #$0f", "up, down, left, right: bits 0-3"),
        L("", "bne jy_held"),
        L("", "sta jlast", "nothing held"),
        L("jy_out", "rts"),
        L("jy_held", "cmp jlast"),
        L("", "beq jy_again"),
        L("", "sta jlast", "a new direction: a step now..."),
        L("", f"ldx #{DELAY}"),
        L("", "stx jwait"),
        L("", "jmp move"),
        L("jy_again", "dec jwait", "...then after the wait"),
        L("", "bne jy_out"),
        L("", f"ldx #{RATE}"),
        L("", "stx jwait"),
        L("", "jmp move"),
        "",
        "; move: the cursor one pixel the ways A's bits say (bit 0 up, 1 down,",
        "; 2 left, 3 right), never off the grid; a pixel is two cells in multicolour",
        L("move", "sta tmp"),
        L("", "lsr tmp", "up"),
        L("", "bcc mv_down"),
        L("", "lda cy"),
        L("", "beq mv_down"),
        L("", "dec cy"),
        L("mv_down", "lsr tmp", "down"),
        L("", "bcc mv_left"),
        L("", "lda cy"),
        L("", f"cmp #{s.rows - 1}"),
        L("", "bcs mv_left"),
        L("", "inc cy"),
        L("mv_left", "lsr tmp", "left"),
        L("", "bcc mv_right"),
        L("", "lda cx"),
        L("", "sec"),
        L("", "sbc step"),
        L("", "bcc mv_right", "not past the left edge"),
        L("", "sta cx"),
        L("mv_right", "lsr tmp", "right"),
        L("", "bcc mv_out"),
        L("", "lda cx"),
        L("", "clc"),
        L("", "adc step"),
        L("", f"cmp #{s.cols}"),
        L("", "bcs mv_out", "not past the right edge"),
        L("", "sta cx"),
        L("mv_out", "rts"),
        "",
        "; key: a key from the KERNAL's buffer, and its routine from the table",
        L("key", "jsr GETIN"),
        L("kgot", "tax", "0: no key"),
        L("", "beq k_none"),
        L("", "ldy mode", "a name being typed takes every key"),
        L("", "beq k_cmd"),
        L("", "jmp typing"),
        L("k_cmd", "ldy #NKEYS-1"),
        L("k_find", "cmp keys,y"),
        L("", "beq k_found"),
        L("", "dey"),
        L("", "bpl k_find"),
        L("k_none", "rts", "not one of ours"),
        L("k_found", "lda khi,y", "the routine's address, less one..."),
        L("", "pha"),
        L("", "lda klo,y"),
        L("", "pha"),
        L("", "txa", "(the key in A)"),
        L("", "rts", "...is where RTS goes"),
        L("k_up", "lda #1"),
        L("", "jmp move"),
        L("k_down", "lda #2"),
        L("", "jmp move"),
        L("k_left", "lda #4"),
        L("", "jmp move"),
        L("k_right", "lda #8"),
        L("", "jmp move"),
        L("k_pen", "sec", "0-3: the pen"),
        L("", "sbc #$30"),
        L("", "ldx SETUP+1"),
        L("", "bne kp_set", "multicolour: any"),
        L("", "cmp #2", "hires: 0 or 1"),
        L("", "bcs kp_out"),
        L("kp_set", "sta pen"),
        L("kp_out", "rts"),
        L("k_mode", "lda SETUP+1", "hires and multicolour, in turn"),
        L("", "eor #1"),
        L("", "sta SETUP+1"),
        L("", "beq km_hi"),
        L("", "lda cx", "multicolour: the cursor on a pair"),
        L("", "and #$fe"),
        L("", "sta cx"),
        L("", "jmp redraw"),
        L("km_hi", "lda pen", "hires: pens 0 and 1"),
        L("", "cmp #2"),
        L("", "bcc km_ok"),
        L("", "lda #1"),
        L("", "sta pen"),
        L("km_ok", "jmp redraw"),
        L("k_f1", "ldx #2", "the sprite's colour..."),
        L("", "bne colour"),
        L("k_f3", "ldx #3", "shared colour 1..."),
        L("", "bne colour"),
        L("k_f5", "ldx #4", "shared colour 2..."),
        L("", "bne colour"),
        L("k_f7", "ldx #5", "the background..."),
        L("colour", "inc SETUP,x", "...one more, 0-15"),
        L("", "lda SETUP,x"),
        L("", "and #15"),
        L("", "sta SETUP,x"),
        L("", "jmp redraw"),
    ]
    out += char_keys() if char else (
        [
            L("k_next", "ldx cur", "the frame after, round to the first"),
            L("", "inx"),
            L("", "cpx SETUP"),
            L("", "bcc kn_set"),
            L("", "ldx #0"),
            L("kn_set", "stx cur"),
            L("", "jmp redraw"),
            L("k_prev", "ldx cur", "the frame before, round to the last"),
            L("", "dex"),
            L("", "bpl kn_set"),
            L("", "ldx SETUP"),
            L("", "dex"),
            L("", "jmp kn_set"),
            L("k_add", "lda SETUP", "a new frame after the last, a copy of this"),
            L("", f"cmp #{NFRAMES}"),
            L("", "bcs ka_out"),
            L("", "jsr setdata"),
            L("", "lda SETUP", "the new frame: FRAMES + 64 x count"),
            L("", "lsr"),
            L("", "lsr"),
            L("", "clc"),
            L("", "adc #>FRAMES"),
            L("", "sta ptr+1"),
            L("", "lda SETUP"),
            L("", "asl"),
            L("", "asl"),
            L("", "asl"),
            L("", "asl"),
            L("", "asl"),
            L("", "asl"),
            L("", "sta ptr"),
            L("", "ldy #63"),
            L("ka_copy", "lda (data),y"),
            L("", "sta (ptr),y"),
            L("", "dey"),
            L("", "bpl ka_copy"),
            L("", "lda SETUP"),
            L("", "sta cur"),
            L("", "inc SETUP"),
            L("", "jmp redraw"),
            L("ka_out", "rts"),
            L("k_drop", "lda SETUP", "the last frame dropped, not the only one"),
            L("", "cmp #2"),
            L("", "bcc ka_out"),
            L("", "dec SETUP"),
            L("", "lda #0"),
            L("", "sta shown"),
            L("", "lda cur"),
            L("", "cmp SETUP"),
            L("", "bcc kd_ok"),
            L("", "ldx SETUP"),
            L("", "dex"),
            L("", "stx cur"),
            L("kd_ok", "jmp redraw"),
            L("k_anim", "lda anim", "the preview animated, or still"),
            L("", "eor #1"),
            L("", "sta anim"),
            L("", f"lda #{SPEED}"),
            L("", "sta atick"),
            L("", "lda cur"),
            L("", "sta shown"),
            L("", "rts"),
        ])
    out += [
        L("k_clear", "jsr setdata", "the " + ("character" if char else "frame") + " cleared"),
        L("", "lda #0"),
        L("", f"ldy #{s.size - 1}"),
        L("kc_loop", "sta (data),y"),
        L("", "dey"),
        L("", "bpl kc_loop"),
        L("", "jmp repaint"),
        L("k_save", "lda #$53", "S: save, once a name is typed"),
        L("", "bne k_name"),
        L("k_load", "lda #$4c", "L: load"),
        L("k_name", "sta mode"),
        L("", "lda #0"),
        L("", "sta nlen"),
        L("", "jmp prompt"),
        "",
        "; typing: the keys of a name. RETURN does it, RUN/STOP gives up, DEL",
        "; takes a letter back",
        L("typing", f"cmp #{RETURN}"),
        L("", "beq t_go"),
        L("", f"cmp #{STOP}"),
        L("", "beq t_stop"),
        L("", f"cmp #${DEL:02x}"),
        L("", "beq t_del"),
        L("", "cmp #$20", "letters, digits and signs: $20-$5f"),
        L("", "bcc t_out"),
        L("", "cmp #$60"),
        L("", "bcs t_out"),
        L("", "ldy nlen"),
        L("", f"cpy #{NAME_MAX}"),
        L("", "bcs t_out"),
        L("", "sta name,y"),
        L("", "inc nlen"),
        L("", "jmp prompt"),
        L("t_del", "lda nlen"),
        L("", "beq t_out"),
        L("", "dec nlen"),
        L("", "jmp prompt"),
        L("t_out", "rts"),
        L("t_stop", "lda #0"),
        L("", "sta mode"),
        L("", "jmp help_msg"),
        L("t_go", "lda mode"),
        L("", "ldx #0"),
        L("", "stx mode"),
        L("", "cmp #$53"),
        L("", "bne t_load"),
        L("", "jmp save"),
    ]
    if write:
        out += [L("t_load", "cmp #$57", "W: the frames written as source"),
                L("", "bne t_ld"),
                L("", "jmp write"),
                L("t_ld", "jmp load")]
    else:
        out.append(L("t_load", "jmp load"))
    out += [
        "",
        "; prompt: the message line: SAVE AS: or LOAD:, the name, a cursor",
        L("prompt", "ldx #0"),
        L("", "lda mode"),
    ]
    if write:
        out += [
            L("", "cmp #$57"),
            L("", "bne pm_sl"),
            L("pm_wr", "lda pr_w,x"),
            L("", "sta msgbuf,x"),
            L("", "inx"),
            L("", f"cpx #{len(PROMPT['W'])}"),
            L("", "bne pm_wr"),
            L("", "beq pm_name"),
            L("pm_sl", "cmp #$53"),
        ]
    else:
        out.append(L("", "cmp #$53"))
    out += [
        L("", "bne pm_load"),
        L("pm_save", "lda pr_s,x"),
        L("", "sta msgbuf,x"),
        L("", "inx"),
        L("", f"cpx #{len(PROMPT['S'])}"),
        L("", "bne pm_save"),
        L("", "beq pm_name"),
        L("pm_load", "lda pr_l,x"),
        L("", "sta msgbuf,x"),
        L("", "inx"),
        L("", f"cpx #{len(PROMPT['L'])}"),
        L("", "bne pm_load"),
        L("pm_name", "ldy #0", "the name, in screen codes"),
        L("pm_ch", "cpy nlen"),
        L("", "beq pm_cur"),
        L("", "lda name,y"),
        L("", "jsr toscreen"),
        L("", "sta msgbuf,x"),
        L("", "inx"),
        L("", "iny"),
        L("", "bne pm_ch"),
        L("pm_cur", f"lda #${SWATCH:02x}", "a reversed space: the cursor"),
        L("", "sta msgbuf,x"),
        L("", "inx"),
        L("", "jmp fill", "spaces to the end of the line"),
        "",
        "; help_msg: the help on the message line",
        L("help_msg", "ldx #0"),
        L("hm_ch", "lda help,x"),
        L("", "sta msgbuf,x"),
        L("", "inx"),
        L("", f"cpx #{len(s.help)}"),
        L("", "bne hm_ch"),
        L("fill", "lda #$20", "spaces from X to the end of the line"),
        L("fl_sp", "cpx #40"),
        L("", "beq fl_out"),
        L("", "sta msgbuf,x"),
        L("", "inx"),
        L("", "bne fl_sp"),
        L("fl_out", "rts"),
        "",
        "; toscreen: a PETSCII letter, digit or sign in A as a screen code",
        L("toscreen", "cmp #$40"),
        L("", "bcc ts_out", "$20-$3f: the same"),
        L("", "sec"),
        L("", "sbc #$40", "$40-$5f: less $40"),
        L("ts_out", "rts"),
    ]
    return out


def char_keys():
    return [
        L("k_next", "inc cur", "the character after: 0-255, round"),
        L("", "jmp repaint"),
        L("k_prev", "dec cur", "the character before"),
        L("", "jmp repaint"),
        L("k_below", "lda cur", f"{PV_WIDE} on: the one below it in the set"),
        L("", "clc"),
        L("", f"adc #{PV_WIDE}"),
        L("", "sta cur"),
        L("", "jmp repaint"),
        L("k_above", "lda cur", f"{PV_WIDE} back: the one above it"),
        L("", "sec"),
        L("", f"sbc #{PV_WIDE}"),
        L("", "sta cur"),
        L("", "jmp repaint"),
    ]


def char_grid():
    """setdata, regs, show and panel of the character editor"""
    out = [
        "; setdata: data = EDIT + 8 x cur",
        L("setdata", "lda #0"),
        L("", "sta data+1"),
        L("", "lda cur"),
        L("", "asl"),
        L("", "rol data+1"),
        L("", "asl"),
        L("", "rol data+1"),
        L("", "asl"),
        L("", "rol data+1"),
        L("", "sta data"),
        L("", "lda data+1"),
        L("", "clc"),
        L("", "adc #>EDIT"),
        L("", "sta data+1"),
        L("", "rts"),
        "",
        "; regs: the colours and the mode from SETUP into the VIC-II, the set's",
        "; Color RAM, and the colours the grid draws a pixel's value in. A",
        "; multicolour character's pairs: 01 BG1, 10 BG2, 11 its Color RAM, which",
        "; has only three bits for a colour: the fourth says multicolour",
        L("regs", "lda SETUP+5", "the background"),
        L("", "sta BACKGROUND"),
        L("", f"lda #{DOT_COLOUR}"),
        L("", "sta pcol"),
        L("", "lda SETUP+3", "shared colour 1: pair 01"),
        L("", "sta BG1"),
        L("", "sta pcol+1"),
        L("", "lda SETUP+4", "shared colour 2: pair 10"),
        L("", "sta BG2"),
        L("", "ldx SETUP+1"),
        L("", "bne rc_mc"),
        L("", "lda SETUP+2", "hires: a 1 is the character's colour"),
        L("", "sta pcol+2"),
        L("", "sta pcol+3"),
        L("", "tay"),
        L("", "lda #$08"),
        L("", "bne rc_set"),
        L("rc_mc", "sta pcol+2"),
        L("", "lda SETUP+2", "multicolour: pair 11 its colour, 0-7..."),
        L("", "and #7"),
        L("", "sta pcol+3"),
        L("", "ora #8", "...and bit 3 set"),
        L("", "tay"),
        L("", "lda #$18", "CTRL2: multicolour"),
        L("rc_set", "sta ctrl2", "for the interrupt at the top of the set"),
        L("", "tya"),
        L("", f"ldx #{PV_WIDE - 1}", "the set's Color RAM"),
    ]
    out.append(L("rc_col", f"sta COLRAM+{screen_at(PV_ROW, PV_COL) - SCREEN},x"))
    for r in range(1, 256 // PV_WIDE):
        out.append(L("", f"sta COLRAM+{screen_at(PV_ROW + r, PV_COL) - SCREEN},x"))
    out += [
        L("", "dex"),
        L("", "bpl rc_col"),
        L("", "ldx SETUP+1"),
        L("", "txa", "the cursor two cells wide in multicolour"),
        L("", "sta SPEXPX"),
        L("", "inx"),
        L("", "stx step", "a pixel: 1 cell, or 2"),
        L("", "rts"),
        "",
        "; show: the cursor over its cell, the marker over the character in the set,",
        "; then the panel",
        L("show", "lda cx"),
        L("", "asl"),
        L("", "asl"),
        L("", "asl"),
        L("", "clc"),
        L("", f"adc #{GRID_X}"),
        L("", "sta SP0X"),
        L("", "lda cy"),
        L("", "asl"),
        L("", "asl"),
        L("", "asl"),
        L("", "clc"),
        L("", f"adc #{GRID_Y}"),
        L("", "sta SP0Y"),
        L("", f"lda #{CURSOR_BLOCK}"),
        L("", "sta SCREEN+$3f8"),
        L("", "sta SCREEN+$3f9", "the marker: the cursor's shape"),
        L("", "lda cur", "its column: X = 8 x (cur and 31) + ..."),
        L("", f"and #{PV_WIDE - 1}"),
        L("", "asl"),
        L("", "asl"),
        L("", "asl"),
        L("", "clc"),
        L("", f"adc #{24 + 8 * PV_COL}"),
        L("", "sta SP0X+2"),
        L("", "lda #0", "...past 255: the ninth bit, sprite 1's"),
        L("", "rol"),
        L("", "asl"),
        L("", "sta MSIGX"),
        L("", "lda cur", "its row: Y = 8 x (cur / 32) + ..."),
        L("", "lsr"),
        L("", "lsr"),
        L("", "and #%00111000"),
        L("", "clc"),
        L("", f"adc #{50 + 8 * PV_ROW}"),
        L("", "sta SP0Y+2"),
        "",
        "; panel: the character, the mode, the pen, the cursor's place, the colours,",
        "; the message line",
        L("panel", "lda cur", "the character, in hex"),
        L("", "jsr hex"),
        L("", f"stx ${screen_at(*C_FIELDS['char']):04x}"),
        L("", f"sta ${screen_at(*C_FIELDS['char']) + 1:04x}"),
    ]
    return out


def hex_code():
    return [
        "; hex: A as two hex digits: X the high one, A the low, screen codes",
        L("hex", "pha"),
        L("", "lsr"),
        L("", "lsr"),
        L("", "lsr"),
        L("", "lsr"),
        L("", "tax"),
        L("", "lda hexd,x"),
        L("", "tax"),
        L("", "pla"),
        L("", "and #15"),
        L("", "tay"),
        L("", "lda hexd,y"),
        L("", "rts"),
    ]


def grid_code(s=SPRITE):
    char = s.kind == "char"
    out = [
        "; paint: the pen into the pixel under the cursor, then its byte drawn",
        L("paint", "jsr setdata"),
        L("", "ldx cy"),
        L("", "stx row"),
        L("", "lda cx"),
        L("", "lsr"),
        L("", "lsr"),
        L("", "lsr"),
        L("", "sta col", "the byte under the cursor: 0-2"),
        L("", "clc"),
        L("", "adc rowoff,x"),
        L("", "tay", "Y: its place in the frame"),
        L("", "lda cx"),
        L("", "and #7"),
        L("", "tax", "X: the pixel's bit, from the left"),
        L("", "lda SETUP+1"),
        L("", "bne pt_mc"),
        L("", "lda hmask,x", "hires: one bit..."),
        L("", "ldx pen"),
        L("", "bne pt_set"),
        L("", "eor #$ff", "...cleared, pen 0"),
        L("", "and (data),y"),
        L("", "jmp pt_put"),
        L("pt_set", "ora (data),y", "...or set, pen 1"),
        L("", "jmp pt_put"),
        L("pt_mc", "txa", "multicolour: a pair"),
        L("", "lsr"),
        L("", "sta pair", "0-3"),
        L("", "tax"),
        L("", "lda (data),y"),
        L("", "and pclear,x", "the pair cleared..."),
        L("", "sta bits"),
        L("", "lda pen", "...and the pen put in: pshift + 4 x pen + pair"),
        L("", "asl"),
        L("", "asl"),
        L("", "ora pair"),
        L("", "tax"),
        L("", "lda pshift,x"),
        L("", "ora bits"),
        L("pt_put", "sta (data),y"),
        "",
        f"; drawbyte: the eight cells of byte `col` (0-{s.bpr - 1}) of row `row` (0-{s.rows - 1}):",
        "; in hires a glyph a bit, in multicolour two cells a pair",
        L("drawbyte", "ldy row"),
        L("", "ldx col"),
        L("", "lda rowlo,y"),
        L("", "clc"),
        L("", "adc eight,x"),
        L("", "sta ptr", "the byte's first cell..."),
        L("", "sta cptr", "...and its Color RAM"),
        L("", "lda rowhi,y"),
        L("", "adc #0"),
        L("", "sta ptr+1"),
        L("", "clc"),
        L("", f"adc #>(COLRAM-SCREEN)"),
        L("", "sta cptr+1"),
        L("", "lda rowoff,y"),
        L("", "clc"),
        L("", "adc col"),
        L("", "tay"),
        L("", "lda (data),y"),
        L("", "sta bits"),
        L("", "ldy #0"),
        L("", "lda SETUP+1"),
        L("", "bne db_mc"),
        L("db_hi", "asl bits", "hires: bit 7 first"),
        L("", "bcc db_off"),
        L("", f"lda #${G['full']:02x}", "1: the full glyph..."),
        L("", "sta (ptr),y"),
        L("", "lda pcol+2", "...in the sprite's colour"),
        L("", "jmp db_put"),
        L("db_off", f"lda #${G['dot']:02x}", "0: a dot..."),
        L("", "sta (ptr),y"),
        L("", "lda pcol", "...in the dots' colour"),
        L("db_put", "sta (cptr),y"),
        L("", "iny"),
        L("", "cpy #8"),
        L("", "bne db_hi"),
        L("", "rts"),
        L("db_mc", "lda #0", "multicolour: the pair's two bits..."),
        L("", "asl bits"),
        L("", "rol"),
        L("", "asl bits"),
        L("", "rol"),
        L("", "tax", "...0-3"),
        L("", "lda lglyph,x", "the left cell"),
        L("", "sta (ptr),y"),
        L("", "lda pcol,x"),
        L("", "sta (cptr),y"),
        L("", "iny"),
        L("", "lda rglyph,x", "the right cell"),
        L("", "sta (ptr),y"),
        L("", "lda pcol,x"),
        L("", "sta (cptr),y"),
        L("", "iny"),
        L("", "cpy #8"),
        L("", "bne db_mc"),
        L("", "rts"),
        "",
        "; redraw: the registers, then the whole grid; repaint: the grid alone",
        L("redraw", "jsr regs"),
        L("repaint", "jsr setdata"),
        L("", "lda #0"),
        L("", "sta row"),
        L("rp_row", "lda #0"),
        L("", "sta col"),
        L("rp_byte", "jsr drawbyte"),
        L("", "inc col"),
        L("", "lda col"),
        L("", f"cmp #{s.bpr}"),
        L("", "bne rp_byte"),
        L("", "inc row"),
        L("", "lda row"),
        L("", f"cmp #{s.rows}"),
        L("", "bne rp_row"),
        L("", "rts"),
        "",
    ]
    out += char_grid() if char else [
        "; setdata: data = FRAMES + 64 x cur",
        L("setdata", "lda cur"),
        L("", "lsr"),
        L("", "lsr"),
        L("", "clc"),
        L("", "adc #>FRAMES"),
        L("", "sta data+1"),
        L("", "lda cur"),
        L("", "and #3"),
        L("", "lsr"),
        L("", "ror"),
        L("", "ror", "(cur and 3) x 64"),
        L("", "sta data"),
        L("", "rts"),
        "",
        "; regs: the colours and the mode from SETUP into the VIC-II, and the",
        "; colours the grid draws a pixel's value in",
        L("regs", "lda SETUP+5", "the background"),
        L("", "sta BACKGROUND"),
        L("", "lda SETUP+2", "the sprite's colour: both previews"),
        L("", "sta SP0COL+1"),
        L("", "sta SP0COL+2"),
        L("", "sta pcol+2"),
        L("", "lda SETUP+3"),
        L("", "sta SPMC0"),
        L("", "sta pcol+1"),
        L("", "lda SETUP+4"),
        L("", "sta SPMC1"),
        L("", "sta pcol+3"),
        L("", f"lda #{DOT_COLOUR}"),
        L("", "sta pcol"),
        L("", "ldx SETUP+1"),
        L("", "lda #%00000100", "the big preview twice as wide..."),
        L("", "cpx #0"),
        L("", "beq rg_wide"),
        L("", "ora #%00000001", "...and the cursor too, in multicolour"),
        L("rg_wide", "sta SPEXPX"),
        L("", "lda #0"),
        L("", "cpx #0"),
        L("", "beq rg_mc"),
        L("", "lda #%00000110", "the previews multicolour"),
        L("rg_mc", "sta SPMC"),
        L("", "inx"),
        L("", "stx step", "a pixel: 1 cell, or 2"),
        L("", "rts"),
        "",
        "; animate: in turn, each frame for a few passes",
        L("animate", "lda anim"),
        L("", "beq an_out"),
        L("", "dec atick"),
        L("", "bne an_out"),
        L("", f"lda #{SPEED}"),
        L("", "sta atick"),
        L("", "inc shown"),
        L("", "lda shown"),
        L("", "cmp SETUP"),
        L("", "bcc an_out"),
        L("", "lda #0"),
        L("", "sta shown"),
        L("an_out", "rts"),
        "",
        "; show: the cursor over its cell, the previews' frame, then the panel",
        L("show", "lda cx"),
        L("", "asl"),
        L("", "asl"),
        L("", "asl"),
        L("", "clc"),
        L("", f"adc #{GRID_X}"),
        L("", "sta SP0X"),
        L("", "lda cy"),
        L("", "asl"),
        L("", "asl"),
        L("", "asl"),
        L("", "clc"),
        L("", f"adc #{GRID_Y}"),
        L("", "sta SP0Y"),
        L("", f"lda #{CURSOR_BLOCK}"),
        L("", "sta SCREEN+$3f8"),
        L("", "lda cur", "the frame in the grid..."),
        L("", "ldx anim"),
        L("", "beq sh_still"),
        L("", "lda shown", "...or the animation's"),
        L("sh_still", "clc"),
        L("", "adc #BLOCK0"),
        L("", "sta SCREEN+$3f9"),
        L("", "sta SCREEN+$3fa"),
        "",
        "; panel: the frame, the mode, the pen, the cursor's place, the colours,",
        "; the animation, the message line",
        L("panel", "ldx cur"),
        L("", "inx"),
        L("", "txa"),
        L("", "ora #$30"),
        L("", f"sta ${screen_at(*FIELDS['frame']):04x}"),
        L("", "lda SETUP"),
        L("", "ora #$30"),
        L("", f"sta ${screen_at(*FIELDS['count']):04x}"),
    ]
    out += [
        L("", "lda SETUP+1", "HIRES or MULTI: five letters from modetx"),
        L("", "asl"),
        L("", "asl"),
        L("", "adc SETUP+1"),
        L("", "tax"),
        L("", "ldy #0"),
        L("pn_mode", "lda modetx,x"),
        L("", f"sta ${screen_at(*s.fields['mode']):04x},y"),
        L("", "inx"),
        L("", "iny"),
        L("", "cpy #5"),
        L("", "bne pn_mode"),
        L("", "lda pen"),
        L("", "ora #$30"),
        L("", f"sta ${screen_at(*s.fields['pen']):04x}"),
        L("", "lda cx", "the pixel's column: in multicolour, the pair's"),
        L("", "ldx SETUP+1"),
        L("", "beq pn_x"),
        L("", "lsr"),
        L("pn_x", "jsr two"),
        L("", f"stx ${screen_at(*s.fields['x']):04x}"),
        L("", f"sta ${screen_at(*s.fields['x']) + 1:04x}"),
        L("", "lda cy"),
        L("", "jsr two"),
        L("", f"stx ${screen_at(*s.fields['y']):04x}"),
        L("", f"sta ${screen_at(*s.fields['y']) + 1:04x}"),
        L("", "lda SETUP+2", "the swatches: the four colours"),
        L("", f"sta ${COLRAM + 40 * 7 + s.swatch_col:04x}"),
        L("", "lda SETUP+3"),
        L("", f"sta ${COLRAM + 40 * 8 + s.swatch_col:04x}"),
        L("", "lda SETUP+4"),
        L("", f"sta ${COLRAM + 40 * 9 + s.swatch_col:04x}"),
        L("", "lda SETUP+5"),
        L("", f"sta ${COLRAM + 40 * 10 + s.swatch_col:04x}"),
    ]
    if not char:
        out += [
        L("", "lda anim", "OFF or ON"),
        L("", "asl"),
        L("", "adc anim"),
        L("", "tax"),
        L("", "ldy #0"),
        L("pn_anim", "lda animtx,x"),
        L("", f"sta ${screen_at(*FIELDS['anim']):04x},y"),
        L("", "inx"),
        L("", "iny"),
        L("", "cpy #3"),
        L("", "bne pn_anim"),
        ]
    out += [
        L("", "ldx #39", "the message line"),
        L("pn_msg", "lda msgbuf,x"),
        L("", f"sta ${screen_at(MSG_ROW, 0):04x},x"),
        L("", "dex"),
        L("", "bpl pn_msg"),
        L("", "rts"),
        "",
    ]
    out += hex_code() + [""] if char else []
    out += [
        "; two: A (0-99) as two digits: X the tens, A the units, screen codes",
        L("two", "ldx #$30"),
        L("tw_ten", "cmp #10"),
        L("", "bcc tw_out"),
        L("", "sbc #10"),
        L("", "inx"),
        L("", "bne tw_ten"),
        L("tw_out", "ora #$30"),
        L("", "rts"),
    ]
    return out


def disk_code(s=SPRITE):
    char = s.kind == "char"
    base = "EDIT" if char else "FRAMES"
    out = [
        "; save: the " + ("set" if char else "frames") + " and SETUP to the file named, on drive 8",
        L("save", "jsr setname"),
        L("", f"lda #<{base}", "the start, in two bytes of zero page..."),
        L("", "sta ptr"),
        L("", f"lda #>{base}"),
        L("", "sta ptr+1"),
        L("", "lda #ptr", "...which A names"),
        L("", "ldx #<SETUP_END", "the end, one past the last byte"),
        L("", "ldy #>SETUP_END"),
        L("dsave", "jsr SAVE"),
        L("", "jmp status", "what the drive says"),
        "",
        f"; load: the file named into {base}, whatever address its first two bytes",
        "; give (secondary address 0); then SETUP, if the file was long enough",
        L("load", "jsr setname"),
        L("", "lda #0", "load, not verify..."),
        L("", f"ldx #<{base}", "...here"),
        L("", f"ldy #>{base}"),
        L("dload", "jsr LOAD"),
        L("", "bcs status", "no file: the drive says why"),
    ]
    if char:
        out += [
            L("", "jsr status"),
            L("", "lda SETUP+1", "the mode, 0 or 1"),
            L("", "and #1"),
            L("", "sta SETUP+1"),
            L("", "beq lc_hi"),
            L("", "lda cx", "multicolour: the cursor on a pair"),
            L("", "and #$fe"),
            L("", "sta cx"),
            L("", "jmp redraw"),
            L("lc_hi", "lda pen", "hires: pens 0 and 1"),
            L("", "cmp #2"),
            L("", "bcc lc_ok"),
            L("", "lda #1"),
            L("", "sta pen"),
            L("lc_ok", "jmp redraw"),
        ]
    else:
        out += [
        L("", "stx end", "one past the last byte loaded"),
        L("", "sty end+1"),
        L("", "jsr status"),
        L("", "lda end+1", "SETUP loaded too?"),
        L("", "cmp #>SETUP_END"),
        L("", "bcc ld_count"),
        L("", "lda end"),
        L("", "cmp #<SETUP_END"),
        L("", "bcs ld_setup"),
        L("ld_count", "lda end", "no: as many frames as the file has bytes for..."),
        L("", "clc"),
        L("", "adc #63"),
        L("", "sta end"),
        L("", "lda end+1"),
        L("", "adc #0"),
        L("", "sec"),
        L("", "sbc #>FRAMES"),
        L("", "asl end", "...(end - FRAMES + 63) / 64: the top two bits"),
        L("", "rol"),
        L("", "asl end", "of the low byte under the high byte"),
        L("", "rol"),
        L("", "sta SETUP"),
        L("ld_setup", "lda SETUP", "the count, 1-8"),
        L("", "bne ld_max"),
        L("", "lda #1"),
        L("ld_max", f"cmp #{NFRAMES + 1}"),
        L("", "bcc ld_ok"),
        L("", f"lda #{NFRAMES}"),
        L("ld_ok", "sta SETUP"),
        L("", "lda SETUP+1", "the mode, 0 or 1"),
        L("", "and #1"),
        L("", "sta SETUP+1"),
        L("", "beq ld_cur"),
        L("", "lda cx"),
        L("", "and #$fe"),
        L("", "sta cx"),
        L("", "lda pen", "(any pen in multicolour; in hires 0-1)"),
        L("ld_cur", "lda #0", "the first frame, still"),
        L("", "sta cur"),
        L("", "sta anim"),
        L("", "sta shown"),
        L("", "lda SETUP+1"),
        L("", "bne ld_draw"),
        L("", "lda pen"),
        L("", "cmp #2"),
        L("", "bcc ld_draw"),
        L("", "lda #1"),
        L("", "sta pen"),
        L("ld_draw", "jmp redraw"),
        ]
    out += [
        "",
        "; setname: the name typed, file 1 on drive 8, secondary address 0",
        L("setname", "lda nlen"),
        L("", "ldx #<name"),
        L("", "ldy #>name"),
        L("", "jsr SETNAM"),
        L("", "lda #1"),
        L("", "ldx #8"),
        L("", "ldy #0"),
        L("", "jmp SETLFS"),
        "",
        "; status: the drive's message, from its command channel (15), on the",
        "; message line: 00, OK,00,00 or what went wrong",
        L("status", "lda #0", "no name"),
        L("", "jsr SETNAM"),
        L("", "lda #15"),
        L("", "ldx #8"),
        L("", "ldy #15"),
        L("", "jsr SETLFS"),
        L("", "jsr OPEN"),
        L("", "ldx #15"),
        L("", "jsr CHKIN"),
        L("", "lda #0"),
        L("", "sta tmp", "where the next letter goes"),
        L("st_ch", "jsr CHRIN"),
        L("", f"cmp #{RETURN}", "the message ends with a RETURN"),
        L("", "beq st_end"),
        L("", "jsr toscreen"),
        L("", "ldx tmp"),
        L("", "sta msgbuf,x"),
        L("", "inc tmp"),
        L("", "cpx #39"),
        L("", "bcc st_ch"),
        L("st_end", "jsr CLRCHN"),
        L("", "lda #15"),
        L("", "jsr CLOSE"),
        L("", "ldx tmp"),
        L("", "jmp fill"),
    ]
    return out


def mirror_code():
    return [
        "; k_mirror: the frame turned round, left to right. In each row the first",
        "; and the third byte change places, and every byte is turned round by flip",
        L("k_mirror", "jsr setdata"),
        L("", "ldy #0", "Y: a row's first byte"),
        L("mr_row", "lda (data),y", "the first byte..."),
        L("", "jsr flip"),
        L("", "pha", "...turned, kept for the third"),
        L("", "iny"),
        L("", "iny"),
        L("", "lda (data),y", "the third..."),
        L("", "jsr flip"),
        L("", "dey"),
        L("", "dey"),
        L("", "sta (data),y", "...turned, the first"),
        L("", "iny"),
        L("", "lda (data),y", "the middle one, turned where it is"),
        L("", "jsr flip"),
        L("", "sta (data),y"),
        L("", "iny"),
        L("", "pla"),
        L("", "sta (data),y", "the third"),
        L("", "iny"),
        L("", "cpy #63"),
        L("", "bne mr_row"),
        L("", "jmp repaint"),
        "",
        "; flip: A turned round: in hires bit by bit; in multicolour pair by pair,",
        "; the two bits of each pair kept in their order",
        L("flip", "sta bits"),
        L("", "lda SETUP+1"),
        L("", "bne fp_mc"),
        L("", "ldx #8", "hires: eight bits, from the right..."),
        L("fp_bit", "lsr bits"),
        L("", "rol", "...in at the right: the first ends at the left"),
        L("", "dex"),
        L("", "bne fp_bit"),
        L("", "rts"),
        L("fp_mc", "lda #0"),
        L("", "ldx #4", "multicolour: four pairs"),
        L("fp_pair", "asl", "what is there, a pair to the left..."),
        L("", "asl"),
        L("", "sta pair"),
        L("", "lda bits"),
        L("", "and #3", "...and the next pair from the right in"),
        L("", "ora pair"),
        L("", "lsr bits"),
        L("", "lsr bits"),
        L("", "dex"),
        L("", "bne fp_pair"),
        L("", "rts"),
    ]


WTEXTS = [("wt_frame", "; FRAME "), ("wt_byte", "!BYTE "), ("wt_pad", "!BYTE 0\r")]


def write_code():
    out = [
        "; k_write: W, a name, then RETURN",
        L("k_write", "lda #$57"),
        L("", "jmp k_name"),
        "",
        "; write: the frames as ACME source, in a sequential file: for each frame a",
        "; comment, a line of !BYTE for each of its 21 rows, the bits as . and #,",
        "; and the 64th byte, 0. The text is PETSCII, which is ASCII here",
        L("write", "ldx nlen", "the name, then ,S,W: sequential, to be written"),
        L("", "ldy #0"),
        L("wr_sfx", "lda suffix,y"),
        L("", "sta name,x"),
        L("", "inx"),
        L("", "iny"),
        L("", f"cpy #{len(SUFFIX)}"),
        L("", "bne wr_sfx"),
        L("", "txa", "the name's length, with the suffix"),
        L("", "ldx #<name"),
        L("", "ldy #>name"),
        L("", "jsr SETNAM"),
        L("", "lda #2"),
        L("", "ldx #8"),
        L("", "ldy #2", "secondary address 2: a channel for data"),
        L("", "jsr SETLFS"),
        L("", "jsr OPEN"),
        L("", "ldx #2"),
        L("", "jsr CHKOUT", "CHROUT now writes to the file"),
        L("", "lda #<FRAMES"),
        L("", "sta ptr"),
        L("", "lda #>FRAMES"),
        L("", "sta ptr+1"),
        L("", "lda #0"),
        L("", "sta end", "the frame, 0 first"),
        L("wr_frame", "ldx #wt_frame-wtexts"),
        L("", "jsr wtext"),
        L("", "lda end"),
        L("", "clc"),
        L("", "adc #$31", "its number, 1-8"),
        L("", "jsr CHROUT"),
        L("", f"lda #{RETURN}"),
        L("", "jsr CHROUT"),
        L("", "lda #0"),
        L("", "sta row"),
        L("wr_row", "ldx #wt_byte-wtexts"),
        L("", "jsr wtext"),
        L("", "lda #0"),
        L("", "sta col"),
        L("wr_byte", "lda #$25", "%"),
        L("", "jsr CHROUT"),
        L("", "ldy col"),
        L("", "lda (ptr),y"),
        L("", "sta bits"),
        L("", "lda #8"),
        L("", "sta pair", "eight bits"),
        L("wr_bit", "asl bits"),
        L("", "lda #$2e", ". for a 0..."),
        L("", "bcc wr_put"),
        L("", "lda #$23", "...# for a 1"),
        L("wr_put", "jsr CHROUT"),
        L("", "dec pair"),
        L("", "bne wr_bit"),
        L("", "inc col"),
        L("", "lda col"),
        L("", "cmp #3"),
        L("", "beq wr_eol"),
        L("", "lda #$2c", "a comma between the three"),
        L("", "jsr CHROUT"),
        L("", "jmp wr_byte"),
        L("wr_eol", f"lda #{RETURN}"),
        L("", "jsr CHROUT"),
        L("", "lda ptr", "the next row: three bytes on"),
        L("", "clc"),
        L("", "adc #3"),
        L("", "sta ptr"),
        L("", "bcc wr_nc"),
        L("", "inc ptr+1"),
        L("wr_nc", "inc row"),
        L("", "lda row"),
        L("", f"cmp #{ROWS}"),
        L("", "bne wr_row"),
        L("", "ldx #wt_pad-wtexts", "the 64th byte..."),
        L("", "jsr wtext"),
        L("", "inc ptr", "...which the next frame starts after"),
        L("", "bne wr_nf"),
        L("", "inc ptr+1"),
        L("wr_nf", "inc end"),
        L("", "lda end"),
        L("", "cmp SETUP", "every frame"),
        L("", "bne wr_frame"),
        L("", "jsr CLRCHN"),
        L("", "lda #2"),
        L("", "jsr CLOSE"),
        L("", "jmp status", "what the drive says"),
        "",
        "; wtext: one of the texts, from X to its 0",
        L("wtext", "stx tmp"),
        L("wt_ch", "ldx tmp"),
        L("", "lda wtexts,x"),
        L("", "beq wt_out"),
        L("", "jsr CHROUT"),
        L("", "inc tmp"),
        L("", "bne wt_ch"),
        L("wt_out", "rts"),
        L("wtexts", "", "PETSCII's capitals are ASCII's; 13 is RETURN"),
    ]
    for label, text in WTEXTS:
        body = text.rstrip("\r")
        tail = ", 13, 0" if text.endswith("\r") else ", 0"
        out.append(L(label, f'!text "{body}"{tail}'))
    return out


def assemble_editor(name, what, s=SPRITE, extra_keys=(), extra_code=(), write=False):
    out = head(name, what) + constants(s) + [""] + setup_code(s) + [""] + init_code(s)
    out += [""] + input_code(s, write) + [""] + grid_code(s) + [""] + disk_code(s)
    if extra_code:
        out += [""] + list(extra_code)
    out += [""] + tables(s, extra_keys)
    return "\n".join(out) + "\n"


PROGRAMS = {
    "editor": ("a sprite editor: a grid of 24 x 21 characters, the sprite itself "
               "beside it, joystick and keyboard, hires and multicolour, eight frames "
               "animated, files on disk", dict()),
    "mirror": ("variation 2, the editor with one more key: X turns the frame round, "
               "left to right", dict(extra_keys=EXTRA_KEYS["mirror"],
                                     extra_code=mirror_code())),
    "source": ("variation 3, the editor with one more key: W writes the frames to "
               "the disk as ACME source", dict(extra_keys=EXTRA_KEYS["source"],
                                               extra_code=write_code(), write=True)),
    "chars": ("variation 1, the editor made a character editor: a grid of 8 x 8, the "
              "set itself edited, the set on the screen below it",
              dict(s=CHAR)),
}


def sources():
    out = {}
    for n, (what, kw) in PROGRAMS.items():
        text = assemble_editor(n, what, **kw)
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
    print(len(PROGRAMS), "sources")


if __name__ == "__main__":
    main()
