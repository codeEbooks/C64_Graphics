; mover.asm -- chapter 9: three balls made of characters, one pixel a
; frame. a and b move right through a window of two cells: a's two glyphs
; are shifted in every frame, b's are copied from a table of the eight
; shifts, made once at the start. c moves down through a window of two
; cells, one above the other. From line 251, with the border black for a,
; white for b and light grey for c; the monitor stops at each.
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
        lda #$1c
        sta MEMPTR
        lda #<t_4
        sta $fb
        lda #>t_4
        sta $fc
        ldx #4
        ldy #1
        jsr print
        lda #<t_10
        sta $fb
        lda #>t_10
        sta $fc
        ldx #10
        ldy #1
        jsr print
        lda #<t_22
        sta $fb
        lda #>t_22
        sta $fc
        ldx #22
        ldy #1
        jsr print
        lda #0                  ; the table: the eight shifts, once
        sta $04
pre     lda #<$3f80
        sta $fd
        lda #>$3f80
        sta $fe
-       jsr shift
        lda $fd
        clc
        adc #16
        sta $fd
        inc $04
        lda $04
        cmp #8
        bne -
pre_end nop
        lda #2                  ; a: the first window, before pixel 0
        sta $10
        lda #$ff
        sta $11
        lda #$60
        sta SCREEN + 242
        lda #$61
        sta SCREEN + 243
        lda #2                  ; b: the first window, before pixel 0
        sta $12
        lda #$ff
        sta $13
        lda #$62
        sta SCREEN + 482
        lda #$63
        sta SCREEN + 483
        lda #2                  ; c: the same, down
        sta $14
        lda #$ff
        sta $15
        lda #$64
        sta SCREEN + 117
        lda #$65
        sta SCREEN + 157
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...and saves Color RAM here
frame   lda #251
-       cmp RASTER
        bne -
        lda #0                  ; black: a
        sta BORDER
go_a    jsr move_a
        lda #1                  ; white: b
        sta BORDER
go_b    jsr move_b
        lda #15                 ; light grey: c
        sta BORDER
go_c    jsr move_c
back    lda #12
        sta BORDER
        jmp frame

; ---- move_a: one pixel right; the glyphs shifted now
move_a  inc $11
        lda $11
        cmp #8
        bne shift_a             ; still in the same window
        lda #0
        sta $11
        ldx $10
        lda #$20                ; spaces where the ball was
        sta SCREEN + 240,x
        sta SCREEN + 240 + 1,x
        inx                     ; one cell right...
        cpx #36
        bne +
        ldx #2                  ; ...or back to the start
+       stx $10
        lda #$60
        sta SCREEN + 240,x
        lda #$61
        sta SCREEN + 240 + 1,x
shift_a lda $11
        sta $04
        lda #<$3300
        sta $fd
        lda #>$3300
        sta $fe
        jmp shift

; ---- move_b: one pixel right; the glyphs copied from the table
move_b  inc $13
        lda $13
        cmp #8
        bne copy_b
        lda #0
        sta $13
        ldx $12
        lda #$20                ; spaces where the ball was
        sta SCREEN + 480,x
        sta SCREEN + 480 + 1,x
        inx                     ; one cell right...
        cpx #36
        bne +
        ldx #2                  ; ...or back to the start
+       stx $12
        lda #$62
        sta SCREEN + 480,x
        lda #$63
        sta SCREEN + 480 + 1,x
copy_b  lda $13
        asl
        asl
        asl
        asl                     ; 16 bytes a shift
        tax
        ldy #0
-       lda $3f80,x
        sta $3310,y
        inx
        iny
        cpy #16
        bne -
        rts

; ---- move_c: one pixel down; the two glyphs, one above the other, are
; ---- 16 bytes in a row: the ball's eight go in at byte $15
move_c  inc $15
        lda $15
        cmp #8
        bne glyph_c
        lda #0
        sta $15
        ldx $14
        ldy #37
        jsr at
        lda #$20                ; spaces where it was
        ldy #0
        sta ($fd),y
        ldy #40
        sta ($fd),y
        ldx $14
        inx                     ; one cell down...
        cpx #21
        bne +
        ldx #2                  ; ...or back to the top
+       stx $14
        ldy #37
        jsr at
        lda #$64
        ldy #0
        sta ($fd),y
        lda #$65
        ldy #40
        sta ($fd),y
glyph_c ldx #15
        lda #0                  ; both glyphs empty...
-       sta $3320,x
        dex
        bpl -
        ldx $15
        ldy #0
-       lda $32b8,y             ; ...then the ball, $15 rows down
        sta $3320,x
        inx
        iny
        cpy #8
        bne -
        rts

; ---- shift: the ball moved right by the count in $04 (0-7), as two glyphs at
; ---- ($fd/$fe): the left one, then the right one, 16 bytes
shift   ldy #7                  ; the rows, from the bottom
-       lda $32b8,y
        sta $02                 ; the left glyph's row...
        lda #0
        sta $03                 ; ...and the right one's
        ldx $04
        beq +
--      lsr $02                 ; one pixel: out of the left glyph...
        ror $03                 ; ...into the right one
        dex
        bne --
+       lda $02
        sta ($fd),y
        tya
        ora #8                  ; the right glyph: eight bytes on
        tay
        lda $03
        sta ($fd),y
        tya
        and #7
        tay
        dey
        bpl -
        rts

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

t_4     !scr "a: shifted in every frame"
        !byte 0
t_10    !scr "b: copied from a table"
        !byte 0
t_22    !scr "c: one pixel down a frame"
        !byte 0
digits  !binary "digits.bin"    ; 10 glyphs, made by tools/glyphs.py
tiles   !binary "tiles.bin"     ; 24 glyphs
