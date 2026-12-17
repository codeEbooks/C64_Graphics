; tiles.asm -- chapter 17: a ball walks one pixel a frame on platforms of
; reversed spaces. Every frame it looks at the cell ahead of it, level with its
; middle: a reversed space there is a wall, and it turns. Then at the cell under
; its foot, 2 pixels further down: a reversed space there is a floor, and the
; ball stands on its top line; anything else, and it falls 2 pixels. The cells
; it stood on turn yellow, the cells it turned at red.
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
        ldx #0                  ; the level: runs of reversed spaces
lv1     lda runs,x              ; the row...
        bmi lv3                 ; ($ff: the end)
        sta row
        lda runs+1,x            ; ...the first column...
        sta col
        lda runs+2,x            ; ...and how many
        sta k
        stx rest
lv2     ldx row
        ldy col
        jsr at
        ldy #0
        lda #160
        sta ($fd),y
        ldx row
        ldy col
        jsr atcol
        ldy #0
        lda #12
        sta ($fd),y
        inc col
        dec k
        bne lv2
        ldx rest
        inx
        inx
        inx
        bne lv1
lv3     nop
        lda #192                ; ball 0: X 48, Y 103
        sta POINTERS+0
        lda #48
        sta SP0X+0
        lda #103
        sta SP0Y+0
        lda #1
        sta SP0COL+0
        lda #0
        sta MSIGX               ; no ninth bits
        lda #%00000001
        sta SPENA
        lda #48
        sta bx
        lda #103
        sta by
        lda #1                  ; to the right
        sta dir
        lda #194                ; 450 frames
        sta left
        lda #1
        sta left+1
loop    jsr frame
step    lda by                  ; across: the cell ahead, level with the middle
        sec
        sbc #40                 ; Y + 1 + 10 - 51: the middle's line, in the window
        lsr
        lsr
        lsr
        sta row
        lda dir
        bmi tl1
        lda bx                  ; right: the next X, + the right edge
        clc
        adc #1+19
        jmp tl2
tl1     lda bx                  ; left: the next X, + the left edge
        clc
        adc #3-1
tl2     sec
        sbc #24                 ; the window's first column is X 24
        lsr
        lsr
        lsr
        sta col
        jsr look
        bne tl3
        lda dir                 ; a wall: the other way...
        eor #$ff
        clc
        adc #1
        sta dir
        lda #2                  ; ...and the wall red
        jsr paint
        jmp tl4
tl3     lda bx                  ; no wall: one pixel on
        clc
        adc dir
        sta bx
tl4     lda by                  ; down: the cell under the foot, if it fell
        clc
        adc #2+1+18-51
        lsr
        lsr
        lsr
        sta row
        lda bx
        sec
        sbc #24-11              ; X + 11 - 24: the foot's column
        lsr
        lsr
        lsr
        sta col
        jsr look
        bne tl5
        lda row                 ; a floor: stand on its top line
        asl
        asl
        asl
        clc
        adc #51-1-18-1
        sta by
        lda #7                  ; and the cell yellow
        jsr paint
        jmp tl6
tl5     lda by                  ; no floor: fall
        clc
        adc #2
        sta by
tl6     lda bx                  ; to the chip
        sta SP0X
        lda by
        sta SP0Y
stepped nop
        dec left
        bne rf1
        dec left+1
        bmi rf2
rf1     jmp loop
rf2     nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- look: Z set if the cell at row, col is a reversed space
look    ldx row
        ldy col
        jsr at
        ldy #0
        lda ($fd),y
        cmp #160
        rts

; ---- paint: the cell at row, col in the colour in A
paint   pha
        ldx row
        ldy col
        jsr atcol
        ldy #0
        pla
        sta ($fd),y
        rts

; ---- atcol: the Color RAM cell at row X, column Y -> ($fd/$fe)
atcol   tya
        clc
        adc rowlo,x
        sta $fd
        lda colhi,x
        adc #0
        sta $fe
        rts

title   !scr "the cell under the foot, the cell ahead"
        !byte 0
runs    !byte 9, 3, 12          ; row 9, columns 3-14
        !byte 15, 7, 22         ; row 15, columns 7-28
        !byte 21, 1, 29         ; row 21, columns 1-29
        !byte 11, 28, 1         ; a wall at column 28
        !byte 12, 28, 1
        !byte 13, 28, 1
        !byte 14, 28, 1
        !byte 17, 1, 1          ; a wall at column 1
        !byte 18, 1, 1
        !byte 19, 1, 1
        !byte 20, 1, 1
        !byte 17, 29, 1         ; a wall at column 29
        !byte 18, 29, 1
        !byte 19, 29, 1
        !byte 20, 29, 1
        !byte $ff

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
