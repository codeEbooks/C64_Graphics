; flock.asm -- chapter 15: eight multicolour fish: the same shape, eight colours
; of their own in $d027-$d02e, and two colours that all eight share, $d025 for
; the outline and $d026 for the eye and the belly.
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
        lda #192                ; sprite 0: block 192
        sta POINTERS+0
        lda #7
        sta SP0COL+0
        lda #<40                ; X 40
        sta SP0X+0
        lda #80                 ; Y 80
        sta SP0Y+0
        lda #192                ; sprite 1: block 192
        sta POINTERS+1
        lda #2
        sta SP0COL+1
        lda #<112               ; X 112
        sta SP0X+2
        lda #80                 ; Y 80
        sta SP0Y+2
        lda #192                ; sprite 2: block 192
        sta POINTERS+2
        lda #3
        sta SP0COL+2
        lda #<184               ; X 184
        sta SP0X+4
        lda #80                 ; Y 80
        sta SP0Y+4
        lda #192                ; sprite 3: block 192
        sta POINTERS+3
        lda #6
        sta SP0COL+3
        lda #<256               ; X 256
        sta SP0X+6
        lda #80                 ; Y 80
        sta SP0Y+6
        lda #192                ; sprite 4: block 192
        sta POINTERS+4
        lda #13
        sta SP0COL+4
        lda #<40                ; X 40
        sta SP0X+8
        lda #150                ; Y 150
        sta SP0Y+8
        lda #192                ; sprite 5: block 192
        sta POINTERS+5
        lda #9
        sta SP0COL+5
        lda #<112               ; X 112
        sta SP0X+10
        lda #150                ; Y 150
        sta SP0Y+10
        lda #192                ; sprite 6: block 192
        sta POINTERS+6
        lda #15
        sta SP0COL+6
        lda #<184               ; X 184
        sta SP0X+12
        lda #150                ; Y 150
        sta SP0Y+12
        lda #192                ; sprite 7: block 192
        sta POINTERS+7
        lda #1
        sta SP0COL+7
        lda #<256               ; X 256
        sta SP0X+14
        lda #150                ; Y 150
        sta SP0Y+14
        lda #%10001000          ; the ninth bits of X
        sta MSIGX
multi   lda #%11111111          ; all eight multicolour
        sta SPMC
        lda #0                  ; 01: $d025, the outline, for all eight
        sta SPMC0
        lda #1                  ; 11: $d026, the eye and the belly
        sta SPMC1
        lda #%11111111
multi_on sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

title   !scr "eight fish: $d025 = 0, $d026 = 1"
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
