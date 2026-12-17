; mix.asm -- chapter 7: the seven pairs of equal luminance, and one pair that is not.
; Each row: colour a alone, colour b alone, a and b on alternate lines, a and
; b on alternate dots; the numbers at the left. The last row is 6 blue and
; 14 light blue, the C64's own two colours, which are not a pair.
; The bitmap is chapter 11's subject: here it only gives every 8 x 8 cell two
; colours of its own, which character mode does not.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        lda #$3b                ; bitmap mode, screen on, 25 rows (chapter 11)
        sta CTRL1
        lda #$08                ; 40 columns, no multicolour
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
        ldx #0                  ; every cell black on black: colour byte $00
-       sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        inx
        bne -

        jsr panels
        jsr print
        jmp *

; ---------------------------------------------------------------------------
; panels: rectangles of cells. Each entry: row, column, width, height (in
; cells), the colour byte (foreground << 4 | background), and the bit patterns
; of the even and the odd lines of every cell. $ff ends the table.
panels  lda #<panel_table
        sta $f9
        lda #>panel_table
        sta $fa
pnext   jsr fetch
        cmp #$ff
        beq pdone
        sta row
        jsr fetch
        sta col
        jsr fetch
        sta width
        jsr fetch
        sta height
        jsr fetch
        sta colour
        jsr fetch
        sta even
        jsr fetch
        sta odd
prow    jsr locate
        ldx width
pcell   ldy #0
        lda colour
        sta ($fb),y             ; the cell's two colours
        ldy #7
-       lda odd                 ; lines 7, 5, 3, 1
        sta ($fd),y
        dey
        lda even                ; lines 6, 4, 2, 0
        sta ($fd),y
        dey
        bpl -
        jsr step
        dex
        bne pcell
        inc row
        dec height
        bne prow
        jmp pnext
pdone   rts

; print: text, copied from the character ROM into the bitmap. Each entry: row,
; column, colour byte, number of characters, then their screen codes.
print   lda #<text_table
        sta $f9
        lda #>text_table
        sta $fa
tnext   jsr fetch
        cmp #$ff
        beq tdone
        sta row
        jsr fetch
        sta col
        jsr fetch
        sta colour
        jsr fetch
        sta width
        jsr locate
tchar   jsr fetch               ; the screen code c: its 8 bytes are at
        pha                     ; $d000 + 8c in the character ROM
        lsr
        lsr
        lsr
        lsr
        lsr
        clc
        adc #$d0
        sta $f8
        pla
        asl
        asl
        asl
        sta $f7
        lda #$33                ; the character ROM in, at $d000 (chapter 6)
        sta $01
        ldy #7
-       lda ($f7),y
        sta ($fd),y
        dey
        bpl -
        lda #$37                ; the I/O back
        sta $01
        ldy #0
        lda colour
        sta ($fb),y
        jsr step
        dec width
        bne tchar
        jmp tnext
tdone   rts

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
height  !byte 0
colour  !byte 0
even    !byte 0
odd     !byte 0

scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }
bmp_lo  !for r, 0, 24 { !byte <($2000 + r * 320) }
bmp_hi  !for r, 0, 24 { !byte >($2000 + r * 320) }

panel_table
        !byte  1,  6, 7, 2, $60, $ff, $ff   ; 6 blue
        !byte  1, 14, 7, 2, $90, $ff, $ff   ; 9 brown
        !byte  1, 22, 8, 2, $69, $ff, $00   ; alternate lines
        !byte  1, 31, 8, 2, $69, $aa, $55   ; alternate dots
        !byte  4,  6, 7, 2, $20, $ff, $ff   ; 2 red
        !byte  4, 14, 7, 2, $b0, $ff, $ff   ; 11 dark grey
        !byte  4, 22, 8, 2, $2b, $ff, $00   ; alternate lines
        !byte  4, 31, 8, 2, $2b, $aa, $55   ; alternate dots
        !byte  7,  6, 7, 2, $40, $ff, $ff   ; 4 purple
        !byte  7, 14, 7, 2, $80, $ff, $ff   ; 8 orange
        !byte  7, 22, 8, 2, $48, $ff, $00   ; alternate lines
        !byte  7, 31, 8, 2, $48, $aa, $55   ; alternate dots
        !byte 10,  6, 7, 2, $c0, $ff, $ff   ; 12 grey
        !byte 10, 14, 7, 2, $e0, $ff, $ff   ; 14 light blue
        !byte 10, 22, 8, 2, $ce, $ff, $00   ; alternate lines
        !byte 10, 31, 8, 2, $ce, $aa, $55   ; alternate dots
        !byte 13,  6, 7, 2, $50, $ff, $ff   ; 5 green
        !byte 13, 14, 7, 2, $a0, $ff, $ff   ; 10 light red
        !byte 13, 22, 8, 2, $5a, $ff, $00   ; alternate lines
        !byte 13, 31, 8, 2, $5a, $aa, $55   ; alternate dots
        !byte 16,  6, 7, 2, $30, $ff, $ff   ; 3 cyan
        !byte 16, 14, 7, 2, $f0, $ff, $ff   ; 15 light grey
        !byte 16, 22, 8, 2, $3f, $ff, $00   ; alternate lines
        !byte 16, 31, 8, 2, $3f, $aa, $55   ; alternate dots
        !byte 19,  6, 7, 2, $70, $ff, $ff   ; 7 yellow
        !byte 19, 14, 7, 2, $d0, $ff, $ff   ; 13 light green
        !byte 19, 22, 8, 2, $7d, $ff, $00   ; alternate lines
        !byte 19, 31, 8, 2, $7d, $aa, $55   ; alternate dots
        !byte 22,  6, 7, 2, $60, $ff, $ff   ; 6 blue
        !byte 22, 14, 7, 2, $e0, $ff, $ff   ; 14 light blue
        !byte 22, 22, 8, 2, $6e, $ff, $00   ; alternate lines
        !byte 22, 31, 8, 2, $6e, $aa, $55   ; alternate dots
        !byte $ff

text_table
        !byte  1,  0, $10, 5   ; "6  9"
        !byte $20, $36, $20, $20, $39
        !byte  4,  0, $10, 5   ; "2 11"
        !byte $20, $32, $20, $31, $31
        !byte  7,  0, $10, 5   ; "4  8"
        !byte $20, $34, $20, $20, $38
        !byte 10,  0, $10, 5   ; "12 14"
        !byte $31, $32, $20, $31, $34
        !byte 13,  0, $10, 5   ; "5 10"
        !byte $20, $35, $20, $31, $30
        !byte 16,  0, $10, 5   ; "3 15"
        !byte $20, $33, $20, $31, $35
        !byte 19,  0, $10, 5   ; "7 13"
        !byte $20, $37, $20, $31, $33
        !byte 22,  0, $10, 5   ; "6 14"
        !byte $20, $36, $20, $31, $34
        !byte $ff
