; partial.asm -- chapter 9: the ROM's set 1 copied to $3000, then our
; glyphs over part of it: the digits ($30-$39) and the tiles ($40-$57),
; from digits.bin and tiles.bin, which tools/glyphs.py made from
; digits.txt and tiles.txt. The monitor stops at `ours` and `ours_end`.
; Then the 256 codes, as in copy.asm.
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
ours    nop
        lda #<digits            ; our digits over the ROM's
        sta $fb
        lda #>digits
        sta $fc
        lda #<$3180             ; code $30 of the set
        sta $fd
        lda #>$3180
        sta $fe
        lda #80                 ; 80 bytes
        sta $02
        jsr put
        lda #<tiles             ; our tiles over the PETSCII graphics
        sta $fb
        lda #>tiles
        sta $fc
        lda #<$3200             ; code $40 of the set
        sta $fd
        lda #>$3200
        sta $fe
        lda #192                ; 192 bytes
        sta $02
        jsr put
ours_end nop
        lda #$1c                ; the set at $3000
        sta MEMPTR
        lda #<title
        sta $fb
        lda #>title
        sta $fc
        ldx #0
        ldy #0
        jsr print
        ldx #2                  ; the header: 0 to f over the columns
        ldy #5
        jsr at
        ldx #0
        ldy #0
-       lda hexdig,x
        sta ($fd),y
        iny
        iny
        inx
        cpx #16
        bne -
        lda #0                  ; the rows: the high four bits of the code
        sta $06
grow    lda $06
        clc
        adc #3
        tax
        ldy #1
        jsr at
        lda $06
        asl
        asl
        asl
        asl
        sta $07                 ; the first code of the row
        ldy #0
        jsr hex8                ; its label, in hexadecimal
        ldy #4
-       lda $07
        sta ($fd),y
        inc $07
        iny
        iny
        cpy #36
        bne -
        inc $06
        lda $06
        cmp #16
        bne grow
        lda #<line1
        sta $fb
        lda #>line1
        sta $fc
        ldx #20
        ldy #0
        jsr print
        lda #<line2
        sta $fb
        lda #>line2
        sta $fc
        ldx #21
        ldy #0
        jsr print
        lda #<status
        sta $fb
        lda #>status
        sta $fc
        ldx #23
        ldy #0
        jsr print
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...and saves Color RAM here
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

title   !scr "our glyphs over the rom's"
        !byte 0
line1   !scr "0123456789 are ours,"
        !byte 0
line2   !scr "and so are the tiles."
        !byte 0
status  !scr "score 004250   lives 3   room 01"
        !byte 0
digits  !binary "digits.bin"    ; 10 glyphs, made by tools/glyphs.py
tiles   !binary "tiles.bin"     ; 24 glyphs
