; joy.asm -- chapter 16: joystick 2 moves the ball, 2 pixels a frame in eight
; directions, over the whole window and no further: X from 24 to 320, in nine
; bits, Y from 50 to 229. Fire turns it yellow. The port's five bits, 0 for
; pressed, and X and Y are printed every frame.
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
        lda #<lport
        sta $fb
        lda #>lport
        sta $fc
        ldx #3
        ldy #1
        jsr print
        lda #<labx
        sta $fb
        lda #>labx
        sta $fc
        ldx #6
        ldy #1
        jsr print
        lda #<laby
        sta $fb
        lda #>laby
        sta $fc
        ldx #7
        ldy #1
        jsr print
        lda #192
        sta POINTERS
        lda #1
        sta SP0COL
        lda #<172               ; X 172, Y 140: the middle
        sta xlo
        lda #>172
        sta xhi
        lda #140
        sta ypos
        jsr setx
        lda ypos
        sta SP0Y
        lda #%00000001
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    jsr frame
step    lda CIA1PRA             ; port 2: 0 for each line pressed
        sta port
        lsr                     ; bit 0, up, into the carry
        bcs jy1
        lda ypos                ; up: Y - 2, not above 50
        sec
        sbc #2
        cmp #50
        bcs jy0
        lda #50
jy0     sta ypos
jy1     lda port
        and #%00000010          ; bit 1, down
        bne jy3
        lda ypos                ; down: Y + 2, not below 229
        clc
        adc #2
        cmp #230
        bcc jy2
        lda #229
jy2     sta ypos
jy3     lda port
        and #%00000100          ; bit 2, left
        bne jy5
        sec                     ; left: X - 2, in nine bits...
        lda xlo
        sbc #2
        sta xlo
        lda xhi
        sbc #0
        sta xhi
        bne jy5                 ; ...not left of 24
        lda xlo
        cmp #24
        bcs jy5
        lda #24
        sta xlo
jy5     lda port
        and #%00001000          ; bit 3, right
        bne jy7
        clc                     ; right: X + 2...
        lda xlo
        adc #2
        sta xlo
        lda xhi
        adc #0
        sta xhi
        beq jy7                 ; ...not right of 320
        lda xlo
        cmp #<321
        bcc jy7
        lda #<320
        sta xlo
jy7     ldx #1
        lda port
        and #%00010000          ; bit 4, fire
        bne jy8
        ldx #7
jy8     stx SP0COL
        jsr setx                ; to the chip
        lda ypos
        sta SP0Y
        jsr bits                ; and on the screen
stepped jmp loop

; ---- bits: the port's five bits under their names, X and Y as numbers
bits    lda port
        sta msb                 ; a copy to shift
        ldx #0
bt1     ldy bcols,x             ; the column of bit x
        lda #$30                ; the screen code of 0...
        lsr msb
        adc #0                  ; ...+ the bit
        sta SCREEN+160,y
        inx
        cpx #5
        bne bt1
        lda xlo
        sta $02
        lda xhi
        sta $03
        ldx #6
        ldy #4
        jsr at
        jsr dec16
        lda ypos
        sta $02
        lda #0
        sta $03
        ldx #7
        ldy #4
        jsr at
        jmp dec16

lport   !scr "port 2:    up down left right fire"
        !byte 0
labx    !scr "x:"
        !byte 0
laby    !scr "y:"
        !byte 0
bcols   !byte 14, 18, 23, 29, 34 ; under up, down, left, right, fire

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

; ---- setx: sprite 0's X, nine bits, from xlo/xhi: the low eight to $d000,
; ---- the ninth to bit 0 of $d010, leaving the other seven sprites' bits alone
setx    lda xlo
        sta SP0X
        lda MSIGX
        and #%11111110          ; bit 0 cleared...
        ldy xhi
        beq setx0
        ora #%00000001          ; ...and set from X 256 on
setx0   sta MSIGX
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
