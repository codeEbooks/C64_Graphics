; boxes.asm -- chapter 17: four pairs of balls: deep in each other, edge to
; edge, corner to corner, and one above the other with a gap. Every frame $D01E
; is read once, and two box tests run on the four pairs: the sprite's own box,
; 24 x 21, and a smaller one, 12 x 12. Under each pair, yes or no for each of
; the three.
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
        lda #<lpair0
        sta $fb
        lda #>lpair0
        sta $fc
        ldx #15
        ldy #1
        jsr print
        lda #<lpair1
        sta $fb
        lda #>lpair1
        sta $fc
        ldx #15
        ldy #9
        jsr print
        lda #<lpair2
        sta $fb
        lda #>lpair2
        sta $fc
        ldx #15
        ldy #17
        jsr print
        lda #<lpair3
        sta $fb
        lda #>lpair3
        sta $fc
        ldx #15
        ldy #25
        jsr print
        lda #<lchip
        sta $fb
        lda #>lchip
        sta $fc
        ldx #17
        ldy #33
        jsr print
        lda #<lbig
        sta $fb
        lda #>lbig
        sta $fc
        ldx #18
        ldy #33
        jsr print
        lda #<lsmall
        sta $fb
        lda #>lsmall
        sta $fc
        ldx #19
        ldy #33
        jsr print
        lda #192                ; ball 0: X 36, Y 100
        sta POINTERS+0
        lda #36
        sta SP0X+0
        lda #100
        sta SP0Y+0
        lda #1
        sta SP0COL+0
        lda #192                ; ball 1: X 44, Y 100
        sta POINTERS+1
        lda #44
        sta SP0X+2
        lda #100
        sta SP0Y+2
        lda #1
        sta SP0COL+1
        lda #192                ; ball 2: X 100, Y 100
        sta POINTERS+2
        lda #100
        sta SP0X+4
        lda #100
        sta SP0Y+4
        lda #1
        sta SP0COL+2
        lda #192                ; ball 3: X 116, Y 100
        sta POINTERS+3
        lda #116
        sta SP0X+6
        lda #100
        sta SP0Y+6
        lda #1
        sta SP0COL+3
        lda #192                ; ball 4: X 164, Y 100
        sta POINTERS+4
        lda #164
        sta SP0X+8
        lda #100
        sta SP0Y+8
        lda #1
        sta SP0COL+4
        lda #192                ; ball 5: X 177, Y 113
        sta POINTERS+5
        lda #177
        sta SP0X+10
        lda #113
        sta SP0Y+10
        lda #1
        sta SP0COL+5
        lda #192                ; ball 6: X 228, Y 100
        sta POINTERS+6
        lda #228
        sta SP0X+12
        lda #100
        sta SP0Y+12
        lda #1
        sta SP0COL+6
        lda #192                ; ball 7: X 228, Y 119
        sta POINTERS+7
        lda #228
        sta SP0X+14
        lda #119
        sta SP0Y+14
        lda #1
        sta SP0COL+7
        lda #0
        sta MSIGX               ; no ninth bits
        lda #%11111111
        sta SPENA
        jsr frame
        lda SSCOLL              ; emptied: what came before
        lda #50                 ; 50 frames
        sta left
        lda #0
        sta left+1
loop    jsr frame
step    lda SSCOLL              ; the chip: once a frame
        sta chip
box     lda #24                 ; the sprite's own box
        sta wide
        lda #21
        sta high
        jsr boxes
        sta big
half    lda #12                 ; a smaller box
        sta wide
        lda #12
        sta high
        jsr boxes
        sta small
boxed   nop
        dec left
        bne loop
        dec left+1
        bpl loop
; ---- the answers: yes or no under each pair, three rows
        ldx #3
an1     stx k
        lda chip                ; the chip: both bits of the pair
        and chipbits,x
        cmp chipbits,x
        jsr yesno
        ldx #17
        jsr answer
        ldx k
        lda big
        and pairbit,x
        cmp pairbit,x
        jsr yesno
        ldx #18
        jsr answer
        ldx k
        lda small
        and pairbit,x
        cmp pairbit,x
        jsr yesno
        ldx #19
        jsr answer
        ldx k
        dex
        bpl an1
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- yesno: Z set (equal) -> the text yes, else no, in $fb/$fc
yesno   beq yn1
        lda #<no
        sta $fb
        lda #>no
        sta $fc
        rts
yn1     lda #<yes
        sta $fb
        lda #>yes
        sta $fc
        rts

; ---- answer: the text at $fb/$fc on row X, under pair k
answer  ldy k
        lda pcol,y
        tay
        jmp print

title   !scr "four pairs: $d01e, and two boxes"
        !byte 0
lpair0  !scr "deep"
        !byte 0
lpair1  !scr "edge"
        !byte 0
lpair2  !scr "corner"
        !byte 0
lpair3  !scr "apart"
        !byte 0
lchip   !scr "$d01e"
        !byte 0
lbig    !scr "24 x 21"
        !byte 0
lsmall  !scr "12 x 12"
        !byte 0
yes     !scr "yes"
        !byte 0
no      !scr "no "
        !byte 0
chipbits !byte %00000011, %00001100, %00110000, %11000000 ; the pair's two sprites
pcol    !byte 1, 9, 17, 25      ; each pair's column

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

; ---- boxes: for each pair, sprites 2k and 2k + 1, do their boxes meet?
; ---- They do if X differs by less than `wide` and Y by less than `high`.
; ---- A: a bit for each pair that met, pair 0 in bit 0
boxes   lda #0
        sta found
        ldx #3                  ; pair 3 first
bx1     txa
        asl
        asl
        tay                     ; 4 k: sprite 2k's X register, from $d000
        lda SP0X,y
        sec
        sbc SP0X+2,y            ; X of one less X of the other...
        bcs bx2
        eor #$ff                ; ...and if that went below 0, 0 less it
        adc #1
bx2     cmp wide
        bcs bx4                 ; too far apart across
        lda SP0Y,y
        sec
        sbc SP0Y+2,y            ; the same with Y
        bcs bx3
        eor #$ff
        adc #1
bx3     cmp high
        bcs bx4                 ; too far apart up and down
        lda found
        ora pairbit,x           ; the boxes meet
        sta found
bx4     dex
        bpl bx1
        lda found
        rts
pairbit !byte %0001, %0010, %0100, %1000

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
