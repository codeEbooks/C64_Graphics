; pace.asm -- chapter 16: 60 pixels a second on any C64. The program counts the
; lines of a frame, 312, 263 or 262, and takes the step for that chip, in fixed
; point; one ball moves one pixel a frame on every chip, the other moves its
; chip's step.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; blocks 192-203: ball, block, walker
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
ink     = $0b                   ; cls: the colour of every cell
xlo     = $12                   ; sprite 0's X, nine bits (setx, chapter 14)
xhi     = $13
port    = $14                   ; joy: the port, as read
ypos    = $15                   ; joy: Y
phase   = $16                   ; wave, orbit: the place in the table
msb     = $17                   ; the ninth bits, built a sprite at a time
chip    = $18                   ; pace: 0 PAL, 1 NTSC, 2 old NTSC
last    = $19                   ; pace: the low eight bits of the frame's last line
fx      = $20                   ; X of eight sprites: the fractions, $20-$27...
lx      = $28                   ; ...the low eight bits of the pixels, $28-$2f...
hx      = $30                   ; ...and the ninth bit, $30-$37
seq     = $38                   ; animation: each sprite's place in its sequence
tim     = $40                   ; animation: the frames left on each sprite's shape
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #0
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #1
        sta ink
        jsr cls
        lda #$15                ; $0400, ROM set 1
        sta MEMPTR
        lda #<title
        sta $fb
        lda #>title
        sta $fc
        ldx #1
        ldy #1
        jsr print
        lda #<llines
        sta $fb
        lda #>llines
        sta $fc
        ldx #3
        ldy #1
        jsr print
        lda #<lstep
        sta $fb
        lda #>lstep
        sta $fc
        ldx #4
        ldy #1
        jsr print
        lda #<lone
        sta $fb
        lda #>lone
        sta $fc
        ldx #7
        ldy #1
        jsr print
        lda #<lown
        sta $fb
        lda #>lown
        sta $fc
        ldx #13
        ldy #1
        jsr print
        jsr lines               ; the frame's last line, low eight bits, in last
        ldx #0                  ; 0: PAL, 312 lines, the last $37
        lda last
        cmp #$30
        bcs pc1
        inx                     ; 1: NTSC, 263 lines, the last $06
        cmp #$06
        beq pc1
        inx                     ; 2: the old NTSC, 262 lines, the last $05
pc1     stx chip
        lda stepf,x             ; the second ball's step
        sta stepf+4
        lda stepi,x
        sta stepi+4
        ldx #1
pc2     lda #192
        sta POINTERS,x
        lda colours,x
        sta SP0COL,x
        lda #0
        sta fx,x
        sta hx,x
        lda #24
        sta lx,x
        sta SP0X,x
        dex
        bpl pc2
        lda #114
        sta SP0Y
        lda #162
        sta SP0Y+2
        lda #0
        sta MSIGX
        jsr shown               ; the lines and the step, on the screen
        lda #%00000011
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    jsr frame
step    ldx #1                  ; each ball: X + its step
pc3     clc
        lda fx,x
        adc stepf+3,x
        sta fx,x
        lda lx,x
        adc stepi+3,x
        sta lx,x
        lda hx,x
        adc #0
        sta hx,x
        beq pc4                 ; from 344 on, back to 0
        lda lx,x
        cmp #<344
        bcc pc4
        lda #0
        sta lx,x
        sta hx,x
pc4     dex
        bpl pc3
        lda lx                  ; to the chip, two balls
        sta SP0X
        lda lx+1
        sta SP0X+2
        lda hx+1
        asl
        ora hx
        sta MSIGX
stepped jmp loop

; ---- lines: the highest line of a frame, low eight bits, in last: wait for
; ---- line 256 (bit 7 of CTRL1), then keep the highest until the frame ends
lines   lda CTRL1
        bpl lines
        lda #0
        sta last
ln1     ldx RASTER              ; the low eight bits...
        lda CTRL1               ; ...and bit 8 after them: 0, a new frame
        bpl ln2
        cpx last
        bcc ln1
        stx last
        jmp ln1
ln2     rts

; ---- shown: lines = 256 + last + 1, and the step in hexadecimal
shown   lda last
        clc
        adc #1
        sta $02
        lda #1
        sta $03
        ldx #3
        ldy #8
        jsr at
        jsr dec16
        ldx #4
        ldy #9
        jsr at
        ldy #0
        lda stepi+4
        jsr hex8
        lda stepf+4
        jmp hex8

; ---- the steps, in 1/256 of a pixel: PAL, NTSC, old NTSC, then the two balls'
stepf   !byte $32, $01, $fc, $00, $00 ; fractions
stepi   !byte 1, 1, 0, 1, 0     ; whole pixels
colours !byte 1, 7
title   !scr "60 pixels a second, on any chip"
        !byte 0
llines  !scr "lines:"
        !byte 0
lstep   !scr "step:  $"
        !byte 0
lone    !scr "one pixel a frame"
        !byte 0
lown    !scr "the chip's own step"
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

; ---- frame: waits for line 251, the lower border, and for its end
frame   lda #251
framew1 cmp RASTER
        bne framew1
framew2 cmp RASTER
        beq framew2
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

; ---- the shapes, made by tools/sprites.py from shapes.txt
        * = SHAPES
        !binary "shapes.bin"
