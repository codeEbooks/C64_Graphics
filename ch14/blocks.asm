; blocks.asm -- chapter 14: eight sprites, each with its own pointer, showing
; the eight frames of a wheel, blocks 200-207; every 8th frame each pointer
; moves on one block, 207 back to 200, and the wheels turn. Under each wheel,
; its pointer. Eight colours on black, from the brightest to the darkest.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; block 192: the balloon, then the solid block
WHEELS  = $3200                 ; blocks 200-207: the wheel's eight frames
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; viewer: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
n       = $0c                   ; the sprite being printed
rest    = $0d                   ; dec3: what is left of the number
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; parked: the phase
cnt     = $10                   ; parked: passes of the loop, $10/$11
xlo     = $12                   ; move: X, nine bits, $12/$13
xhi     = $13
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
        lda #<title
        sta $fb
        lda #>title
        sta $fc
        ldx #2
        ldy #1
        jsr print
        ldx #7                  ; sprite n: block 200 + n, its colour, its place
setp    txa                     ; the pointer: which block,
        ora #200                ; 200 + n
        sta POINTERS,x
        lda colours,x           ; the colour: $d027 + n
        sta SP0COL,x
        dex
        bpl setp
        ldx #15                 ; X and Y: $d000 + 2n and $d001 + 2n
setxy   lda places,x
        sta SP0X,x
        dex
        bpl setxy
        lda #%11000000          ; the ninth bits of X
        sta MSIGX
        lda #%11111111          ; on
        sta SPENA
        jsr numbers
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    lda #8                  ; 8 frames...
        sta wait
lwait   jsr frame
        dec wait
        bne lwait
step    ldx #7                  ; ...then every pointer one block on
stp1    lda POINTERS,x
        clc
        adc #1
        and #%00000111          ; 207 + 1 = 208: back to 200
        ora #200
        sta POINTERS,x
        dex
        bpl stp1
        jsr numbers
stepped jmp loop

title   !scr "eight sprites, eight pointers"
        !byte 0
places  !byte <32, 100, <72, 100, <112, 100, <152, 100
        !byte <192, 100, <232, 100, <272, 100, <312, 100
colours !byte 1, 7, 3, 5, 14, 4, 2, 9
cols    !byte 1, 6, 11, 16, 21, 26, 31, 36

numbers ldx #0                  ; the eight values at POINTERS, under the sprites
num1    stx n
        ldy cols,x
        ldx #10
        jsr at
        ldx n
        lda POINTERS,x
        ldy #0
        jsr dec3
        ldx n
        inx
        cpx #8
        bne num1
        rts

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

; ---- frame: waits for line 251, the lower border, and for its end (chapter 13)
frame   lda #251
frw1    cmp RASTER
        bne frw1
frw2    cmp RASTER
        beq frw2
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

; ---- the shapes, made by tools/sprites.py from shapes.txt and wheels.txt
        * = SHAPES
        !binary "shapes.bin"
        * = WHEELS
        !binary "wheels.bin"
