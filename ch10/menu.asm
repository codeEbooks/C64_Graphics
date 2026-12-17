; menu.asm -- chapter 10: chapter 8's window in extended background colour.
; ECM: bits 7-6 of every code choose one of four backgrounds, $D021-$D024,
; and the code's other six bits one of 64 glyphs; the ink is Color RAM's.
; The bar moves from the second item to the fourth by rewriting codes
; alone: the monitor stops at move and move_end.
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
        lda #1                  ; $D021-$D024: the four backgrounds
        sta BACKGROUND
        lda #11
        sta BG1
        lda #6
        sta BG2
        lda #14
        sta BG3
        lda #26                 ; shadow: 26 x 13, background 1
        sta $02
        lda #13
        sta $03
        lda #$60
        sta $04
        lda #0
        sta $05
        ldx #5
        ldy #8
        jsr fill
        lda #26                 ; frame: 26 x 13, background 2
        sta $02
        lda #13
        sta $03
        lda #$a0
        sta $04
        lda #0
        sta $05
        ldx #4
        ldy #7
        jsr fill
        lda #24                 ; inside: 24 x 11, background 0
        sta $02
        lda #11
        sta $03
        lda #$20
        sta $04
        lda #0
        sta $05
        ldx #5
        ldy #8
        jsr fill
        lda #24                 ; bar: 24 x 1, background 3
        sta $02
        lda #1
        sta $03
        lda #$e0
        sta $04
        lda #0
        sta $05
        ldx #9
        ldy #8
        jsr fill
        lda #<t_title
        sta $fb
        lda #>t_title
        sta $fc
        ldx #4
        ldy #9
        jsr print
        ldy #5                  ; row 4: colour 1
        lda #1
-       sta COLRAM+169,y
        dey
        bpl -
        lda #<t_item0
        sta $fb
        lda #>t_item0
        sta $fc
        ldx #7
        ldy #11
        jsr print
        lda #<t_item1
        sta $fb
        lda #>t_item1
        sta $fc
        ldx #9
        ldy #11
        jsr print
        lda #<t_item2
        sta $fb
        lda #>t_item2
        sta $fc
        ldx #11
        ldy #11
        jsr print
        lda #<t_item3
        sta $fb
        lda #>t_item3
        sta $fc
        ldx #13
        ldy #11
        jsr print
        lda #<t_item4
        sta $fb
        lda #>t_item4
        sta $fc
        ldx #15
        ldy #11
        jsr print
        lda #<t_key0
        sta $fb
        lda #>t_key0
        sta $fc
        ldx #21
        ldy #4
        jsr print
        lda #<t_key1
        sta $fb
        lda #>t_key1
        sta $fc
        ldx #21
        ldy #13
        jsr print
        ldy #4                  ; row 21: colour 1
        lda #1
-       sta COLRAM+853,y
        dey
        bpl -
        lda #<t_key2
        sta $fb
        lda #>t_key2
        sta $fc
        ldx #21
        ldy #22
        jsr print
        ldy #4                  ; row 21: colour 1
        lda #1
-       sta COLRAM+862,y
        dey
        bpl -
        lda #<t_key3
        sta $fb
        lda #>t_key3
        sta $fc
        ldx #21
        ldy #31
        jsr print
        lda CTRL1
        ora #%01000000          ; ECM: extended background colour
        sta CTRL1
        ldx #9                  ; the bar on the second item
        jsr hilite
move    ldx #9                  ; the bar moves: off the second item...
        jsr unhilite
        ldx #13                 ; ...and on the fourth
        jsr hilite
move_end nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...and the VIC-II's registers
-       jmp -                   ; the picture stays on the screen

; ---- the bar: bits 7-6 of the code choose the background. hilite sets them
; ---- to 11, $D024, in the 24 cells of the window's row X; unhilite to 00
hilite  ldy #8
        jsr at                  ; ($fd/$fe): the row's first cell in the window
        ldy #23
-       lda ($fd),y
        ora #%11000000          ; background 3: $D024
        sta ($fd),y
        dey
        bpl -
        rts

unhilite ldy #8
        jsr at
        ldy #23
-       lda ($fd),y
        and #%00111111          ; background 0: $D021
        sta ($fd),y
        dey
        bpl -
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

t_title !byte $a0, $8d, $85, $8e, $95, $a0, 0 ; on the frame: + $80, background 2
t_item0 !scr "play"
        !byte 0
t_item1 !scr "options"
        !byte 0
t_item2 !scr "high scores"
        !byte 0
t_item3 !scr "credits"
        !byte 0
t_item4 !scr "quit"
        !byte 0
t_key0  !byte $24, $04, $30, $32, $31, 0 ; the key: each on its background
t_key1  !byte $64, $44, $70, $72, $72, 0 ; background 1
t_key2  !byte $a4, $84, $b0, $b2, $b3, 0 ; background 2
t_key3  !byte $e4, $c4, $f0, $f2, $f4, 0 ; background 3
