; den.asm -- chapter 2: moving the text down by four lines:
; YSCROLL, bits 0-2 of $D011, from 3 to 7. Read, masked and written
; back, the other five bits keep their values.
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

        jsr tprint
        lda CTRL1               ; the register as it is
        and #%11111000          ; YSCROLL off, the other bits kept
        ora #%00000111          ; YSCROLL 7
        sta CTRL1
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
        !byte 0, 1, 6                ; ROW 00
        !byte $12, $0f, $17, $20, $30, $30
        !byte 1, 1, 6                ; ROW 01
        !byte $12, $0f, $17, $20, $30, $31
        !byte 2, 1, 6                ; ROW 02
        !byte $12, $0f, $17, $20, $30, $32
        !byte 3, 1, 6                ; ROW 03
        !byte $12, $0f, $17, $20, $30, $33
        !byte 4, 1, 6                ; ROW 04
        !byte $12, $0f, $17, $20, $30, $34
        !byte 5, 1, 6                ; ROW 05
        !byte $12, $0f, $17, $20, $30, $35
        !byte 6, 1, 6                ; ROW 06
        !byte $12, $0f, $17, $20, $30, $36
        !byte 7, 1, 6                ; ROW 07
        !byte $12, $0f, $17, $20, $30, $37
        !byte 8, 1, 6                ; ROW 08
        !byte $12, $0f, $17, $20, $30, $38
        !byte 9, 1, 6                ; ROW 09
        !byte $12, $0f, $17, $20, $30, $39
        !byte 10, 1, 6                ; ROW 10
        !byte $12, $0f, $17, $20, $31, $30
        !byte 11, 1, 6                ; ROW 11
        !byte $12, $0f, $17, $20, $31, $31
        !byte 12, 1, 6                ; ROW 12
        !byte $12, $0f, $17, $20, $31, $32
        !byte 13, 1, 6                ; ROW 13
        !byte $12, $0f, $17, $20, $31, $33
        !byte 14, 1, 6                ; ROW 14
        !byte $12, $0f, $17, $20, $31, $34
        !byte 15, 1, 6                ; ROW 15
        !byte $12, $0f, $17, $20, $31, $35
        !byte 16, 1, 6                ; ROW 16
        !byte $12, $0f, $17, $20, $31, $36
        !byte 17, 1, 6                ; ROW 17
        !byte $12, $0f, $17, $20, $31, $37
        !byte 18, 1, 6                ; ROW 18
        !byte $12, $0f, $17, $20, $31, $38
        !byte 19, 1, 6                ; ROW 19
        !byte $12, $0f, $17, $20, $31, $39
        !byte 20, 1, 6                ; ROW 20
        !byte $12, $0f, $17, $20, $32, $30
        !byte 21, 1, 6                ; ROW 21
        !byte $12, $0f, $17, $20, $32, $31
        !byte 22, 1, 6                ; ROW 22
        !byte $12, $0f, $17, $20, $32, $32
        !byte 23, 1, 6                ; ROW 23
        !byte $12, $0f, $17, $20, $32, $33
        !byte 24, 1, 6                ; ROW 24
        !byte $12, $0f, $17, $20, $32, $34
        !byte 11, 12, 12                ; YSCROLL = 7:
        !byte $19, $13, $03, $12, $0f, $0c, $0c, $20, $3d, $20, $37, $3a
        !byte 12, 12, 28                ; THE TEXT IS FOUR LINES LOWER
        !byte $14, $08, $05, $20, $14, $05, $18, $14, $20, $09, $13, $20
        !byte $06, $0f, $15, $12, $20, $0c, $09, $0e, $05, $13, $20, $0c
        !byte $0f, $17, $05, $12
        !byte $ff
