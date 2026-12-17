; when.asm -- chapter 17: two balls that share pixels on lines 143-146. In frame
; n, n from 0 to 39, $D01E is read at line 120 + n and kept, then read again at
; line 252, after the frame routine, and kept. Each read empties the register;
; the bit comes back only when the beam draws a pixel the two share. The two
; rows of results are printed, a digit a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; block 192: the ball
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
ink     = $0b                   ; cls: the colour of every cell
rest    = $0d                   ; dec3: what is left of the number
hits    = $10                   ; $D01E or $D01F, read once
second  = $11                   ; twice: the second read
left    = $12                   ; frames left to run, 16 bits
k       = $14                   ; when: the frame, 0-39
bx      = $15                   ; tiles: the ball's X...
by      = $16                   ; ...its Y...
dir     = $17                   ; ...and its way: 1 right, $ff left
row     = $18                   ; tiles: a cell's row...
col     = $19                   ; ...and its column
ypos    = $1a                   ; floor: the two balls' Y, $1a-$1b
moving  = $1c                   ; floor: 1 while ball n falls, $1c-$1d
nirq    = $20                   ; irq: the interrupts in this frame
count   = $21                   ; irq: all the interrupts, 16 bits
lines   = $28                   ; irq: the line of each, $28-$2d
wide    = $30                   ; boxes: the box's width...
high    = $31                   ; ...and height
found   = $32                   ; boxes: a bit for each pair that met
chip    = $33                   ; boxes: $D01E
big     = $34                   ; boxes: the sprite's own boxes
small   = $35                   ; boxes: the smaller ones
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
        lda #<lfirst
        sta $fb
        lda #>lfirst
        sta $fc
        ldx #3
        ldy #0
        jsr print
        lda #<lruler
        sta $fb
        lda #>lruler
        sta $fc
        ldx #4
        ldy #0
        jsr print
        lda #<lthen
        sta $fb
        lda #>lthen
        sta $fc
        ldx #7
        ldy #0
        jsr print
        lda #192                ; ball 0: X 160, Y 128
        sta POINTERS+0
        lda #160
        sta SP0X+0
        lda #128
        sta SP0Y+0
        lda #1
        sta SP0COL+0
        lda #192                ; ball 1: X 171, Y 139
        sta POINTERS+1
        lda #171
        sta SP0X+2
        lda #139
        sta SP0Y+2
        lda #1
        sta SP0COL+1
        lda #0
        sta MSIGX               ; no ninth bits
        lda #%00000011
        sta SPENA
        jsr frame
        lda SSCOLL              ; emptied: what came before
        ldx #0
scan    stx k
        txa
        clc
        adc #120                ; line 120 + n
wait    cmp RASTER
        bne wait
read    lda SSCOLL              ; the first read, early in the line
        ldx k
        sta atline,x
        jsr frame               ; line 251, and its end
read2   lda SSCOLL              ; the second
        ldx k
        sta at252,x
        inx
        cpx #40
        bne scan
        ldx #5
        ldy #0
        jsr at
        ldy #0
atlp    lda atline,y            ; the low four bits, as a digit
        and #$0f
        tax
        lda hexdig,x
        sta ($fd),y
        iny
        cpy #40
        bne atlp
        ldx #8
        ldy #0
        jsr at
        ldy #0
at2p    lda at252,y             ; the low four bits, as a digit
        and #$0f
        tax
        lda hexdig,x
        sta ($fd),y
        iny
        cpy #40
        bne at2p
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

title   !scr "when the bit comes: 40 frames"
        !byte 0
lfirst  !scr "$d01e read at line 120 + n, frame n:"
        !byte 0
lruler  !scr "0123456789012345678901234567890123456789"
        !byte 0
lthen   !scr "then read again at line 252:"
        !byte 0
atline  !fill 40, 0             ; the first read of each frame
at252   !fill 40, 0             ; the second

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

; ---- the ball, made by tools/sprites.py from shapes.txt
        * = SHAPES
        !binary "shapes.bin"
