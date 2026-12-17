; speeds.asm -- chapter 16: eight balls moving right, at 1/8, 2/8 ... 8/8 of a
; pixel a frame. Each X is three bytes: a fraction, the low eight bits of the
; pixels and the ninth; the step is a fraction and a whole number. The carry out
; of the fraction moves the ball.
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
        lda #<lab0
        sta $fb
        lda #>lab0
        sta $fc
        ldx #1
        ldy #30
        jsr print
        lda #<lab1
        sta $fb
        lda #>lab1
        sta $fc
        ldx #4
        ldy #30
        jsr print
        lda #<lab2
        sta $fb
        lda #>lab2
        sta $fc
        ldx #7
        ldy #30
        jsr print
        lda #<lab3
        sta $fb
        lda #>lab3
        sta $fc
        ldx #10
        ldy #30
        jsr print
        lda #<lab4
        sta $fb
        lda #>lab4
        sta $fc
        ldx #13
        ldy #30
        jsr print
        lda #<lab5
        sta $fb
        lda #>lab5
        sta $fc
        ldx #16
        ldy #30
        jsr print
        lda #<lab6
        sta $fb
        lda #>lab6
        sta $fc
        ldx #19
        ldy #30
        jsr print
        lda #<lab7
        sta $fb
        lda #>lab7
        sta $fc
        ldx #22
        ldy #30
        jsr print
        ldx #7                  ; eight balls
sp0     lda #192
        sta POINTERS,x
        lda colours,x
        sta SP0COL,x
        lda #0                  ; X: no fraction...
        sta fx,x
        lda #24                 ; ...24 pixels...
        sta lx,x
        lda #0                  ; ...under 256
        sta hx,x
        dex
        bpl sp0
        ldx #15                 ; Y, and X's low bits, of the eight
sp1     lda places,x
        sta SP0X,x
        dex
        bpl sp1
        lda #0
        sta MSIGX
        lda #%11111111
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    jsr frame
step    ldx #7                  ; each ball: X + its step
sp2     clc
        lda fx,x                ; the fractions...
        adc stepf,x
        sta fx,x
        lda lx,x                ; ...the carry, and the whole pixels...
        adc stepi,x
        sta lx,x
        lda hx,x                ; ...and the carry into the ninth bit
        adc #0
        sta hx,x
        beq sp3                 ; from X 344 on, out of the window:
        lda lx,x
        cmp #<344
        bcc sp3
        lda #0                  ; back to 0
        sta lx,x
        sta hx,x
sp3     dex
        bpl sp2
        ldx #7                  ; to the chip: X's low bits...
        ldy #14
sp4     lda lx,x
        sta SP0X,y
        lda hx,x                ; ...and the ninth bits, sprite 7 first
        lsr
        rol msb
        dey
        dey
        dex
        bpl sp4
        lda msb
        sta MSIGX
stepped jmp loop

stepf   !byte $20, $40, $60, $80, $a0, $c0, $e0, $00 ; the steps: fractions...
stepi   !byte 0, 0, 0, 0, 0, 0, 0, 1 ; ...and whole pixels
places  !byte <24, 52, <24, 76, <24, 100, <24, 124
        !byte <24, 148, <24, 172, <24, 196, <24, 220
colours !byte 1, 7, 3, 13, 15, 10, 14, 5
lab0    !scr "1/8 $0020"
        !byte 0
lab1    !scr "1/4 $0040"
        !byte 0
lab2    !scr "3/8 $0060"
        !byte 0
lab3    !scr "1/2 $0080"
        !byte 0
lab4    !scr "5/8 $00a0"
        !byte 0
lab5    !scr "3/4 $00c0"
        !byte 0
lab6    !scr "7/8 $00e0"
        !byte 0
lab7    !scr "  1 $0100"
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
