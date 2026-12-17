; layers.asm -- chapter 15: the figure three times, every sprite expanded both
; ways: its hires outline alone, its multicolour body alone, and the two laid
; one on the other at the same X and Y, the outline in front: it is sprite 0,
; the body sprite 1.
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
        ldx #1
        ldy #1
        jsr print
        lda #<lab0
        sta $fb
        lda #>lab0
        sta $fc
        ldx #15
        ldy #28
        jsr print
        lda #<lab1
        sta $fb
        lda #>lab1
        sta $fc
        ldx #15
        ldy #2
        jsr print
        lda #<lab2
        sta $fb
        lda #>lab2
        sta $fc
        ldx #15
        ldy #14
        jsr print
        nop                     ; 0: outline, 1: body, the same place; 2: outline; 3: body
        lda #194                ; sprite 0: block 194
        sta POINTERS+0
        lda #0
        sta SP0COL+0
        lda #<248               ; X 248
        sta SP0X+0
        lda #70                 ; Y 70
        sta SP0Y+0
        lda #193                ; sprite 1: block 193
        sta POINTERS+1
        lda #10
        sta SP0COL+1
        lda #<248               ; X 248
        sta SP0X+2
        lda #70                 ; Y 70
        sta SP0Y+2
        lda #194                ; sprite 2: block 194
        sta POINTERS+2
        lda #0
        sta SP0COL+2
        lda #<40                ; X 40
        sta SP0X+4
        lda #70                 ; Y 70
        sta SP0Y+4
        lda #193                ; sprite 3: block 193
        sta POINTERS+3
        lda #10
        sta SP0COL+3
        lda #<136               ; X 136
        sta SP0X+6
        lda #70                 ; Y 70
        sta SP0Y+6
        lda #%00000000          ; the ninth bits of X
        sta MSIGX
        lda #%00001010          ; the bodies, 1 and 3, multicolour
        sta SPMC
        lda #7                  ; 01: the shirt
        sta SPMC0
        lda #6                  ; 11: the hair, the trousers
        sta SPMC1
        lda #%00001111          ; all four expanded
        sta SPEXPX
        sta SPEXPY
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

title   !scr "two sprites, one figure"
        !byte 0
lab0    !scr "both"
        !byte 0
lab1    !scr "hires"
        !byte 0
lab2    !scr "multicolour"
        !byte 0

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
