; bank3.asm -- chapter 2: the VIC-II in bank 3, $c000-$ffff. The screen at
; $c400 (offset $0400), the font at $d000 (offset $1000). The program
; fills the RAM at $d000-$d7ff with a checkerboard, with the I/O switched out:
; where the VIC-II reads its font from RAM, every character is that
; checkerboard; where it reads the character ROM, the text is text.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
FONT   = $d000
SCREEN_N = $c400
start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
        lda #$34                ; RAM at $d000: the I/O and the ROMs out (chapter 6)
        sta $01
        ldx #0                  ; the checkerboard: $aa, $55, $aa ...
fill    txa
        and #1
        tay
        lda checker,y
        sta FONT,x
        sta FONT + $100,x
        sta FONT + $200,x
        sta FONT + $300,x
        sta FONT + $400,x
        sta FONT + $500,x
        sta FONT + $600,x
        sta FONT + $700,x
        inx
        bne fill
        lda #$37                ; the I/O back
        sta $01
        ldx #0                  ; 1,000 cells: four strips of 256, the last
-       lda #$20                ; one overlapping the third
        sta SCREEN_N,x
        sta SCREEN_N + $100,x
        sta SCREEN_N + $200,x
        sta SCREEN_N + $2e8,x
        lda #1
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -

        jsr tprint
        lda #$14                ; screen at offset $0400, font at offset $1000
        sta MEMPTR
        lda CIA2PRA             ; the bank: bits 0-1 of $dd00, inverted
        and #%11111100
        ora #%00000000          ; bank 3: 0
        sta CIA2PRA
done    jmp done

checker !byte $aa, $55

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

scr_lo  !for r, 0, 24 { !byte <(SCREEN_N + r * 40) }
scr_hi  !for r, 0, 24 { !byte >(SCREEN_N + r * 40) }

text_table
        !byte 10, 4, 30                ; THE VIC-II READS ITS FONT FROM
        !byte $14, $08, $05, $20, $16, $09, $03, $2d, $09, $09, $20, $12
        !byte $05, $01, $04, $13, $20, $09, $14, $13, $20, $06, $0f, $0e
        !byte $14, $20, $06, $12, $0f, $0d
        !byte 12, 4, 23                ; OFFSET $1000 OF BANK 3,
        !byte $0f, $06, $06, $13, $05, $14, $20, $24, $31, $30, $30, $30
        !byte $20, $0f, $06, $20, $02, $01, $0e, $0b, $20, $33, $2c
        !byte 14, 4, 30                ; AND THE PROGRAM HAS FILLED THE
        !byte $01, $0e, $04, $20, $14, $08, $05, $20, $10, $12, $0f, $07
        !byte $12, $01, $0d, $20, $08, $01, $13, $20, $06, $09, $0c, $0c
        !byte $05, $04, $20, $14, $08, $05
        !byte 16, 4, 30                ; RAM THERE WITH A CHECKERBOARD.
        !byte $12, $01, $0d, $20, $14, $08, $05, $12, $05, $20, $17, $09
        !byte $14, $08, $20, $01, $20, $03, $08, $05, $03, $0b, $05, $12
        !byte $02, $0f, $01, $12, $04, $2e
        !byte 0, 0, 19                ; BANK 3: $C000-$FFFF
        !byte $02, $01, $0e, $0b, $20, $33, $3a, $20, $24, $03, $30, $30
        !byte $30, $2d, $24, $06, $06, $06, $06
        !byte $ff
