; gravity.asm -- chapter 16: a ball thrown up at 4 pixels a frame, moving right
; at 3/4 of a pixel a frame; every frame gravity adds 1/16 of a pixel to its
; speed down. On the floor it bounces back at 7/8 of the speed. X and Y and the
; speed are fixed point, a byte of fraction; every frame the bitmap gets a dot
; where the ball's centre is.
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
        lda #0                  ; the ground: line 195, X 0-319
        sta xl
        sta xh
        lda #195
        sta yy
gr1     jsr plot
        inc xl
        bne gr2
        inc xh
gr2     lda xh
        beq gr1
        lda xl
        cmp #<320
        bcc gr1
        lda #253
        sta POINTERS
        lda #2
        sta SP0COL
        lda #0                  ; X 8, Y 186, no fractions
        sta gxf
        sta gyf
        sta gxh
        lda #8
        sta gxl
        lda #186
        sta gyl
        lda #<64512             ; the speed in Y: -4 pixels a frame
        sta vyf
        lda #>64512
        sta vyl
        jsr show                ; the ball where it starts
        lda #%00000001
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    jsr frame
step    lda gxh                 ; X: + 3/4, up to 308
        beq gv1
        lda gxl
        cmp #<308
        bcs gv2
gv1     clc
        lda gxf
        adc #$c0
        sta gxf
        lda gxl
        adc #0
        sta gxl
        lda gxh
        adc #0
        sta gxh
gv2     clc                     ; the speed in Y: + 1/16, gravity
        lda vyf
        adc #$10
        sta vyf
        lda vyl
        adc #0
        sta vyl
        clc                     ; Y: + the speed, up while it is negative
        lda gyf
        adc vyf
        sta gyf
        lda gyl
        adc vyl
        sta gyl
        cmp #186                ; below the floor, line 186?
        bcc gv3
        lda vyl                 ; only on the way down
        bmi gv3
bounce  lda #186                ; on the floor...
        sta gyl
        lda #0
        sta gyf
        lda vyl                 ; ...the speed less an eighth of it...
        sta tl
        lda vyf
        sta tf
        lsr tl
        ror tf
        lsr tl
        ror tf
        lsr tl
        ror tf
        sec
        lda vyf
        sbc tf
        sta tf
        lda vyl
        sbc tl
        sta tl
        sec                     ; ...the other way: 0 - it
        lda #0
        sbc tf
        sta vyf
        lda #0
        sbc tl
        sta vyl
gv3     jsr show
stepped jmp loop

; ---- show: a dot at the ball's centre, then the sprite on it: the chip's
; ---- X is the bitmap's + 13, its Y the bitmap's + 40
show    lda gxl
        sta xl
        lda gxh
        sta xh
        lda gyl
        sta yy
        jsr plot
        clc
        lda gxl
        adc #13
        sta SP0X
        lda gxh
        adc #0
        sta MSIGX               ; only sprite 0 is on
        clc
        lda gyl
        adc #40
        sta SP0Y
        rts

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
