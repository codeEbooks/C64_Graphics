; mcview.asm -- chapter 15: the fish's 63 bytes, block 192, read in pairs:
; twelve pairs a row, each pair two cells, a full stop for 00 and for the others
; a reversed space in the colour the pair stands for: $d025, the sprite's own,
; $d026. Each row's three bytes in hexadecimal beside it; at the right the
; sprite, multicolour, and below it the same block read as a hires sprite.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; blocks 192-193: the fish, the figure
MADE    = $3080                 ; blocks 194-201: outline, solid, disc, planet
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; mcview: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
npair   = $0c                   ; mcview: the pairs left in the byte
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; cost: the phase
cnt     = $10                   ; cost: passes of the loop, $10/$11
cp      = $14                   ; mcview: the Color RAM cell, $14/$15
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #12
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #0
        sta ink
        jsr cls
        lda #<title
        sta $fb
        lda #>title
        sta $fc
        ldx #0
        ldy #1
        jsr print
        lda #<lpairs
        sta $fb
        lda #>lpairs
        sta $fc
        ldx #1
        ldy #35
        jsr print
        lda #<lbits
        sta $fb
        lda #>lbits
        sta $fc
        ldx #6
        ldy #35
        jsr print
        lda #0                  ; the two shared colours...
        sta SPMC0
        lda #1
        sta SPMC1
        lda #7                  ; ...and the fish's own, for both sprites
        sta SP0COL
        sta SP0COL+1
        lda SPMC0               ; the grid's colours, from the registers:
        sta pcol+1              ; 01: $d025
        lda SP0COL
        sta pcol+2              ; 10: the sprite's own
        lda SPMC1
        sta pcol+3              ; 11: $d026
        lda #0
        sta row
        sta off
vrow    ldx row                 ; the screen row: 2 + the sprite's row
        inx
        inx
        ldy #1
        jsr at                  ; ($fd/$fe): the row's first cell...
        lda $fd                 ; ...and the same cell of Color RAM
        sta cp
        lda $fe
        clc
        adc #>(COLRAM-SCREEN)
        sta cp+1
        ldy #0
        lda #3                  ; three bytes a row
        sta nbyte
vbyte   ldx off
        lda SHAPES,x            ; the next byte of the shape...
        sta bits
        lda #4                  ; ...four pairs, bits 7-6 first
        sta npair
vpair   lda #0
        asl bits                ; the pair's left bit...
        rol
        asl bits                ; ...and its right bit
        rol                     ; A: the pair, 0-3
        tax
        lda pcode,x             ; two cells: the code...
        sta ($fd),y
        lda pcol,x              ; ...and the colour
        sta (cp),y
        iny
        lda pcode,x
        sta ($fd),y
        lda pcol,x
        sta (cp),y
        iny
        dec npair
        bne vpair
        inc off
        dec nbyte
        bne vbyte
        ldy #25                 ; column 26: the row's bytes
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
        nop                     ; the same block twice: sprite 0 in pairs, sprite 1 in bits
        lda #192                ; sprite 0: block 192
        sta POINTERS+0
        lda #7
        sta SP0COL+0
        lda #<304               ; X 304
        sta SP0X+0
        lda #66                 ; Y 66
        sta SP0Y+0
        lda #192                ; sprite 1: block 192
        sta POINTERS+1
        lda #7
        sta SP0COL+1
        lda #<304               ; X 304
        sta SP0X+2
        lda #106                ; Y 106
        sta SP0Y+2
        lda #%00000011          ; the ninth bits of X
        sta MSIGX
        lda #%00000001          ; sprite 0 multicolour, sprite 1 hires
        sta SPMC
        lda #%00000011
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

title   !scr "block 192 at $3000, read in pairs"
        !byte 0
lpairs  !scr "pairs"
        !byte 0
lbits   !scr "bits"
        !byte 0
pcode   !byte 46, 160, 160, 160 ; 00, 01, 10, 11: the cells' codes...
pcol    !byte 0, 0, 0, 0        ; ...and colours: 00 black, the rest set above

; ---- cls: a space in every cell, in the colour in ink. 1,000 cells: the
; ---- pointers, the screen's last eight bytes, are left alone
cls     ldx #0
cls1    lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x       ; $2e8 + 255 = 999: never $3f8
        lda ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne cls1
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

; ---- the shapes, made by tools/sprites.py from shapes.txt and made.txt
        * = SHAPES
        !binary "shapes.bin"
        * = MADE
        !binary "made.bin"
