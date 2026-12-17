; grid.asm -- appendix D: the sixteen colours two by two, on alternate dots,
; in a hires bitmap; down the diagonal each colour alone
!cpu 6510
!source "vic.inc"
!source "stub.inc"
ROW0    = 6                     ; the grid's first row...
COL0    = 5                     ; ...and its first column
scr     = $fb                   ; the colour byte of a cell, two bytes
bmp     = $fd                   ; its eight bytes of bitmap, two bytes
rom     = $f7                   ; a glyph in the character ROM, two bytes

start   sei                     ; no cursor writing into the colours
        lda #$7f
        sta CIA1ICR
        lda #0                  ; black border, no sprites
        sta BORDER
        sta SPENA
        tay                     ; the bitmap, $2000-$3fff: all 0
        sta bmp
        ldx #$20
        stx bmp+1
-       sta (bmp),y
        iny
        bne -
        inc bmp+1
        dex
        bne -
-       sta SCREEN,y            ; every cell black on black
        sta SCREEN+$100,y
        sta SCREEN+$200,y
        sta SCREEN+$300,y
        iny
        bne -
        lda #$3b                ; bitmap mode, screen on, 25 rows
        sta CTRL1
        lda #$08                ; 40 columns, hires
        sta CTRL2
        lda #$18                ; colours at $0400, bitmap at $2000
        sta MEMPTR
        ldx #0                  ; X: a colour, 0-15
label   lda #ROW0-3             ; its number over its column,
        sta row                 ; the tens above the units...
        txa
        asl                     ; COL0 + 2X (the carry is clear)
        adc #COL0
        sta col
        jsr locate
        lda tens,x
        jsr glyph
        inc row
        jsr locate
        lda ones,x
        jsr glyph
        txa                     ; ...and left of its row
        clc
        adc #ROW0
        sta row
        lda #COL0-3
        sta col
        jsr locate
        lda tens,x
        jsr glyph
        lda ones,x
        jsr glyph
        inx
        cpx #16
        bne label
        lda #ROW0               ; the grid, row by row
        sta row
        ldx #0                  ; X: the row a, the background
grow    stx back
        lda #COL0
        sta col
        jsr locate
        lda #0                  ; the column b, times 16: the foreground
        sta fore
gcell   lda fore                ; the colour byte: b in the high nybble,
        ora back                ; a in the low
        sta pair
        jsr paint               ; two cells of the same pair
        jsr paint
        lda fore                ; the next column
        clc
        adc #$10
        sta fore
        bcc gcell               ; after $F0 the carry: 16 done
        inc row
        inx
        cpx #16
        bne grow
done    nop
idle    jmp idle

; paint: the cell at scr/bmp gets the colour byte `pair` and alternate
; dots, then scr and bmp move one cell right
paint   ldy #0
        lda pair
        sta (scr),y
        ldy #7
-       lda #$55                ; lines 7, 5, 3, 1: the second pixel first
        sta (bmp),y
        dey
        lda #$aa                ; lines 6, 4, 2, 0: the first pixel first
        sta (bmp),y
        dey
        bpl -
step    inc scr
        bne +
        inc scr+1
+       clc
        lda bmp
        adc #8
        sta bmp
        bcc +
        inc bmp+1
+       rts

; glyph: the screen code in A, copied from the character ROM into the
; cell at scr/bmp, white on black; then one cell right
glyph   pha                     ; its 8 bytes are at $d000 + 8 times A
        lsr
        lsr
        lsr
        lsr
        lsr
        clc
        adc #$d0
        sta rom+1
        pla
        asl
        asl
        asl
        sta rom
        lda #$33                ; the character ROM in, at $d000
        sta $01
        ldy #7
-       lda (rom),y
        sta (bmp),y
        dey
        bpl -
        lda #$37                ; the I/O back
        sta $01
        iny
        lda #$10                ; white on black
        sta (scr),y
        jmp step

; locate: scr and bmp of the cell in row `row`, column `col`
locate  ldy row
        clc
        lda scr_lo,y
        adc col
        sta scr
        lda scr_hi,y
        adc #0
        sta scr+1
        lda col                 ; col times 8 is up to 312: two bytes
        lsr
        lsr
        lsr
        lsr
        lsr
        sta bmp+1
        lda col
        asl
        asl
        asl
        clc
        adc bmp_lo,y
        sta bmp
        lda bmp_hi,y
        adc bmp+1
        sta bmp+1
        rts

row     !byte 0
col     !byte 0
back    !byte 0
fore    !byte 0
pair    !byte 0
tens    !byte $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $31, $31, $31, $31, $31, $31
ones    !byte $30, $31, $32, $33, $34, $35, $36, $37
        !byte $38, $39, $30, $31, $32, $33, $34, $35
scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }
bmp_lo  !for r, 0, 24 { !byte <($2000 + r * 320) }
bmp_hi  !for r, 0, 24 { !byte >($2000 + r * 320) }
last                            ; the program's last byte is the one before
!if last > $2000 { !error "the program runs into the bitmap" }
