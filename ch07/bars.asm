; bars.asm -- chapter 7: the sixteen colours, one bar each. Columns 4-35 of
; rows 2-21 are reversed spaces, two columns to a colour; under each bar, in
; row 23, its number. Background and border 0 black, so bar 0 is not there.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
        ldx #0                  ; 1,000 spaces in white: four strips of 256,
-       lda #$20                ; the last one overlapping the third
        sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        lda #1                  ; 1 white
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -

        lda #<(SCREEN + 40*2 + 4)       ; the screen and Color RAM
        sta $fb                 ; are both on a page boundary:
        sta $fd                 ; the low bytes are the same
        lda #>(SCREEN + 40*2 + 4)
        sta $fc
        lda #>(COLRAM + 40*2 + 4)
        sta $fe
        ldx #20                 ; 20 rows
row     ldy #31                 ; 32 columns
-       lda #$a0                ; screen code 160: a reversed space
        sta ($fb),y
        tya
        lsr                     ; columns 2c and 2c + 1 get colour c
        sta ($fd),y
        dey
        bpl -
        clc                     ; down one row: 40 bytes on, in both
        lda $fb
        adc #40
        sta $fb
        sta $fd
        bcc +
        inc $fc
        inc $fe
+       dex
        bne row
        ldx #31                 ; the numbers, in 1 white
-       lda labels,x
        sta SCREEN + 40*23 + 4,x
        dex
        bpl -
        jmp *

labels  !scr " 0 1 2 3 4 5 6 7 8 9101112131415"
