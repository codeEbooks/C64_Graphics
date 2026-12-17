; inv_den.asm -- chapter 10: the screen off: DEN, bit 4 of $D011, at 0.
; One screen, the same in all five programs: text in colour 1, text in
; colour 15, a block of reversed spaces, and three sprites, the first in
; front of the foreground and the other two behind it. After two frames
; the program keeps $D01F, and then runs a loop the monitor times, from
; work to work_end.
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
        lda #6                  ; the colours of power-on
        sta BACKGROUND
        lda #14
        sta BORDER
        ldx #0                  ; 1 in all of Color RAM
        lda #1
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #2
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #3
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #4
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #5
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #6
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #7
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #8
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #10
        ldy #0
        jsr print
        ldy #39                 ; row 10: colour 15
        lda #15
-       sta COLRAM+400,y
        dey
        bpl -
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #11
        ldy #0
        jsr print
        ldy #39                 ; row 11: colour 15
        lda #15
-       sta COLRAM+440,y
        dey
        bpl -
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #12
        ldy #0
        jsr print
        ldy #39                 ; row 12: colour 15
        lda #15
-       sta COLRAM+480,y
        dey
        bpl -
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #13
        ldy #0
        jsr print
        ldy #39                 ; row 13: colour 15
        lda #15
-       sta COLRAM+520,y
        dey
        bpl -
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #14
        ldy #0
        jsr print
        ldy #39                 ; row 14: colour 15
        lda #15
-       sta COLRAM+560,y
        dey
        bpl -
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #15
        ldy #0
        jsr print
        ldy #39                 ; row 15: colour 15
        lda #15
-       sta COLRAM+600,y
        dey
        bpl -
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #16
        ldy #0
        jsr print
        ldy #39                 ; row 16: colour 15
        lda #15
-       sta COLRAM+640,y
        dey
        bpl -
        lda #32                 ; the block: 32 x 5
        sta $02
        lda #5
        sta $03
        lda #$a0
        sta $04
        lda #1
        sta $05
        ldx #18
        ldy #4
        jsr fill
        ldx #62                 ; the disc, to $0340
-       lda disc,x
        sta $0340,x
        dex
        bpl -
        lda #13                 ; sprite 0: X 60, Y 66, colour 2, in front
        sta $07f8
        lda #60
        sta SP0X+0
        lda #66
        sta SP0Y+0
        lda #2
        sta SP0COL+0
        lda #13                 ; sprite 1: X 150, Y 130, colour 7, behind
        sta $07f9
        lda #150
        sta SP0X+2
        lda #130
        sta SP0Y+2
        lda #7
        sta SP0COL+1
        lda #13                 ; sprite 2: X 240, Y 195, colour 5, behind
        sta $07fa
        lda #240
        sta SP0X+4
        lda #195
        sta SP0Y+4
        lda #5
        sta SP0COL+2
        lda #%00000110          ; behind the foreground: sprites 1 and 2
        sta SPPRIO
        lda #%00000111
        sta SPENA
        lda #$0b                ; $D011: the screen off: DEN, bit 4 of $D011, at 0
        sta CTRL1
        lda #$08
        sta CTRL2
        lda SBCOLL              ; reading $D01F empties it
        ldx #2                  ; 2 frames: line 250, 2 times
--      lda #250
-       cmp RASTER
        bne -
-       cmp RASTER              ; and past it
        beq -
        dex
        bne --
        lda SBCOLL              ; sprites that met the foreground in two frames
        sta hits
        ldx #1                  ; 1 frames: line 250, 1 times
--      lda #250
-       cmp RASTER
        bne -
-       cmp RASTER              ; and past it
        beq -
        dex
        bne --
work    ldy #20                 ; the loop: 20 x 256 turns
        ldx #0
-       dex
        bne -
        dey
        bne -
work_end nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...and the VIC-II's registers
-       jmp -                   ; the picture stays on the screen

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

t_line  !scr "the chip reads this line in every frame."
        !byte 0
; a disc, 21 pixels across
disc    !byte $00, $7e, $00, $01, $ff, $80, $07, $ff, $e0, $0f, $ff, $f0
        !byte $1f, $ff, $f8, $1f, $ff, $f8, $3f, $ff, $fc, $3f, $ff, $fc
        !byte $3f, $ff, $fc, $3f, $ff, $fc, $7f, $ff, $fe, $3f, $ff, $fc
        !byte $3f, $ff, $fc, $3f, $ff, $fc, $3f, $ff, $fc, $1f, $ff, $f8
        !byte $1f, $ff, $f8, $0f, $ff, $f0, $07, $ff, $e0, $01, $ff, $80
        !byte $00, $7e, $00
hits    !byte 0                 ; $D01F, after two frames
