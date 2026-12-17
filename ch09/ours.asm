; ours.asm -- chapter 9: eight of our glyphs, drawn large from the set
; at $3000 after copyrom and put, a cell a bit, as glyph.asm draws the ROM's:
; the three that turn or move, the ball, and the four frames of the fire.
; The screen stays in set 1 of the ROM.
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
        lda #<t_title
        sta $fb
        lda #>t_title
        sta $fc
        ldx #0
        ldy #0
        jsr print
        lda #<t_n0
        sta $fb
        lda #>t_n0
        sta $fc
        ldx #3
        ldy #1
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow0   lda $08
        clc
        adc #4
        tax
        ldy #1
        jsr at
        ldx $08
        lda $3218,x             ; code $43 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow0
        lda #<t_n1
        sta $fb
        lda #>t_n1
        sta $fc
        ldx #3
        ldy #11
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow1   lda $08
        clc
        adc #4
        tax
        ldy #11
        jsr at
        ldx $08
        lda $3230,x             ; code $46 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow1
        lda #<t_n2
        sta $fb
        lda #>t_n2
        sta $fc
        ldx #3
        ldy #21
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow2   lda $08
        clc
        adc #4
        tax
        ldy #21
        jsr at
        ldx $08
        lda $3228,x             ; code $45 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow2
        lda #<t_n3
        sta $fb
        lda #>t_n3
        sta $fc
        ldx #3
        ldy #31
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow3   lda $08
        clc
        adc #4
        tax
        ldy #31
        jsr at
        ldx $08
        lda $32b8,x             ; code $57 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow3
        lda #<t_n4
        sta $fb
        lda #>t_n4
        sta $fc
        ldx #14
        ldy #1
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow4   lda $08
        clc
        adc #15
        tax
        ldy #1
        jsr at
        ldx $08
        lda $3298,x             ; code $53 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow4
        lda #<t_n5
        sta $fb
        lda #>t_n5
        sta $fc
        ldx #14
        ldy #11
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow5   lda $08
        clc
        adc #15
        tax
        ldy #11
        jsr at
        ldx $08
        lda $32a0,x             ; code $54 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow5
        lda #<t_n6
        sta $fb
        lda #>t_n6
        sta $fc
        ldx #14
        ldy #21
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow6   lda $08
        clc
        adc #15
        tax
        ldy #21
        jsr at
        ldx $08
        lda $32a8,x             ; code $55 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow6
        lda #<t_n7
        sta $fb
        lda #>t_n7
        sta $fc
        ldx #14
        ldy #31
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
orow7   lda $08
        clc
        adc #15
        tax
        ldy #31
        jsr at
        ldx $08
        lda $32b0,x             ; code $56 of our set
        ldy #0
        jsr bits
        inc $08
        lda $08
        cmp #8
        bne orow7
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

; ---- bits: the byte in A as eight cells from ($fd/$fe) + Y, bit 7 first: a
; ---- block for a 1, a dot for a 0
bits    ldx #8
-       asl                     ; the next bit, into the carry
        pha
        lda #$2e                ; a dot...
        bcc +
        lda #$a0                ; ...or a block: the reversed space
+       sta ($fd),y
        pla
        iny
        dex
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

t_title !scr "our glyphs, from the set at $3000"
        !byte 0
t_n0    !scr "$43 surf"
        !byte 0
t_n1    !scr "$46 belt"
        !byte 0
t_n2    !scr "$45 fall"
        !byte 0
t_n3    !scr "$57 ball"
        !byte 0
t_n4    !scr "fire 0"
        !byte 0
t_n5    !scr "fire 1"
        !byte 0
t_n6    !scr "fire 2"
        !byte 0
t_n7    !scr "fire 3"
        !byte 0
digits  !binary "digits.bin"    ; 10 glyphs, made by tools/glyphs.py
tiles   !binary "tiles.bin"     ; 24 glyphs
