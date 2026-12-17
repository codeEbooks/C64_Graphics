; orbit.asm -- chapter 16: eight balls on a figure of eight, 256 points 32
; apart: X in nine bits and Y from three tables that gen16.py computed. First
; the program draws the path, a dot at every point; then every frame each ball
; moves on one point.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BITMAP  = $2000
POINTERS = SCREEN + $3f8        ; the screen kilobyte's last eight bytes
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
; ---- zero page of the bitmap programs, after chapter 11's ($02-$29, $fb-$fe)
gxf     = $30                   ; gravity: X, a fraction...
gxl     = $31                   ; ...and 16 bits of pixels
gxh     = $32
gyf     = $33                   ; gravity: Y, a fraction and a pixel
gyl     = $34
vyf     = $35                   ; gravity: the speed in Y, signed: a fraction...
vyl     = $36                   ; ...and pixels
tf      = $37                   ; gravity: a speed for a while
tl      = $38
phase   = $39                   ; orbit: the place on the path
msb     = $3a                   ; orbit: the ninth bits
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #$01                ; every cell: ink 0 black, paper 1 white
        ldx #12                 ; the border: 12
        jsr bmon
        ldx #62                 ; the ball into block 253, $3f40:
bmb     lda ball,x              ; after the 8,000 bytes of the bitmap, the
        sta $3f40,x             ; clear has emptied it
        dex
        bpl bmb
        ldx #0                  ; the path: 256 dots, at the ball's centre
ob0     sec
        lda pxl,x
        sbc #13                 ; the chip's X less 13: the bitmap's
        sta xl
        lda pxh,x
        sbc #0
        sta xh
        lda py,x
        sbc #40
        sta yy
        txa
        pha
        jsr plot
        pla
        tax
        inx
        bne ob0
        ldx #7
ob1     lda #253
        sta POINTERS,x
        lda colours,x
        sta SP0COL,x
        dex
        bpl ob1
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
step    inc phase               ; one point on
        jsr place
stepped jmp loop

; ---- place: ball n at point phase + 32 n of the path, for the eight
place   ldx #14                 ; 2 n: sprite 7 first
pl1     txa
        asl                     ; 2 n x 16 = 32 n
        asl
        asl
        asl
        clc
        adc phase
        tay                     ; the ball's point
        lda pxl,y               ; X, low eight bits
        sta SP0X,x
        lda py,y                ; Y
        sta SP0Y,x
        lda pxh,y               ; the ninth bit of X, into msb
        lsr
        rol msb
        dex
        dex
        bpl pl1
        lda msb
        sta MSIGX
        rts
colours !byte 2, 6, 9, 11, 4, 8, 0, 14

; ---- the path: x = 160 + 140 sin(2 pi i / 256), y = 96 + 70 sin(4 pi i / 256),
; ---- i = 0-255, in the bitmap; the tables hold the chip's X and Y (+ 13, + 40)
pxl     !byte $ad, $b0, $b4, $b7, $bb, $be, $c2, $c5, $c8, $cc, $cf, $d2, $d6, $d9, $dc, $df
        !byte $e3, $e6, $e9, $ec, $ef, $f2, $f5, $f8, $fb, $fe, $00, $03, $06, $08, $0b, $0e
        !byte $10, $12, $15, $17, $19, $1b, $1d, $1f, $21, $23, $25, $27, $28, $2a, $2c, $2d
        !byte $2e, $30, $31, $32, $33, $34, $35, $36, $36, $37, $37, $38, $38, $39, $39, $39
        !byte $39, $39, $39, $39, $38, $38, $37, $37, $36, $36, $35, $34, $33, $32, $31, $30
        !byte $2e, $2d, $2c, $2a, $28, $27, $25, $23, $21, $1f, $1d, $1b, $19, $17, $15, $12
        !byte $10, $0e, $0b, $08, $06, $03, $00, $fe, $fb, $f8, $f5, $f2, $ef, $ec, $e9, $e6
        !byte $e3, $df, $dc, $d9, $d6, $d2, $cf, $cc, $c8, $c5, $c2, $be, $bb, $b7, $b4, $b0
        !byte $ad, $aa, $a6, $a3, $9f, $9c, $98, $95, $92, $8e, $8b, $88, $84, $81, $7e, $7b
        !byte $77, $74, $71, $6e, $6b, $68, $65, $62, $5f, $5c, $5a, $57, $54, $52, $4f, $4c
        !byte $4a, $48, $45, $43, $41, $3f, $3d, $3b, $39, $37, $35, $33, $32, $30, $2e, $2d
        !byte $2c, $2a, $29, $28, $27, $26, $25, $24, $24, $23, $23, $22, $22, $21, $21, $21
        !byte $21, $21, $21, $21, $22, $22, $23, $23, $24, $24, $25, $26, $27, $28, $29, $2a
        !byte $2c, $2d, $2e, $30, $32, $33, $35, $37, $39, $3b, $3d, $3f, $41, $43, $45, $48
        !byte $4a, $4c, $4f, $52, $54, $57, $5a, $5c, $5f, $62, $65, $68, $6b, $6e, $71, $74
        !byte $77, $7b, $7e, $81, $84, $88, $8b, $8e, $92, $95, $98, $9c, $9f, $a3, $a6, $aa
pxh     !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $01, $01, $01, $01, $01, $01
        !byte $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01
        !byte $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01
        !byte $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01
        !byte $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01, $01
        !byte $01, $01, $01, $01, $01, $01, $01, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
py      !byte $88, $8b, $8f, $92, $96, $99, $9c, $a0, $a3, $a6, $a9, $ac, $af, $b2, $b4, $b7
        !byte $b9, $bc, $be, $c0, $c2, $c4, $c6, $c7, $c9, $ca, $cb, $cc, $cd, $cd, $ce, $ce
        !byte $ce, $ce, $ce, $cd, $cd, $cc, $cb, $ca, $c9, $c7, $c6, $c4, $c2, $c0, $be, $bc
        !byte $b9, $b7, $b4, $b2, $af, $ac, $a9, $a6, $a3, $a0, $9c, $99, $96, $92, $8f, $8b
        !byte $88, $85, $81, $7e, $7a, $77, $74, $70, $6d, $6a, $67, $64, $61, $5e, $5c, $59
        !byte $57, $54, $52, $50, $4e, $4c, $4a, $49, $47, $46, $45, $44, $43, $43, $42, $42
        !byte $42, $42, $42, $43, $43, $44, $45, $46, $47, $49, $4a, $4c, $4e, $50, $52, $54
        !byte $57, $59, $5c, $5e, $61, $64, $67, $6a, $6d, $70, $74, $77, $7a, $7e, $81, $85
        !byte $88, $8b, $8f, $92, $96, $99, $9c, $a0, $a3, $a6, $a9, $ac, $af, $b2, $b4, $b7
        !byte $b9, $bc, $be, $c0, $c2, $c4, $c6, $c7, $c9, $ca, $cb, $cc, $cd, $cd, $ce, $ce
        !byte $ce, $ce, $ce, $cd, $cd, $cc, $cb, $ca, $c9, $c7, $c6, $c4, $c2, $c0, $be, $bc
        !byte $b9, $b7, $b4, $b2, $af, $ac, $a9, $a6, $a3, $a0, $9c, $99, $96, $92, $8f, $8b
        !byte $88, $85, $81, $7e, $7a, $77, $74, $70, $6d, $6a, $67, $64, $61, $5e, $5c, $59
        !byte $57, $54, $52, $50, $4e, $4c, $4a, $49, $47, $46, $45, $44, $43, $43, $42, $42
        !byte $42, $42, $42, $43, $43, $44, $45, $46, $47, $49, $4a, $4c, $4e, $50, $52, $54
        !byte $57, $59, $5c, $5e, $61, $64, $67, $6a, $6d, $70, $74, $77, $7a, $7e, $81, $85

; ---- the ball, made by tools/sprites.py from shapes.txt: block 192 of shapes.bin
ball    !binary "shapes.bin", 63, 0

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

; ---- frame: waits for line 251, the lower border, and for its end
frame   lda #251
framew1 cmp RASTER
        bne framew1
framew2 cmp RASTER
        beq framew2
        rts

; ---- the line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7)
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
pixbit  !byte $80, $40, $20, $10, $08, $04, $02, $01
