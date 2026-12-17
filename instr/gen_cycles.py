#!/usr/bin/env python3
"""gen_cycles.py -- writes the sources of the cycle instrument.

The instrument answers one question: how many cycles does the VIC-II take
from the processor, and where in the frame? It does not ask the VIC-II. It
asks a clock that the VIC-II cannot stop: CIA 1's timer A, which counts every
cycle of the machine whether the processor runs or not.

The program starts the timer free-running from $FFFF, waits for raster line
0, and then runs SAMPLES blocks of code laid one after the other, with no
loop. Every block costs exactly 63 processor cycles, one PAL line:

    lda TA_LO       4 cycles   read the timer's low byte (on the 4th cycle)
    sta buf+i       4          keep it
    bit $02         3
    nop x 26       52          wait

If the VIC-II took nothing, two readings would be 63 timer counts apart. A
reading that is 63 + k apart says the VIC-II held the processor for k cycles
between the two. After the last block the program switches the sprites off,
clears the screen (black on white, for the printed page), and prints every difference as two hexadecimal digits,
twenty to a row, under a key row "0123456789ABCDEF": the photograph carries
the numbers, and readback.py reads them.

Variants (one .asm each): which sprites are on during the measurement, all
of them at Y = 100. The sprites' data is whatever is in memory: the
instrument measures when the VIC-II reads it, not what it shows.
"""
import os

SAMPLES = 320                  # 320 x 63 cycles = 20,160: more than a frame
SPRITE_Y = 100
VARIANTS = {                   # name: the sprites switched on ($D015)
    "cycles_none": 0b00000000,
    "cycles_s0":   0b00000001,
    "cycles_s3":   0b00001000,
    "cycles_s012": 0b00000111,
    "cycles_s7":   0b10000000,
    "cycles_s05":  0b00100001,
    "cycles_all":  0b11111111,
}
HERE = os.path.dirname(os.path.abspath(__file__))


def source(name, mask):
    out = [f"; {name}.asm -- the cycle instrument (written by gen_cycles.py).",
           f"; Sprites on during the measurement: %{mask:08b}, all at Y = {SPRITE_Y}.",
           "; Every block below costs 63 processor cycles; the differences between",
           "; the timer readings it keeps are 63 plus the cycles the VIC-II took.",
           "!cpu 6510",
           '!source "vic.inc"',
           '!source "stub.inc"',
           "",
           "TA_LO   = $dc04            ; CIA 1 timer A, low byte",
           "TA_HI   = $dc05",
           "TA_CTRL = $dc0e",
           "buf     = $4000            ; one byte for each reading",
           f"SAMPLES = {SAMPLES}",
           "",
           "start   sei",
           "        lda #$7f           ; no interrupts from the CIAs",
           "        sta CIA1ICR",
           "        sta $dd0d",
           "        lda #$ff           ; timer A: from $ffff, again and again",
           "        sta TA_LO",
           "        sta TA_HI",
           "        lda #%00010001     ; load the latch, start, continuous, count cycles",
           "        sta TA_CTRL",
           f"        lda #{mask}",
           "        sta SPENA",
           "        ldx #14            ; the eight sprites at the same Y",
           f"-       lda #{SPRITE_Y}",
           "        sta SP0Y,x",
           "        lda #40",
           "        sta SP0X,x",
           "        dex",
           "        dex",
           "        bpl -",
           "-       bit CTRL1          ; wait for the lower half of the frame...",
           "        bpl -",
           "-       bit CTRL1          ; ...then for line 0",
           "        bmi -",
           "",
           "; ---- the measurement: SAMPLES blocks of 63 cycles, no loop"]
    for i in range(SAMPLES):
        out += [f"        lda TA_LO          ; block {i}",
                f"        sta buf+{i}",
                "        bit $02",
                "        !fill 26, $ea      ; 26 nop"]
    out += ["",
            "; ---- the report: every difference, in hexadecimal, on the screen",
            "        lda #0",
            "        sta SPENA",
            "        lda #1             ; for the printed page: black on white",
            "        sta BACKGROUND",
            "        lda #12            ; 12 grey border",
            "        sta BORDER",
            "        ldx #0",
            "-       lda #$20           ; clear the screen: spaces",
            "        sta SCREEN,x",
            "        sta SCREEN+$100,x",
            "        sta SCREEN+$200,x",
            "        sta SCREEN+$2e8,x",
            "        lda #0             ; 0 black ink everywhere",
            "        sta COLRAM,x",
            "        sta COLRAM+$100,x",
            "        sta COLRAM+$200,x",
            "        sta COLRAM+$2e8,x",
            "        inx",
            "        bne -",
            "        ldx #15            ; row 0: the key, 0-9 and A-F",
            "-       lda hexdig,x",
            "        sta SCREEN,x",
            "        dex",
            "        bpl -",
            "        lda #<buf          ; $fb/$fc: the reading before",
            "        sta $fb",
            "        lda #>buf",
            "        sta $fc",
            "        lda #<(SCREEN+80)  ; $fd/$fe: where the next digits go",
            "        sta $fd",
            "        lda #>(SCREEN+80)",
            "        sta $fe",
            f"        lda #<({SAMPLES}-1)  ; $02/$03: differences still to print",
            "        sta $02",
            f"        lda #>({SAMPLES}-1)",
            "        sta $03",
            "next    ldy #0",
            "        lda ($fb),y        ; earlier reading - later reading",
            "        sec",
            "        iny",
            "        sbc ($fb),y",
            "        pha",
            "        lsr",
            "        lsr",
            "        lsr",
            "        lsr",
            "        tax",
            "        lda hexdig,x",
            "        ldy #0",
            "        sta ($fd),y",
            "        pla",
            "        and #$0f",
            "        tax",
            "        lda hexdig,x",
            "        iny",
            "        sta ($fd),y",
            "        inc $fb            ; the next pair of readings",
            "        bne +",
            "        inc $fc",
            "+       clc                ; two cells further on the screen",
            "        lda $fd",
            "        adc #2",
            "        sta $fd",
            "        bcc +",
            "        inc $fe",
            "+       lda $02            ; one fewer to print",
            "        bne +",
            "        dec $03",
            "+       dec $02",
            "        lda $02",
            "        ora $03",
            "        bne next",
            "        jmp *",
            "",
            'hexdig  !scr "0123456789abcdef"   ; screen codes: digits, then A-F',
            ""]
    return "\n".join(out)


if __name__ == "__main__":
    for name, mask in VARIANTS.items():
        with open(os.path.join(HERE, name + ".asm"), "w") as f:
            f.write(source(name, mask))
        print(name + ".asm")
