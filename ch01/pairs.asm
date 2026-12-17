; pairs.asm -- chapter 1: in multicolour, two bits make one pixel, twice as
; wide, of one of four colours: %00 the background ($D021), %01 and %10 the
; two halves of the cell's screen byte, %11 its nybble of Color RAM. Six
; cells, two rows tall, each filled with one byte.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #1                  ; 1 white: the border and the pair %00
        sta BORDER
        sta BACKGROUND
        lda #$3b                ; bitmap mode, screen on, 25 rows (chapter 11)
        sta CTRL1
        lda #$18                ; 40 columns, multicolour
        sta CTRL2
        lda #$18                ; colours at $0400, bitmap at $2000 (chapter 6)
        sta MEMPTR

        lda #$20                ; clear the bitmap, $2000-$3fff: 32 pages
        sta $fc
        ldy #0
        sty $fb
        tya
        ldx #32
-       sta ($fb),y
        iny
        bne -
        inc $fc
        dex
        bne -
        lda #$0b                ; every cell's colour byte
        ldx #0
-       sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        inx
        bne -
        lda #15                 ; Color RAM: the colour of the pair %11
        ldx #0
-       sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -

        lda #%00011011
        ldx #2
        jsr show
        lda #%11100100
        ldx #4
        jsr show
        lda #%01010101
        ldx #6
        jsr show
        lda #%10101010
        ldx #8
        jsr show
        lda #%11111111
        ldx #10
        jsr show
        lda #%00000000
        ldx #12
        jsr show
done    jmp done

; show: the byte in A, in the 16 lines of the cells at rows 2-3, column X
show    stx col
        pha
        lda #2
        sta row
        jsr locate
        pla
        pha
        ldy #7
-       sta ($fd),y
        dey
        bpl -
        inc row
        jsr locate
        pla
        ldy #7
-       sta ($fd),y
        dey
        bpl -
        rts

; ---------------------------------------------------------------------------
; locate: ($fb) = the colour byte of cell (row, col), ($fd) = its 8 bytes
locate  ldy row
        clc
        lda scr_lo,y
        adc col
        sta $fb
        lda scr_hi,y
        adc #0
        sta $fc
        lda col                 ; col * 8 is up to 312: two bytes
        lsr
        lsr
        lsr
        lsr
        lsr
        sta $fe
        lda col
        asl
        asl
        asl
        clc
        adc bmp_lo,y
        sta $fd
        lda bmp_hi,y
        adc $fe
        sta $fe
        rts

; step: one cell to the right
step    inc $fb
        bne +
        inc $fc
+       clc
        lda $fd
        adc #8
        sta $fd
        bcc +
        inc $fe
+       rts

fetch   ldy #0
        lda ($f9),y
        inc $f9
        bne +
        inc $fa
+       rts

row     !byte 0
col     !byte 0
width   !byte 0
colour  !byte 0

scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }
bmp_lo  !for r, 0, 24 { !byte <($2000 + r * 320) }
bmp_hi  !for r, 0, 24 { !byte >($2000 + r * 320) }
