; cells.asm -- chapter 1: colour belongs to the cell. The same disc twice,
; in hires: on the left every cell has 0 black ink, on the right each cell
; has its own ink, so the disc is cut into squares of 8 x 8 pixels.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #1                  ; 1 white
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
        lda #$01                ; every cell's colour byte
        ldx #0
-       sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        inx
        bne -

        jsr print
        ldx #63
-       lda disc + 0,x
        sta $2000 + 6 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 0,x
        sta $2000 + 6 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 64,x
        sta $2000 + 7 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 64,x
        sta $2000 + 7 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 128,x
        sta $2000 + 8 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 128,x
        sta $2000 + 8 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 192,x
        sta $2000 + 9 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 192,x
        sta $2000 + 9 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 256,x
        sta $2000 + 10 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 256,x
        sta $2000 + 10 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 320,x
        sta $2000 + 11 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 320,x
        sta $2000 + 11 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 384,x
        sta $2000 + 12 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 384,x
        sta $2000 + 12 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 448,x
        sta $2000 + 13 * 320 + 6 * 8,x
        dex
        bpl -
        ldx #63
-       lda disc + 448,x
        sta $2000 + 13 * 320 + 26 * 8,x
        dex
        bpl -
        ldx #7
-       lda inks + 0,x
        sta SCREEN + 6 * 40 + 26,x
        dex
        bpl -
        ldx #7
-       lda inks + 8,x
        sta SCREEN + 7 * 40 + 26,x
        dex
        bpl -
        ldx #7
-       lda inks + 16,x
        sta SCREEN + 8 * 40 + 26,x
        dex
        bpl -
        ldx #7
-       lda inks + 24,x
        sta SCREEN + 9 * 40 + 26,x
        dex
        bpl -
        ldx #7
-       lda inks + 32,x
        sta SCREEN + 10 * 40 + 26,x
        dex
        bpl -
        ldx #7
-       lda inks + 40,x
        sta SCREEN + 11 * 40 + 26,x
        dex
        bpl -
        ldx #7
-       lda inks + 48,x
        sta SCREEN + 12 * 40 + 26,x
        dex
        bpl -
        ldx #7
-       lda inks + 56,x
        sta SCREEN + 13 * 40 + 26,x
        dex
        bpl -
done    jmp done

; ---------------------------------------------------------------------------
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
colour  !byte 0

scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }
bmp_lo  !for r, 0, 24 { !byte <($2000 + r * 320) }
bmp_hi  !for r, 0, 24 { !byte >($2000 + r * 320) }

text_table
        !byte 15, 6, $01, 7                ; ONE INK
        !byte $0f, $0e, $05, $20, $09, $0e, $0b
        !byte 15, 24, $01, 13                ; AN INK A CELL
        !byte $01, $0e, $20, $09, $0e, $0b, $20, $01, $20, $03, $05, $0c
        !byte $0c
        !byte $ff

disc                            ; 64 x 64 pixels, in the bitmap's order
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $01, $03
        !byte $00, $00, $00, $07, $1f, $7f, $ff, $ff, $00, $00, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $00, $00, $ff, $ff, $ff, $ff, $ff, $ff, $00, $00, $00, $e0, $f8, $fe, $ff, $ff
        !byte $00, $00, $00, $00, $00, $00, $80, $c0, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $01, $03, $07, $1f, $3f, $7f, $7f, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $e0, $f8, $fc, $fe, $fe, $ff, $ff, $ff, $00, $00, $00, $00, $00, $00, $80, $c0
        !byte $03, $07, $07, $0f, $0f, $1f, $1f, $1f, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $c0, $e0, $e0, $f0, $f0, $f8, $f8, $f8
        !byte $3f, $3f, $3f, $3f, $3f, $3f, $3f, $3f, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $fc, $fc, $fc, $fc, $fc, $fc, $fc, $fc
        !byte $3f, $3f, $3f, $3f, $3f, $3f, $3f, $3f, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $fc, $fc, $fc, $fc, $fc, $fc, $fc, $fc
        !byte $1f, $1f, $1f, $0f, $0f, $07, $07, $03, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $f8, $f8, $f8, $f0, $f0, $e0, $e0, $c0
        !byte $03, $01, $00, $00, $00, $00, $00, $00, $ff, $ff, $ff, $7f, $7f, $3f, $1f, $07
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff
        !byte $ff, $ff, $ff, $fe, $fe, $fc, $f8, $e0, $c0, $80, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $03, $01, $00, $00, $00, $00, $00, $00
        !byte $ff, $ff, $7f, $1f, $07, $00, $00, $00, $ff, $ff, $ff, $ff, $ff, $ff, $00, $00
        !byte $ff, $ff, $ff, $ff, $ff, $ff, $00, $00, $ff, $ff, $fe, $f8, $e0, $00, $00, $00
        !byte $c0, $80, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
inks                            ; the colour byte of each cell: ink << 4 | paper
        !byte $01, $61, $41, $51, $01, $61, $41, $51
        !byte $61, $41, $51, $01, $61, $41, $51, $01
        !byte $41, $51, $01, $61, $41, $51, $01, $61
        !byte $51, $01, $61, $41, $51, $01, $61, $41
        !byte $01, $61, $41, $51, $01, $61, $41, $51
        !byte $61, $41, $51, $01, $61, $41, $51, $01
        !byte $41, $51, $01, $61, $41, $51, $01, $61
        !byte $51, $01, $61, $41, $51, $01, $61, $41
