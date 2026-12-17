#!/usr/bin/env python3
"""gen31.py -- the sources of chapter 31, "A game screen: a scrolling map,
sixteen sprites, and a panel".

    python3 gen31.py

Then ACME, for each: acme -f cbm -o NAME.prg NAME.asm

No source of this chapter is written by hand. The map, the rules and the
demonstration's joystick are in world31.py, which meas31.py also runs; the
glyphs are chapter 10's multicolour tiles (mctiles.txt), chapter 9's digits
(digits.txt), chapter 30's letters (font.txt) and the energy bar drawn here
(bar.txt); the shapes are chapter 29's four and the player's six, drawn here
(shapes.txt). tools/glyphs.py and tools/sprites.py turn them into bytes. The
engine is chapter 28's (the copies, the cut above the panel) and the
multiplexer chapter 29's, both taken from their generators. It writes:

    map.asm         the map in a window of 38 x 19 cells over the panel: the
                    engine of chapter 28 standing still
    player.asm      the player, walked by the demonstration's joystick or a
                    real one: ladders, floors, gems; the camera follows him
    enemies.asm     sixteen enemies on their rounds, on chapter 29's
                    multiplexer: seven sprites shared, sprite 7 the player's
    game.asm        the whole screen: hits, fire and water, the score, the
                    gems and the energy in the panel
    budget.asm      game.asm painting the border a colour for each piece of
                    the frame's work while it runs
    more.asm        24 enemies instead of 16
    locked.asm      the camera locked on the player: no dead zone
    pixels.asm      the hits found by the VIC-II: sprite 7's bit in $D01E
    sink.asm        the floor read from the screen, as if it did not scroll:
                    the player stands in the air or in the girder (Where it
                    breaks)

Every program counts its frames in `frames` ($02); chapter 31's photographs
use the count to save the memory and to watch the stores of one frame.
"""
import os
import shutil
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "ch28"))
sys.path.insert(0, os.path.join(ROOT, "ch29"))
sys.path.insert(0, HERE)
import gen28 as G28             # noqa: E402
import gen29 as G29             # noqa: E402
import glyphs as GL             # noqa: E402
import world31 as W             # noqa: E402

L = G28.L
SCREEN, SCREEN_B = G28.SCREEN_A, G28.SCREEN_B
SET = G28.SET
MAP_AT = 0x4000
SHAPES_AT = W.FIRST_BLOCK * 64
assert SHAPES_AT == 0x3C00
ROWS = G28.PANEL_ROWS            # 19 rows of map
FRAME_LINE, CUT_LINE = G28.FRAME_LINE, G28.CUT_LINE
SLOTS = 7                        # sprites 0-6 for the enemies
PLAYER = 7                       # sprite 7: the player's, never shared
PLAYER_COLOUR = 1                # white
LETTER_FIRST = 0x01              # A-Z: chapter 30's letters, codes 1-26
BAR = 0x58                       # the bar's glyphs: $58 (empty) to $60 (eight columns)
BAR_CELLS = W.ENERGY_MAX // 8

PANEL_ROW_SCORE, PANEL_ROW_ENERGY = 20, 22
SCORE_TEXT = (PANEL_ROW_SCORE, 2, "score")
GEMS_TEXT = (PANEL_ROW_SCORE, 24, "gems")
ENERGY_TEXT = (PANEL_ROW_ENERGY, 2, "energy")
SCORE_AT = (PANEL_ROW_SCORE, 8)          # five digits
GEMS_AT = (PANEL_ROW_SCORE, 29)          # two digits
BAR_AT = (PANEL_ROW_ENERGY, 9)           # 24 cells
PANEL_COLOURS = {19: 2, 20: 1, 21: 1, 22: 5, 23: 1, 24: 2}
TOTAL_GEMS = sum(r.count("$") for r in W.MAP)

# --------------------------------------------------------------------------- the programs

PROGRAMS = {
    "map": dict(what="the map in a window of 38 x 19 cells over the panel: chapter 28's "
                "engine, standing still", player=False, n=0),
    "player": dict(what="the player, walked by the demonstration's joystick or by a real "
                   "one: floors, ladders, walls, gems; the camera follows him with a dead "
                   "zone", n=0),
    "enemies": dict(what="sixteen enemies on their rounds, on chapter 29's multiplexer: "
                    "sprites 0-6 shared, sprite 7 the player's", n=16),
    "game": dict(what="the whole game screen: the enemies and the fire hurt, the score, "
                 "the gems and the energy in the panel", n=16, scoring=True),
    "budget": dict(what="game.asm painting the border a colour for each piece of the "
                   "frame's work while it runs", n=16, scoring=True, budget=True),
    "more": dict(what="game.asm with 24 enemies instead of 16", n=24, scoring=True),
    "locked": dict(what="game.asm with the camera locked on the player: no dead zone",
                   n=16, scoring=True, zone="locked"),
    "pixels": dict(what="game.asm with the hits found by the VIC-II: sprite 7's bit in "
                   "$D01E, read in the frame's interrupt", n=16, scoring=True,
                   pixels=True),
    "sink": dict(what="game.asm reading the floor from the screen in front, its cell "
                 "worked out as if the screen did not scroll (Where it breaks)", n=16,
                 scoring=True, sink=True),
}
for _p in PROGRAMS.values():
    _p.setdefault("player", True)
    for _k in ("scoring", "budget", "pixels", "sink"):
        _p.setdefault(_k, False)
    _p.setdefault("zone", "zone")
    # chapter 29's settings for the multiplexer's routines
    _p.update(sorts=1, slots=SLOTS, walk="up", group=True, lineoff=G29.LINEOFF,
              motion="game31")


def variant(name):
    p = PROGRAMS[name]
    return ("locked" if p["zone"] == "locked" else "sink" if p["sink"] else
            "pixels" if p["pixels"] else "game")


def model(name, passes=260, tape=None):
    """world31.py's game for the program: the state after each pass"""
    p = PROGRAMS[name]
    return W.demo(p["n"], variant(name), passes, tape or W.TAPE, p["player"], p["scoring"])


# the budget's colours: (piece, colour, what)
BUDGET = [("irq", 2, "the frame's interrupt: the move, the registers, the first sprites"),
          ("copy", 8, "the copy of the screen behind"),
          ("mux", 7, "the multiplexer's interrupts"),
          ("cut", 4, "the cut above the panel"),
          ("player", 5, "the joystick and the player"),
          ("enemies", 6, "the enemies, the hits and the energy"),
          ("place", 14, "the sprites' places on the screen"),
          ("sort", 3, "the sort"),
          ("choose", 10, "the choice and the records"),
          ("panel", 13, "the panel")]
BUDGET_COLOUR = {k: c for k, c, _w in BUDGET}

# --------------------------------------------------------------------------- zero page

ZP = dict(G28.ZP)
for _k in ("tick", "ready", "cur", "next", "last", "k", "yy", "jn", "ob", "msb", "nacc",
           "key", "keyy", "ii", "ends", "masks", "rec", "wrec"):
    ZP[_k] = G29.ZP[_k]
ZP31 = dict(pxl=0x40, pxh=0x41, py=0x42, face=0x43, climb=0x44, joy=0x45, demo=0x46,
            tpos=0x47, tleft=0x49, tbits=0x4A, energy=0x4B, score=0x4C, gems=0x4E,
            hit=0x4F, qxl=0x54, qxh=0x55, qy=0x56, ax=0x57, ay=0x58, wdx=0x59, wdy=0x5A,
            pdx=0x5B, pdy=0x5C, go=0x5D, pnx=0x5E, pny=0x5F, pnptr=0x60, pmsb=0x61,
            fk=0x62, bk=0x63, hurt=0x64, gc=0x65, gr=0x66, mt0=0x67, mt1=0x68, mt2=0x69,
            mptr=0x6A, mdst=0x6C, nm0=0x6E, nm1=0x6F, coll=0x70, passes=0x71,
            shown=0x72, shgems=0x73)
assert not set(ZP31.values()) & set(ZP.values())
ZP.update(ZP31)
NOTES = dict(G28.ZP_NOTES)
NOTES.update({k: v for k, v in G29.ZP_NOTES.items() if k in ZP})
NOTES.update(step="", mdx="the move this frame: -1, 0 or 1",
             pxl="the player: X in the world, 0-511", pxh="", py="Y in the world, 0-255",
             face="0 right, 1 left", climb="1: on a ladder, moving",
             joy="what is held: up 1, down 2, left 4, right 8, fire 16",
             demo="1: the demonstration's joystick", tpos="its next entry",
             tleft="frames left in this entry", tbits="what it holds",
             energy="0-192", score="two bytes", gems="gems picked", hit="1: an enemy touches",
             qxl="a point of the world: X", qxh="", qy="Y",
             ax="the camera after the next move:", ay="X and Y in the world",
             wdx="the move this pass plans", wdy="", pdx="the move the next frame makes",
             pdy="", go="1: the frame moved; copy for the next move",
             pnx="the player's sprite for the next frame: X", pny="Y", pnptr="shape",
             pmsb="$80 if X is 256 or more", fk="what is under the feet",
             bk="what is at the feet, a row up", hurt="1: fire or water underfoot",
             gc="a gem's tile: column and row of", gr="its top left cell",
             mt0="the main program's own", mt1="workspace: the interrupts use",
             mt2="tmp, ptr and dst", mptr="", mdst="", nm0="a number to print", nm1="",
             coll="pixels.asm: $D01E, gathered", passes="the main program's passes",
             shown="the energy the bar shows", shgems="the gems the panel shows")


def zp_for(name):
    p = PROGRAMS[name]
    keys = [k for k in ZP if k not in ("step", "band", "num", "numhi", "x0", "y0", "x1")]
    keys = ["frames", "front", "xs", "ys", "mx", "my", "mdx", "mdy", "cdx", "cdy", "x0",
            "y0", "x1", "band", "nmx", "nmy", "tmp", "ptr", "dst"]
    if p["n"]:
        keys += ["tick", "ready", "cur", "next", "last", "k", "yy", "jn", "ob", "msb",
                 "nacc", "key", "keyy", "ii", "ends", "masks", "rec", "wrec"]
    else:
        keys += ["tick", "ready"]
    if not p["player"]:
        keys += ["pdx", "pdy", "go"]
    if p["player"]:
        keys += [k for k in ZP31 if k != "coll"]
    if p["pixels"]:
        keys += ["coll"]
    return keys


def head(name):
    p = PROGRAMS[name]
    out = textwrap.wrap(f"{name}.asm -- chapter 31: {p['what']}", 78, initial_indent="; ",
                        subsequent_indent="; ")
    out += ["!cpu 6510", '!source "vic.inc"', '!source "stub.inc"',
            L("BORDER_COLOUR", f"= {G28.BORDER_COLOUR}", "light grey"),
            L("SCREEN_B", f"= ${SCREEN_B:04x}", "the second screen; the first is SCREEN"),
            L("MAP", f"= ${MAP_AT:04x}", f"the map: {W.COLS} x {W.ROWS} cells, a byte a cell")]
    for k in zp_for(name):
        out += [L(k, f"= ${ZP[k]:02x}", NOTES.get(k, ""))]
    if p["n"]:
        out += [L("GAP", f"= {W.GAP}", "a sprite's next object: this far below, or none")]
    if p["player"]:
        consts = [("UP", W.UP, "the joystick's bits, set when held"), ("DOWN", W.DOWN, ""),
                  ("LEFT", W.LEFTB, ""), ("RIGHT", W.RIGHTB, ""),
                  ("SOLID", W.SOLID, "what a cell is: a bit each"), ("FLOOR", W.FLOOR, ""),
                  ("LADDER", W.LADDER, ""), ("GEMBIT", W.GEMBIT, ""), ("HURT", W.HURT, ""),
                  ("PLAYER", W.PLAYER_BLOCK, "the player's first shape")]
        for k, v, c in consts:
            out += [L(k, f"= {v}", c)]
    return out


def count():
    """the frame counted, and the monitor's four stops of chapter 29 and two
    more, which save the map"""
    return G28.count() + [L("dump4", "nop", "...takes the RAM again..."),
                          L("dump5", "nop", "...and saves the map, $4000-$47FF")]


# --------------------------------------------------------------------------- the setup

def setup(name):
    p = PROGRAMS[name]
    cx, cy = W.Game(p["n"], variant(name)).start_camera()
    mx, xs, my, ys = cx // 8, 7 - cx % 8, cy // 8, 7 - cy % 8
    out = G28.stop_cias()
    out += [L("", "lda #0"), L("", "sta SPENA", "no sprites yet"),
            L("", "sta frames", "no frames yet"), L("", "sta front", "SCREEN in front"),
            L("", "sta tick"), L("", "sta ready"),
            L("", f"lda #{xs}", f"the camera at X {cx}, Y {cy}"), L("", "sta xs"),
            L("", f"lda #{ys}"), L("", "sta ys"),
            L("", f"lda #{mx}"), L("", "sta mx"), L("", f"lda #{my}"), L("", "sta my"),
            L("", "lda #BORDER_COLOUR", "a light grey border..."), L("", "sta BORDER"),
            L("", f"lda #{G28.PAPER}", "...round black"), L("", "sta BACKGROUND"),
            L("", f"lda #{G28.MC_SHARED[1]}", "the two colours every cell shares"),
            L("", "sta BG1"), L("", f"lda #{G28.MC_SHARED[2]}"), L("", "sta BG2"),
            L("", "ldx #0", "the Color RAM: the map's rows all one colour"),
            L("", f"lda #{8 + G28.PLAY_COLOUR}", "+ 8: multicolour"),
            L("-", "sta COLRAM,x"), L("", "sta COLRAM+$100,x"),
            L("", "sta COLRAM+$200,x"), L("", "sta COLRAM+$2e8,x"),
            L("", "inx"), L("", "bne -")]
    out += [L("", "ldx #39", f"rows {ROWS}-24: the panel, hires, on both screens")]
    for r in range(ROWS, 25):
        code = G28.CODE["girder"] if r in (ROWS, 24) else W.SP
        out += [L("-" if r == ROWS else "", f"lda #${code:02x}"),
                L("", f"sta {G28.row(SCREEN, r)},x"), L("", f"sta {G28.row(SCREEN_B, r)},x"),
                L("", f"lda #{PANEL_COLOURS[r]}"), L("", f"sta {G28.row(0xD800, r)},x")]
    out += [L("", "dex"), L("", "bpl -"),
            L("", "ldx #panel_end-panel_text-1", "the panel's words and first numbers"),
            L("-", "lda panel_text,x"), L("", "ldy panel_where,x"),
            L("", "sta SCREEN+800,y"), L("", "sta SCREEN_B+800,y"),
            L("", "dex"), L("", "bpl -")]
    out += [L("", "lda mx", f"the map's rows 0-{ROWS - 1} into SCREEN"),
            L("", "sta nmx"), L("", "lda my"), L("", "sta nmy"),
            L("", "lda #0"), L("", "sta x1", "the row: x1, which the copies use later"),
            L("-", "ldx x1"),
            L("", "lda #<SCREEN"), L("", "sta dst"), L("", "lda #>SCREEN"), L("", "sta dst+1"),
            L("", "jsr putrow"),
            L("", "inc x1"), L("", "lda x1"), L("", f"cmp #{ROWS}"), L("", "bne -")]
    out += [L("", "jsr regs", "the registers for the first frame"),
            L("", f"lda #${G28.MEMPTR_A:02x}", "SCREEN, and our set at $3000"),
            L("", "sta MEMPTR")]
    if p["player"]:
        px, py = W.PLAYER_START
        out += [L("", f"lda #<{px}", f"the player at X {px}, Y {py}"), L("", "sta pxl"),
                L("", f"lda #>{px}"), L("", "sta pxh"), L("", f"lda #{py}"), L("", "sta py"),
                L("", "lda #0"), L("", "sta face"), L("", "sta climb"), L("", "sta tleft"),
                L("", "sta score"), L("", "sta score+1"), L("", "sta gems"),
                L("", "sta pdx"), L("", "sta pdy"), L("", "sta wdx"), L("", "sta wdy"),
                L("", "sta cdx"), L("", "sta cdy"), L("", "sta go"),
                L("", "sta passes"), L("", "sta shgems")]
        if p["pixels"]:
            out += [L("", "sta coll", "no collision seen yet")]
        out += [L("", f"lda #{W.ENERGY_MAX}", "the panel as the setup writes it"),
                L("", "sta shown")]
        out += [L("", "lda #1", "the demonstration, until a joystick moves"),
                L("", "sta demo"),
                L("", "lda #<tape"), L("", "sta tpos"), L("", "lda #>tape"), L("", "sta tpos+1"),
                L("", f"lda #{W.ENERGY_MAX}"), L("", "sta energy"),
                L("", f"lda #{PLAYER_COLOUR}", "sprite 7: the player, white"),
                L("", f"sta SP0COL+{PLAYER}")]
    if p["n"]:
        out += mux_setup()
    if p["player"]:
        out += [L("", "jsr camera0", "the player's sprite for the first frame"),
                L("", "jsr place")]
    if p["player"] and not p["n"]:
        out += [L("", "lda #$80", "sprite 7 only"), L("", "sta SPENA")]
    out += G28.arm("irq", FRAME_LINE, "the frame's interrupt")
    out += [L("", "lda #1", "the raster interrupt on"), L("", "sta IMR"), L("", "sta IRR"),
            L("", "lda #1", "the first interrupt starts the main program"),
            L("", "sta ready"), L("", "cli")]
    out += [L("", "jmp main") if p["player"] else L("hold", "jmp hold", "the main program: "
                                                     "nothing")]
    out += [L("nmi", "rti")]
    return out


def mux_setup():
    return [L("", "lda #0"), L("", "sta cur"), L("", "sta ends"), L("", "sta ends+1"),
            L("", "sta MSIGX"), L("", "sta rec"),
            L("", "lda #>list0"), L("", "sta rec+1"),
            L("", "sta masks", "no sprites until the first list is built"),
            L("", "sta masks+1")]


def panel_data():
    text, where = [], []
    for r, c, word in (SCORE_TEXT, GEMS_TEXT, ENERGY_TEXT):
        for i, ch in enumerate(word):
            text.append(LETTER_FIRST + ord(ch) - ord("a"))
            where.append(40 * (r - 20) + c + i)
    for r, c, n in ((SCORE_AT[0], SCORE_AT[1], 5), (GEMS_AT[0], GEMS_AT[1], 2)):
        for i in range(n):
            text.append(G28.ZERO)
            where.append(40 * (r - 20) + c + i)
    for i in range(BAR_CELLS):
        text.append(BAR + 8)
        where.append(40 * (BAR_AT[0] - 20) + BAR_AT[1] + i)
    assert max(where) < 256
    return (["", "; ---- the panel's words, digits and bar: codes, and their places from row 20"]
            + G29.byte_rows("panel_text", text) + [L("panel_end")]
            + G29.byte_rows("panel_where", where))


# --------------------------------------------------------------------------- the frame

def push_b(piece, budget):
    """an interrupt's start; in budget.asm, the border its colour, the one it
    found kept on the stack"""
    out = G28.push()
    if budget:
        out += [L("", "lda BORDER", "the colour of what it stopped"), L("", "pha"),
                L("", f"lda #{BUDGET_COLOUR[piece]}"), L("", "sta BORDER")]
    return out


def pull_b(budget):
    out = []
    if budget:
        out += [L("", "pla"), L("", "sta BORDER", "the colour of what it stopped, again")]
    return out + G28.pull()


def frame_handler(name):
    p = PROGRAMS[name]
    b = p["budget"]
    out = ["", f"; ---- line {FRAME_LINE}, below the window: once a frame. If the main program's",
           "; pass is done: the lists swap, the camera makes the move planned a pass ago,",
           "; and the screen behind is copied for the move just planned"]
    out += G28.labelled("irq", push_b("irq", b))
    out += count()
    if p["pixels"]:
        out += [L("", "lda SSCOLL", "the sprites that touched in the frame"),
                L("gather", "ora coll"), L("", "sta coll")]
    if not p["player"]:
        out += [L("", "jsr regs", "the registers for the next frame: the same"),
                L("", "lda #0"), L("", "sta go")]
        out += [L("group", "jmp idle")]
        out += [L("idle", "lda #<cut", "the panel's interrupt next"),
                L("", "sta $fffe"), L("", "lda #>cut"), L("", "sta $ffff"),
                L("", f"lda #{CUT_LINE}"), L("", "sta RASTER"),
                L("copy", "nop", "nothing to copy: the map stands still")]
        return out + G28.labelled("out", pull_b(b))
    out += [L("", "lda ready", "the pass done?"), L("", "bne +"),
            L("", "jsr regs", "no: nothing moves; the registers as they were"),
            L("", "lda #0"), L("", "sta go"), L("", "jmp group"),
            L("+", "lda #0"), L("", "sta ready")]
    if p["n"]:
        out += [L("", "lda cur", "the lists swap"), L("", "eor #1"), L("", "sta cur")]
    out += [L("", "lda #1", "the main program's next pass"), L("", "sta tick")]
    if True:
        out += [L("", "lda pnx", "the player's sprite"), L("", f"sta SP0X+{2 * PLAYER}"),
                L("", "lda pny"), L("", f"sta SP0Y+{2 * PLAYER}"),
                L("", "lda pmsb"), L("", "sta MSIGX"),
                L("", "lda pnptr"), L("", f"sta SCREEN+$3f8+{PLAYER}"),
                L("", f"sta SCREEN_B+$3f8+{PLAYER}"),
                L("", "lda pdx", "the move planned a pass ago, now"),
                L("", "sta mdx"), L("", "lda pdy"), L("", "sta mdy"),
                L("", "lda wdx", "the move just planned: the next"),
                L("", "sta pdx"), L("", "lda wdy"), L("", "sta pdy"),
                L("", "jsr shift", "XSCROLL, YSCROLL and the map's corner"),
                L("", "lda cdx"), L("", "ora cdy"), L("", "beq +", "no coarse step"),
                L("swap", "jsr flip", "a coarse step: the screen behind is ready"),
                L("+", "jsr regs", "the registers for the next frame"),
                L("", "lda #1"), L("", "sta go")]
    out += [L("group", "nop")]
    if p["n"]:
        out += first_group()
    else:
        out += [L("", "jmp idle")]
    out += [L("idle", "lda #<cut", "no objects' interrupts: the panel's next"),
            L("", "sta $fffe"), L("", "lda #>cut"), L("", "sta $ffff"),
            L("", f"lda #{CUT_LINE}"), L("", "sta RASTER"),
            L("copy", "cli", "the objects' interrupts may come now")]
    if b:
        out += [L("", f"lda #{BUDGET_COLOUR['copy']}"), L("", "sta BORDER")]
    out += [L("", "lda go"), L("", "beq +"),
            L("", "jsr ahead", "the next move: a step? the copy now"),
            L("+", "nop")]
    out += G28.labelled("out", pull_b(b))
    return out


def first_group():
    S = SLOTS
    out = [L("", "ldx cur", "the list the interrupts read"), L("", "lda listhi,x"),
           L("", "sta rec+1"), L("", "lda ends,x"), L("", "sta last"),
           L("", "lda masks,x", "the sprites in use"), L("", "sta SPENA"),
           L("", "ldy #0", f"the first {S} objects, one in each sprite"),
           L("first", "cpy last"), L("", "beq idle", "no more objects"),
           L("", f"cpy #{8 * S}"), L("", "beq firstx")]
    out += G29.put(["SCREEN", "SCREEN_B"])
    out += [L("", "jmp first"),
            L("firstx", "sty next"),
            L("", "lda (rec),y", "the next object's line"), L("", "sta RASTER"),
            L("", "lda #<mux"), L("", "sta $fffe"), L("", "lda #>mux"), L("", "sta $ffff"),
            L("", "jmp copy")]
    return out


def cut_handler(name):
    """chapter 28's cut, with the border in budget.asm"""
    out = G28.cut_handler("eight", G28.PROGRAMS["eight"])
    if PROGRAMS[name]["budget"]:
        i = next(k for k, s in enumerate(out) if s.startswith("cut "))
        j = out.index(L("", "sta IRR")) if False else i + 4
        assert out[i + 4] == L("", "sta IRR"), out[i:i + 6]
        out[j + 1:j + 1] = [L("", "lda BORDER", "the colour of what it stopped"),
                            L("", "pha"), L("", f"lda #{BUDGET_COLOUR['cut']}"),
                            L("", "sta BORDER")]
        k = len(out) - 1 - out[::-1].index(L("", "pla"))
        k = len(out) - 4                     # pla tax pla rti
        assert out[k:] == [L("", "pla"), L("", "tax"), L("", "pla"), L("", "rti")], out[k:]
        out[k:k] = [L("", "pla"), L("", "sta BORDER", "the colour of what it stopped, again")]
    return out


def mux_handler(name):
    out = G29.mux_handler(PROGRAMS[name], ["SCREEN", "SCREEN_B"], "cut", CUT_LINE)
    if PROGRAMS[name]["budget"]:
        i = out.index(L("", "sta IRR", ""))
        i = next(k for k, s in enumerate(out) if s.startswith("mux "))
        assert out[i + 6].startswith(L("", "sta IRR")), out[i:i + 8]
        out[i + 7:i + 7] = [L("", "lda BORDER", "the colour of what it stopped"),
                            L("", "pha"), L("", f"lda #{BUDGET_COLOUR['mux']}"),
                            L("", "sta BORDER")]
        k = next(k for k, s in enumerate(out) if s.startswith("mout "))
        out[k:k] = [L("mout", "pla"), L("", "sta BORDER", "the colour of what it stopped, again")]
        out[k + 2] = L("", out[k + 2][8:].split(";")[0].strip())
    return out


# --------------------------------------------------------------------------- the engine

def engine_routines():
    """chapter 28's: the move (here `shift`), the registers, the flip, the
    copies; `ahead` reads the move from pdx and pdy instead of a table"""
    src = G28.engine_routines("eight", G28.PROGRAMS["eight"])
    a = src.index(L("move", "lda #0"))
    b = next(k for k, s in enumerate(src) if s.startswith("ahead "))
    c = next(k for k, s in enumerate(src) if s.startswith("panel "))
    d = next(k for k, s in enumerate(src) if s.startswith("putrowx "))
    e = next(k for k, s in enumerate(src) if s.startswith("dxs "))
    head_, moved = src[a:b - 4], src[b - 4:c - 3]
    out = ["", "; ---- this frame's move, mdx and mdy: XSCROLL and YSCROLL, and when one",
           "; passes 0 or 7 the coarse step, cdx and cdy, and the map's corner"]
    out += G29.rename_engine(src[a + 0:b - 4][2:] if False else head_)[0:]
    out = [s for s in out if s]
    out = ["", "; ---- this frame's move, mdx and mdy: XSCROLL and YSCROLL, and when one",
           "; passes 0 or 7 the coarse step, cdx and cdy, and the map's corner"] + \
        [s for s in G29.rename_engine(head_) if not s.startswith(";")]
    out += ahead(moved)
    out += src[d - 2:e]
    return out


def ahead(lines):
    """chapter 28's ahead, the move from pdx and pdy"""
    out = []
    skip = 0
    for s in lines:
        if s.startswith("ahead "):
            out.append(L("ahead", "lda #0", "the next move: pdx and pdy"))
            skip = 1
            continue
        if skip:
            if s == L("", "lda #0"):
                skip = 0
            continue
        s = s.replace("lda dxs,x", "lda pdx").replace("lda dys,x", "lda pdy")
        out.append(s)
    assert any("lda pdx" in s for s in out) and any("lda pdy" in s for s in out)
    return [s for s in out]


# --------------------------------------------------------------------------- the main program

def main_loop(name):
    """each piece of the pass labelled m_ and its routine's name, where the
    monitor stops to time it"""
    p = PROGRAMS[name]
    b = p["budget"]
    steps = [("player", "input", "the joystick: the demonstration's or a real one"),
             (None, "camera0", "the camera after the next move"),
             (None, "player", "the player: a step, a ladder, a fall; a gem"),
             (None, "camera", "the move after it: the player out of the zone?")]
    if p["n"]:
        steps += [("enemies", "enemies", "each enemy a step on its round")]
        if p["pixels"]:
            steps += [(None, "hits", "sprite 7 touched another?")]
    steps += [("place", "place", "the sprites' places for the next frame" +
               ("; the hits" if p["scoring"] and not p["pixels"] else ""))]
    if p["scoring"]:
        steps += [(None, "damage", "the energy")]
    if p["n"]:
        steps += [("sort", "isort", "insertion: the order kept from the pass before"),
                  ("choose", "chooseup", "the objects that get a sprite"),
                  (None, "build", "their records, in the list behind")]
    if p["scoring"]:
        steps += [("panel", "panel", "the score, the gems, the energy")]
    out = ["", "; ---- the main program: a pass each time the frame's interrupt has moved",
           L("main", "lda tick"), L("", "beq main"), L("", "lda #0"), L("", "sta tick")]
    for piece, routine, what in steps:
        lines = []
        if b and piece:
            lines += [L("", f"lda #{BUDGET_COLOUR[piece]}", "the border: " + piece),
                      L("", "sta BORDER")]
        lines += [L("", f"jsr {routine}", what)]
        out += G28.labelled(f"m_{routine}", lines)
    lines = []
    if b:
        lines += [L("", "lda #BORDER_COLOUR", "the pass done: grey"), L("", "sta BORDER")]
    lines += [L("", "inc passes", "one pass more"),
              L("", "lda #1", "the pass done"), L("", "sta ready"), L("", "jmp main")]
    out += G28.labelled("m_ready", lines)
    return out


def input_routine():
    return ["", "; ---- the joystick in port 2, bits set when held; until it first moves, the",
            "; demonstration's: (frames, bits) entries, a 0 to start again",
            L("input", "lda CIA1PRA"), L("", "eor #$ff"), L("", "and #$1f"), L("", "sta joy"),
            L("", "lda demo"), L("", "beq inputx", "a real joystick: done"),
            L("", "lda joy"), L("", "beq tapein", "nothing held: the demonstration"),
            L("", "lda #0", "the joystick moved: it plays from now"), L("", "sta demo"),
            L("", "rts"),
            L("tapein", "lda tleft"), L("", "bne +", "frames left in this entry"),
            L("", "ldy #0"), L("", "lda (tpos),y"), L("", "bne ++"),
            L("", "lda #<tape", "the end: from the start again"), L("", "sta tpos"),
            L("", "lda #>tape"), L("", "sta tpos+1"), L("", "lda (tpos),y"),
            L("++", "sta tleft"), L("", "iny"), L("", "lda (tpos),y"), L("", "sta tbits"),
            L("", "lda tpos"), L("", "clc"), L("", "adc #2"), L("", "sta tpos"),
            L("", "bcc +"), L("", "inc tpos+1"),
            L("+", "dec tleft"), L("", "lda tbits"), L("", "sta joy"),
            L("inputx", "rts")]


def cell_routines(name):
    p = PROGRAMS[name]
    out = ["", "; ---- the cell of the map under the point qx, qy of the world: its code in A,",
           "; and mptr, y pointing at it. 64 cells a row: the row times 64, the column",
           L("cellm", "lda qy"), L("", "and #$18", "(qy / 8) mod 4, times 64"),
           L("", "asl"), L("", "asl"), L("", "asl"), L("", "sta mptr"),
           L("", "lda qy", "qy / 32: the page"), L("", "lsr"), L("", "lsr"), L("", "lsr"),
           L("", "lsr"), L("", "lsr"), L("", "ora #>MAP"), L("", "sta mptr+1"),
           L("", "lda qxh", "qx / 8: the column, 0-63"), L("", "lsr"), L("", "lda qxl"),
           L("", "ror"), L("", "lsr"), L("", "lsr"), L("", "tay"),
           L("", "lda (mptr),y"), L("", "rts")]
    if p["sink"]:
        out += ["", "; ---- what the cell at qx, qy is, read from the screen in front: the",
                "; point's place on the screen, and from it a cell, worked out as if XSCROLL",
                "; were 0 and YSCROLL 3. Wrong by the scroll: the mistake of the chapter",
                L("look", "lda mx", "the camera now: 8 mx + 7 - XSCROLL"),
                L("", "asl"), L("", "asl"), L("", "asl"), L("", "ora #7"),
                L("", "sec"), L("", "sbc xs"), L("", "sta mt0"),
                L("", "lda qxl", "X on the screen: qx - camera + 31;"),
                L("", "sec"), L("", "sbc mt0"), L("", "sta mt1"),
                L("", "lda qxh"), L("", "sbc #0"), L("", "sta mt2"),
                L("", "lda mt1", "its column (X - 24) / 8: + 7, / 8"),
                L("", "clc"), L("", "adc #7"), L("", "sta mt1"),
                L("", "lda mt2"), L("", "adc #0"),
                L("", "lsr"), L("", "ror mt1"), L("", "lsr"), L("", "ror mt1"),
                L("", "lsr"), L("", "ror mt1"),
                L("", "lda my", "the line: qy - camera + 55; its row"),
                L("", "asl"), L("", "asl"), L("", "asl"), L("", "ora #7"),
                L("", "sec"), L("", "sbc ys"), L("", "sta mt0"),
                L("", "lda qy"), L("", "sec"), L("", "sbc mt0"),
                L("", "clc"), L("", "adc #4", "(line - 51) / 8"),
                L("", "lsr"), L("", "lsr"), L("", "lsr"), L("", "tax"),
                L("", "ldy front"),
                L("", "lda row40lo,x"), L("", "clc"), L("", "adc mt1"), L("", "sta mptr"),
                L("", "lda row40hi,x"), L("", "adc screens,y"), L("", "sta mptr+1"),
                L("", "ldy #0"), L("", "lda (mptr),y"),
                L("", "tax"), L("", "lda kinds,x"), L("", "rts")]
    else:
        out += ["", "; ---- what the cell at qx, qy is: a bit for each thing",
                L("look", "jsr cellm"), L("", "tax"), L("", "lda kinds,x"), L("", "rts")]
    return out


def player_routine(name):
    p = PROGRAMS[name]
    out = ["", "; ---- the player's pass: up or down a ladder, a fall, or a step; then what",
           "; is underfoot and a gem. The figure: X + 12 its middle, Y + 21 under its feet",
           L("player", "jsr middle", "qx: X + 12; qy: Y + 21"),
           L("", "jsr look", "under the feet"), L("", "sta fk"),
           L("", "dec qy"), L("", "jsr look", "at the feet"), L("", "sta bk"),
           L("", "lda joy"), L("", "and #UP"), L("", "beq +"),
           L("", "lda bk", "up: a ladder at the feet"), L("", "and #LADDER"), L("", "beq +"),
           L("", "dec py"), L("", "lda #1"), L("", "sta climb"), L("", "jmp pdone"),
           L("+", "lda joy"), L("", "and #DOWN"), L("", "beq +"),
           L("", "lda fk", "down: a ladder under the feet"), L("", "and #LADDER"),
           L("", "beq +"),
           L("", "inc py"), L("", "lda #1"), L("", "sta climb"), L("", "jmp pdone"),
           L("+", "lda #0"), L("", "sta climb"),
           L("", "lda fk"), L("", "and #FLOOR|LADDER"), L("", "bne stand"),
           L("", "inc py", "nothing underfoot: a pixel down"), L("", "jmp pdone"),
           L("stand", "lda joy"), L("", "and #RIGHT"), L("", "beq +"),
           L("", "lda #0"), L("", "sta face"),
           L("", f"lda #{W.RIGHT_EDGE}", "a wall at the right?"), L("", "jsr wall"),
           L("", "bne pdone"),
           L("", "inc pxl"), L("", "bne pdone"), L("", "inc pxh"), L("", "jmp pdone"),
           L("+", "lda joy"), L("", "and #LEFT"), L("", "beq pdone"),
           L("", "lda #1"), L("", "sta face"),
           L("", f"lda #{W.LEFT_EDGE}", "a wall at the left?"), L("", "jsr wall"),
           L("", "bne pdone"),
           L("", "lda pxl"), L("", "bne +"), L("", "dec pxh"), L("+", "dec pxl"),
           L("pdone", "jsr middle", "fire or water underfoot?"),
           L("", "jsr look"), L("", "and #HURT"), L("", "beq +"), L("", "lda #1"),
           L("+", "sta hurt"),
           L("", "lda qy", f"a gem at the middle: Y + {W.FEET - W.GEM_ROW}"), L("", "sec"),
           L("", f"sbc #{W.GEM_ROW}"), L("", "sta qy"),
           L("", "jsr cellm"), L("", "tax"), L("", "lda kinds,x"), L("", "and #GEMBIT"),
           L("", "beq +"), L("", "jsr pick"),
           L("+", "rts"),
           "", "; ---- qx = X + 12, qy = Y + 21",
           L("middle", "lda pxl"), L("", f"clc"), L("", f"adc #{W.CENTRE}"), L("", "sta qxl"),
           L("", "lda pxh"), L("", "adc #0"), L("", "sta qxh"),
           L("", "lda py"), L("", "clc"), L("", f"adc #{W.FEET}"), L("", "sta qy"),
           L("", "rts"),
           "", "; ---- a wall at column X + A of the figure, at its feet or its head:",
           "; not 0 if so",
           L("wall", "clc"), L("", "adc pxl"), L("", "sta qxl"),
           L("", "lda pxh"), L("", "adc #0"), L("", "sta qxh"),
           L("", "lda py"), L("", "clc"), L("", f"adc #{W.FEET - 1}"), L("", "sta qy"),
           L("", "jsr look"), L("", "sta mt2"),
           L("", "lda py"), L("", "clc"), L("", f"adc #{W.FEET - W.HEAD}"), L("", "sta qy"),
           L("", "jsr look"), L("", "ora mt2"), L("", "and #SOLID"), L("", "rts")]
    out += pick_routine(name)
    return out


def pick_routine(name):
    out = ["", "; ---- a gem picked: its tile's four cells cleared in the map, and on the",
           "; two screens where they show: the one in front with the corner mx, my, the",
           "; one behind with the corner it gets at the coarse step it holds",
           L("pick", "lda qxh", "the tile's top left cell: an even column..."),
           L("", "lsr"), L("", "lda qxl"), L("", "ror"), L("", "lsr"), L("", "lsr"),
           L("", "and #$fe"), L("", "sta gc"),
           L("", "lda qy", "...and an even row"), L("", "lsr"), L("", "lsr"), L("", "lsr"),
           L("", "and #$fe"), L("", "sta gr"),
           L("", "lda #0", "the map: row gr times 64"), L("", "sta mptr"),
           L("", "lda gr"), L("", "lsr"), L("", "ror mptr"), L("", "lsr"),
           L("", "ror mptr"), L("", "ora #>MAP"), L("", "sta mptr+1"),
           L("", "ldy gc"), L("", f"lda #${W.SP:02x}", "four spaces"),
           L("", "sta (mptr),y"), L("", "iny"), L("", "sta (mptr),y"),
           L("", "tya"), L("", "clc"), L("", "adc #63"), L("", "tay"),
           L("", f"lda #${W.SP:02x}"), L("", "sta (mptr),y"), L("", "iny"),
           L("", "sta (mptr),y"),
           L("", "lda score", f"{W.SCORE_GEM} points"), L("", "clc"),
           L("", f"adc #{W.SCORE_GEM}"), L("", "sta score"),
           L("", "bcc +"), L("", "inc score+1"), L("+", "inc gems"),
           L("", "ldx front", "the screen in front"), L("", "lda mx"), L("", "sta mt0"),
           L("", "lda my"), L("", "sta mt1"), L("", "jsr blank4"),
           L("", "lda front", "the screen behind"), L("", "eor #1"), L("", "tax"),
           L("", "lda mx"), L("", "clc"), L("", "adc cdx"), L("", "sta mt0"),
           L("", "lda my"), L("", "clc"), L("", "adc cdy"), L("", "sta mt1"),
           "; ---- the four cells on screen x, whose corner is mt0, mt1",
           L("blank4", "lda gr"), L("", "sec"), L("", "sbc mt1"), L("", "sta mt2"),
           L("", "jsr blank2", "the tile's top row..."), L("", "inc mt2"),
           "; ---- two cells in row mt2, if it is on the screen",
           L("blank2", "ldy mt2", "...then its bottom row"), L("", f"cpy #{ROWS}"),
           L("", "bcs blankx", "off the screen, above or below"),
           L("", "lda row40lo,y"), L("", "sta mdst"),
           L("", "lda row40hi,y"), L("", "clc"), L("", "adc screens,x"), L("", "sta mdst+1"),
           L("", "lda gc"), L("", "sec"), L("", "sbc mt0"), L("", "tay"),
           L("", f"lda #${W.SP:02x}"),
           L("", "cpy #40"), L("", "bcs +", "off the screen at the left or right"),
           L("", "sta (mdst),y"), L("+", "iny"), L("", "cpy #40"), L("", "bcs blankx"),
           L("", "sta (mdst),y"),
           L("blankx", "rts")]
    return out


def camera_routines(name):
    zone = W.LOCKED if PROGRAMS[name]["zone"] == "locked" else W.ZONE
    (x0, x1), (y0, y1) = zone["x"], zone["y"]
    return ["", "; ---- the camera after the move the next frame makes: 8 mx + 7 - XSCROLL",
            "; + pdx across, and the same down",
            L("camera0", "lda mx"), L("", "asl"), L("", "asl"), L("", "asl"), L("", "ora #7"),
            L("", "sec"), L("", "sbc xs"), L("", "clc"), L("", "adc pdx"), L("", "sta ax"),
            L("", "lda my"), L("", "asl"), L("", "asl"), L("", "asl"), L("", "ora #7"),
            L("", "sec"), L("", "sbc ys"), L("", "clc"), L("", "adc pdy"), L("", "sta ay"),
            L("", "rts"),
            "", f"; ---- the move after it: the player's place in that camera, kept between "
            f"{x0} and", f"; {x1} across and {y0} and {y1} down; the camera inside the map",
            L("camera", "lda #0"), L("", "sta wdx"), L("", "sta wdy"),
            L("", "lda pxl", "across: X - ax"), L("", "sec"), L("", "sbc ax"),
            L("", "sta mt0"), L("", "lda pxh"), L("", "sbc #0"),
            L("", "bne right", "256 or more"),
            L("", "lda mt0"), L("", f"cmp #{x1 + 1}"), L("", "bcs right"),
            L("", f"cmp #{x0}"), L("", "bcs cvert", "in the zone"),
            L("", "lda ax", "left of it: left, unless at the map's edge"),
            L("", "beq cvert"), L("", "lda #$ff"), L("", "sta wdx"), L("", "jmp cvert"),
            L("right", "lda ax", "right of it: right, unless at the edge"),
            L("", f"cmp #{W.CAMX_MAX}"), L("", "bcs cvert"),
            L("", "lda #1"), L("", "sta wdx"),
            L("cvert", "lda py", "down: Y - ay"), L("", "sec"), L("", "sbc ay"),
            L("", f"cmp #{y1 + 1}"), L("", "bcs down"),
            L("", f"cmp #{y0}"), L("", "bcs vdone", "in the zone"),
            L("", "lda ay"), L("", "beq vdone"), L("", "lda #$ff"), L("", "sta wdy"),
            L("", "rts"),
            L("down", "lda ay"), L("", f"cmp #{W.CAMY_MAX}"), L("", "bcs vdone"),
            L("", "lda #1"), L("", "sta wdy"),
            L("vdone", "rts")]


def enemy_routines(name):
    p = PROGRAMS[name]
    n = p["n"]
    out = ["", "; ---- each enemy a pixel along its round, turning at either end; across or",
           "; up and down. Its X or its Y moves with it, by the same pixel",
           L("enemies", f"ldx #{n - 1}"),
           L("-", "ldy ed,x", "the way it goes: 1 or -1"),
           L("", "tya"), L("", "clc"), L("", "adc ep,x"), L("", "sta ep,x"),
           L("", "beq eturn", "at either end..."), L("", "cmp erng,x"), L("", "bne +"),
           L("eturn", "tya", "...it turns, after this step"), L("", "eor #$fe"),
           L("", "sta ed,x"),
           L("+", "lda eaxis,x"), L("", "bne evert"),
           L("", "tya", "across: X, a pixel"), L("", "bmi eleft"),
           L("", "inc exl,x"), L("", "bne enext"), L("", "inc exh,x"), L("", "jmp enext"),
           L("eleft", "lda exl,x"), L("", "bne +"), L("", "dec exh,x"),
           L("+", "dec exl,x"), L("", "jmp enext"),
           L("evert", "tya", "up and down: Y, a pixel"), L("", "clc"), L("", "adc ey,x"),
           L("", "sta ey,x"),
           L("enext", "dex"), L("", "bpl -"),
           L("emoved", "rts")]
    if p["scoring"] and not p["pixels"]:
        out += ["", "; ---- enemy x within 15 pixels across and 18 down of the player: a hit.",
                "; Only a drawn enemy can be that near: the player is always on the screen",
                L("touch", "lda exl,x", "X - player's X + 15: 0-30?"), L("", "sec"),
                L("", "sbc pxl"), L("", "sta nm0"), L("", "lda exh,x"), L("", "sbc pxh"),
                L("", "sta nm1"),
                L("", "lda nm0"), L("", "clc"), L("", "adc #15"), L("", "sta nm0"),
                L("", "lda nm1"), L("", "adc #0"), L("", "bne tno"),
                L("", "lda nm0"), L("", "cmp #31"), L("", "bcs tno"),
                L("", "lda ey,x", "Y - player's Y: -18 to 18?"), L("", "sec"),
                L("", "sbc py"), L("", "bcs +"),
                L("", "cmp #256-18", "below 0: -18 or more"), L("", "bcc tno"),
                L("", "jmp tyes"),
                L("+", "cmp #19"), L("", "bcs tno"),
                L("tyes", "lda #1"), L("", "sta hit"),
                L("tno", "rts")]
    if p["pixels"]:
        out += ["", "; ---- a hit: sprite 7 touched another sprite in a frame since the last pass",
                L("hits", "lda coll"), L("", "and #$80"), L("", "beq +"), L("", "lda #1"),
                L("+", "sta hit"), L("", "lda #0"), L("", "sta coll"),
                L("hdone", "rts")]
    return out


def damage_routine():
    return ["", "; ---- the energy: one less for fire or water, one less for a hit, never "
            "below 0",
            L("damage", "lda hurt"), L("", "clc"), L("", "adc hit"), L("", "sta mt0"),
            L("", "lda energy"), L("", "sec"), L("", "sbc mt0"), L("", "bcs +"),
            L("", "lda #0"), L("+", "sta energy"), L("", "rts")]


def place_routine(name):
    p = PROGRAMS[name]
    out = ["", "; ---- the sprites' places in the camera of the next frame: X = world X -",
           f"; (ax - {W.SX_OFF}), Y = world Y - ay + {W.SY_OFF}. The player's first",
           L("place", "lda ax", f"ax - {W.SX_OFF}: two bytes, in qxl, qxh"),
           L("", "sec"), L("", f"sbc #{W.SX_OFF}"), L("", "sta qxl"),
           L("", "lda #0"), L("", "sbc #0"), L("", "sta qxh"),
           L("", "lda pxl"), L("", "sec"), L("", "sbc qxl"), L("", "sta pnx"),
           L("", "lda pxh"), L("", "sbc qxh"), L("", "beq +"), L("", "lda #$80"),
           L("+", "sta pmsb", "the ninth bit: sprite 7's"),
           L("", "lda py"), L("", "sec"), L("", "sbc ay"), L("", "clc"),
           L("", f"adc #{W.SY_OFF}"), L("", "sta pny"),
           L("", "lda climb", "the shape: climbing..."), L("", "beq +"),
           L("", "lda py", "...a hand up every four lines"), L("", "lsr"), L("", "lsr"),
           L("", "and #1"), L("", "ora #PLAYER+4"), L("", "sta pnptr"), L("", "jmp ++"),
           L("+", "lda pxl", "...or walking, legs apart every four pixels"),
           L("", "lsr"), L("", "lsr"), L("", "and #1"), L("", "sta mt0"),
           L("", "lda face", "and the way it faces"), L("", "asl"), L("", "ora mt0"),
           L("", "clc"), L("", "adc #PLAYER"), L("", "sta pnptr"),
           L("++", "nop")]
    if p["n"]:
        (x0, x1), (y0, y1) = W.CULL_X, W.CULL_Y
        if p["scoring"] and not p["pixels"]:
            out += [L("", "lda #0", "no hit yet"), L("", "sta hit")]
        out += [L("", f"ldx #{p['n'] - 1}",
                  f"the enemies: drawn if X is {x0}-{x1} and Y {y0}-{y1}"),
                L("-", "lda exl,x"), L("", "sec"), L("", "sbc qxl"), L("", "sta mt0"),
                L("", "lda exh,x"), L("", "sbc qxh"), L("", "sta mt1"),
                L("", "bmi cull", "left of the screen"), L("", "beq +"),
                L("", "cmp #1"), L("", "bne cull", "512 or more"),
                L("", "lda mt0"), L("", f"cmp #{x1 - 256 + 1}"), L("", "bcs cull"),
                L("", "jmp ++"),
                L("+", "lda mt0"), L("", f"cmp #{x0}"), L("", "bcc cull"),
                L("++", "lda ey,x", "Y - ay"), L("", "sec"), L("", "sbc ay"), L("", "bcs +"),
                L("", f"cmp #{256 + y0 - W.SY_OFF}", "above the camera: a little"),
                L("", "bcc cull"), L("", "jmp ++"),
                L("+", f"cmp #{y1 - W.SY_OFF + 1}"), L("", "bcs cull"),
                L("++", "clc"), L("", f"adc #{W.SY_OFF}"), L("", "sta objy,x"),
                L("", "lda mt0"), L("", "sta objxl,x"), L("", "lda mt1"), L("", "sta objxh,x")]
        if p["scoring"] and not p["pixels"]:
            out += [L("", "jsr touch", "drawn: near enough to touch?")]
        out += [L("", "jmp +"),
                L("cull", "lda #255", "not drawn: last in the order"), L("", "sta objy,x"),
                L("+", "dex"), L("", "bpl -")]
    out += [L("placed", "rts")]
    return out


def choose_routines(name):
    """chapter 29's choice from the top, stopping at the first enemy not drawn,
    and its records, with the player's ninth bit in $D010. Here x counts the
    chosen eight at a time, so that one index serves the records and a table
    of eight bytes for each chosen object (jtab): the object, its Y, its
    sprite twice, its bit in $D010 to clear and to set, its sprite"""
    n, S = PROGRAMS[name]["n"], SLOTS
    out = ["", f"; ---- the objects that get a sprite, from the top: an object takes the",
           f"; sprite of the one {S} places before it, if that one is {W.GAP} lines or more",
           "; above it. The enemies not drawn come last. x: 8 x the chosen so far",
           L("chooseup", "ldx #0", "none chosen"), L("", "ldy #0", "the place in order"),
           L("cu", "sty k"), L("", "lda order,y"), L("", "sta jobj,x", "the object"),
           L("", "tay"), L("", "lda objy,y"), L("", "cmp #255"),
           L("", "beq cdone", "not drawn: neither are the rest"),
           L("", "sta jy,x", "its Y"), L("", "sta yy"),
           L("", f"cpx #{8 * S}"), L("", "bcc cuyes", f"the first {S}: a sprite each"),
           L("", f"lda jy-{8 * S},x", "the Y of the one whose sprite it would take"),
           L("", "clc"), L("", f"adc #{W.GAP}"),
           L("", "bcs cuno"), L("", "cmp yy"), L("", "beq cuyes"),
           L("", "bcs cuno", "too close: no sprite this frame"),
           L("cuyes", "txa", "chosen: eight on"), L("", "clc"), L("", "adc #8"), L("", "tax"),
           L("cuno", "ldy k"), L("", "iny"), L("", f"cpy #{n}"), L("", "bne cu"),
           L("cdone", "stx nacc", "8 x the chosen"), L("chosen", "rts")]
    out += ["", "; ---- the records of the chosen objects, top first, in the list behind:",
            "; line, 2 x sprite, Y, X, $D010, sprite, colour, shape. A routine for each list",
            L("build", "lda pmsb", "the player's ninth bit, in every record"),
            L("", "sta msb"), L("", "ldx #0"),
            L("", "lda cur", "the list the interrupts read..."), L("", "bne build0"),
            L("", "jmp build1", "...so this one")]
    for k in (0, 1):
        lst = f"list{k}"
        out += [L(f"build{k}", "cpx nacc"), L("", f"beq bdone{k}"),
                L("", "ldy jobj,x", "the object"),
                L("", "lda #0", "the first ones need no line"),
                L("", f"cpx #{8 * S}"), L("", "bcc +"),
                L("", f"lda jy-{8 * S},x", "the object before it in its sprite..."),
                L("", "clc"), L("", f"adc #{G29.LINEOFF}", "...last drawn at Y + 21; a "
                                                         "line spare"),
                L("+", f"sta {lst},x"),
                L("", "lda j2s,x"), L("", f"sta {lst}+1,x"),
                L("", "lda objy,y"), L("", f"sta {lst}+2,x"),
                L("", "lda objxl,y"), L("", f"sta {lst}+3,x"),
                L("", "lda msb", "$D010: this sprite's bit..."), L("", "and jand,x"),
                L("", "sta msb"),
                L("", "lda objxh,y"), L("", "beq +"),
                L("", "lda msb", "...set if X is 256 or more"), L("", "ora jor,x"),
                L("", "sta msb"),
                L("+", "lda msb"), L("", f"sta {lst}+4,x"),
                L("", "lda js,x"), L("", f"sta {lst}+5,x"),
                L("", "lda objcol,y"), L("", f"sta {lst}+6,x"),
                L("", "lda objptr,y"), L("", f"sta {lst}+7,x"),
                L("", "txa"), L("", "clc"), L("", "adc #8"), L("", "tax"),
                L("", f"jmp build{k}"),
                L(f"bdone{k}", f"ldy #{k}", "the list's end and its sprites"),
                L("", "jmp bdone")]
    out += [L("bdone", "txa"), L("", "sta ends,y", "8 x the objects"),
            L("", "lsr"), L("", "lsr"), L("", "lsr"), L("", "tax"),
            L("", f"cpx #{S}"), L("", "bcc +"), L("", f"ldx #{S}"),
            L("+", "lda spenas,x"), L("", "sta masks,y"),
            L("built", "rts")]
    return out


def isort_routine(name):
    return G29.isort_routine(PROGRAMS[name])


def panel_routine():
    srow, scol = SCORE_AT
    grow, gcol = GEMS_AT
    brow, bcol = BAR_AT
    so, go_, bo = 40 * srow + scol, 40 * grow + gcol, 40 * brow + bcol
    return ["", "; ---- the panel of both screens, where it changed. The energy only goes down:",
            "; the bar's cell that holds its end, and the cell after it, empty",
            L("panel", "lda energy"), L("", "cmp shown"), L("", "beq pgems", "the same"),
            L("", "sta shown"),
            L("", "lsr", "the cell: energy / 8"), L("", "lsr"), L("", "lsr"), L("", "tax"),
            L("", "lda energy", "in it: energy mod 8 columns"), L("", "and #7"),
            L("", f"ora #${BAR:02x}"),
            L("", f"sta SCREEN+{bo},x"), L("", f"sta SCREEN_B+{bo},x"),
            L("", f"cpx #{BAR_CELLS - 1}"), L("", "bcs pgems", "the last cell: none after it"),
            L("", f"lda #${BAR:02x}", "the cell after it: empty"),
            L("", f"sta SCREEN+{bo + 1},x"), L("", f"sta SCREEN_B+{bo + 1},x"),
            L("pgems", "lda gems", "a gem picked?"), L("", "cmp shgems"),
            L("", "beq paneled", "no: the score has not changed either"),
            L("", "sta shgems"),
            L("", "ldy #0", "the gems: tens, units"),
            L("-", "cmp #10"), L("", "bcc +"), L("", "sbc #10"), L("", "iny"), L("", "jmp -"),
            L("+", f"ora #${G28.ZERO:02x}"), L("", f"sta SCREEN+{go_ + 1}"),
            L("", f"sta SCREEN_B+{go_ + 1}"),
            L("", "tya"), L("", f"ora #${G28.ZERO:02x}"), L("", f"sta SCREEN+{go_}"),
            L("", f"sta SCREEN_B+{go_}"),
            L("", "lda score", "the score in five digits"), L("", "sta nm0"),
            L("", "lda score+1"), L("", "sta nm1"),
            L("", "ldx #0", "ten thousands, thousands, hundreds, tens"),
            L("--", "ldy #0"),
            L("-", "lda nm0"), L("", "sec"), L("", "sbc p10lo,x"), L("", "sta mt0"),
            L("", "lda nm1"), L("", "sbc p10hi,x"), L("", "bcc +", "below: this digit done"),
            L("", "sta nm1"), L("", "lda mt0"), L("", "sta nm0"), L("", "iny"), L("", "jmp -"),
            L("+", "tya"), L("", f"ora #${G28.ZERO:02x}", "a digit's screen code"),
            L("", f"sta SCREEN+{so},x"), L("", f"sta SCREEN_B+{so},x"),
            L("", "inx"), L("", "cpx #4"), L("", "bne --"),
            L("", "lda nm0", "the units"), L("", f"ora #${G28.ZERO:02x}"),
            L("", f"sta SCREEN+{so + 4}"), L("", f"sta SCREEN_B+{so + 4}"),
            L("paneled", "rts"),
            L("p10lo", "!byte <10000, <1000, <100, <10"),
            L("p10hi", "!byte >10000, >1000, >100, >10")]


# --------------------------------------------------------------------------- the data

def enemy_data(name):
    n = PROGRAMS[name]["n"]
    en = W.enemy_list(n)
    out = ["", f"; ---- the {n} enemies: axis (0 across, 1 up and down), the round's length,",
           "; the place on it and the way it goes; made by world31.py"]
    out += G29.byte_rows("eaxis", [e[0] for e in en])
    out += G29.byte_rows("erng", [e[3] for e in en])
    out += G29.byte_rows("ep", [e[4] for e in en])
    out += G29.byte_rows("ed", [e[5] & 255 for e in en])
    xy = [W.Game.enemy_xy(None, list(e)) for e in en]
    out += G29.byte_rows("exl", [x & 255 for x, _y in xy], comment="X and Y in the world, "
                         "where they start")
    out += G29.byte_rows("exh", [x >> 8 for x, _y in xy])
    out += G29.byte_rows("ey", [y for _x, y in xy])
    out += G29.byte_rows("objptr", [W.FIRST_BLOCK + i % len(W.ENEMY_SHAPES) for i in range(n)],
                         comment="shapes")
    out += G29.byte_rows("objcol", [W.ENEMY_COLOURS[i % len(W.ENEMY_COLOURS)]
                                    for i in range(n)], comment="colours")
    out += [L("objy", f"!fill {n}, 0", "the sprites' Y, X and ninth bit"),
            L("objxl", f"!fill {n}, 0"), L("objxh", f"!fill {n}, 0")]
    out += G29.byte_rows("order", range(n), comment="the order by Y, kept")
    out += ["; the chosen objects: eight bytes each, for the j-th chosen the object, its Y,",
            "; its sprite twice, its bit in $D010 to clear and to set, and its sprite",
            L("jobj", "= jtab"), L("jy", "= jtab+1"), L("j2s", "= jtab+2"),
            L("jand", "= jtab+3"), L("jor", "= jtab+4"), L("js", "= jtab+5")]
    rows = []
    for j in range(n):
        s_ = j % SLOTS
        rows += [0, 0, 2 * s_, 0xFF ^ (1 << s_), 1 << s_, s_, 0, 0]
    out += G29.byte_rows("jtab", rows, per=8)
    out += G29.byte_rows("spenas", [((1 << j) - 1) | 0x80 for j in range(SLOTS)]
                         + [(1 << SLOTS) - 1 | 0x80], comment="$D015 for 0-7 objects chosen")
    out += [L("listhi", "!byte >list0, >list1", "the two lists' pages"),
            L("", "!align 255, 0"),
            L("list0", "!fill 256, 0", "the two lists of records"),
            L("list1", "!fill 256, 0")]
    return out


def game_data(name):
    out = ["", "; ---- what each code is: solid 1, a floor 2, a ladder 4, a gem 8, it hurts 16",
           L("", "!align 255, 0")]
    out += G29.byte_rows("kinds", list(W.kinds()))
    out += ["", "; ---- the demonstration's joystick: frames, then what is held; 0 to start "
            "again"]
    vals = []
    for frames, bits in W.TAPE:
        vals += [frames, bits]
    out += G29.byte_rows("tape", vals + [0])
    return out


def engine_data(name):
    out = ["", "!if * > $2fff { !error \"the code reaches the character set\" }",
           "; ---- the character set at $3000: chapter 30's letters at $01-$1A, a space at",
           f"; $20, the digits at $30-$39, the tiles at $40-$52, the bar at ${BAR:02x}-"
           f"${BAR + 8:02x}",
           L("", f"* = ${SET:04x}"),
           L("", f"!fill {8 * LETTER_FIRST}, 0"),
           L("", '!binary "letters.bin"', "A-Z"),
           L("", f"!fill ${SET + 8 * 0x30:04x} - *, 0"),
           L("", '!binary "digits.bin"', "0-9"),
           L("", f"!fill ${SET + 8 * 0x40:04x} - *, 0"),
           L("", '!binary "mctiles.bin"', f"{len(G28.MC_GLYPHS)} glyphs"),
           L("", f"!fill ${SET + 8 * BAR:04x} - *, 0"),
           L("", '!binary "bar.bin"', "the bar: 0-8 columns"),
           L("", f"!fill ${SCREEN_B:04x} - *, 0"),
           L("", "!fill $400, $20", "SCREEN_B: spaces, until the first copy"),
           "", f"; ---- the shapes: blocks {W.FIRST_BLOCK}-"
           f"{W.FIRST_BLOCK + len(W.ENEMY_SHAPES) + len(W.PLAYER_SHAPES) - 1}",
           L("", f"* = ${SHAPES_AT:04x}"),
           L("", '!binary "shapes.bin"', "four enemies, six of the player"),
           L("", "!fill $3fff - *, 0"),
           L("", "!byte 0", "the ghost byte: idle lines show black"),
           "", f"; ---- the map: {W.COLS} x {W.ROWS} cells, row after row, made by world31.py "
           f"from its", f"; {W.TILES_W} x {W.TILES_H} tiles",
           L("", f"* = ${MAP_AT:04x}"),
           L("", '!binary "mine31.bin"', f"{W.COLS * W.ROWS:,} bytes")]
    return out


def source(name):
    p = PROGRAMS[name]
    out = head(name) + [""]
    out += setup(name)
    if p["player"]:
        out += main_loop(name)
    out += frame_handler(name)
    out += cut_handler(name)
    if p["n"]:
        out += mux_handler(name)
    out += engine_routines()
    if p["player"]:
        out += input_routine() + camera_routines(name) + cell_routines(name)
        out += player_routine(name)
    if p["n"]:
        out += enemy_routines(name)
    if p["scoring"]:
        out += damage_routine()
    if p["player"]:
        out += place_routine(name)
    if p["n"]:
        out += isort_routine(name) + choose_routines(name)
    if p["scoring"]:
        out += panel_routine()
    out += panel_data()
    if p["player"]:
        out += game_data(name)
    if p["n"]:
        out += enemy_data(name)
    out += engine_data(name)
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- the shapes

def _player(k):
    """the player's six shapes: 24 x 21, the figure in columns 6-17"""
    rows = [["."] * 24 for _ in range(21)]

    def put(x, y):
        if 0 <= x < 24 and 0 <= y < 21:
            rows[y][x] = "#"

    left = k in (2, 3)
    climb = k >= 4
    for y in range(0, 6):                    # the head
        for x in range(9, 15):
            if (x - 11.5) ** 2 + (y - 2.5) ** 2 <= 9.2:
                put(x, y)
    if not climb:                            # the eye: a hole on the side it faces
        rows[2][13 if not left else 10] = "."
    for y in range(6, 14):                   # the body
        for x in range(8, 16):
            put(x, y)
    if climb:                                # arms: one up, one down
        up = 8 if k == 4 else 15
        dn = 15 if k == 4 else 8
        for y in range(0, 7):
            put(up - (1 if up == 8 else -1), y)
            put(up, y)
        for y in range(6, 12):
            put(dn + (-1 if dn == 8 else 1), y)
    else:
        for y in range(7, 12):               # arms down at the sides
            put(6, y)
            put(17, y)
            put(7, y)
            put(16, y)
    apart = k in (1, 3, 5)
    for y in range(14, 21):                  # the legs
        if apart or climb and k == 5:
            d = (y - 13) // 2
            put(9 - d, y)
            put(10 - d, y)
            put(13 + d, y)
            put(14 + d, y)
        else:
            for x in (9, 10, 13, 14):
                put(x, y)
    for x in range(6, 18):                   # nothing outside the figure's columns
        pass
    out = ["".join(r) for r in rows]
    assert all(set(r[:6] + r[18:]) == {"."} for r in out), k
    return out


def shapes_text():
    out = ["; shapes.txt -- chapter 31: chapter 29's four enemies and the player's six",
           "; shapes, worked out by gen31.py from circles and lines; blocks "
           f"{W.FIRST_BLOCK}-{W.FIRST_BLOCK + 9}, $3C00-$3E7F. A",
           "; row is 24 characters, # for a bit at 1 and . for a bit at 0. "
           "tools/sprites.py", "; turns it into shapes.bin:",
           ";     python3 ../tools/sprites.py shapes.txt -o shapes.bin"]
    for k, nm in enumerate(W.ENEMY_SHAPES):
        out += ["", f"sprite {W.FIRST_BLOCK + k} {nm}"] + G29._shape(nm)
    for k, nm in enumerate(W.PLAYER_SHAPES):
        out += ["", f"sprite {W.PLAYER_BLOCK + k} player, {nm}"] + _player(k)
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- the glyphs

def font_glyphs():
    """chapter 30's letters: {letter: 8 rows of # and .}"""
    out, cur = {}, None
    for line in open(os.path.join(ROOT, "ch30", "font.txt")):
        line = line.strip()
        if line.startswith("glyph"):
            parts = line.split()
            cur = parts[3] if len(parts) > 3 and parts[2] == "letter" else None
            if cur:
                out[cur] = []
        elif cur and line and not line.startswith(";"):
            out[cur].append(line)
    assert len(out) == 26 and all(len(v) == 8 for v in out.values())
    return out


def letters_text():
    f = font_glyphs()
    out = ["; letters.txt -- chapter 31: the panel's letters, chapter 30's (ch30/font.txt)",
           "; as they are, for codes $01-$1A: A-Z, the order of the C64's own screen codes.",
           ";     python3 ../tools/glyphs.py letters.txt -o letters.bin"]
    for i, ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        out += ["", f"glyph ${LETTER_FIRST + i:02x} {ch}"] + f[ch]
    return "\n".join(out) + "\n"


def bar_text():
    out = ["; bar.txt -- chapter 31: the energy bar's nine glyphs, for codes "
           f"${BAR:02x}-${BAR + 8:02x}: a frame",
           "; with 0 to 8 columns filled. A cell of the bar holds eight units of energy.",
           ";     python3 ../tools/glyphs.py bar.txt -o bar.bin"]
    for k in range(9):
        rows = ["########"]
        for _y in range(6):
            rows.append("".join("#" if x < k else "." for x in range(8)))
        rows.append("########")
        out += ["", f"glyph ${BAR + k:02x} {k} of 8"] + rows
    return "\n".join(out) + "\n"


def binaries():
    texts = {"shapes.txt": shapes_text(), "letters.txt": letters_text(), "bar.txt": bar_text()}
    for f, t in texts.items():
        with open(os.path.join(HERE, f), "w") as fh:
            fh.write(t)
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sprites.py"), "shapes.txt",
                    "-o", "shapes.bin"], cwd=HERE, check=True)
    for f in ("letters", "bar"):
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "glyphs.py"), f"{f}.txt",
                        "-o", f"{f}.bin"], cwd=HERE, check=True)
    for f in ("mctiles.bin", "digits.bin", "mctiles.txt", "digits.txt"):
        shutil.copy(os.path.join(ROOT, "ch28", f), os.path.join(HERE, f))
    with open(os.path.join(HERE, "mine31.bin"), "wb") as fh:
        fh.write(W.map_bytes())


def sources():
    return {f"{n}.asm": source(n) for n in PROGRAMS}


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
