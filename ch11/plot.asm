; plot.asm -- chapter 11: a sine curve, 320 pixels, and its axis, 320 more, every one
; through plot. The monitor stops at curve and curve_end.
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
curve   lda #0                  ; the curve: X 0-255...
        sta xh
        ldx #0
cloop1  stx xl
        lda sine,x
        sta yy
        jsr plot
        ldx xl
        inx
        bne cloop1
        inc xh                  ; ...and 256-319
cloop2  stx xl
        lda sine+256,x
        sta yy
        jsr plot
        ldx xl
        inx
        cpx #64
        bne cloop2
        lda #100                ; the axis: line 100, X 319 down to 0
        sta yy
aloop   jsr plot
        lda xl
        bne adec
        lda xh
        beq curve_end
        dec xh
adec    dec xl
        jmp aloop
curve_end nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- the curve: Y = 100 - 90 sin(2 pi X / 320), rounded
sine    !byte $64, $62, $60, $5f, $5d, $5b, $59, $58, $56, $54, $52, $51, $4f, $4d, $4c, $4a
        !byte $48, $47, $45, $43, $42, $40, $3e, $3d, $3b, $3a, $38, $36, $35, $33, $32, $31
        !byte $2f, $2e, $2c, $2b, $2a, $28, $27, $26, $24, $23, $22, $21, $20, $1e, $1d, $1c
        !byte $1b, $1a, $19, $18, $17, $16, $15, $15, $14, $13, $12, $12, $11, $10, $10, $0f
        !byte $0e, $0e, $0d, $0d, $0c, $0c, $0c, $0b, $0b, $0b, $0b, $0a, $0a, $0a, $0a, $0a
        !byte $0a, $0a, $0a, $0a, $0a, $0a, $0b, $0b, $0b, $0b, $0c, $0c, $0c, $0d, $0d, $0e
        !byte $0e, $0f, $10, $10, $11, $12, $12, $13, $14, $15, $15, $16, $17, $18, $19, $1a
        !byte $1b, $1c, $1d, $1e, $20, $21, $22, $23, $24, $26, $27, $28, $2a, $2b, $2c, $2e
        !byte $2f, $31, $32, $33, $35, $36, $38, $3a, $3b, $3d, $3e, $40, $42, $43, $45, $47
        !byte $48, $4a, $4c, $4d, $4f, $51, $52, $54, $56, $58, $59, $5b, $5d, $5f, $60, $62
        !byte $64, $66, $68, $69, $6b, $6d, $6f, $70, $72, $74, $76, $77, $79, $7b, $7c, $7e
        !byte $80, $81, $83, $85, $86, $88, $8a, $8b, $8d, $8e, $90, $92, $93, $95, $96, $97
        !byte $99, $9a, $9c, $9d, $9e, $a0, $a1, $a2, $a4, $a5, $a6, $a7, $a8, $aa, $ab, $ac
        !byte $ad, $ae, $af, $b0, $b1, $b2, $b3, $b3, $b4, $b5, $b6, $b6, $b7, $b8, $b8, $b9
        !byte $ba, $ba, $bb, $bb, $bc, $bc, $bc, $bd, $bd, $bd, $bd, $be, $be, $be, $be, $be
        !byte $be, $be, $be, $be, $be, $be, $bd, $bd, $bd, $bd, $bc, $bc, $bc, $bb, $bb, $ba
        !byte $ba, $b9, $b8, $b8, $b7, $b6, $b6, $b5, $b4, $b3, $b3, $b2, $b1, $b0, $af, $ae
        !byte $ad, $ac, $ab, $aa, $a8, $a7, $a6, $a5, $a4, $a2, $a1, $a0, $9e, $9d, $9c, $9a
        !byte $99, $97, $96, $95, $93, $92, $90, $8e, $8d, $8b, $8a, $88, $86, $85, $83, $81
        !byte $80, $7e, $7c, $7b, $79, $77, $76, $74, $72, $70, $6f, $6d, $6b, $69, $68, $66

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

; ---- the line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7)
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
pixbit  !byte $80, $40, $20, $10, $08, $04, $02, $01
