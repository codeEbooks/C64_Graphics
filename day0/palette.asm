; palette.asm -- day 0: the sixteen colours as VICE draws them.
; Columns 0-15 of rows 2-22 are reversed spaces in colours 0-15; the rest of
; the window is background 0 black, the border 15 light grey.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #15
        sta BORDER
        lda #0
        sta BACKGROUND
        lda #<(SCREEN + 80)
        sta $fb
        lda #>(SCREEN + 80)
        sta $fc
        lda #<(COLRAM + 80)
        sta $fd
        lda #>(COLRAM + 80)
        sta $fe
        ldx #21                 ; 21 rows
row     ldy #15
-       lda #$a0                ; screen code 160: a reversed space
        sta ($fb),y
        tya                     ; column y gets colour y
        sta ($fd),y
        dey
        bpl -
        clc
        lda $fb
        adc #40
        sta $fb
        sta $fd
        bcc +
        inc $fc
        inc $fe
+       dex
        bne row
        jmp *
