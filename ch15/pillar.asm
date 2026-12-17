; pillar.asm -- chapter 15: the figure behind a pillar of bricks: the bricks are
; drawn with the pair 11, the cell's own colour, the mortar with 10, $d023; the
; chip counts both as foreground, and the pillar hides the figure.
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
        lda #12
        sta BORDER
        sta BACKGROUND
        ldx #0                  ; $2000-$27ff: zeros, glyph $20 a space
        txa
clr     sta $2000,x
        sta $2100,x
        sta $2200,x
        sta $2300,x
        sta $2400,x
        sta $2500,x
        sta $2600,x
        sta $2700,x
        inx
        bne clr
        ldx #15                 ; the brick and the floor
gl      lda glyphs,x
        sta $2200,x
        dex
        bpl gl
        ldx #0                  ; every cell a space...
cells   lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne cells
        ldx #3                  ; row 2: the pillar
p2      lda #$40
        sta SCREEN+98,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+98,x
        dex
        bpl p2
        ldx #3
p3      lda #$40
        sta SCREEN+138,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+138,x
        dex
        bpl p3
        ldx #3
p4      lda #$40
        sta SCREEN+178,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+178,x
        dex
        bpl p4
        ldx #3
p5      lda #$40
        sta SCREEN+218,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+218,x
        dex
        bpl p5
        ldx #3
p6      lda #$40
        sta SCREEN+258,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+258,x
        dex
        bpl p6
        ldx #3
p7      lda #$40
        sta SCREEN+298,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+298,x
        dex
        bpl p7
        ldx #3
p8      lda #$40
        sta SCREEN+338,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+338,x
        dex
        bpl p8
        ldx #3
p9      lda #$40
        sta SCREEN+378,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+378,x
        dex
        bpl p9
        ldx #3
p10     lda #$40
        sta SCREEN+418,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+418,x
        dex
        bpl p10
        ldx #3
p11     lda #$40
        sta SCREEN+458,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+458,x
        dex
        bpl p11
        ldx #3
p12     lda #$40
        sta SCREEN+498,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+498,x
        dex
        bpl p12
        ldx #3
p13     lda #$40
        sta SCREEN+538,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+538,x
        dex
        bpl p13
        ldx #3
p14     lda #$40
        sta SCREEN+578,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+578,x
        dex
        bpl p14
        ldx #3
p15     lda #$40
        sta SCREEN+618,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+618,x
        dex
        bpl p15
        ldx #3
p16     lda #$40
        sta SCREEN+658,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+658,x
        dex
        bpl p16
        ldx #3
p17     lda #$40
        sta SCREEN+698,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+698,x
        dex
        bpl p17
        ldx #3
p18     lda #$40
        sta SCREEN+738,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+738,x
        dex
        bpl p18
        ldx #3
p19     lda #$40
        sta SCREEN+778,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+778,x
        dex
        bpl p19
        ldx #3
p20     lda #$40
        sta SCREEN+818,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+818,x
        dex
        bpl p20
        ldx #3
p21     lda #$40
        sta SCREEN+858,x
        lda #10                 ; multicolour, own colour red
        sta COLRAM+858,x
        dex
        bpl p21
        ldx #119                ; the floor: rows 22-24
fl      lda #$41
        sta SCREEN+880,x
        lda #8                  ; multicolour, own colour black
        sta COLRAM+880,x
        dex
        bpl fl
        lda #0                  ; 01: $d022, used by no glyph
        sta BG1
        lda #15                 ; 10: $d023, the mortar
        sta BG2
        nop                     ; the figure: outline in front of body, both behind the picture
        lda #194                ; sprite 0: block 194
        sta POINTERS+0
        lda #0
        sta SP0COL+0
        lda #<144               ; X 144
        sta SP0X+0
        lda #188                ; Y 188
        sta SP0Y+0
        lda #193                ; sprite 1: block 193
        sta POINTERS+1
        lda #10
        sta SP0COL+1
        lda #<144               ; X 144
        sta SP0X+2
        lda #188                ; Y 188
        sta SP0Y+2
        lda #%00000000          ; the ninth bits of X
        sta MSIGX
        lda #%00000010
        sta SPMC
        lda #7
        sta SPMC0
        lda #6
        sta SPMC1
        lda #%00000011
        sta SPEXPX
        sta SPEXPY
        sta SPPRIO              ; both behind
        sta SPENA
        lda #$18                ; the screen at $0400, the glyphs at $2000
        sta MEMPTR
        lda #$d8                ; multicolour text
        sta CTRL2
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- the glyphs, a row a byte, in pairs: . 00, a 01, b 10, # 11
glyphs  !byte %11111110         ; ###b: brick
        !byte %11111110         ; ###b: brick
        !byte %11111110         ; ###b: brick
        !byte %10101010         ; bbbb: brick
        !byte %11101111         ; #b##: brick
        !byte %11101111         ; #b##: brick
        !byte %11101111         ; #b##: brick
        !byte %10101010         ; bbbb: brick
        !byte %10101010         ; bbbb: floor
        !byte %11101110         ; #b#b: floor
        !byte %10111011         ; b#b#: floor
        !byte %11101110         ; #b#b: floor
        !byte %10111011         ; b#b#: floor
        !byte %11101110         ; #b#b: floor
        !byte %10111011         ; b#b#: floor
        !byte %11101110         ; #b#b: floor

; ---- the shapes, made by tools/sprites.py from shapes.txt and made.txt
        * = SHAPES
        !binary "shapes.bin"
        * = MADE
        !binary "made.bin"
