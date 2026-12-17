; slots.asm -- chapter 12: five discs in five colours, 365 spans, every wide
; pixel through mcpen, which finds the colour a place in its cell. The monitor
; stops at draw and draw_end.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BITMAP  = $2000
; ---- zero page
xl      = $02                   ; plot: X, 0-319, low byte...
xh      = $03                   ; ...and high byte
yy      = $04                   ; plot: Y, 0-199
x0l     = $05                   ; line: from (x0, y0)...
x0h     = $06
y0      = $07
x1l     = $08                   ; ...to (x1, y1)
x1h     = $09
y1      = $0a
dxl     = $0b                   ; line: |x1 - x0|
dxh     = $0c
dy      = $0d                   ; line: |y1 - y0|
errl    = $0e                   ; line: the error
errh    = $0f
sx      = $10                   ; line: the step in X, 1 or -1
sy      = $11                   ; line: the step in Y, 1 or -1
cntl    = $12                   ; line: the pixels still to go
cnth    = $13
xbl     = $14                   ; span: the right end
xbh     = $15
cells   = $16                   ; span: cells from the left end to the right
lmask   = $17                   ; span: the left end's byte
rmask   = $18                   ; span: the right end's byte
cxl     = $19                   ; circle: the centre...
cxh     = $1a
cy      = $1b
rad     = $1c                   ; ...and the radius
cu      = $1d                   ; circle: the point (u, v) of the octant
cv      = $1e
du      = $1f                   ; circle: the offsets of the four points
dv      = $20
dl      = $21                   ; circle: the midpoint's decision, signed
dh      = $22
tmp     = $23
ink     = $24                   ; colour: the screen byte, ink and paper
tix     = $25                   ; btext: the next character
src     = $26                   ; btext: the glyph in the ROM, $26/$27
cptr    = $28                   ; colour: the cell in the screen, $28/$29
ptr     = $fb                   ; plot: the byte in the bitmap, $fb/$fc
txt     = $fd                   ; btext: the text, $fd/$fe
pen4    = $2a                   ; mcplot: the pen, its pair four times
ccol    = $2b                   ; mcpen: the cell in Color RAM, $2b/$2c
bgc     = $2d                   ; mcpen: the background, $D021's colour
pdat    = $2e                   ; the table of spans, $2e/$2f
brow    = $30                   ; block: the first row...
bcol    = $31                   ; ...and the first column
scrb    = $32                   ; block: the screen byte...
colb    = $33                   ; ...and Color RAM
kk      = $34                   ; pairs: the block, 0-15
rows7   = $35                   ; block: the rows still to do
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #0                  ; the background, pair 00: 0
        sta BACKGROUND
        lda #11
        sta BORDER
        lda #$00                ; pairs 01 and 10: 0 and 0
        ldx #0                  ; pair 11: 0
        jsr mcon
        lda #0                  ; mcpen's background
        sta bgc
        lda #0
        sta xh
        lda #<discs
        sta pdat
        lda #>discs
        sta pdat+1
draw0   jsr draw
draw_end nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- the discs: Y, first X, last X, colour
; disc 0: centre (80, 72), colour 2
discs   !byte 36, 80, 80, 2, 37, 76, 84, 2, 38, 74, 86, 2, 39, 73, 87, 2
        !byte 40, 72, 88, 2, 41, 71, 89, 2, 42, 70, 90, 2, 43, 69, 91, 2
        !byte 44, 69, 91, 2, 45, 68, 92, 2, 46, 68, 92, 2, 47, 67, 93, 2
        !byte 48, 67, 93, 2, 49, 66, 94, 2, 50, 66, 94, 2, 51, 65, 95, 2
        !byte 52, 65, 95, 2, 53, 65, 95, 2, 54, 64, 96, 2, 55, 64, 96, 2
        !byte 56, 64, 96, 2, 57, 64, 96, 2, 58, 63, 97, 2, 59, 63, 97, 2
        !byte 60, 63, 97, 2, 61, 63, 97, 2, 62, 63, 97, 2, 63, 63, 97, 2
        !byte 64, 62, 98, 2, 65, 62, 98, 2, 66, 62, 98, 2, 67, 62, 98, 2
        !byte 68, 62, 98, 2, 69, 62, 98, 2, 70, 62, 98, 2, 71, 62, 98, 2
        !byte 72, 62, 98, 2, 73, 62, 98, 2, 74, 62, 98, 2, 75, 62, 98, 2
        !byte 76, 62, 98, 2, 77, 62, 98, 2, 78, 62, 98, 2, 79, 62, 98, 2
        !byte 80, 62, 98, 2, 81, 63, 97, 2, 82, 63, 97, 2, 83, 63, 97, 2
        !byte 84, 63, 97, 2, 85, 63, 97, 2, 86, 63, 97, 2, 87, 64, 96, 2
        !byte 88, 64, 96, 2, 89, 64, 96, 2, 90, 64, 96, 2, 91, 65, 95, 2
        !byte 92, 65, 95, 2, 93, 65, 95, 2, 94, 66, 94, 2, 95, 66, 94, 2
        !byte 96, 67, 93, 2, 97, 67, 93, 2, 98, 68, 92, 2, 99, 68, 92, 2
        !byte 100, 69, 91, 2, 101, 69, 91, 2, 102, 70, 90, 2, 103, 71, 89, 2
        !byte 104, 72, 88, 2, 105, 73, 87, 2, 106, 74, 86, 2, 107, 76, 84, 2
        !byte 108, 80, 80, 2
; disc 1: centre (93, 91), colour 5
        !byte 55, 93, 93, 5, 56, 89, 97, 5, 57, 87, 99, 5, 58, 86, 100, 5
        !byte 59, 85, 101, 5, 60, 84, 102, 5, 61, 83, 103, 5, 62, 82, 104, 5
        !byte 63, 82, 104, 5, 64, 81, 105, 5, 65, 81, 105, 5, 66, 80, 106, 5
        !byte 67, 80, 106, 5, 68, 79, 107, 5, 69, 79, 107, 5, 70, 78, 108, 5
        !byte 71, 78, 108, 5, 72, 78, 108, 5, 73, 77, 109, 5, 74, 77, 109, 5
        !byte 75, 77, 109, 5, 76, 77, 109, 5, 77, 76, 110, 5, 78, 76, 110, 5
        !byte 79, 76, 110, 5, 80, 76, 110, 5, 81, 76, 110, 5, 82, 76, 110, 5
        !byte 83, 75, 111, 5, 84, 75, 111, 5, 85, 75, 111, 5, 86, 75, 111, 5
        !byte 87, 75, 111, 5, 88, 75, 111, 5, 89, 75, 111, 5, 90, 75, 111, 5
        !byte 91, 75, 111, 5, 92, 75, 111, 5, 93, 75, 111, 5, 94, 75, 111, 5
        !byte 95, 75, 111, 5, 96, 75, 111, 5, 97, 75, 111, 5, 98, 75, 111, 5
        !byte 99, 75, 111, 5, 100, 76, 110, 5, 101, 76, 110, 5, 102, 76, 110, 5
        !byte 103, 76, 110, 5, 104, 76, 110, 5, 105, 76, 110, 5, 106, 77, 109, 5
        !byte 107, 77, 109, 5, 108, 77, 109, 5, 109, 77, 109, 5, 110, 78, 108, 5
        !byte 111, 78, 108, 5, 112, 78, 108, 5, 113, 79, 107, 5, 114, 79, 107, 5
        !byte 115, 80, 106, 5, 116, 80, 106, 5, 117, 81, 105, 5, 118, 81, 105, 5
        !byte 119, 82, 104, 5, 120, 82, 104, 5, 121, 83, 103, 5, 122, 84, 102, 5
        !byte 123, 85, 101, 5, 124, 86, 100, 5, 125, 87, 99, 5, 126, 89, 97, 5
        !byte 127, 93, 93, 5
; disc 2: centre (88, 123), colour 3
        !byte 87, 88, 88, 3, 88, 84, 92, 3, 89, 82, 94, 3, 90, 81, 95, 3
        !byte 91, 80, 96, 3, 92, 79, 97, 3, 93, 78, 98, 3, 94, 77, 99, 3
        !byte 95, 77, 99, 3, 96, 76, 100, 3, 97, 76, 100, 3, 98, 75, 101, 3
        !byte 99, 75, 101, 3, 100, 74, 102, 3, 101, 74, 102, 3, 102, 73, 103, 3
        !byte 103, 73, 103, 3, 104, 73, 103, 3, 105, 72, 104, 3, 106, 72, 104, 3
        !byte 107, 72, 104, 3, 108, 72, 104, 3, 109, 71, 105, 3, 110, 71, 105, 3
        !byte 111, 71, 105, 3, 112, 71, 105, 3, 113, 71, 105, 3, 114, 71, 105, 3
        !byte 115, 70, 106, 3, 116, 70, 106, 3, 117, 70, 106, 3, 118, 70, 106, 3
        !byte 119, 70, 106, 3, 120, 70, 106, 3, 121, 70, 106, 3, 122, 70, 106, 3
        !byte 123, 70, 106, 3, 124, 70, 106, 3, 125, 70, 106, 3, 126, 70, 106, 3
        !byte 127, 70, 106, 3, 128, 70, 106, 3, 129, 70, 106, 3, 130, 70, 106, 3
        !byte 131, 70, 106, 3, 132, 71, 105, 3, 133, 71, 105, 3, 134, 71, 105, 3
        !byte 135, 71, 105, 3, 136, 71, 105, 3, 137, 71, 105, 3, 138, 72, 104, 3
        !byte 139, 72, 104, 3, 140, 72, 104, 3, 141, 72, 104, 3, 142, 73, 103, 3
        !byte 143, 73, 103, 3, 144, 73, 103, 3, 145, 74, 102, 3, 146, 74, 102, 3
        !byte 147, 75, 101, 3, 148, 75, 101, 3, 149, 76, 100, 3, 150, 76, 100, 3
        !byte 151, 77, 99, 3, 152, 77, 99, 3, 153, 78, 98, 3, 154, 79, 97, 3
        !byte 155, 80, 96, 3, 156, 81, 95, 3, 157, 82, 94, 3, 158, 84, 92, 3
        !byte 159, 88, 88, 3
; disc 3: centre (72, 123), colour 7
        !byte 87, 72, 72, 7, 88, 68, 76, 7, 89, 66, 78, 7, 90, 65, 79, 7
        !byte 91, 64, 80, 7, 92, 63, 81, 7, 93, 62, 82, 7, 94, 61, 83, 7
        !byte 95, 61, 83, 7, 96, 60, 84, 7, 97, 60, 84, 7, 98, 59, 85, 7
        !byte 99, 59, 85, 7, 100, 58, 86, 7, 101, 58, 86, 7, 102, 57, 87, 7
        !byte 103, 57, 87, 7, 104, 57, 87, 7, 105, 56, 88, 7, 106, 56, 88, 7
        !byte 107, 56, 88, 7, 108, 56, 88, 7, 109, 55, 89, 7, 110, 55, 89, 7
        !byte 111, 55, 89, 7, 112, 55, 89, 7, 113, 55, 89, 7, 114, 55, 89, 7
        !byte 115, 54, 90, 7, 116, 54, 90, 7, 117, 54, 90, 7, 118, 54, 90, 7
        !byte 119, 54, 90, 7, 120, 54, 90, 7, 121, 54, 90, 7, 122, 54, 90, 7
        !byte 123, 54, 90, 7, 124, 54, 90, 7, 125, 54, 90, 7, 126, 54, 90, 7
        !byte 127, 54, 90, 7, 128, 54, 90, 7, 129, 54, 90, 7, 130, 54, 90, 7
        !byte 131, 54, 90, 7, 132, 55, 89, 7, 133, 55, 89, 7, 134, 55, 89, 7
        !byte 135, 55, 89, 7, 136, 55, 89, 7, 137, 55, 89, 7, 138, 56, 88, 7
        !byte 139, 56, 88, 7, 140, 56, 88, 7, 141, 56, 88, 7, 142, 57, 87, 7
        !byte 143, 57, 87, 7, 144, 57, 87, 7, 145, 58, 86, 7, 146, 58, 86, 7
        !byte 147, 59, 85, 7, 148, 59, 85, 7, 149, 60, 84, 7, 150, 60, 84, 7
        !byte 151, 61, 83, 7, 152, 61, 83, 7, 153, 62, 82, 7, 154, 63, 81, 7
        !byte 155, 64, 80, 7, 156, 65, 79, 7, 157, 66, 78, 7, 158, 68, 76, 7
        !byte 159, 72, 72, 7
; disc 4: centre (67, 91), colour 1
        !byte 55, 67, 67, 1, 56, 63, 71, 1, 57, 61, 73, 1, 58, 60, 74, 1
        !byte 59, 59, 75, 1, 60, 58, 76, 1, 61, 57, 77, 1, 62, 56, 78, 1
        !byte 63, 56, 78, 1, 64, 55, 79, 1, 65, 55, 79, 1, 66, 54, 80, 1
        !byte 67, 54, 80, 1, 68, 53, 81, 1, 69, 53, 81, 1, 70, 52, 82, 1
        !byte 71, 52, 82, 1, 72, 52, 82, 1, 73, 51, 83, 1, 74, 51, 83, 1
        !byte 75, 51, 83, 1, 76, 51, 83, 1, 77, 50, 84, 1, 78, 50, 84, 1
        !byte 79, 50, 84, 1, 80, 50, 84, 1, 81, 50, 84, 1, 82, 50, 84, 1
        !byte 83, 49, 85, 1, 84, 49, 85, 1, 85, 49, 85, 1, 86, 49, 85, 1
        !byte 87, 49, 85, 1, 88, 49, 85, 1, 89, 49, 85, 1, 90, 49, 85, 1
        !byte 91, 49, 85, 1, 92, 49, 85, 1, 93, 49, 85, 1, 94, 49, 85, 1
        !byte 95, 49, 85, 1, 96, 49, 85, 1, 97, 49, 85, 1, 98, 49, 85, 1
        !byte 99, 49, 85, 1, 100, 50, 84, 1, 101, 50, 84, 1, 102, 50, 84, 1
        !byte 103, 50, 84, 1, 104, 50, 84, 1, 105, 50, 84, 1, 106, 51, 83, 1
        !byte 107, 51, 83, 1, 108, 51, 83, 1, 109, 51, 83, 1, 110, 52, 82, 1
        !byte 111, 52, 82, 1, 112, 52, 82, 1, 113, 53, 81, 1, 114, 53, 81, 1
        !byte 115, 54, 80, 1, 116, 54, 80, 1, 117, 55, 79, 1, 118, 55, 79, 1
        !byte 119, 56, 78, 1, 120, 56, 78, 1, 121, 57, 77, 1, 122, 58, 76, 1
        !byte 123, 59, 75, 1, 124, 60, 74, 1, 125, 61, 73, 1, 126, 63, 71, 1
        !byte 127, 67, 67, 1
        !byte $ff               ; the end

; ---- mcon: every cell's screen byte set to A and its Color RAM to X, the
; ---- bitmap cleared; then the multicolour bitmap mode on
mcon    ldy #0
mcfill  sta SCREEN,y
        sta SCREEN+$100,y
        sta SCREEN+$200,y
        sta SCREEN+$2e8,y
        iny
        bne mcfill
        txa
mccol   sta COLRAM,y
        sta COLRAM+$100,y
        sta COLRAM+$200,y
        sta COLRAM+$2e8,y
        iny
        bne mccol
        jsr clear
        lda #$18                ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #$3b                ; BMM on
        sta CTRL1
        lda #$d8                ; MCM on, 40 columns
        sta CTRL2
        rts

; ---- clear: the 8,000 bytes of the bitmap at $2000 and the 192 after
; ---- them to 0, 32 stores in a loop that runs 256 times
clear   lda #0
fillbm  ldx #0                  ; fill: the same, with the byte in A
clear_l sta $2000,x
        sta $2100,x
        sta $2200,x
        sta $2300,x
        sta $2400,x
        sta $2500,x
        sta $2600,x
        sta $2700,x
        sta $2800,x
        sta $2900,x
        sta $2a00,x
        sta $2b00,x
        sta $2c00,x
        sta $2d00,x
        sta $2e00,x
        sta $2f00,x
        sta $3000,x
        sta $3100,x
        sta $3200,x
        sta $3300,x
        sta $3400,x
        sta $3500,x
        sta $3600,x
        sta $3700,x
        sta $3800,x
        sta $3900,x
        sta $3a00,x
        sta $3b00,x
        sta $3c00,x
        sta $3d00,x
        sta $3e00,x
        sta $3f00,x
        inx
        bne clear_l
        rts

; ---- mcplot: the wide pixel X ($02, 0-159), Y ($04, 0-199) set to the pen in
; ---- $2a: its pair four times, $00, $55, $AA or $FF
mcplot  ldy yy
        ldx xl
        lda xlo,x               ; the cell's first byte...
        clc
        adc ylo,y               ; ...+ the row of cells and the line in the cell
        sta ptr
        lda xhi,x
        adc yhi,y
        sta ptr+1
        ldy #0
        lda (ptr),y
        eor pen4                ; the bits that differ from the pen...
        and xmask,x             ; ...in this pixel's pair only...
        eor (ptr),y             ; ...flipped: the pair becomes the pen's
        sta (ptr),y
        rts

; ---- mcpen: the wide pixel X ($02), Y ($04) in colour $24, 0-15. A cell
; ---- has three places for colours of its own: the screen's high nybble
; ---- (pair 01), its low nybble (10) and Color RAM (11). A place that holds
; ---- the background is free. A colour the cell lacks takes the first free
; ---- place; with none, it takes Color RAM, and all of pair 11 changes
mcpen   lda yy
        lsr
        lsr
        lsr
        tay                     ; the row of cells
        lda xl
        lsr
        lsr                     ; X / 4: the column
        clc
        adc rowlo,y
        sta cptr
        sta ccol                ; the same low byte in Color RAM
        lda rowhi,y
        adc #0
        sta cptr+1
        clc
        adc #$d4                ; $D800 - $0400
        sta ccol+1
        ldy #0
        lda ink
        cmp bgc
        beq pen0                ; the background: pair 00
        lda (cptr),y
        lsr
        lsr
        lsr
        lsr
        cmp ink
        beq pen1                ; the high nybble already: 01
        lda (cptr),y
        and #$0f
        cmp ink
        beq pen2                ; the low nybble: 10
        lda (ccol),y
        and #$0f                ; Color RAM has four bits
        cmp ink
        beq pen3                ; Color RAM: 11
        lda (cptr),y            ; a new colour: the high nybble, if free
        lsr
        lsr
        lsr
        lsr
        cmp bgc
        beq take1
        lda (cptr),y            ; the low nybble, if free
        and #$0f
        cmp bgc
        beq take2
take3   lda ink                 ; Color RAM, free or not
        sta (ccol),y
        jmp pen3
take1   lda (cptr),y
        and #$0f
        ldx ink
        ora hi16,x              ; the colour, four bits up
        sta (cptr),y
        jmp pen1
take2   lda (cptr),y
        and #$f0
        ora ink
        sta (cptr),y
        jmp pen2
pen0    lda #$00
        jmp penset
pen1    lda #$55
        jmp penset
pen2    lda #$aa
        jmp penset
pen3    lda #$ff
penset  sta pen4
        jmp mcplot
; ---- the colours 0-15 in the high nybble
hi16    !for c, 0, 15 { !byte c << 4 }

; ---- draw: spans from the table at ($2e/$2f), four bytes each: Y, the first X,
; ---- the last X, the colour; $FF ends it. Every pixel through mcpen
draw    ldy #0
        lda (pdat),y
        cmp #$ff
        beq drawn
        sta yy
        iny
        lda (pdat),y
        sta xl
        iny
        lda (pdat),y
        sta xbl
        iny
        lda (pdat),y
        sta ink
        lda pdat
        clc
        adc #4
        sta pdat
        bcc dspan
        inc pdat+1
dspan   jsr mcpen
        lda xl
        cmp xbl
        beq draw                ; the last pixel of the span
        inc xl
        jmp dspan
drawn   rts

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

; ---- line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7), as in chapter 11
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
; ---- wide pixel X: its cell's first byte, 8 x (X / 4), and its pair's mask
xlo     !for x, 0, 159 { !byte <(8 * (x >> 2)) }
xhi     !for x, 0, 159 { !byte >(8 * (x >> 2)) }
xmask   !for x, 0, 159 { !byte $c0 >> (2 * (x & 3)) }
