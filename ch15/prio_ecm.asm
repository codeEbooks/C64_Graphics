; prio_ecm.asm -- chapter 15: extended background colour text: the same stripes
; in every program of 15.4, rows 4-11 of the screen, each byte 00011011. Four
; sprites over them: a block behind them, a block in front of them, and a disc
; behind them laid on a block in front of them.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; blocks 192-193: the fish, the figure
MADE    = $3080                 ; blocks 194-201: outline, solid, disc, planet
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; mcview: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
npair   = $0c                   ; mcview: the pairs left in the byte
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; cost: the phase
cnt     = $10                   ; cost: passes of the loop, $10/$11
cp      = $14                   ; mcview: the Color RAM cell, $14/$15
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #0                  ; black, everywhere
        sta BORDER
        sta BACKGROUND
        ldx #0                  ; $2000-$2fff: zeros
        txa
clr     sta $2000,x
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
        inx
        bne clr
        ldx #7                  ; glyph $1f: the stripes
        lda #%00011011
glyph   sta $20f8,x
        dex
        bpl glyph
        ldx #0                  ; every cell: the screen...
cells   lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and Color RAM
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne cells
        ldx #39                 ; the band, rows 4-11: column X of each row
band    lda ecmcode,x
        sta SCREEN+160,x
        sta SCREEN+200,x
        sta SCREEN+240,x
        sta SCREEN+280,x
        sta SCREEN+320,x
        sta SCREEN+360,x
        sta SCREEN+400,x
        sta SCREEN+440,x
        lda #7
        sta COLRAM+160,x
        sta COLRAM+200,x
        sta COLRAM+240,x
        sta COLRAM+280,x
        sta COLRAM+320,x
        sta COLRAM+360,x
        sta COLRAM+400,x
        sta COLRAM+440,x
        dex
        bpl band
        lda #0                  ; background 0, codes $00-$3f
        sta BACKGROUND+0
        lda #6                  ; background 1, codes $40-$7f
        sta BACKGROUND+1
        lda #9                  ; background 2, codes $80-$bf
        sta BACKGROUND+2
        lda #11                 ; background 3, codes $c0-$ff
        sta BACKGROUND+3
        lda #196                ; sprite 0: block 196
        sta POINTERS+0
        lda #10
        sta SP0COL+0
        lda #<222               ; X 222
        sta SP0X+0
        lda #96                 ; Y 96
        sta SP0Y+0
        lda #195                ; sprite 1: block 195
        sta POINTERS+1
        lda #1
        sta SP0COL+1
        lda #<210               ; X 210
        sta SP0X+2
        lda #96                 ; Y 96
        sta SP0Y+2
        lda #195                ; sprite 2: block 195
        sta POINTERS+2
        lda #14
        sta SP0COL+2
        lda #<56                ; X 56
        sta SP0X+4
        lda #96                 ; Y 96
        sta SP0Y+4
        lda #195                ; sprite 3: block 195
        sta POINTERS+3
        lda #14
        sta SP0COL+3
        lda #<128               ; X 128
        sta SP0X+6
        lda #96                 ; Y 96
        sta SP0Y+6
        lda #%00000000          ; the ninth bits of X
        sta MSIGX
        lda #%00001110          ; wide
        sta SPEXPX
prio    lda #%00000101          ; sprites 0 and 2 behind the picture
        sta SPPRIO
        lda #$18                ; the screen at $0400, the rest at $2000
        sta MEMPTR
        lda #$c8
        sta CTRL2
        lda #$5b                ; extended background colour text
        sta CTRL1
        lda #%00001111
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- the band's codes, column by column: the four backgrounds in turn
ecmcode !byte $1f, $5f, $9f, $df, $1f, $5f, $9f, $df, $1f, $5f
        !byte $9f, $df, $1f, $5f, $9f, $df, $1f, $5f, $9f, $df
        !byte $1f, $5f, $9f, $df, $1f, $5f, $9f, $df, $1f, $5f
        !byte $9f, $df, $1f, $5f, $9f, $df, $1f, $5f, $9f, $df

; ---- the shapes, made by tools/sprites.py from shapes.txt and made.txt
        * = SHAPES
        !binary "shapes.bin"
        * = MADE
        !binary "made.bin"
