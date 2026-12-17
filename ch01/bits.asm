; bits.asm -- chapter 1: a byte is eight pixels. Hires bitmap, black ink on
; white paper. Each row prints an instruction and, in column 18, fills the
; eight lines of one cell with the byte that instruction leaves in A.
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
        lda #%11110000         ; the byte
        ldx #2
        jsr show
        lda #%11110000
        ora #%00111100         ; the mask
        ldx #4
        jsr show
        lda #%11110000
        and #%00111100         ; the mask
        ldx #6
        jsr show
        lda #%11110000
        eor #%00111100         ; the mask
        ldx #8
        jsr show
done    jmp done

; show: the byte in A, in all eight lines of the cell at row X, column 18
show    stx row
        pha
        lda #18
        sta col
        jsr locate
        pla
        ldy #7
-       sta ($fd),y
        dey
        bpl -
        rts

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
        !byte 2, 2, $01, 14                ; LDA #%11110000
        !byte $0c, $04, $01, $20, $23, $25, $31, $31, $31, $31, $30, $30
        !byte $30, $30
        !byte 4, 2, $01, 14                ; ORA #%00111100
        !byte $0f, $12, $01, $20, $23, $25, $30, $30, $31, $31, $31, $31
        !byte $30, $30
        !byte 6, 2, $01, 14                ; AND #%00111100
        !byte $01, $0e, $04, $20, $23, $25, $30, $30, $31, $31, $31, $31
        !byte $30, $30
        !byte 8, 2, $01, 14                ; EOR #%00111100
        !byte $05, $0f, $12, $20, $23, $25, $30, $30, $31, $31, $31, $31
        !byte $30, $30
        !byte $ff
