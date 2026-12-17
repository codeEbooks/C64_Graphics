; sprite_rom.asm -- chapter 6: a sprite whose shape is written to $1000,
; block 64 of bank 0. Where it breaks: in bank 0 the VIC-II sees the character ROM there, not the shape.
; Sprite 0, both ways expanded, black on the white of a report.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #12                 ; the border
        sta BORDER
        lda #1                  ; the background
        sta BACKGROUND
        ldx #0
        lda #0                  ; the ink: every place of Color RAM
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$300,x
        inx
        bne -
        ldx #0                  ; every cell a space
        lda #$20
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        ldx #62                 ; the 63 bytes of the shape, to $1000
-       lda shape,x
        sta $1000,x
        dex
        bpl -
        lda #64                 ; the pointer: block 64, $1000 / 64
        sta SCREEN+$3f8
        lda #160
        sta SP0X
        lda #110
        sta SP0Y
        lda #0                  ; no ninth bit of X
        sta MSIGX
        lda #1                  ; both ways expanded
        sta SPEXPX
        sta SPEXPY
        lda #0
        sta SP0COL
        lda #1
        sta SPENA
done    clc                     ; everything is in place: the monitor saves the RAM here
-       bcc -                   ; and the program waits for ever
shape   !byte $00, $20, $00
        !byte $00, $70, $00
        !byte $00, $f8, $00
        !byte $00, $d8, $00
        !byte $01, $dc, $00
        !byte $01, $8c, $00
        !byte $01, $fc, $00
        !byte $01, $fc, $00
        !byte $01, $dc, $00
        !byte $01, $8c, $00
        !byte $01, $dc, $00
        !byte $01, $fc, $00
        !byte $03, $fe, $00
        !byte $07, $ff, $00
        !byte $0f, $77, $80
        !byte $1e, $73, $c0
        !byte $1c, $71, $c0
        !byte $18, $70, $c0
        !byte $00, $f8, $00
        !byte $01, $8c, $00
        !byte $03, $06, $00
