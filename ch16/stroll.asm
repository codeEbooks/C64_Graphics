; stroll.asm -- chapter 16: a walker crossing the screen and a figure waving:
; two sequences in one table, one routine. The walker moves on $0084 of a pixel
; a frame, its stride over four shapes of 4 frames, so that the foot on the
; ground stays where it is.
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
        ldx #39                 ; the ground: row 18, reversed spaces in 11
gnd     lda #160
        sta SCREEN+720,x
        lda #11
        sta COLRAM+720,x
        dex
        bpl gnd
        lda #0                  ; sprite 0, the walker: the walk, from its first pair
        sta seq
        sta first
        lda #17                 ; sprite 1: the wave, from offset 17
        sta seq+1
        sta first+1
        ldx #1
sr0     ldy seq,x
        lda seqs,y
        sta POINTERS,x
        lda seqs+1,y
        sta tim,x
        lda #1
        sta who,x
        sta SP0COL,x
        dex
        bpl sr0
        lda #0                  ; the walker's X: 24, no fraction
        sta fx
        sta xhi
        lda #24
        sta xlo
        jsr setx
        lda #173
        sta SP0Y
        sta SP0Y+2
        lda #<290               ; the other at X 290: ninth bit set
        sta SP0X+2
        lda MSIGX
        ora #%00000010
        sta MSIGX
        lda #%00000011
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    jsr frame
step    clc                     ; the walker's X + $0084
        lda fx
        adc #$84
        sta fx
        lda xlo
        adc #0
        sta xlo
        lda xhi
        adc #0
        sta xhi
        beq sr1                 ; from 344 on, back to 0
        lda xlo
        cmp #<344
        bcc sr1
        lda #0
        sta xlo
        sta xhi
sr1     jsr setx
        jsr animate
stepped jmp loop

title   !scr "two sequences, one routine"
        !byte 0

first   !fill 8, 0              ; each sprite's first pair, as an offset
who     !fill 8, 0              ; 1: animated
seqs    !byte 194, 4, 195, 4, 196, 4, 197, 4 ; the walk: block, frames
        !byte 198, 4, 199, 4, 200, 4, 201, 4, 0 ; 0: back to the first
        !byte 202, 50, 203, 8, 202, 8, 203, 8 ; the wave, from offset 17
        !byte 202, 8, 203, 8, 0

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

; ---- animate: for each sprite whose bit is in `who`, one frame less on its
; ---- shape; when none are left, the next pair of its sequence: a block for
; ---- the pointer and the frames it stays. A block of 0 sends the sprite
; ---- back to the first pair of its sequence, at first,x
animate ldx #7
an1     lda who,x
        beq an3                 ; not animated
        dec tim,x
        bne an3                 ; the same shape a while longer
        ldy seq,x
        iny                     ; the next pair
        iny
        lda seqs,y
        bne an2
        ldy first,x             ; the end: back to the first
an2     tya
        sta seq,x
        lda seqs,y              ; the block...
        sta POINTERS,x
        lda seqs+1,y            ; ...and how long it stays
        sta tim,x
an3     dex
        bpl an1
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
