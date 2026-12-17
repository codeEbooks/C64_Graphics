; panel.asm -- chapter 12: the picture's rows 0-18 above, five rows of text
; below. Every frame the text mode goes on in line 205, in the empty row 19, and
; the picture's mode in line 251, in the lower border. The monitor stops at
; frame, text_on and pic_on.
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
        lda #0                  ; the background, pair 00: 0, black
        sta BACKGROUND
        lda #0
        sta BORDER
copy    ldx #0                  ; 1,000 bytes of colours: the screen and Color RAM
cploop  lda scrdata,x
        sta SCREEN,x
        lda scrdata+$100,x
        sta SCREEN+$100,x
        lda scrdata+$200,x
        sta SCREEN+$200,x
        lda scrdata+$2e8,x
        sta SCREEN+$2e8,x
        lda coldata,x
        sta COLRAM,x
        lda coldata+$100,x
        sta COLRAM+$100,x
        lda coldata+$200,x
        sta COLRAM+$200,x
        lda coldata+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne cploop
copy_end lda #$18               ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #$3b                ; BMM on
        sta CTRL1
        lda #$d8                ; MCM on
        sta CTRL2
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
frame   lda #205                ; line 205: row 19, empty
pw1     cmp RASTER
        bne pw1
        lda #$1b                ; BMM off...
        sta CTRL1
        lda #$c8                ; ...MCM off...
        sta CTRL2
        lda #$15                ; ...and the characters from the ROM at $1000
        sta MEMPTR
text_on lda #251                ; line 251: the lower border
pw2     cmp RASTER
        bne pw2
        lda #$3b                ; the picture again
        sta CTRL1
        lda #$d8
        sta CTRL2
        lda #$18
        sta MEMPTR
pic_on  jmp frame

; ---- the bitmap, where the VIC-II reads it; the colours after it
        * = BITMAP
        !binary "panel_bitmap.bin"
scrdata !binary "panel_screen.bin"
coldata !binary "panel_colour.bin"
