; text.asm -- chapter 7: ten lines of text in ten pairs of colours.
; Each line: foreground on background, at the left in 1 white on 0 black,
; then the same words in those two colours. The last four lines are pairs
; of equal luminance.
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

        !byte $ff

text_table
        !byte  2,  0, $10, 8   ; "14 ON  6"
        !byte $31, $34, $20, $0f, $0e, $20, $20, $36
        !byte  2,  9, $e6, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte  4,  0, $10, 8   ; "1 ON  0"
        !byte $20, $31, $20, $0f, $0e, $20, $20, $30
        !byte  4,  9, $10, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte  6,  0, $10, 8   ; "0 ON  1"
        !byte $20, $30, $20, $0f, $0e, $20, $20, $31
        !byte  6,  9, $01, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte  8,  0, $10, 8   ; "7 ON  6"
        !byte $20, $37, $20, $0f, $0e, $20, $20, $36
        !byte  8,  9, $76, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte 10,  0, $10, 8   ; "12 ON 11"
        !byte $31, $32, $20, $0f, $0e, $20, $31, $31
        !byte 10,  9, $cb, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte 12,  0, $10, 8   ; "1 ON  7"
        !byte $20, $31, $20, $0f, $0e, $20, $20, $37
        !byte 12,  9, $17, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte 14,  0, $10, 8   ; "5 ON 10"
        !byte $20, $35, $20, $0f, $0e, $20, $31, $30
        !byte 14,  9, $5a, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte 16,  0, $10, 8   ; "2 ON 11"
        !byte $20, $32, $20, $0f, $0e, $20, $31, $31
        !byte 16,  9, $2b, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte 18,  0, $10, 8   ; "13 ON  7"
        !byte $31, $33, $20, $0f, $0e, $20, $20, $37
        !byte 18,  9, $d7, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte 20,  0, $10, 8   ; "3 ON 15"
        !byte $20, $33, $20, $0f, $0e, $20, $31, $35
        !byte 20,  9, $3f, 29   ; "SIXTEEN COLOURS, NINE GREYS"
        !byte $20, $13, $09, $18, $14, $05, $05, $0e, $20, $03, $0f, $0c
        !byte $0f, $15, $12, $13, $2c, $20, $0e, $09, $0e, $05, $20, $07
        !byte $12, $05, $19, $13, $20
        !byte $ff
