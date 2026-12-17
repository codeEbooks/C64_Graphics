; wave.asm -- chapter 16: eight balls in a wave: ball n's Y is sine(phase + 32
; n), from a table of 256 bytes that gen16.py computed; the phase moves on 4
; every frame, a whole wave in 64 frames.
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
        ldx #7
wv0     lda #192
        sta POINTERS,x
        lda colours,x
        sta SP0COL,x
        dex
        bpl wv0
        ldx #15
wv1     lda places,x            ; X, and a first Y
        sta SP0X,x
        dex
        bpl wv1
        lda #%11000000          ; the ninth bits of X
        sta MSIGX
        lda #0
        sta phase
        jsr place
        lda #%11111111
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    jsr frame
step    lda phase
        clc
        adc #4
        sta phase
        jsr place
stepped jmp loop

; ---- place: ball n's Y = sine(phase + 32 n), for the eight; X stays
place   ldx #14                 ; 2 n: sprite 7 first
pl1     txa
        asl                     ; 2 n x 16 = 32 n
        asl
        asl
        asl
        clc
        adc phase
        tay                     ; the ball's place in the table
        lda sine,y
        sta SP0Y,x
        dex
        dex
        bpl pl1
        rts

title   !scr "eight balls, one table of 256 bytes"
        !byte 0
places  !byte <36, 130, <76, 130, <116, 130, <156, 130
        !byte <196, 130, <236, 130, <276, 130, <316, 130
colours !byte 1, 7, 3, 13, 15, 10, 14, 5

; ---- sine: 130 + 48 x sin(2 pi i / 256), rounded, i = 0-255 (gen16.py)
sine    !byte $82, $83, $84, $86, $87, $88, $89, $8a, $8b, $8d, $8e, $8f, $90, $91, $92, $93
        !byte $94, $95, $97, $98, $99, $9a, $9b, $9c, $9d, $9e, $9f, $a0, $a0, $a1, $a2, $a3
        !byte $a4, $a5, $a6, $a6, $a7, $a8, $a9, $a9, $aa, $ab, $ab, $ac, $ac, $ad, $ad, $ae
        !byte $ae, $af, $af, $b0, $b0, $b0, $b1, $b1, $b1, $b1, $b1, $b2, $b2, $b2, $b2, $b2
        !byte $b2, $b2, $b2, $b2, $b2, $b2, $b1, $b1, $b1, $b1, $b1, $b0, $b0, $b0, $af, $af
        !byte $ae, $ae, $ad, $ad, $ac, $ac, $ab, $ab, $aa, $a9, $a9, $a8, $a7, $a6, $a6, $a5
        !byte $a4, $a3, $a2, $a1, $a0, $a0, $9f, $9e, $9d, $9c, $9b, $9a, $99, $98, $97, $95
        !byte $94, $93, $92, $91, $90, $8f, $8e, $8d, $8b, $8a, $89, $88, $87, $86, $84, $83
        !byte $82, $81, $80, $7e, $7d, $7c, $7b, $7a, $79, $77, $76, $75, $74, $73, $72, $71
        !byte $70, $6f, $6d, $6c, $6b, $6a, $69, $68, $67, $66, $65, $64, $64, $63, $62, $61
        !byte $60, $5f, $5e, $5e, $5d, $5c, $5b, $5b, $5a, $59, $59, $58, $58, $57, $57, $56
        !byte $56, $55, $55, $54, $54, $54, $53, $53, $53, $53, $53, $52, $52, $52, $52, $52
        !byte $52, $52, $52, $52, $52, $52, $53, $53, $53, $53, $53, $54, $54, $54, $55, $55
        !byte $56, $56, $57, $57, $58, $58, $59, $59, $5a, $5b, $5b, $5c, $5d, $5e, $5e, $5f
        !byte $60, $61, $62, $63, $64, $64, $65, $66, $67, $68, $69, $6a, $6b, $6c, $6d, $6f
        !byte $70, $71, $72, $73, $74, $75, $76, $77, $79, $7a, $7b, $7c, $7d, $7e, $80, $81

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
