#!/usr/bin/env python3
"""gen08.py -- writes the sources of chapter 8, "Standard character mode".

    python3 gen08.py

No source of this chapter is written by hand. It writes:

    codes.asm           the 256 screen codes in a grid of 16 x 16, a line of
                        text and the same line reversed, in set 1 ($D018 = $15)
    codes_lower.asm     the same bytes, in set 2 ($D018 = $17)
    petscii.asm         every PETSCII code through the KERNAL's CHROUT, each
                        in its own cell, in quote mode; reads back the screen
                        code CHROUT wrote, converts every code with `scr`, and
                        counts the codes where the two differ
    cells.asm           the address of every row's first cell, by a table
                        and by multiplying by 40, and in Color RAM
    print.asm           a line of text and six numbers, printed by the
                        book's routines and by the KERNAL's and BASIC's
    clear_*.asm         the screen and Color RAM cleared, in every frame, in
                        four ways, with the border black while it runs
    box.asm             part of the screen filled: a window, its shadow, a bar
    title.asm           a title screen made of the character ROM's shapes
    broken.asm          text typed with !pet, written to the screen three
                        ways: Where it breaks

Then ACME: acme -f cbm -o NAME.prg NAME.asm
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

BORDER_GREY, INK, PAPER = 12, 0, 1
GRID_ROW, GRID_COL = 3, 5            # codes and petscii: the grid's first row and column
SAMPLE = "Same bytes, two sets: Screen Codes 1-26."
NUMBERS = [0, 7, 42, 2026, 12345, 65535]
LINE = "a line of text, in thirty-eight cells."       # 38: no wrap for CHROUT
assert len(LINE) == 38, len(LINE)
PET_TEXT = "Screen Codes Are Not PETSCII."
CLEAR = {"kernal": "the KERNAL's own: JSR $E544",
         "bytes": "one cell at a time, through a pointer",
         "pages": "four pages at a time, indexed by X",
         "unrolled": "one store for every cell"}
BAND = 0                              # the border's colour while the clear runs


def asm_line(label, ins, comment=""):
    s = (f"{label:<8}" if len(label) < 8 else label + " ") + ins
    if comment:
        s = f"{s:<32}; {comment}" if len(s) < 32 else f"{s} ; {comment}"
    return s.rstrip()


def A(*rows):
    """rows of (label, instruction[, comment]) -> lines"""
    return [asm_line(*(r if len(r) == 3 else (*r, ""))) for r in rows]


def byte_rows(label, data, per=16, comment=""):
    out = []
    for i in range(0, len(data), per):
        line = "!byte " + ", ".join(f"${b:02x}" for b in data[i:i + per])
        out.append(asm_line(label if i == 0 else "", line, comment if i == 0 else ""))
    return out


def quiet():
    return A(("start", "sei", "no interrupts from the processor's side..."),
             ("", "lda #$7f", "...nor from the CIAs"),
             ("", "sta CIA1ICR"),
             ("", "sta $dd0d"),
             ("", "lda CIA1ICR", "forget any that were waiting"),
             ("", "lda $dd0d"),
             ("", "lda #0", "no sprites"),
             ("", "sta SPENA"))


def done():
    """the end of a program that is measured: the monitor saves the RAM at
    `done`, switches to the I/O at `done_io` and saves Color RAM at
    `done_col`; each runs once"""
    return A(("done", "nop", "the monitor saves the RAM here..."),
             ("done_io", "nop", "...looks at the I/O..."),
             ("done_col", "nop", "...and saves Color RAM here"),
             ("-", "jmp -", "the picture stays on the screen"))


def text(label, s, petscii=False):
    s = s.replace('"', '\\"')
    return [asm_line(label, f'!{"pet" if petscii else "scr"} "{s}"'), asm_line("", "!byte 0")]


def say(label, row, col, routine="print"):
    """print the text at `label` at a row and a column"""
    return A(("", f"lda #<{label}"), ("", "sta $fb"), ("", f"lda #>{label}"), ("", "sta $fc"),
             ("", f"ldx #{row}"), ("", f"ldy #{col}"), ("", f"jsr {routine}"))


# the routines every program of the chapter carries. ROWS and PRINT are the
# listings of 8.2 and 8.3
ROWS = """
; ---- the rows: the address of each row's first cell, in the screen and in
; ---- Color RAM. The low bytes are the same: $0400 and $D800 both end in $00
rowlo   !for r, 0, 24 { !byte <(SCREEN + 40 * r) }
rowhi   !for r, 0, 24 { !byte >(SCREEN + 40 * r) }
colhi   !for r, 0, 24 { !byte >(COLRAM + 40 * r) }

; ---- at: the cell at row X, column Y -> ($fd/$fe)
at      tya
        clc
        adc rowlo,x             ; the row's first cell, plus the column
        sta $fd
        lda rowhi,x
        adc #0                  ; the carry, into the high byte
        sta $fe
        rts
"""

PRINT = """
; ---- print: screen codes from ($fb/$fc), up to a 0, at row X, column Y
print   jsr at
        ldy #0
-       lda ($fb),y
        beq +                   ; the 0 at the end
        sta ($fd),y
        iny
        bne -
+       rts

; ---- dec16: the number in $02/$03 as five digits, from the cell ($fd/$fe);
; ---- zeros in front become spaces
dec16   ldy #0                  ; the cell
        ldx #0                  ; the power of ten: 10000, 1000, 100, 10
        stx $04                 ; 0 until a digit other than 0 is printed
power   lda #$30                ; the digit, as a screen code: "0"
        sta $05
-       lda $02                 ; does the power fit?
        cmp plo,x
        lda $03
        sbc phi,x
        bcc +                   ; no: the digit is done
        sta $03                 ; yes: subtract it...
        lda $02
        sbc plo,x
        sta $02
        inc $05                 ; ...and count it
        bne -
+       lda $05
        ora $04                 ; "0" with nothing in front of it...
        cmp #$30
        bne +
        lda #$20                ; ...becomes a space
        sta ($fd),y
        bne next
+       lda $05
        sta ($fd),y
        sta $04
next    iny
        inx
        cpx #4
        bne power
        lda $02                 ; the units, always
        ora #$30
        sta ($fd),y
        rts
plo     !byte <10000, <1000, <100, <10
phi     !byte >10000, >1000, >100, >10

; ---- hex8: A as two hexadecimal digits, at ($fd/$fe) + Y; Y moves on two
hex8    pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        iny
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        sta ($fd),y
        iny
        rts
hexdig  !scr "0123456789abcdef"
"""

SCR = """
; ---- scr: a PETSCII code in A -> its screen code in A, as the KERNAL's
; ---- CHROUT draws it in quote mode
scr     cmp #$20
        bcc rev                 ; $00-$1f, control codes: reversed $00-$1f + $80
        cmp #$60
        bcc low6                ; $20-$5f: the low six bits
        cmp #$80
        bcc not5                ; $60-$7f: without bit 5, $40-$5f
        cmp #$a0
        bcc ctrl2               ; $80-$9f, control codes: reversed $40-$5f
        cmp #$c0
        bcc flip                ; $a0-$bf: $60-$7f
        cmp #$ff
        bcc low7                ; $c0-$fe: without bit 7, $40-$7e
        lda #$5e                ; $ff: the same shape as $de
        rts
rev     ora #$80
        rts
low6    and #$3f
        rts
not5    and #$df
        rts
ctrl2   ora #$40                ; $80-$9f -> $c0-$df
        rts
flip    eor #$c0                ; $a0-$bf -> $60-$7f
        rts
low7    and #$7f
        rts
"""

PAGE = """
; ---- page: black on white, a grey border, a space in every cell
page    lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$15                ; the screen at $0400, set 1 of the ROM
        sta MEMPTR
        lda #1                  ; 1 white paper
        sta BACKGROUND
        lda #12                 ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20                ; a space in every cell...
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and 0 black ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        rts
"""


def routines(*parts):
    return "".join(parts)


# --- 8.1 and 8.5: codes.asm, codes_lower.asm ----------------------------------
def grid():
    """the header of digits on GRID_ROW - 1, then 16 rows of a label and 16
    cells, two columns apart: the code is in $07"""
    return A(("", f"ldx #{GRID_ROW - 1}", "the header: 0 to f over the columns"),
             ("", f"ldy #{GRID_COL}"), ("", "jsr at"),
             ("", "ldx #0"), ("", "ldy #0"),
             ("-", "lda hexdig,x"), ("", "sta ($fd),y"), ("", "iny"), ("", "iny"),
             ("", "inx"), ("", "cpx #16"), ("", "bne -"),
             ("", "lda #0", "the rows: the high four bits of the code"),
             ("", "sta $06"),
             ("grow", "lda $06"), ("", "clc"), ("", f"adc #{GRID_ROW}"), ("", "tax"),
             ("", "ldy #1"), ("", "jsr at"),
             ("", "lda $06"), ("", "asl"), ("", "asl"), ("", "asl"), ("", "asl"),
             ("", "sta $07", "the first code of the row"),
             ("", "ldy #0"), ("", "jsr hex8", "its label, in hexadecimal"))


def codes_asm(memptr):
    set_ = 1 if memptr == 0x15 else 2
    L = [f"; codes{'' if set_ == 1 else '_lower'}.asm -- chapter 8: the 256 screen codes, "
         "code n in row n / 16,",
         "; column n % 16 of a grid, then a line of text and the same line with",
         f"; bit 7 set: reversed. Character set {set_} of the ROM: $D018 = ${memptr:02x}. "
         "codes.asm",
         "; and codes_lower.asm differ in that one value.", HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    L += A(("", f"lda #${memptr:02x}", f"set {set_}: the characters at "
            f"${0x1000 if set_ == 1 else 0x1800:04x} of the bank"),
           ("", "sta MEMPTR"))
    L += say("title", 0, 0)
    L += grid()
    L += A(("", f"ldy #{GRID_COL - 1}", "the 16 codes of the row"),
           ("-", "lda $07"), ("", "sta ($fd),y"), ("", "inc $07"), ("", "iny"), ("", "iny"),
           ("", f"cpy #{GRID_COL - 1 + 32}"), ("", "bne -"),
           ("", "inc $06"), ("", "lda $06"), ("", "cmp #16"), ("", "bne grow"))
    L += say("sample", GRID_ROW + 17, 0)
    L += say("sample", GRID_ROW + 19, 0)
    L += A(("", "ldy #0", "the second copy, reversed: bit 7 of every code"),
           ("-", "lda ($fd),y"), ("", "ora #$80"), ("", "sta ($fd),y"), ("", "iny"),
           ("", f"cpy #{len(SAMPLE)}"), ("", "bne -"))
    L += done()
    L.append(routines(PAGE, ROWS, PRINT))
    L += text("title", "the 256 screen codes")
    L += text("sample", SAMPLE)
    return "\n".join(L) + "\n"


# --- 8.1: petscii.asm -----------------------------------------------------------
PLOT, STROUT, LINPRT, CLRSCR = 0xFFF0, 0xAB1E, 0xBDCD, 0xE544
QUOTE, CURSOR_COLOUR = 0xD4, 0x0286
KERN, OURS = 0xC000, 0xC100
DIFFER = "codes where chrout and scr differ: $"


def petscii_asm():
    L = ["; petscii.asm -- chapter 8: what the KERNAL's CHROUT draws for each of",
         "; the 256 PETSCII codes. Code n goes to row n / 16, column n % 16 of a",
         "; grid: PLOT puts the cursor there, the quote flag is set (so that a",
         "; control code is drawn, not obeyed), CHROUT prints it, and the screen",
         f"; code it left in the cell is kept at ${KERN:04x} + n. Then `scr` converts",
         f"; every code, to ${OURS:04x} + n, and the program prints how many differ.", HEAD]
    L += quiet()
    L += A(("", "jsr page"), ("", f"lda #{INK}", "CHROUT's colour: black"),
           ("", f"sta ${CURSOR_COLOUR:04x}"))
    L += say("title", 0, 0)
    L += grid()
    L += A(("", "ldy #0"),
           ("-", "lda $07", "the code..."), ("", "sta code"),
           ("", "tya"), ("", "asl"), ("", "clc"), ("", f"adc #{GRID_COL}"), ("", "sta col"),
           ("", "tay"), ("", "ldx $06"), ("", "txa"), ("", "clc"), ("", f"adc #{GRID_ROW}"),
           ("", "tax"), ("", "stx row"),
           ("", "clc", "...the cursor to its cell..."), ("", f"jsr ${PLOT:04x}"),
           ("", "lda #1", "...quote mode..."), ("", f"sta ${QUOTE:02x}"),
           ("", "lda code"), ("", "jsr CHROUT", "...and the KERNAL prints it"),
           ("", "ldx row", "what is in the cell now"), ("", "ldy col"), ("", "jsr at"),
           ("", "ldy #0"), ("", "lda ($fd),y"), ("", "ldx code"), ("", f"sta ${KERN:04x},x"),
           ("", "inc $07"), ("", "lda $07"), ("", "and #$0f"), ("", "tay"),
           ("", "bne -"),
           ("", "inc $06"), ("", "lda $06"), ("", "cmp #16"), ("", "beq +"), ("", "jmp grow"),
           ("+", "ldx #0", "every code through scr"),
           ("-", "txa"), ("", "jsr scr"), ("", f"sta ${OURS:04x},x"), ("", "inx"), ("", "bne -"),
           ("", "ldy #0", "and the codes where the two differ"),
           ("-", f"lda ${KERN:04x},x"), ("", f"cmp ${OURS:04x},x"), ("", "beq +"), ("", "iny"),
           ("+", "inx"), ("", "bne -"),
           ("", "sty differ"))
    L += say("t_differ", GRID_ROW + 17, 0)
    L += A(("", "lda differ", "the count, after the text"), ("", f"ldy #{len(DIFFER)}"),
           ("", "jsr hex8"))
    L += done()
    L.append(routines(PAGE, ROWS, PRINT, SCR))
    L += A(("code", "!byte 0"), ("row", "!byte 0"), ("col", "!byte 0"), ("differ", "!byte 0"))
    L += text("title", "chrout in quote mode, petscii $00-$ff")
    L += text("t_differ", DIFFER)
    return "\n".join(L) + "\n"


# --- 8.2: cells.asm -------------------------------------------------------------
def cells_asm():
    L = ["; cells.asm -- chapter 8: the address of every row's first cell, three",
         "; ways: from the table rowlo/rowhi, by multiplying the row by 40, and in",
         "; Color RAM from the table colhi. The 25 rows are worked out by the table",
         "; (`table` to `table_end`) and by multiplying (`times` to `times_end`)",
         "; and kept; then row r of the screen shows r and its three addresses.", HEAD]
    L += quiet()
    L += A(("", "jsr page"),
           ("table", "ldx #0", "25 rows by the table"),
           ("-", "lda rowlo,x"), ("", "sta tlo,x"), ("", "lda rowhi,x"), ("", "sta thi,x"),
           ("", "inx"), ("", "cpx #25"), ("", "bne -"),
           ("table_end", "ldx #0", "25 rows by multiplying"),
           ("times", "jsr times40"), ("", "lda $fd"), ("", "sta mlo,x"), ("", "lda $fe"),
           ("", "sta mhi,x"), ("", "inx"), ("", "cpx #25"), ("", "bne times"),
           ("times_end", "lda #0", "row r: r, then the three addresses"),
           ("", "sta $06"),
           ("row", "lda $06"), ("", "sta $02"), ("", "lda #0"), ("", "sta $03"),
           ("", "ldx $06"), ("", "ldy #0"), ("", "jsr at"), ("", "jsr dec16"),
           ("", "ldx $06"), ("", "ldy #8"), ("", "jsr at"), ("", "ldy #0"),
           ("", "ldx $06"), ("", "lda thi,x"), ("", "jsr hex8"), ("", "ldx $06"),
           ("", "lda tlo,x"), ("", "jsr hex8"),
           ("", "ldy #7"), ("", "ldx $06"), ("", "lda mhi,x"), ("", "jsr hex8"),
           ("", "ldx $06"), ("", "lda mlo,x"), ("", "jsr hex8"),
           ("", "ldy #14"), ("", "ldx $06"), ("", "lda colhi,x"), ("", "jsr hex8"),
           ("", "ldx $06"), ("", "lda rowlo,x"), ("", "jsr hex8"),
           ("", "inc $06"), ("", "lda $06"), ("", "cmp #25"), ("", "bne row"))
    L += done()
    L.append("""
; ---- times40: the first cell of row X, as SCREEN + 40 * X -> ($fd/$fe)
times40 lda #0
        sta $fe
        txa                     ; the row, 0-24
        asl
        asl
        asl                     ; x 8: at most 192, still one byte
        sta $fd
        asl                     ; x 16: from row 16 on, two bytes
        rol $fe
        asl                     ; x 32
        rol $fe
        adc $fd                 ; x 32 + x 8 = x 40 (the carry is 0)
        sta $fd
        lda $fe
        adc #>SCREEN            ; plus the screen (its low byte is 0)
        sta $fe
        rts
""")
    L.append(routines(PAGE, ROWS, PRINT))
    L += A(("tlo", "!fill 25, 0"), ("thi", "!fill 25, 0"), ("mlo", "!fill 25, 0"),
           ("mhi", "!fill 25, 0"))
    return "\n".join(L) + "\n"


# --- 8.3: print.asm -------------------------------------------------------------
# what is measured: (label, what). The monitor stops at NAME and at NAME_end
SPANS = ([("line", f"print: {len(LINE)} characters")]
         + [(f"dec_{k}", f"dec16: {n}") for k, n in enumerate(NUMBERS)]
         + [("hex", "hex8 twice: $d018")]
         + [("k_line", f"STROUT: {len(LINE)} characters")]
         + [(f"k_dec_{k}", f"LINPRT: {n}") for k, n in enumerate(NUMBERS)])
OURS_ROW, KERNAL_ROW = 2, 13


def print_asm():
    L = ["; print.asm -- chapter 8: a line of 40 characters and six numbers,",
         "; printed by the book's routines (print, dec16, hex8) and then by the",
         "; ROMs': BASIC's STROUT, which sends a string to CHROUT, and LINPRT,",
         "; which prints a number the way PRINT does. Every call is measured:",
         "; the monitor stops at NAME, the call, and at NAME_end, after it.", HEAD]
    L += quiet()
    L += A(("", "jsr page"), ("", f"lda #{INK}", "CHROUT's colour: black"),
           ("", f"sta ${CURSOR_COLOUR:04x}"))
    L += say("t_ours", OURS_ROW, 0)
    L += A(("", "lda #<t_line"), ("", "sta $fb"), ("", "lda #>t_line"), ("", "sta $fc"),
           ("", f"ldx #{OURS_ROW + 1}"), ("", "ldy #0"),
           ("line", "jsr print"), ("line_end", "nop"))
    for k, n in enumerate(NUMBERS):
        row = OURS_ROW + 3 + k
        L += A(("", f"ldx #{row}"), ("", "ldy #0"), ("", "jsr at"),
               ("", f"lda #<{n}"), ("", "sta $02"), ("", f"lda #>{n}"), ("", "sta $03"),
               (f"dec_{k}", "jsr dec16"), (f"dec_{k}_end", "nop"))
    L += A(("", f"ldx #{OURS_ROW + 3 + len(NUMBERS)}"), ("", "ldy #1"), ("", "jsr at"),
           ("", "ldy #0"), ("", "lda #$24", "a dollar sign, then $d018"), ("", "sta ($fd),y"),
           ("", "iny"),
           ("hex", "lda #$d0"), ("", "jsr hex8"), ("", "lda #$18"), ("", "jsr hex8"),
           ("hex_end", "nop"))
    L += say("t_kernal", KERNAL_ROW, 0)
    L += A(("", "clc"), ("", f"ldx #{KERNAL_ROW + 1}"), ("", "ldy #0"),
           ("", f"jsr ${PLOT:04x}"),
           ("", "lda #<p_line"), ("", "ldy #>p_line"),
           ("k_line", f"jsr ${STROUT:04x}"), ("k_line_end", "nop"))
    for k, n in enumerate(NUMBERS):
        row = KERNAL_ROW + 3 + k
        L += A(("", "clc"), ("", f"ldx #{row}"), ("", "ldy #0"), ("", f"jsr ${PLOT:04x}"),
               ("", f"lda #>{n}"), ("", f"ldx #<{n}"),
               (f"k_dec_{k}", f"jsr ${LINPRT:04x}"), (f"k_dec_{k}_end", "nop"))
    L += A(("", "sei", "CHROUT turned the interrupts on"))
    L += done()
    L.append(routines(PAGE, ROWS, PRINT))
    L += text("t_ours", "the book's routines: print, dec16, hex8")
    L += text("t_kernal", "the roms': strout and linprt")
    L += text("t_line", LINE)
    L += text("p_line", LINE.lower(), petscii=True)
    return "\n".join(L) + "\n"


# --- 8.4: clear_*.asm -----------------------------------------------------------
def clear_body(how):
    if how == "kernal":
        return A(("clear", f"jmp ${CLRSCR:04x}", "the KERNAL's: spaces, and $0286's colour"))
    if how == "bytes":
        return A(("clear", "lda #<SCREEN", "one cell at a time, as a pointer moves"),
                 ("", "sta $fd"), ("", "lda #>SCREEN"), ("", "sta $fe"),
                 ("", "lda #<COLRAM"), ("", "sta $fb"), ("", "lda #>COLRAM"), ("", "sta $fc"),
                 ("", "lda #<1000", "1,000 cells to go"), ("", "sta $02"),
                 ("", "lda #>1000"), ("", "sta $03"),
                 ("", "ldy #0"),
                 ("-", "lda #$20", "a space..."), ("", "sta ($fd),y"),
                 ("", f"lda #{INK}", "...and its colour"), ("", "sta ($fb),y"),
                 ("", "inc $fd", "the next cell"), ("", "bne +"), ("", "inc $fe"),
                 ("+", "inc $fb"), ("", "bne +"), ("", "inc $fc"),
                 ("+", "lda $02", "one fewer to go"), ("", "bne +"), ("", "dec $03"),
                 ("+", "dec $02"), ("", "lda $02"), ("", "ora $03"), ("", "bne -"),
                 ("", "rts"))
    if how == "pages":
        return A(("clear", "ldx #0", "four cells in each of the two memories at a time"),
                 ("-", "lda #$20"), ("", "sta SCREEN,x"), ("", "sta SCREEN+$100,x"),
                 ("", "sta SCREEN+$200,x"), ("", "sta SCREEN+$2e8,x", "$2e8 + 255 = 999"),
                 ("", f"lda #{INK}"), ("", "sta COLRAM,x"), ("", "sta COLRAM+$100,x"),
                 ("", "sta COLRAM+$200,x"), ("", "sta COLRAM+$2e8,x"),
                 ("", "inx"), ("", "bne -"), ("", "rts"))
    if how == "unrolled":
        rows = [("clear", "lda #$20", "one store for every cell: 1,000...")]
        rows += [("", "!for c, 0, 999 { sta SCREEN + c }")]
        rows += [("", f"lda #{INK}", "...and 1,000 for the colours")]
        rows += [("", "!for c, 0, 999 { sta COLRAM + c }")]
        rows += [("", "rts")]
        return A(*rows)
    raise ValueError(how)


def clear_asm(how):
    L = [f"; clear_{how}.asm -- chapter 8: the screen and Color RAM cleared {CLEAR[how]},",
         "; once in every frame from line 0, with the border black while it runs.",
         "; The monitor stops at `go`, the call, and at `back`, after it.", HEAD]
    L += quiet()
    L += A(("", "jsr page"), ("", f"lda #{INK}", "the KERNAL's colour: black"),
           ("", f"sta ${CURSOR_COLOUR:04x}"),
           ("frame", "bit CTRL1", "wait for the lower half of a frame..."),
           ("", "bpl frame"),
           ("-", "bit CTRL1", "...then for line 0 of the next"),
           ("", "bmi -"),
           ("", f"lda #{BAND}", "the border black..."), ("", "sta BORDER"),
           ("go", "jsr clear", "...while the clear runs"),
           ("back", f"lda #{BORDER_GREY}"), ("", "sta BORDER"),
           ("", "jmp frame"))
    L.append("")
    L += clear_body(how)
    L.append(routines(PAGE))
    return "\n".join(L) + "\n"


# --- 8.4: box.asm ---------------------------------------------------------------
FILL = """
; ---- fill: a box of $02 columns by $03 rows from row X, column Y: the
; ---- code in $04 in every cell, the colour in $05 in every place
fill    sty $06                 ; the column
frow    lda rowlo,x             ; the row's first cell, plus the column...
        clc
        adc $06
        sta $fd
        sta $fb                 ; ...and the same in Color RAM
        lda rowhi,x
        adc #0
        sta $fe
        clc
        adc #>(COLRAM - SCREEN) ; Color RAM is $d400 further on
        sta $fc
        ldy $02                 ; the columns, from the right
        dey
-       lda $04
        sta ($fd),y
        lda $05
        sta ($fb),y
        dey
        bpl -
        inx                     ; the next row
        dec $03
        bne frow
        rts
"""
# (label, row, column, width, height, code, colour): drawn in this order
BOXES = [("shadow", 5, 8, 26, 13, 0xA0, 11),
         ("frame", 4, 7, 26, 13, 0xA0, 6),
         ("inside", 5, 8, 24, 11, 0x20, 0),
         ("bar", 9, 8, 24, 1, 0xA0, 14)]
MENU = ["play", "options", "high scores", "credits", "quit"]
MENU_ROW, MENU_COL = 7, 11


def box_asm():
    L = ["; box.asm -- chapter 8: part of the screen filled through the tables of",
         "; the rows: a window, its shadow, its inside, and a bar across it. Each",
         "; fill is measured: the monitor stops at NAME, the call, and at NAME_end.",
         "; Then the window's title and its menu, the second line reversed.", HEAD]
    L += quiet()
    L += A(("", "jsr page"))
    for name, row, col, w, h, code, colour in BOXES:
        L += A(("", f"lda #{w}", f"{name}: {w} x {h}"), ("", "sta $02"), ("", f"lda #{h}"),
               ("", "sta $03"), ("", f"lda #${code:02x}"), ("", "sta $04"),
               ("", f"lda #{colour}"), ("", "sta $05"), ("", f"ldx #{row}"),
               ("", f"ldy #{col}"), (name, "jsr fill"), (f"{name}_end", "nop"))
    L += say("t_title", BOXES[1][1], BOXES[1][2] + 2)
    for k, item in enumerate(MENU):
        L += say(f"t_item{k}", MENU_ROW + 2 * k, MENU_COL)
    bar_row = BOXES[3][1]
    L += A(("", f"ldx #{bar_row}", "the bar's text, reversed: bit 7 set"),
           ("", f"ldy #{BOXES[3][2]}"), ("", "jsr at"), ("", f"ldy #{BOXES[3][3] - 1}"),
           ("-", "lda ($fd),y"), ("", "ora #$80"), ("", "sta ($fd),y"), ("", "dey"),
           ("", "bpl -"))
    L += done()
    L.append(routines(FILL, PAGE, ROWS, PRINT))
    L += text("t_title", " menu ")
    for k, item in enumerate(MENU):
        L += text(f"t_item{k}", item)
    return "\n".join(L) + "\n"


# --- 8.6: title.asm -------------------------------------------------------------
FULL, EMPTY = 0xA0, 0x20
LR, LL, UL, UR = 0xE9, 0xDF, 0x69, 0x5F       # filled: lower right, lower left, upper left, upper right
LETTERS = {"V": ["#..#", "#..#", "#..#", "u##U", ".uU."],
           "I": ["##", "##", "##", "##", "##"],
           "C": ["l###", "#...", "#...", "#...", "u###"],
           "-": ["...", "...", "###", "...", "..."]}
SHAPE = {"#": FULL, ".": EMPTY, "u": UR, "U": UL, "l": LR, "L": LL}
TITLE_COLOURS = [1, 1, 15, 15, 12]            # the rows of the big letters, top down
SKY, BORDER_TITLE = 0, 0


def title_screen():
    """the 1,000 screen codes and 1,000 colours of the title, from the
    character ROM's shapes alone"""
    codes = [[EMPTY] * 40 for _ in range(25)]
    cols = [[1] * 40 for _ in range(25)]

    def put(r, c, code, colour):
        codes[r][c], cols[r][c] = code, colour

    # the frame: rounded corners and lines, light blue
    for c in range(1, 39):
        put(0, c, 0x40, 14); put(24, c, 0x40, 14)
    for r in range(1, 24):
        put(r, 0, 0x5D, 14); put(r, 39, 0x5D, 14)
    put(0, 0, 0x55, 14); put(0, 39, 0x49, 14); put(24, 0, 0x4A, 14); put(24, 39, 0x4B, 14)
    # the stars: a fixed scatter, from a small generator of the book's own
    seed = 2026
    taken = set()
    for k in range(60):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        r, c = 1 + (seed >> 8) % 13, 1 + (seed >> 16) % 38
        if {(r, c - 1), (r, c), (r, c + 1), (r - 1, c), (r + 1, c)} & taken:
            continue                             # no two stars side by side
        if 5 <= r <= 15 and 6 <= c <= 34:
            continue                             # none over the words
        if 1 <= r <= 5 and 30 <= c <= 35:
            continue                             # none on the moon
        taken.add((r, c))
        put(r, c, [0x2E, 0x2A, 0x2E, 0x51][k % 4], [15, 1, 12, 7][k % 4])
    # the moon, upper right: a circle of four triangles and eight full cells
    mr, mc = 2, 31
    moon = [[LR, FULL, FULL, LL], [FULL, FULL, FULL, FULL], [UR, FULL, FULL, UL]]
    for dr, row in enumerate(moon):
        for dc, code in enumerate(row):
            put(mr + dr, mc + dc, code, 7)
    # the title, in letters made of cells
    word, gap = "VIC-II", 1
    width = sum(len(LETTERS[ch][0]) for ch in word) + gap * (len(word) - 1)
    c0, r0 = (40 - width) // 2, 6
    for r in range(5):
        for c in range(c0, c0 + width):
            put(r0 + r, c, EMPTY, 1)
    c = c0
    for ch in word:
        for r, row in enumerate(LETTERS[ch]):
            for dc, s in enumerate(row):
                if s != ".":
                    put(r0 + r, c + dc, SHAPE[s], TITLE_COLOURS[r])
        c += len(LETTERS[ch][0]) + gap
    # the words under it, in the ROM's letters
    for r, (s, colour) in {12: ("g r a p h i c s", 3), 14: ("a picture in 256 characters", 15)}.items():
        c = (40 - len(s)) // 2
        for k, ch in enumerate(s):
            put(r, c + k, ord(ch) - 96 if "a" <= ch <= "z" else ord(ch), colour)
    # the mountains: slopes of one cell a column, peaks two cells wide
    peaks = [(5, 17), (14, 19), (25, 16), (34, 18)]     # (column, top row)
    top = [24] * 40
    for c in range(1, 39):
        top[c] = min(max(pr, pr + abs(c - pc) - (1 if c > pc else 0)) for pc, pr in peaks)
        top[c] = min(top[c], 22)
    for c in range(1, 39):
        t = top[c]
        left, right = top[c - 1] if c > 1 else 22, top[c + 1] if c < 38 else 22
        if left > t and right > t:
            code = FULL
        elif left > t:
            code = LR
        elif right > t:
            code = LL
        else:
            code = FULL
        put(t, c, code, 12)
        for r in range(t + 1, 23):
            put(r, c, FULL, 12)
        if t <= 18:
            put(t, c, code, 1)                   # snow on the high tops
    # the lake: a line of water under the mountains
    for c in range(1, 39):
        put(23, c, 0x77 if c % 3 else 0x63, 14)
    return [x for row in codes for x in row], [x for row in cols for x in row]


def title_asm():
    L = ["; title.asm -- chapter 8: a title screen made of the character ROM's",
         "; shapes alone: 1,000 screen codes and 1,000 colours, copied four pages",
         "; at a time. No byte of a character set is the program's own.", HEAD]
    L += quiet()
    L += A(("", "jsr page"),
           ("", f"lda #{BORDER_TITLE}", "a black border..."), ("", "sta BORDER"),
           ("", f"lda #{SKY}", "...and a black sky"), ("", "sta BACKGROUND"),
           ("", "ldx #0", "the codes and the colours, four pages at a time"),
           ("-", "lda codes,x"), ("", "sta SCREEN,x"), ("", "lda codes+$100,x"),
           ("", "sta SCREEN+$100,x"), ("", "lda codes+$200,x"), ("", "sta SCREEN+$200,x"),
           ("", "lda codes+$2e8,x"), ("", "sta SCREEN+$2e8,x"),
           ("", "lda colours,x"), ("", "sta COLRAM,x"), ("", "lda colours+$100,x"),
           ("", "sta COLRAM+$100,x"), ("", "lda colours+$200,x"), ("", "sta COLRAM+$200,x"),
           ("", "lda colours+$2e8,x"), ("", "sta COLRAM+$2e8,x"),
           ("", "inx"), ("", "bne -"))
    L += done()
    L.append(routines(PAGE))
    codes, cols = title_screen()
    L += byte_rows("codes", codes, per=20)
    L += byte_rows("colours", cols, per=20)
    return "\n".join(L) + "\n"


# --- Where it breaks: broken.asm --------------------------------------------------
BROKEN_ROWS = {"raw": 4, "and": 8, "scr": 12}


def broken_asm():
    L = ["; broken.asm -- chapter 8, Where it breaks: a line typed with !pet, so",
         "; in PETSCII, written to the screen three ways, in set 2: as it is, with",
         "; AND #$3F (the quick repair), and through scr.", HEAD]
    L += quiet()
    L += A(("", "jsr page"), ("", "lda #$17", "set 2: lower and upper case"),
           ("", "sta MEMPTR"))
    L += say("t_head", 0, 0)
    L += say("t_raw", BROKEN_ROWS["raw"] - 1, 0)
    L += say("t_and", BROKEN_ROWS["and"] - 1, 0)
    L += say("t_scr", BROKEN_ROWS["scr"] - 1, 0)
    for key, op in (("raw", None), ("and", "and #$3f"), ("scr", "jsr scr")):
        L += A(("", f"ldx #{BROKEN_ROWS[key]}"), ("", "ldy #0"), ("", "jsr at"),
               ("", "ldy #0"),
               ("-", "lda pet,y", "a PETSCII code..."), ("", f"beq {key}_end"))
        if op:
            L += A(("", op, "...repaired..."), )
        L += A(("", "sta ($fd),y", "...on the screen"), ("", "iny"), ("", "bne -"))
        L += [asm_line(f"{key}_end", "nop")]
    L += done()
    L.append(routines(PAGE, ROWS, PRINT, SCR))
    L += text("t_head", "Where it breaks: text typed with !pet")
    L += text("t_raw", "1. As it is:")
    L += text("t_and", "2. With AND #$3F:")
    L += text("t_scr", "3. Through scr:")
    L += text("pet", PET_TEXT, petscii=True)
    return "\n".join(L) + "\n"


PROGRAMS = (["codes", "codes_lower", "petscii", "cells", "print"]
            + [f"clear_{h}" for h in CLEAR] + ["box", "title", "broken"])


def sources():
    out = {"codes.asm": codes_asm(0x15), "codes_lower.asm": codes_asm(0x17),
           "petscii.asm": petscii_asm(), "cells.asm": cells_asm(), "print.asm": print_asm(),
           "box.asm": box_asm(), "title.asm": title_asm(), "broken.asm": broken_asm()}
    for how in CLEAR:
        out[f"clear_{how}.asm"] = clear_asm(how)
    return out


def main():
    for inc in ("vic.inc", "stub.inc"):
        shutil.copy(os.path.join(ROOT, inc), os.path.join(HERE, inc))
    for name, src in sources().items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(src)


if __name__ == "__main__":
    main()
