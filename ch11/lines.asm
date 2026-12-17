; lines.asm -- chapter 11: 32 lines from the centre to the edges, every pixel
; through plot. The monitor stops at each line and at fan_end.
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
fan0    lda #<160               ; from (160, 100) to (0, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #0
        sta y1
        jsr line
fan1    lda #<160               ; from (160, 100) to (40, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<40
        sta x1l
        lda #>40
        sta x1h
        lda #0
        sta y1
        jsr line
fan2    lda #<160               ; from (160, 100) to (80, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<80
        sta x1l
        lda #>80
        sta x1h
        lda #0
        sta y1
        jsr line
fan3    lda #<160               ; from (160, 100) to (120, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<120
        sta x1l
        lda #>120
        sta x1h
        lda #0
        sta y1
        jsr line
fan4    lda #<160               ; from (160, 100) to (160, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<160
        sta x1l
        lda #>160
        sta x1h
        lda #0
        sta y1
        jsr line
fan5    lda #<160               ; from (160, 100) to (200, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<200
        sta x1l
        lda #>200
        sta x1h
        lda #0
        sta y1
        jsr line
fan6    lda #<160               ; from (160, 100) to (240, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<240
        sta x1l
        lda #>240
        sta x1h
        lda #0
        sta y1
        jsr line
fan7    lda #<160               ; from (160, 100) to (280, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<280
        sta x1l
        lda #>280
        sta x1h
        lda #0
        sta y1
        jsr line
fan8    lda #<160               ; from (160, 100) to (319, 0)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #0
        sta y1
        jsr line
fan9    lda #<160               ; from (160, 100) to (319, 25)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #25
        sta y1
        jsr line
fan10   lda #<160               ; from (160, 100) to (319, 50)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #50
        sta y1
        jsr line
fan11   lda #<160               ; from (160, 100) to (319, 75)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #75
        sta y1
        jsr line
fan12   lda #<160               ; from (160, 100) to (319, 100)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #100
        sta y1
        jsr line
fan13   lda #<160               ; from (160, 100) to (319, 125)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #125
        sta y1
        jsr line
fan14   lda #<160               ; from (160, 100) to (319, 150)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #150
        sta y1
        jsr line
fan15   lda #<160               ; from (160, 100) to (319, 175)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #175
        sta y1
        jsr line
fan16   lda #<160               ; from (160, 100) to (319, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<319
        sta x1l
        lda #>319
        sta x1h
        lda #199
        sta y1
        jsr line
fan17   lda #<160               ; from (160, 100) to (279, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<279
        sta x1l
        lda #>279
        sta x1h
        lda #199
        sta y1
        jsr line
fan18   lda #<160               ; from (160, 100) to (239, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<239
        sta x1l
        lda #>239
        sta x1h
        lda #199
        sta y1
        jsr line
fan19   lda #<160               ; from (160, 100) to (199, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<199
        sta x1l
        lda #>199
        sta x1h
        lda #199
        sta y1
        jsr line
fan20   lda #<160               ; from (160, 100) to (159, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<159
        sta x1l
        lda #>159
        sta x1h
        lda #199
        sta y1
        jsr line
fan21   lda #<160               ; from (160, 100) to (119, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<119
        sta x1l
        lda #>119
        sta x1h
        lda #199
        sta y1
        jsr line
fan22   lda #<160               ; from (160, 100) to (79, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<79
        sta x1l
        lda #>79
        sta x1h
        lda #199
        sta y1
        jsr line
fan23   lda #<160               ; from (160, 100) to (39, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<39
        sta x1l
        lda #>39
        sta x1h
        lda #199
        sta y1
        jsr line
fan24   lda #<160               ; from (160, 100) to (0, 199)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #199
        sta y1
        jsr line
fan25   lda #<160               ; from (160, 100) to (0, 174)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #174
        sta y1
        jsr line
fan26   lda #<160               ; from (160, 100) to (0, 149)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #149
        sta y1
        jsr line
fan27   lda #<160               ; from (160, 100) to (0, 124)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #124
        sta y1
        jsr line
fan28   lda #<160               ; from (160, 100) to (0, 99)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #99
        sta y1
        jsr line
fan29   lda #<160               ; from (160, 100) to (0, 74)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #74
        sta y1
        jsr line
fan30   lda #<160               ; from (160, 100) to (0, 49)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #49
        sta y1
        jsr line
fan31   lda #<160               ; from (160, 100) to (0, 24)
        sta x0l
        lda #>160
        sta x0h
        lda #100
        sta y0
        lda #<0
        sta x1l
        lda #>0
        sta x1h
        lda #24
        sta y1
        jsr line
fan_end nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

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

; ---- plot: the pixel at X ($02/$03, 0-319), Y ($04, 0-199) set to 1
plot    ldy yy
        lda xl
        and #%11111000          ; 8 x (X / 8): the cell's first byte, 0-248...
        clc
        adc ylo,y               ; ...+ the row of cells and the line in the cell
        sta ptr
        lda yhi,y
        adc xh                  ; X 256-319: one page more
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
