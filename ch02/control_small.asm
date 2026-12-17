; control_small.asm -- chapter 2: the edges of the screen. A frame of reverse
; spaces around the 40 x 25 cells, and CTRL1 = $13, CTRL2 = $c0:
; RSEL (bit 3 of $D011) off: 24 rows, CSEL (bit 3 of $D016) off: 38 columns,
; YSCROLL 3, XSCROLL 0.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #12                 ; 12 grey
        sta BORDER
        lda #1                  ; 1 white
        sta BACKGROUND
        ldx #0                  ; 1,000 cells: four strips of 256, the last
-       lda #$20                ; one overlapping the third
        sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        lda #0
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -

        ldx #39                 ; the frame: rows 0 and 24
-       lda #$a0                ; a reverse space
        sta SCREEN,x
        sta SCREEN + 24 * 40,x
        dex
        bpl -
        ldx #24                 ; columns 0 and 39
-       lda scr_lo,x
        sta $fb
        lda scr_hi,x
        sta $fc
        lda #$a0
        ldy #0
        sta ($fb),y
        ldy #39
        sta ($fb),y
        dex
        bpl -
        jsr tprint
        lda #$13                ; %00010011
        sta CTRL1
        lda #$c0                ; %11000000
        sta CTRL2
done    jmp done

; ---------------------------------------------------------------------------
; tprint: text into the screen. Each entry: row, column, number of
; characters, then their screen codes; $ff ends the table.
tprint  lda #<text_table
        sta $f9
        lda #>text_table
        sta $fa
tnext   jsr fetch
        cmp #$ff
        beq tdone
        tay
        clc
        lda scr_lo,y
        sta $fb
        lda scr_hi,y
        sta $fc
        jsr fetch               ; the column
        clc
        adc $fb
        sta $fb
        bcc +
        inc $fc
+       jsr fetch
        tax                     ; the count
        ldy #0
tchar   sty $f8
        jsr fetch
        ldy $f8
        sta ($fb),y
        iny
        dex
        bne tchar
        jmp tnext
tdone   rts

fetch   ldy #0
        lda ($f9),y
        inc $f9
        bne +
        inc $fa
+       rts

scr_lo  !for r, 0, 24 { !byte <(SCREEN + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN + r * 40) }

text_table
        !byte 10, 9, 24                ; CTRL1 = $13  CTRL2 = $C0
        !byte $03, $14, $12, $0c, $31, $20, $3d, $20, $24, $31, $33, $20
        !byte $20, $03, $14, $12, $0c, $32, $20, $3d, $20, $24, $03, $30
        !byte 12, 10, 19                ; 24 ROWS, 38 COLUMNS
        !byte $32, $34, $20, $12, $0f, $17, $13, $2c, $20, $33, $38, $20
        !byte $03, $0f, $0c, $15, $0d, $0e, $13
        !byte $ff
