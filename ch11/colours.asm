; colours.asm -- chapter 11: the 256 screen bytes $00-$FF, one a cell, on 16 x 16 cells:
; ink across, from the high nybble, paper down, from the low. Each
; cell's bitmap is four pixels of ink and four of paper, both ways.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
GRID_ROW = 5
GRID_COL = 12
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
        ldx #15                 ; the paper, 15 to 0: a row of the grid each
grow    stx tmp
        lda gbmlo,x
        sta ptr
        lda gbmhi,x
        sta ptr+1
        ldy #127                ; 16 cells, 128 bytes
gbyte   tya
        and #7
        tax
        lda gpat,x
        sta (ptr),y
        dey
        bpl gbyte
        ldx tmp
        lda gsclo,x
        sta cptr
        lda gschi,x
        sta cptr+1
        ldy #15                 ; the ink, 15 to 0: a cell each
gcell   tya
        asl
        asl
        asl
        asl
        ora tmp                 ; ink x 16 + paper
        sta (cptr),y
        dey
        bpl gcell
        ldx tmp
        dex
        bpl grow
        lda #<t0
        sta txt
        lda #>t0
        sta txt+1
        ldx #1
        ldy #1
        jsr btext
        lda #<t1
        sta txt
        lda #>t1
        sta txt+1
        ldx #2
        ldy #1
        jsr btext
        lda #<t2
        sta txt
        lda #>t2
        sta txt+1
        ldx #3
        ldy #12
        jsr btext
        lda #<t3
        sta txt
        lda #>t3
        sta txt+1
        ldx #12
        ldy #3
        jsr btext
        lda #<thex
        sta txt
        lda #>thex
        sta txt+1
        ldx #4
        ldy #12
        jsr btext
        lda #<h0
        sta txt
        lda #>h0
        sta txt+1
        ldx #5
        ldy #10
        jsr btext
        lda #<h1
        sta txt
        lda #>h1
        sta txt+1
        ldx #6
        ldy #10
        jsr btext
        lda #<h2
        sta txt
        lda #>h2
        sta txt+1
        ldx #7
        ldy #10
        jsr btext
        lda #<h3
        sta txt
        lda #>h3
        sta txt+1
        ldx #8
        ldy #10
        jsr btext
        lda #<h4
        sta txt
        lda #>h4
        sta txt+1
        ldx #9
        ldy #10
        jsr btext
        lda #<h5
        sta txt
        lda #>h5
        sta txt+1
        ldx #10
        ldy #10
        jsr btext
        lda #<h6
        sta txt
        lda #>h6
        sta txt+1
        ldx #11
        ldy #10
        jsr btext
        lda #<h7
        sta txt
        lda #>h7
        sta txt+1
        ldx #12
        ldy #10
        jsr btext
        lda #<h8
        sta txt
        lda #>h8
        sta txt+1
        ldx #13
        ldy #10
        jsr btext
        lda #<h9
        sta txt
        lda #>h9
        sta txt+1
        ldx #14
        ldy #10
        jsr btext
        lda #<h10
        sta txt
        lda #>h10
        sta txt+1
        ldx #15
        ldy #10
        jsr btext
        lda #<h11
        sta txt
        lda #>h11
        sta txt+1
        ldx #16
        ldy #10
        jsr btext
        lda #<h12
        sta txt
        lda #>h12
        sta txt+1
        ldx #17
        ldy #10
        jsr btext
        lda #<h13
        sta txt
        lda #>h13
        sta txt+1
        ldx #18
        ldy #10
        jsr btext
        lda #<h14
        sta txt
        lda #>h14
        sta txt+1
        ldx #19
        ldy #10
        jsr btext
        lda #<h15
        sta txt
        lda #>h15
        sta txt+1
        ldx #20
        ldy #10
        jsr btext
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen
gbmlo   !for r, 0, 15 { !byte <(BITMAP + 320 * (GRID_ROW + r) + 8 * GRID_COL) }
gbmhi   !for r, 0, 15 { !byte >(BITMAP + 320 * (GRID_ROW + r) + 8 * GRID_COL) }
gsclo   !for r, 0, 15 { !byte <(SCREEN + 40 * (GRID_ROW + r) + GRID_COL) }
gschi   !for r, 0, 15 { !byte >(SCREEN + 40 * (GRID_ROW + r) + GRID_COL) }
gpat    !byte $f0, $f0, $f0, $f0, $0f, $0f, $0f, $0f ; four pixels of ink, four of paper
t0      !scr "each cell: ink in the high nybble,"
        !byte 0
t1      !scr "paper in the low one"
        !byte 0
t2      !scr "ink"
        !byte 0
t3      !scr "paper"
        !byte 0
thex    !scr "0123456789abcdef"
        !byte 0
h0      !scr "0"
        !byte 0
h1      !scr "1"
        !byte 0
h2      !scr "2"
        !byte 0
h3      !scr "3"
        !byte 0
h4      !scr "4"
        !byte 0
h5      !scr "5"
        !byte 0
h6      !scr "6"
        !byte 0
h7      !scr "7"
        !byte 0
h8      !scr "8"
        !byte 0
h9      !scr "9"
        !byte 0
h10     !scr "a"
        !byte 0
h11     !scr "b"
        !byte 0
h12     !scr "c"
        !byte 0
h13     !scr "d"
        !byte 0
h14     !scr "e"
        !byte 0
h15     !scr "f"
        !byte 0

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
