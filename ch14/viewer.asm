; viewer.asm -- chapter 14: the balloon's 63 bytes, block 192, as a grid: a cell
; a bit, a reversed space for a 1 and a full stop for a 0, row by row, with each
; row's three bytes in hexadecimal beside it; and the sprite itself, from the
; same bytes, at the grid's right.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; block 192: the balloon, then the solid block
WHEELS  = $3200                 ; blocks 200-207: the wheel's eight frames
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; viewer: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
n       = $0c                   ; the sprite being printed
rest    = $0d                   ; dec3: what is left of the number
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; parked: the phase
cnt     = $10                   ; parked: passes of the loop, $10/$11
xlo     = $12                   ; move: X, nine bits, $12/$13
xhi     = $13
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        jsr page                ; black on white, a grey border (chapter 8)
        lda #<title
        sta $fb
        lda #>title
        sta $fc
        ldx #0
        ldy #1
        jsr print
        lda #0
        sta row
        sta off
vrow    ldx row                 ; the screen row: 2 + the sprite's row
        inx
        inx
        ldy #1
        jsr at                  ; ($fd/$fe): the row's first cell
        ldy #0
        lda #3                  ; three bytes a row
        sta nbyte
vbyte   ldx off
        lda SHAPES,x            ; the next byte of the shape...
        sta bits
        ldx #8                  ; ...bit 7 first: the leftmost pixel
vbit    asl bits                ; the bit into the carry
        lda #46                 ; a 0: a full stop
        bcc vput
        lda #160                ; a 1: a reversed space
vput    sta ($fd),y
        iny
        dex
        bne vbit
        inc off
        dec nbyte
        bne vbyte
        ldy #30                 ; column 31: the row's bytes
        lda off
        sec
        sbc #3
        sta k
vhex    ldx k
        lda SHAPES,x
        jsr hex8                ; two digits; X is lost, Y moves on two
        iny                     ; a space
        inc k
        lda k
        cmp off
        bne vhex
        inc row
        lda row
        cmp #21
        bne vrow
sprite  lda #192                ; the same bytes as a sprite: sprite 0's pointer
        sta POINTERS
        lda #0                  ; black
        sta SP0COL
        lda #240                ; X: column 27
        sta SP0X
        lda #0                  ; the ninth bit of X: 0
        sta MSIGX
        lda #66                 ; Y: the top row on the grid's first line
        sta SP0Y
        lda #%00000001          ; sprite 0 on
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

title   !scr "block 192 at $3000: 21 rows of 3 bytes"
        !byte 0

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

; ---- the shapes, made by tools/sprites.py from shapes.txt and wheels.txt
        * = SHAPES
        !binary "shapes.bin"
        * = WHEELS
        !binary "wheels.bin"
