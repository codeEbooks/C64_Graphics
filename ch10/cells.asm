; cells.asm -- chapter 10: multicolour mode, and what bit 3 of Color RAM
; does. One glyph, four stripes, the pairs 00, 01, 10 and 11 in every row,
; in sixteen blocks, one for each value of Color RAM: 0-7 are hires cells,
; 8-15 multicolour. Below them, the ROM's letters in colours 7, 15, 1, 9.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        jsr page
        lda #<$3000             ; the ROM's set 1, to our set
        sta $fd
        lda #>$3000
        sta $fe
        jsr copyrom
        lda #<stripes           ; the glyph of stripes, code $40
        sta $fb
        lda #>stripes
        sta $fc
        lda #<$3200             ; code $40 of the set
        sta $fd
        lda #>$3200
        sta $fe
        lda #8                  ; 8 bytes
        sta $02
        jsr put
        lda #$1c                ; the set at $3000
        sta MEMPTR
        ldx #0                  ; 1 in all of Color RAM
        lda #1
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #0                  ; the background: pairs 00
        sta BACKGROUND
        lda #9                  ; pairs 01
        sta BG1
        lda #12                 ; pairs 10
        sta BG2
        lda CTRL2
        ora #%00010000          ; MCM: multicolour
        sta CTRL2
        lda #0                  ; the sixteen blocks
        sta $0f
nextb   ldx $0f
        lda bcolour,x
        sta $05                 ; Color RAM: the block's number
        lda #$40
        sta $04
        lda #4
        sta $02
        lda #3
        sta $03
        ldy bcolumn,x
        lda brow,x
        tax
        jsr fill
        ldx $0f                 ; its number, under it
        lda blabel,x
        pha
        ldy bcolumn,x
        iny
        lda brow,x
        clc
        adc #3
        tax
        jsr at
        pla
        ldy #0
        sta ($fd),y
        inc $0f
        lda $0f
        cmp #16
        bne nextb
        lda #<t_title0
        sta $fb
        lda #>t_title0
        sta $fc
        ldx #0
        ldy #0
        jsr print
        lda #<t_title1
        sta $fb
        lda #>t_title1
        sta $fc
        ldx #7
        ldy #0
        jsr print
        lda #<t_title2
        sta $fb
        lda #>t_title2
        sta $fc
        ldx #13
        ldy #0
        jsr print
        lda #<t_line0
        sta $fb
        lda #>t_line0
        sta $fc
        ldx #15
        ldy #0
        jsr print
        ldy #39                 ; row 15: colour 7
        lda #7
-       sta COLRAM+600,y
        dey
        bpl -
        lda #<t_line1
        sta $fb
        lda #>t_line1
        sta $fc
        ldx #17
        ldy #0
        jsr print
        ldy #39                 ; row 17: colour 15
        lda #15
-       sta COLRAM+680,y
        dey
        bpl -
        lda #<t_line2
        sta $fb
        lda #>t_line2
        sta $fc
        ldx #19
        ldy #0
        jsr print
        ldy #39                 ; row 19: colour 1
        lda #1
-       sta COLRAM+760,y
        dey
        bpl -
        lda #<t_line3
        sta $fb
        lda #>t_line3
        sta $fc
        ldx #21
        ldy #0
        jsr print
        ldy #39                 ; row 21: colour 9
        lda #9
-       sta COLRAM+840,y
        dey
        bpl -
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...and the VIC-II's registers
-       jmp -                   ; the picture stays on the screen

; ---- copyrom: the ROM's set 1, 2 KB from $D000, to the RAM at ($fd/$fe).
; ---- No interrupt may come while the ROM is in: the I/O chips are out
copyrom php                     ; the interrupt flag, as it is...
        sei                     ; ...then off
        lda $01
        pha
        and #%11111011          ; CHAREN to 0: the character ROM at $D000
        sta $01
        lda #<$d000
        sta $fb
        lda #>$d000
        sta $fc
        ldx #8                  ; 8 pages: 256 glyphs of 8 bytes
        ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        bne -
        inc $fc                 ; the next page, in both
        inc $fe
        dex
        bne -
        pla                     ; $01 as it was: the I/O back
        sta $01
        plp                     ; and the interrupt flag
        rts

; ---- put: $02 bytes (1-256; 0 is 256) from ($fb/$fc) to ($fd/$fe): our glyphs
; ---- over the copy
put     ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        cpy $02
        bne -
        rts

; ---- fill: a box of $02 columns by $03 rows from row X, column Y: the
; ---- code in $04 in every cell, the colour in $05 in every place
fill    sty $06                 ; the column
frow    lda rowlo,x             ; the row's first cell, plus the column...
        clc
        adc $06
        sta $fd
        sta $fb                 ; ...and the same in Color RAM
        lda rowhi,x
        adc #0
        sta $fe
        clc
        adc #>(COLRAM - SCREEN) ; Color RAM is $d400 further on
        sta $fc
        ldy $02                 ; the columns, from the right
        dey
-       lda $04
        sta ($fd),y
        lda $05
        sta ($fb),y
        dey
        bpl -
        inx                     ; the next row
        dec $03
        bne frow
        rts

; ---- page: black on white, a grey border, a space in every cell
page    lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$15                ; the screen at $0400, set 1 of the ROM
        sta MEMPTR
        lda #1                  ; 1 white paper
        sta BACKGROUND
        lda #12                 ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20                ; a space in every cell...
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and 0 black ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        rts

; ---- the rows: the address of each row's first cell, in the screen and in
; ---- Color RAM. The low bytes are the same: $0400 and $D800 both end in $00
rowlo   !for r, 0, 24 { !byte <(SCREEN + 40 * r) }
rowhi   !for r, 0, 24 { !byte >(SCREEN + 40 * r) }
colhi   !for r, 0, 24 { !byte >(COLRAM + 40 * r) }

; ---- at: the cell at row X, column Y -> ($fd/$fe)
at      tya
        clc
        adc rowlo,x             ; the row's first cell, plus the column
        sta $fd
        lda rowhi,x
        adc #0                  ; the carry, into the high byte
        sta $fe
        rts

; ---- print: screen codes from ($fb/$fc), up to a 0, at row X, column Y
print   jsr at
        ldy #0
-       lda ($fb),y
        beq +                   ; the 0 at the end
        sta ($fd),y
        iny
        bne -
+       rts

; ---- dec16: the number in $02/$03 as five digits, from the cell ($fd/$fe);
; ---- zeros in front become spaces
dec16   ldy #0                  ; the cell
        ldx #0                  ; the power of ten: 10000, 1000, 100, 10
        stx $04                 ; 0 until a digit other than 0 is printed
power   lda #$30                ; the digit, as a screen code: "0"
        sta $05
-       lda $02                 ; does the power fit?
        cmp plo,x
        lda $03
        sbc phi,x
        bcc +                   ; no: the digit is done
        sta $03                 ; yes: subtract it...
        lda $02
        sbc plo,x
        sta $02
        inc $05                 ; ...and count it
        bne -
+       lda $05
        ora $04                 ; "0" with nothing in front of it...
        cmp #$30
        bne +
        lda #$20                ; ...becomes a space
        sta ($fd),y
        bne next
+       lda $05
        sta ($fd),y
        sta $04
next    iny
        inx
        cpx #4
        bne power
        lda $02                 ; the units, always
        ora #$30
        sta ($fd),y
        rts
plo     !byte <10000, <1000, <100, <10
phi     !byte >10000, >1000, >100, >10

; ---- hex8: A as two hexadecimal digits, at ($fd/$fe) + Y; Y moves on two
hex8    pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        iny
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        sta ($fd),y
        iny
        rts
hexdig  !scr "0123456789abcdef"

; each block's row, column, Color RAM value and label, a hex digit
brow    !byte 2, 2, 2, 2, 2, 2, 2, 2, 9, 9, 9, 9, 9, 9, 9, 9
bcolumn !byte 0, 5, $0a, $0f, $14, $19, $1e, $23, 0, 5, $0a, $0f, $14, $19, $1e, $23
bcolour !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, $0a, $0b, $0c, $0d, $0e, $0f
blabel  !byte $30, $31, $32, $33, $34, $35, $36, $37, $38, $39, 1, 2, 3, 4, 5, 6
stripes !fill 8, %00011011      ; pairs 00 01 10 11 in every row
t_title0 !scr "colour ram 0-7: hires cells"
        !byte 0
t_title1 !scr "colour ram 8-15: multicolour cells"
        !byte 0
t_title2 !scr "the same text in four colours:"
        !byte 0
t_line0 !scr "colour 7: a hires cell, 7 yellow"
        !byte 0
t_line1 !scr "colour 15: multicolour, its own 7"
        !byte 0
t_line2 !scr "colour 1: a hires cell, 1 white"
        !byte 0
t_line3 !scr "colour 9: multicolour, its own 1"
        !byte 0
