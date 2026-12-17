; floor.asm -- chapter 17: two balls fall 4 pixels a frame. Ball 0 falls onto a
; floor of reversed spaces, ball 1 onto a multicolour ground whose glyph has
; three rows of the pair 01, grass, over five of 10, earth. Once a frame $D01F
; is read; a ball whose bit is set stops where it is. When both have stopped,
; their Y and the frames are printed.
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
        lda #<$2000             ; the ROM's glyphs to the RAM (chapter 9)...
        sta $fd
        lda #>$2000
        sta $fe
        jsr copyrom
        ldx #15                 ; ...and glyphs 64 and 65, ground and earth, of our own
gr1     lda ground,x
        sta $2200,x
        dex
        bpl gr1
        lda #0
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #1
        sta ink
        jsr cls
        lda #$15                ; $0400, ROM set 1
        sta MEMPTR
        lda #$18                ; the screen at $0400, the glyphs at $2000
        sta MEMPTR
        lda #%00011000          ; multicolour, 40 columns
        sta CTRL2
        lda #5                  ; the pair 01
        sta BG1
        lda #9                  ; the pair 10
        sta BG2
        lda #<title
        sta $fb
        lda #>title
        sta $fc
        ldx #1
        ldy #1
        jsr print
        lda #<lrock
        sta $fb
        lda #>lrock
        sta $fc
        ldx #3
        ldy #1
        jsr print
        lda #<lgrass
        sta $fb
        lda #>lgrass
        sta $fc
        ldx #4
        ldy #1
        jsr print
        lda #<lframes
        sta $fb
        lda #>lframes
        sta $fc
        ldx #6
        ldy #1
        jsr print
        ldx #10                 ; row 18 and the rows under it: rock...
fl0     lda #160
        sta SCREEN+722,x
        sta SCREEN+762,x
        lda #3
        sta COLRAM+722,x
        sta COLRAM+762,x
        dex
        bpl fl0
        ldx #10                 ; ...and ground, in multicolour
fl1     lda #64
        sta SCREEN+736,x
        lda #65                 ; under it, earth
        sta SCREEN+776,x
        lda #8                  ; multicolour
        sta COLRAM+736,x
        sta COLRAM+776,x
        dex
        bpl fl1
        lda #192                ; ball 0: X 60, Y 110
        sta POINTERS+0
        lda #60
        sta SP0X+0
        lda #110
        sta SP0Y+0
        lda #1
        sta SP0COL+0
        lda #192                ; ball 1: X 180, Y 110
        sta POINTERS+1
        lda #180
        sta SP0X+2
        lda #110
        sta SP0Y+2
        lda #7
        sta SP0COL+1
        lda #0
        sta MSIGX               ; no ninth bits
        lda #%00000011
        sta SPENA
        lda #110
        sta ypos
        sta ypos+1
        lda #1
        sta moving
        sta moving+1
        lda #0
        sta k                   ; the frames
        jsr frame
        lda SBCOLL              ; emptied: what came before
loop    jsr frame
step    lda SBCOLL              ; once a frame, and kept
        sta hits
        ldx #1                  ; ball 1, then ball 0
fa1     lda moving,x
        beq fa3                 ; stopped already
        lda hits
        and ballbit,x
        beq fa2
        lda #0                  ; its bit: it met the floor, and stops
        sta moving,x
        beq fa3
fa2     lda ypos,x              ; no bit: 4 pixels further down
        clc
        adc #4
        sta ypos,x
        txa
        asl
        tay                     ; 2 n: its Y register
        lda ypos,x
        sta SP0Y,y
fa3     dex
        bpl fa1
        inc k
stepped lda moving
        ora moving+1
        bne loop                ; until both have stopped
        ldx #3
        ldy #21
        jsr at
        ldy #0
        lda ypos+0
        jsr dec3
        ldx #4
        ldy #21
        jsr at
        ldy #0
        lda ypos+1
        jsr dec3
        ldx #6
        ldy #9
        jsr at
        ldy #0
        lda k
        jsr dec3
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

title   !scr "two floors, stopped by $d01f"
        !byte 0
lrock   !scr "ball 0 on rock:   y"
        !byte 0
lgrass  !scr "ball 1 on grass:  y"
        !byte 0
lframes !scr "frames: "
        !byte 0
ballbit !byte %00000001, %00000010 ; ball 0's bit, ball 1's
ground  !byte $55, $55, $55, $aa, $aa, $aa, $aa, $aa ; grass in 01, earth in 10
        !byte $aa, $aa, $aa, $aa, $aa, $aa, $aa, $aa ; earth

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

; ---- copyrom: the ROM's set 1, 2 KB from $D000, to the RAM at ($fd/$fe).
; ---- No interrupt may come while the ROM is in: the I/O chips are out
copyrom php                     ; the interrupt flag, as it is...
        sei                     ; ...then off
        lda $01
        pha
        and #%11111011          ; CHAREN to 0: the character ROM at $D000
        sta $01
        lda #<$d000
        sta $fb
        lda #>$d000
        sta $fc
        ldx #8                  ; 8 pages: 256 glyphs of 8 bytes
        ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        bne -
        inc $fc                 ; the next page, in both
        inc $fe
        dex
        bne -
        pla                     ; $01 as it was: the I/O back
        sta $01
        plp                     ; and the interrupt flag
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
