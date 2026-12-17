; regs.asm -- chapter 2: the 64 registers of the VIC-II. Each one in turn:
; keep its value, write 0, read it back, put the value back. Then the 64
; values read, in hexadecimal, eight to a row from row 4. The VIC-II
; answers at 16 places in $D000-$D3FF: the program compares the 15 copies
; with the first, leaving out the registers that change by themselves
; ($D011, $D012, $D019, $D01E, $D01F), and prints how many agree.
; Row 0 is the key that tools/screen.py reads the photograph with.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
        ldx #0                  ; 1,000 cells: four strips of 256, the last
-       lda #$20                ; one overlapping the third
        sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        lda #1
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -

        ldx #16
-       lda key,x               ; row 0: the key
        sta SCREEN,x
        dex
        bpl -

        ldx #0                  ; the test, register by register
test    lda VIC,x
        sta keep                ; the value before
        lda #0
        sta VIC,x               ; write 0
        lda VIC,x               ; and read it back
        sta result,x
        lda keep
        sta VIC,x               ; the value before, back
        inx
        cpx #64
        bne test
        lda #0                  ; the colours again: the test put them back
        sta BORDER
        sta BACKGROUND

        lda #0                  ; the copies: $D040, $D080 ... $D3C0
        sta same
        lda #$40
        sta $fd
        lda #$d0
        sta $fe
copy    ldy #0
        ldx #0                  ; X counts the registers that differ
cmpr    lda volatile,y
        bne skip
        lda ($fd),y
        cmp VIC,y
        beq skip
        inx
skip    iny
        cpy #64
        bne cmpr
        txa
        bne +
        inc same                ; all 59 agree
+       clc
        lda $fd
        adc #64
        sta $fd
        bcc +
        inc $fe
+       lda $fe
        cmp #$d4
        bne copy

        jsr tprint
        lda #<(SCREEN + 4 * 40)  ; the dump
        sta $fb
        lda #>(SCREEN + 4 * 40)
        sta $fc
        ldx #0                  ; X: the register
drow    ldy #0
        lda #$d0                ; the address of the row
        jsr hex
        txa
        jsr hex
dcol    lda result,x
        iny
        jsr hex
        inx
        txa
        and #7
        bne dcol
        clc
        lda $fb
        adc #40
        sta $fb
        bcc +
        inc $fc
+       cpx #64
        bne drow
        lda #<(SCREEN + 13 * 40 + 19)
        sta $fb
        lda #>(SCREEN + 13 * 40 + 19)
        sta $fc
        ldy #0
        lda same
        jsr hex
done    jmp done

; hex: A as two hexadecimal digits at ($fb),y; Y moves on by two
hex     stx xsave
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda digits,x
        sta ($fb),y
        iny
        pla
        and #$0f
        tax
        lda digits,x
        sta ($fb),y
        iny
        ldx xsave
        rts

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
        !byte 2, 0, 27                ; READ BACK AFTER WRITING $00
        !byte $12, $05, $01, $04, $20, $02, $01, $03, $0b, $20, $01, $06
        !byte $14, $05, $12, $20, $17, $12, $09, $14, $09, $0e, $07, $20
        !byte $24, $30, $30
        !byte 3, 0, 28                ; REG  +0 +1 +2 +3 +4 +5 +6 +7
        !byte $12, $05, $07, $20, $20, $2b, $30, $20, $2b, $31, $20, $2b
        !byte $32, $20, $2b, $33, $20, $2b, $34, $20, $2b, $35, $20, $2b
        !byte $36, $20, $2b, $37
        !byte 13, 0, 18                ; COPIES THAT AGREE:
        !byte $03, $0f, $10, $09, $05, $13, $20, $14, $08, $01, $14, $20
        !byte $01, $07, $12, $05, $05, $3a
        !byte $ff

keep    !byte 0
same    !byte 0
xsave   !byte 0
digits
        !byte $30, $31, $32, $33, $34, $35, $36, $37, $38, $39, $01, $02, $03, $04, $05, $06
key
        !byte $30, $31, $32, $33, $34, $35, $36, $37, $38, $39, $01, $02
        !byte $03, $04, $05, $06, $20
volatile                        ; 1: left out of the test of the copies
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $01, $01, $00, $00, $00, $00, $00, $00, $01, $00, $00, $00, $00, $01, $01
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
result  !fill 64, 0
