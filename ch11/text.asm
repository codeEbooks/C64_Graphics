; text.asm -- chapter 11: the ROM's glyphs copied into the bitmap, cell by cell, beside
; a frame and a disc. The monitor stops at each line of text and at
; text_end.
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
        lda #<4                 ; from (4, 4) to (315, 4)
        sta x0l
        lda #>4
        sta x0h
        lda #4
        sta y0
        lda #<315
        sta x1l
        lda #>315
        sta x1h
        lda #4
        sta y1
        jsr line
        lda #<315               ; from (315, 4) to (315, 195)
        sta x0l
        lda #>315
        sta x0h
        lda #4
        sta y0
        lda #<315
        sta x1l
        lda #>315
        sta x1h
        lda #195
        sta y1
        jsr line
        lda #<315               ; from (315, 195) to (4, 195)
        sta x0l
        lda #>315
        sta x0h
        lda #195
        sta y0
        lda #<4
        sta x1l
        lda #>4
        sta x1h
        lda #195
        sta y1
        jsr line
        lda #<4                 ; from (4, 195) to (4, 4)
        sta x0l
        lda #>4
        sta x0h
        lda #195
        sta y0
        lda #<4
        sta x1l
        lda #>4
        sta x1h
        lda #4
        sta y1
        jsr line
        lda #<250
        sta cxl
        lda #>250
        sta cxh
        lda #150
        sta cy
        lda #30
        sta rad
        jsr disc
tline0  nop
        lda #<t0
        sta txt
        lda #>t0
        sta txt+1
        ldx #2
        ldy #2
        jsr btext
tline1  nop
        lda #<t1
        sta txt
        lda #>t1
        sta txt+1
        ldx #5
        ldy #2
        jsr btext
tline2  nop
        lda #<t2
        sta txt
        lda #>t2
        sta txt+1
        ldx #6
        ldy #2
        jsr btext
tline3  nop
        lda #<t3
        sta txt
        lda #>t3
        sta txt+1
        ldx #7
        ldy #2
        jsr btext
tline4  nop
        lda #<t4
        sta txt
        lda #>t4
        sta txt+1
        ldx #8
        ldy #2
        jsr btext
tline5  nop
        lda #<t5
        sta txt
        lda #>t5
        sta txt+1
        ldx #10
        ldy #2
        jsr btext
text_end nop
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen
t0      !scr "text on a bitmap"
        !byte 0
t1      !scr "each glyph is eight bytes in the"
        !byte 0
t2      !scr "character rom, and each cell of the"
        !byte 0
t3      !scr "bitmap is eight bytes in a row: a"
        !byte 0
t4      !scr "glyph goes into a cell whole."
        !byte 0
t5      !scr "the rom is read with charen at 0."
        !byte 0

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

; ---- span: every pixel from X ($02/$03) to xb ($14/$15) on line Y ($04),
; ---- a byte at a time: the two ends in part, the cells between whole
span    ldy yy
        lda xl
        and #%11111000
        clc
        adc ylo,y
        sta ptr
        lda yhi,y
        adc xh
        sta ptr+1               ; the left end's byte, as plot finds it
        lda xbh
        lsr
        lda xbl
        ror
        lsr
        lsr
        sta tmp                 ; the right end's column of cells
        lda xh
        lsr
        lda xl
        ror
        lsr
        lsr                     ; the left end's
        eor #$ff
        sec
        adc tmp
        sta cells               ; how many cells from the left end to the right
        lda xl
        and #7
        tax
        lda leftb,x
        sta lmask
        lda xbl
        and #7
        tax
        lda rightb,x
        sta rmask
        ldy #0
        lda cells
        bne spanl
        lda lmask               ; one cell: the pixels both ends allow
        and rmask
        ora (ptr),y
        sta (ptr),y
        rts
spanl   lda lmask               ; the left end
        ora (ptr),y
        sta (ptr),y
        ldx cells
spanm   dex
        beq spanr
        jsr snext
        lda #$ff                ; a whole cell's line
        sta (ptr),y
        jmp spanm
spanr   jsr snext
        lda rmask               ; the right end
        ora (ptr),y
        sta (ptr),y
        rts
snext   lda ptr                 ; the next cell: 8 bytes on
        clc
        adc #8
        sta ptr
        bcc snext1
        inc ptr+1
snext1  rts
leftb   !byte $ff, $7f, $3f, $1f, $0f, $07, $03, $01
rightb  !byte $80, $c0, $e0, $f0, $f8, $fc, $fe, $ff

; ---- circle and disc: centre (cx, cy), radius rad, by the midpoint method:
; ---- (u, v) walks the octant from (rad, 0) while v <= u; circle plots the
; ---- eight points (cx +/- u, cy +/- v), (cx +/- v, cy +/- u), disc draws
; ---- the four spans between them
circle  lda #<eight
        ldx #>eight
        jmp midp
disc    lda #<spans
        ldx #>spans
midp    sta each+1
        stx each+2
        lda rad
        sta cu
        lda #0
        sta cv
        sec                     ; d = 1 - rad
        lda #1
        sbc rad
        sta dl
        lda #0
        sbc #0
        sta dh
cloop   lda cu
        cmp cv
        bcc cdone               ; v > u: the octant is done
each    jsr eight
        inc cv
        lda dh
        bmi cin                 ; d < 0: the midpoint is inside
        dec cu                  ; outside: u one step in, d + 2v + 1 - 2u
        jsr addv
        lda cu
        asl
        sta tmp
        sec
        lda dl
        sbc tmp
        sta dl
        lda dh
        sbc #0
        sta dh
        jmp cloop
cin     jsr addv                ; d + 2v + 1
        jmp cloop
cdone   rts
addv    lda cv
        asl
        ora #1
        clc
        adc dl
        sta dl
        lda dh
        adc #0
        sta dh
        rts
; ---- the eight points: (u, v) as they are, then swapped
eight   lda cu
        sta du
        lda cv
        sta dv
        jsr four
        lda cv
        sta du
        lda cu
        sta dv
four    lda cy                  ; (cx +/- du, cy + dv)...
        clc
        adc dv
        sta yy
        jsr pair
        lda cy                  ; ...and (cx +/- du, cy - dv)
        sec
        sbc dv
        sta yy
pair    clc
        lda cxl
        adc du
        sta xl
        lda cxh
        adc #0
        sta xh
        jsr dot
        sec
        lda cxl
        sbc du
        sta xl
        lda cxh
        sbc #0
        sta xh
        jmp dot
; ---- the four spans: from cx - du to cx + du on lines cy +/- dv
spans   lda cu
        sta du
        lda cv
        sta dv
        jsr spans2
        lda cv
        sta du
        lda cu
        sta dv
spans2  lda cy
        clc
        adc dv
        sta yy
        jsr span1
        lda cy
        sec
        sbc dv
        sta yy
span1   sec
        lda cxl
        sbc du
        sta xl
        lda cxh
        sbc #0
        sta xh
        clc
        lda cxl
        adc du
        sta xbl
        lda cxh
        adc #0
        sta xbh
        jmp span

; ---- btext: screen codes from ($fd/$fe), up to a 0, into the bitmap from
; ---- row X, column Y; each glyph's 8 bytes from the character ROM
btext   lda #0
        sta tmp
        tya
        asl
        asl
        asl                     ; 8 x the column: bit 8 in the carry...
        rol tmp                 ; ...kept
        clc
        adc browlo,x
        sta ptr
        lda browhi,x
        adc tmp
        sta ptr+1               ; $2000 + 320 x row + 8 x column
        lda #0
        sta tix
bnext   ldy tix
        lda (txt),y
        beq bdone               ; the 0 at the end
        sta src                 ; $D000 + 8 x the code
        lda #0
        sta src+1
        asl src
        rol src+1
        asl src
        rol src+1
        asl src
        rol src+1
        lda src+1
        ora #$d0
        sta src+1
        lda #$33                ; the character ROM in, at $D000
        sta $01
        ldy #7
bcopy   lda (src),y             ; the glyph's 8 bytes are the cell's 8 bytes
        sta (ptr),y
        dey
        bpl bcopy
        lda #$37                ; the I/O back
        sta $01
        lda ptr                 ; the next cell: 8 bytes on
        clc
        adc #8
        sta ptr
        bcc bsame
        inc ptr+1
bsame   inc tix
        jmp bnext
bdone   rts
; ---- the first byte of each row of cells in the bitmap: $2000 + 320 x row
browlo  !for r, 0, 24 { !byte <(BITMAP + 320 * r) }
browhi  !for r, 0, 24 { !byte >(BITMAP + 320 * r) }

; ---- the line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7)
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
pixbit  !byte $80, $40, $20, $10, $08, $04, $02, $01
