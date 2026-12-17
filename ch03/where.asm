; where.asm -- chapter 3: eight sprites shaped like a corner, each at an
; (X, Y) of its own, in a colour of its own. A photograph says where the
; corner's top-left pixel lands; meas03.py compares it with X and Y.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #12                 ; the border 12, grey
        sta BORDER
        lda #1                  ; the background white, the screen empty
        sta BACKGROUND
        ldx #0
        lda #$20
-       sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        inx
        bne -
        ldx #62                 ; the shape, at $0340: block 13
-       lda shape,x
        sta 13 * 64,x
        dex
        bpl -
        ldx #7                  ; the eight: pointer, colour
-       lda #13
        sta SCREEN + $3f8,x
        lda colours,x
        sta SP0COL,x
        dex
        bpl -
        ldx #15                 ; X and Y, low eight bits
-       lda places,x
        sta SP0X,x
        dex
        bpl -
        lda #%10100010          ; the ninth bit of X
        sta MSIGX
        lda #$ff                ; all eight on
        sta SPENA
        jmp *

places
        !byte 24, 50            ; X = 24, Y = 50
        !byte 87, 249           ; X = 343, Y = 249
        !byte 100, 80           ; X = 100, Y = 80
        !byte 160, 110          ; X = 160, Y = 110
        !byte 255, 140          ; X = 255, Y = 140
        !byte 0, 170            ; X = 256, Y = 170
        !byte 200, 200          ; X = 200, Y = 200
        !byte 44, 215           ; X = 300, Y = 215
colours !byte 0, 2, 4, 6, 8, 9, 11, 14
shape                           ; a corner: the top row and the left column
        !byte $ff, $ff, $ff, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00
        !byte $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00
        !byte $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00, $80, $00, $00
