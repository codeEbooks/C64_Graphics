; irq.asm -- chapter 17: two balls that touch; the collision interrupt, and the
; main loop reads $D01E at line 252: one interrupt a frame, on the first line
; the balls share. Each interrupt turns the border white, or blue after a white
; one, from where the beam is, and keeps its line; at line 252 the border is
; grey again. For 100 frames the count and the lines are printed.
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
        lda #<lcount
        sta $fb
        lda #>lcount
        sta $fc
        ldx #3
        ldy #1
        jsr print
        lda #<lthis
        sta $fb
        lda #>lthis
        sta $fc
        ldx #5
        ldy #1
        jsr print
        lda #192                ; ball 0: X 150, Y 140
        sta POINTERS+0
        lda #150
        sta SP0X+0
        lda #140
        sta SP0Y+0
        lda #1
        sta SP0COL+0
        lda #192                ; ball 1: X 160, Y 146
        sta POINTERS+1
        lda #160
        sta SP0X+2
        lda #146
        sta SP0Y+2
        lda #1
        sta SP0COL+1
        lda #0
        sta MSIGX               ; no ninth bits
        lda #%00000011
        sta SPENA
        lda #<irq               ; the KERNAL jumps through $0314 (chapter 19)
        sta $0314
        lda #>irq
        sta $0315
        lda #0
        sta nirq
        sta count
        sta count+1
        jsr frame
        lda SSCOLL              ; emptied: what came before
        lda #%00000100          ; bit 2: the sprite-sprite interrupt...
        sta IMR                 ; ...on
        lda #$ff
        sta IRR                 ; nothing waiting
        cli
        lda #100                ; 100 frames
        sta left
        lda #0
        sta left+1
loop    jsr frame               ; line 251, and its end
grey    lda #12
        sta BORDER              ; the border grey again
        lda SSCOLL              ; empty: the next collision interrupts
        jsr show
        lda #0
        sta nirq
        dec left
        bne loop
        dec left+1
        bpl loop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop2   jsr frame               ; the same, without printing
        lda #12
        sta BORDER              ; the border grey again
        lda SSCOLL              ; empty: the next collision interrupts
        lda #0
        sta nirq
        jmp loop2

; ---- the handler: the KERNAL has saved A, X and Y
irq     lda nirq                ; the border white, blue, white...: from here
        and #1
        tax
        lda irqink,x
        sta BORDER
        ldx nirq
        cpx #6
        bcs ir1                 ; room for 6 lines
        lda RASTER
        sta lines,x             ; the line, in this frame
        inc nirq
ir1     inc count
        bne ir2
        inc count+1
ir2     lda #%00000100
        sta IRR                 ; bit 2 acknowledged
        jmp $ea81               ; the KERNAL: Y, X, A back, and RTI

; ---- show: the count, and this frame's lines, on rows 3 and 6
show    lda count
        sta $02
        lda count+1
        sta $03
        ldx #3
        ldy #20
        jsr at
        jsr dec16
        ldx #6
        ldy #0
        jsr at
        ldy #39
        lda #$20                ; the row emptied...
sh1     sta ($fd),y
        dey
        bpl sh1
        ldy #1                  ; ...and a line every five cells
        ldx #0
sh2     cpx nirq
        beq sh3
        lda lines,x
        stx k
        jsr dec3
        iny
        iny
        ldx k
        inx
        bne sh2
sh3     rts

title   !scr "the interrupt, $d01e read at line 252"
        !byte 0
lcount  !scr "interrupts so far:"
        !byte 0
lthis   !scr "this frame, on lines:"
        !byte 0
irqink  !byte 1, 6              ; the border after an even interrupt, an odd one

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

; ---- dec3: A, 0-255, as three digits at ($fd/$fe) + Y; Y moves on three
dec3    ldx #$2f                ; the screen code of "0", less one
d3h     inx                     ; hundreds: subtract until it goes below 0...
        sec
        sbc #100
        bcs d3h
        adc #100                ; ...and add back the one too many
        sta rest
        txa
        sta ($fd),y
        iny
        lda rest
        ldx #$2f
d3t     inx                     ; tens, the same way
        sec
        sbc #10
        bcs d3t
        adc #10
        sta rest
        txa
        sta ($fd),y
        iny
        lda rest                ; units
        ora #$30
        sta ($fd),y
        iny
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
