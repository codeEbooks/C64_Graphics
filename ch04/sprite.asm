; sprite.asm -- chapter 4: the sprite of sprite.bas, in machine code.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   ldx #62                 ; 63 bytes of shape, to $0340, 832
-       lda shape,x
        sta $0340,x
        dex
        bpl -
        lda #13                 ; the pointer: block 13
        sta SCREEN + $3f8       ; $07f8, 2040
        lda #172                ; X
        sta SP0X
        lda #140                ; Y
        sta SP0Y
        lda #1                  ; the colour: white
        sta SP0COL
        lda #1                  ; sprite 0 on
        sta SPENA
        rts

shape                           ; 21 rows of 3 bytes
        !byte $3f, $ff, $fc, $40, $00, $02, $80, $00, $01
        !byte $98, $63, $f1, $98, $63, $f1, $98, $60, $c1
        !byte $98, $60, $c1, $9f, $e0, $c1, $9f, $e0, $c1
        !byte $98, $60, $c1, $98, $60, $c1, $98, $63, $f1
        !byte $98, $63, $f1, $80, $00, $01, $40, $00, $02
        !byte $3f, $8f, $fe, $00, $90, $00, $00, $a0, $00
        !byte $00, $c0, $00, $00, $80, $00, $00, $00, $00
