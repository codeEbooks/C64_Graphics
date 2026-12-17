; wide.asm -- chapter 12: two lines in pen 3, an axis in pen 2 and a sine curve
; in pen 1, every wide pixel through mcplot. The monitor stops at diag, axis,
; curve and wide_end.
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
        lda #$72                ; pairs 01 and 10: 7 and 2
        ldx #5                  ; pair 11: 5
        jsr mcon
diag    lda #$ff                ; pen 3: Color RAM's colour
        sta pen4
        lda #<0                 ; from (0, 0) to (159, 199)
        sta x0l
        lda #>0
        sta x0h
        lda #0
        sta y0
        lda #<159
        sta x1l
        lda #>159
        sta x1h
        lda #199
        sta y1
        jsr line
        lda #<0                 ; from (0, 199) to (159, 0)
        sta x0l
        lda #>0
        sta x0h
        lda #199
        sta y0
        lda #<159
        sta x1l
        lda #>159
        sta x1h
        lda #0
        sta y1
        jsr line
axis    lda #$aa                ; pen 2: the low nybble
        sta pen4
        lda #100
        sta yy
        lda #0
        sta xh
        sta xl
aloop   jsr mcplot
        inc xl
        lda xl
        cmp #160
        bne aloop
curve   lda #$55                ; pen 1: the high nybble
        sta pen4
        ldx #0
cloop   stx xl
        lda sine,x
        sta yy
        jsr mcplot
        ldx xl
        inx
        cpx #160
        bne cloop
wide_end nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- the curve: Y = 100 - 90 sin(2 pi X / 160), rounded
sine    !byte $64, $60, $5d, $59, $56, $52, $4f, $4c, $48, $45, $42, $3e
        !byte $3b, $38, $35, $32, $2f, $2c, $2a, $27, $24, $22, $20, $1d
        !byte $1b, $19, $17, $15, $14, $12, $11, $10, $0e, $0d, $0c, $0c
        !byte $0b, $0b, $0a, $0a, $0a, $0a, $0a, $0b, $0b, $0c, $0c, $0d
        !byte $0e, $10, $11, $12, $14, $15, $17, $19, $1b, $1d, $20, $22
        !byte $24, $27, $2a, $2c, $2f, $32, $35, $38, $3b, $3e, $42, $45
        !byte $48, $4c, $4f, $52, $56, $59, $5d, $60, $64, $68, $6b, $6f
        !byte $72, $76, $79, $7c, $80, $83, $86, $8a, $8d, $90, $93, $96
        !byte $99, $9c, $9e, $a1, $a4, $a6, $a8, $ab, $ad, $af, $b1, $b3
        !byte $b4, $b6, $b7, $b8, $ba, $bb, $bc, $bc, $bd, $bd, $be, $be
        !byte $be, $be, $be, $bd, $bd, $bc, $bc, $bb, $ba, $b8, $b7, $b6
        !byte $b4, $b3, $b1, $af, $ad, $ab, $a8, $a6, $a4, $a1, $9e, $9c
        !byte $99, $96, $93, $90, $8d, $8a, $86, $83, $80, $7c, $79, $76
        !byte $72, $6f, $6b, $68

dot     = mcplot                ; every pixel of a line through mcplot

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

; ---- line: from (x0, y0) to (x1, y1), every pixel through dot. Bresenham:
; ---- step along the longer axis; the error decides the steps on the other
line    sec
        lda x1l
        sbc x0l
        sta dxl
        lda x1h
        sbc x0h
        sta dxh                 ; x1 - x0
        ldx #1                  ; right: sx = 1
        bcs dxpos
        lda #0                  ; left: dx = 0 - dx, sx = -1
        sec
        sbc dxl
        sta dxl
        lda #0
        sbc dxh
        sta dxh
        ldx #$ff
dxpos   stx sx
        sec
        lda y1
        sbc y0
        ldx #1                  ; down: sy = 1
        bcs dypos
        eor #$ff                ; up: dy = 0 - dy (the carry is clear: +1)
        adc #1
        ldx #$ff
dypos   sta dy
        stx sy
        lda x0l                 ; the first pixel
        sta xl
        lda x0h
        sta xh
        lda y0
        sta yy
        lda dxh
        bne xmajor              ; dx 256 or more: X is the longer axis
        lda dxl
        cmp dy
        bcs xmajor              ; dx >= dy
        jmp ymajor
; ---- X the longer: dx + 1 pixels, the error starts at dx / 2
xmajor  lda dxh
        lsr
        sta errh
        lda dxl
        ror
        sta errl
        lda dxl
        sta cntl
        lda dxh
        sta cnth
xloop   jsr dot
        lda cntl                ; the last pixel?
        bne xcount
        lda cnth
        beq xdone
        dec cnth
xcount  dec cntl
        lda sx                  ; X one step
        bmi xleft
        inc xl
        bne xerr
        inc xh
        jmp xerr
xleft   lda xl
        bne xleft1
        dec xh
xleft1  dec xl
xerr    sec                     ; error - dy...
        lda errl
        sbc dy
        sta errl
        lda errh
        sbc #0
        sta errh
        bcs xloop               ; ...still 0 or more: Y stays
        lda errl                ; below 0: error + dx, and Y one step
        adc dxl                 ; (the carry is clear)
        sta errl
        lda errh
        adc dxh
        sta errh
        lda yy
        clc
        adc sy
        sta yy
        jmp xloop
xdone   rts
; ---- Y the longer: dy + 1 pixels, the error starts at dy / 2
ymajor  lda dy
        lsr
        sta errl
        lda dy
        sta cntl
yloop   jsr dot
        lda cntl                ; the last pixel?
        beq ydone
        dec cntl
        lda yy                  ; Y one step
        clc
        adc sy
        sta yy
        sec                     ; error - dx...
        lda errl
        sbc dxl
        sta errl
        bcs yloop               ; ...still 0 or more: X stays
        adc dy                  ; below 0: error + dy (the carry is clear)...
        sta errl
        lda sx                  ; ...and X one step
        bmi yleft
        inc xl
        bne yloop
        inc xh
        jmp yloop
yleft   lda xl
        bne yleft1
        dec xh
yleft1  dec xl
        jmp yloop
ydone   rts

; ---- line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7), as in chapter 11
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
; ---- wide pixel X: its cell's first byte, 8 x (X / 4), and its pair's mask
xlo     !for x, 0, 159 { !byte <(8 * (x >> 2)) }
xhi     !for x, 0, 159 { !byte >(8 * (x >> 2)) }
xmask   !for x, 0, 159 { !byte $c0 >> (2 * (x & 3)) }
