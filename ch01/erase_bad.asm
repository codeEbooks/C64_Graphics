; erase_bad.asm -- chapter 1: Where it breaks: the bar erased with ORA, which turns pixels on.
; The bar is one pixel wide and eight tall. It starts at the left of
; column 16, row 12, and steps 4 pixels to the right 15 times:
; erase it where it is, draw it where it goes.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

BASE = $2000 + 12 * 320 + 16 * 8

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
        ldx #0                  ; X: the bar's x, from the left of the cell
        jsr plot
next    jsr erase               ; erase it here,
        txa
        clc
        adc #4
        tax
        jsr plot                ; and draw it 4 pixels on
        cpx #60
        bne next
done    jmp done

; where: Y = the first of the eight bytes that hold pixel X, and the masks
where   txa
        and #7
        tay
        lda set,y
        sta pmask               ; the pixel's bit
        lda clear,y
        sta cmask               ; every bit but the pixel's
        txa
        and #$38                ; (X / 8) * 8
        tay
        rts

plot    jsr where
        lda #8
        sta count
-       lda BASE,y
        ora pmask               ; turn the pixel on
        sta BASE,y
        iny
        dec count
        bne -
        rts

erase   jsr where
        lda #8
        sta count
-       lda BASE,y
        ora cmask               ; meant to turn the pixel off
        sta BASE,y
        iny
        dec count
        bne -
        rts

set     !byte $80, $40, $20, $10, $08, $04, $02, $01
clear   !byte $7f, $bf, $df, $ef, $f7, $fb, $fd, $fe
pmask   !byte 0
cmask   !byte 0
count   !byte 0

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
        !byte 10, 16, $01, 10                ; ERASE: ORA
        !byte $05, $12, $01, $13, $05, $3a, $20, $0f, $12, $01
        !byte $ff
