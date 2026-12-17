; pairs.asm -- chapter 12: the byte %00011011 in 32 blocks of 3 x 4 cells. Upper
; blocks: the screen byte $72 and Color RAM 0-15. Lower blocks: the screen's
; high nybble 0-15, its low nybble 2 and Color RAM 5.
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
        ldx #15                 ; the blocks, 15 to 0
pblk    stx kk
        lda bkcol,x
        sta bcol
        lda bkup,x
        sta brow                ; the upper block
        lda #$72
        sta scrb
        lda kk
        sta colb                ; Color RAM: k
        jsr block
        ldx kk
        lda bklow,x
        sta brow                ; the lower block
        txa
        asl
        asl
        asl
        asl
        ora #$02
        sta scrb                ; the high nybble: k
        lda #5
        sta colb
        jsr block
        ldx kk
        dex
        bpl pblk
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- block k: its column, the upper block's row, the lower block's row
bkcol   !byte 5, 9, 13, 17, 21, 25, 29, 33, 5, 9, 13, 17, 21, 25, 29, 33
bkup    !byte 2, 2, 2, 2, 2, 2, 2, 2, 7, 7, 7, 7, 7, 7, 7, 7
bklow   !byte 13, 13, 13, 13, 13, 13, 13, 13, 18, 18, 18, 18, 18, 18, 18, 18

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

; ---- block: 4 rows of 3 cells from row brow, column bcol: every byte
; ---- %00011011, every screen byte scrb, every Color RAM colb
block   lda #4
        sta rows7
        ldx brow
blrow   lda rowlo,x             ; the screen and Color RAM: row X, column bcol
        clc
        adc bcol
        sta cptr
        sta ccol
        lda rowhi,x
        adc #0
        sta cptr+1
        clc
        adc #$d4
        sta ccol+1
        ldy #2
blcol   lda scrb
        sta (cptr),y
        lda colb
        sta (ccol),y
        dey
        bpl blcol
        lda bcol                ; the bitmap: $2000 + 320 x row + 8 x column
        asl
        asl
        asl                     ; 8 x the column; bit 8 in the carry
        sta ptr
        lda #0
        rol
        sta ptr+1
        lda ptr
        clc
        adc browlo,x
        sta ptr
        lda ptr+1
        adc browhi,x
        sta ptr+1
        ldy #23                 ; 3 cells, 24 bytes
        lda #%00011011
blbyte  sta (ptr),y
        dey
        bpl blbyte
        inx
        dec rows7
        bne blrow
        rts
browlo  !for r, 0, 24 { !byte <(BITMAP + 320 * r) }
browhi  !for r, 0, 24 { !byte >(BITMAP + 320 * r) }
