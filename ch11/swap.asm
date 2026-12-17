; swap.asm -- chapter 11: a five-pointed star, 12 pictures, each drawn in the
; bitmap that is not shown: bank 0's at $2000 or bank 1's at $6000. When
; a picture is finished, the program waits for line 251 and switches
; the bank. The monitor stops at picture, drawn and swap.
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
BITMAP2 = $6000
SCREEN2 = $4400
hpage   = $2a                   ; plot: $00 for bank 0's bitmap, $40 for bank 1's
pic     = $2b                   ; the picture, 0-11
lp      = $2c                   ; the picture's lines, $2c/$2d
lix     = $2e                   ; the next byte of them
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #$10                ; every cell: ink 1, paper 0
        ldx #11                 ; the border: 11
        jsr bmon
        lda #$10                ; bank 1's screen: ink 1, paper 0 too
        ldx #0
s2fill  sta SCREEN2,x
        sta SCREEN2+$100,x
        sta SCREEN2+$200,x
        sta SCREEN2+$2e8,x
        inx
        bne s2fill
        jsr clear2
        lda #0
        sta pic
        lda #$40                ; bank 0 is shown: draw in bank 1's
        sta hpage
picture lda hpage
        bne pclr2
        jsr clear
        jmp pdraw
pclr2   jsr clear2
pdraw   ldx pic                 ; the picture's five lines, from the table
        lda piclo,x
        sta lp
        lda pichi,x
        sta lp+1
        ldy #0
pline   lda (lp),y
        sta x0l
        iny
        lda (lp),y
        sta x0h
        iny
        lda (lp),y
        sta y0
        iny
        lda (lp),y
        sta x1l
        iny
        lda (lp),y
        sta x1h
        iny
        lda (lp),y
        sta y1
        iny
        sty lix
        jsr line
        ldy lix
        cpy #30
        bne pline
drawn   lda #251                ; finished: wait for line 251
pwait   cmp RASTER
        bne pwait
        lda CIA2PRA
        and #%11111100
        ldx hpage
        beq show0
        ora #%00000010          ; bank 1
        jmp swap
show0   ora #%00000011          ; bank 0
swap    sta CIA2PRA
        lda hpage               ; and draw in the other
        eor #$40
        sta hpage
        inc pic
        lda pic
        cmp #12
        bne picture
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- the lines of the pictures: x0, y0, x1, y1, six bytes a line
piclo   !for k, 0, 11 { !byte <(stars + 30 * k) }
pichi   !for k, 0, 11 { !byte >(stars + 30 * k) }
stars   !byte $a0, 0, $0a, $ea, 0, $ad, $18, 1, $48, $56, 0, $ad, $ea, 0, $ad
        !byte $28, 0, $48, $56, 0, $ad, $a0, 0, $0a, $28, 0, $48, $18, 1, $48
        !byte $ad, 0, $0a, $df, 0, $b2, $1b, 1, $51, $4c, 0, $a7, $df, 0, $b2
        !byte $2d, 0, $3f, $4c, 0, $a7, $ad, 0, $0a, $2d, 0, $3f, $1b, 1, $51
        !byte $ba, 0, $0c, $d3, 0, $b6, $1d, 1, $5b, $42, 0, $a0, $d3, 0, $b6
        !byte $33, 0, $37, $42, 0, $a0, $ba, 0, $0c, $33, 0, $37, $1d, 1, $5b
        !byte $c7, 0, $0e, $c7, 0, $ba, $1e, 1, $64, $3a, 0, $99, $c7, 0, $ba
        !byte $3a, 0, $2f, $3a, 0, $99, $c7, 0, $0e, $3a, 0, $2f, $1e, 1, $64
        !byte $d3, 0, $12, $ba, 0, $bc, $1d, 1, $6d, $33, 0, $91, $ba, 0, $bc
        !byte $42, 0, $28, $33, 0, $91, $d3, 0, $12, $42, 0, $28, $1d, 1, $6d
        !byte $df, 0, $16, $ad, 0, $be, $1b, 1, $77, $2d, 0, $89, $ad, 0, $be
        !byte $4c, 0, $21, $2d, 0, $89, $df, 0, $16, $4c, 0, $21, $1b, 1, $77
        !byte $ea, 0, $1b, $a0, 0, $be, $18, 1, $80, $28, 0, $80, $a0, 0, $be
        !byte $56, 0, $1b, $28, 0, $80, $ea, 0, $1b, $56, 0, $1b, $18, 1, $80
        !byte $f4, 0, $21, $93, 0, $be, $13, 1, $89, $25, 0, $77, $93, 0, $be
        !byte $61, 0, $16, $25, 0, $77, $f4, 0, $21, $61, 0, $16, $13, 1, $89
        !byte $fe, 0, $28, $86, 0, $bc, $0d, 1, $91, $23, 0, $6d, $86, 0, $bc
        !byte $6d, 0, $12, $23, 0, $6d, $fe, 0, $28, $6d, 0, $12, $0d, 1, $91
        !byte 6, 1, $2f, $79, 0, $ba, 6, 1, $99, $22, 0, $64, $79, 0, $ba
        !byte $79, 0, $0e, $22, 0, $64, 6, 1, $2f, $79, 0, $0e, 6, 1, $99
        !byte $0d, 1, $37, $6d, 0, $b6, $fe, 0, $a0, $23, 0, $5b, $6d, 0, $b6
        !byte $86, 0, $0c, $23, 0, $5b, $0d, 1, $37, $86, 0, $0c, $fe, 0, $a0
        !byte $13, 1, $3f, $61, 0, $b2, $f4, 0, $a7, $25, 0, $51, $61, 0, $b2
        !byte $93, 0, $0a, $25, 0, $51, $13, 1, $3f, $93, 0, $0a, $f4, 0, $a7

dot     = plot                  ; every pixel through plot

; ---- bmon: every cell's colours (the screen at $0400) set to A, the border
; ---- to X, the bitmap cleared; then the hires bitmap mode on
bmon    stx BORDER
        ldx #0
bmfill  sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne bmfill
        jsr clear
        lda #$18                ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #$3b                ; BMM on; the screen on, 25 rows, YSCROLL 3
        sta CTRL1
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

; ---- clear2: the 8,000 bytes of the bitmap at $6000 and the 192 after
; ---- them to 0, 32 stores in a loop that runs 256 times
clear2  lda #0
        ldx #0
clear2_l sta $6000,x
        sta $6100,x
        sta $6200,x
        sta $6300,x
        sta $6400,x
        sta $6500,x
        sta $6600,x
        sta $6700,x
        sta $6800,x
        sta $6900,x
        sta $6a00,x
        sta $6b00,x
        sta $6c00,x
        sta $6d00,x
        sta $6e00,x
        sta $6f00,x
        sta $7000,x
        sta $7100,x
        sta $7200,x
        sta $7300,x
        sta $7400,x
        sta $7500,x
        sta $7600,x
        sta $7700,x
        sta $7800,x
        sta $7900,x
        sta $7a00,x
        sta $7b00,x
        sta $7c00,x
        sta $7d00,x
        sta $7e00,x
        sta $7f00,x
        inx
        bne clear2_l
        rts

; ---- plot: the pixel at X ($02/$03, 0-319), Y ($04, 0-199) set to 1
plot    ldy yy
        lda xl
        and #%11111000          ; 8 x (X / 8): the cell's first byte, 0-248...
        clc
        adc ylo,y               ; ...+ the row of cells and the line in the cell
        sta ptr
        lda yhi,y
        adc xh                  ; X 256-319: one page more
        ora hpage               ; the bitmap of the other bank: + $4000
        sta ptr+1
        lda xl
        and #%00000111          ; the pixel in the byte, 0-7 from the left
        tax
        ldy #0
        lda (ptr),y
        ora pixbit,x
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

; ---- the line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7)
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
pixbit  !byte $80, $40, $20, $10, $08, $04, $02, $01
