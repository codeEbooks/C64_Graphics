; ramp_bad.asm -- chapter 7: the same bands in the order of their numbers: Where it breaks.
; Rows 4-19 are sixteen bands of reversed spaces, columns 4-39, one colour
; each from the table `colours`; at the left of each band, its number.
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

        lda #<(SCREEN + 40*4)
        sta $fb
        sta $fd
        lda #>(SCREEN + 40*4)
        sta $fc
        lda #>(COLRAM + 40*4)
        sta $fe
        ldx #0                  ; band number
band    ldy #39
-       lda #$a0                ; a reversed space...
        sta ($fb),y
        lda colours,x           ; ...in the band's colour
        sta ($fd),y
        dey
        cpy #3
        bne -
        ldy #1                  ; the number, in columns 1 and 2
        lda tens,x
        sta ($fb),y
        iny
        lda units,x
        sta ($fb),y
        clc
        lda $fb
        adc #40
        sta $fb
        sta $fd
        bcc +
        inc $fc
        inc $fe
+       inx
        cpx #16
        bne band
        jmp *

colours !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
tens    !scr "          111111"
units   !scr "0123456789012345"
