; plasma.asm -- chapter 33: twelve rows of plasma: sixteen shades as
; characters, the sum of two tables of sines for each cell
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 11
PAPER   = 0
frames  = $02                   ; one more each frame
flag    = $03                   ; 1: the frame's interrupt has run
za      = $08                   ; the stable handler keeps A here...
zx      = $09                   ; ...and X here
tmp     = $0a                   ; scratch
phase   = $0b                   ; the wave's step this frame
src     = $10                   ; a letter's eight bytes (two bytes)
dst     = $12                   ; where they go (two bytes)
        * = $0810
start   jmp setup               ; the program is at $4000

* = $4000
setup   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #$0b                ; the screen off while it is filled
        sta CTRL1
        lda #BORDER_COLOUR
        sta BORDER
        lda #PAPER
        sta BACKGROUND
        lda #0                  ; no sprites
        sta SPENA
        ldx #0                  ; the screen and Color RAM, from their copies
-       lda screen,x
        sta SCREEN,x
        lda screen+$100,x
        sta SCREEN+$100,x
        lda screen+$200,x
        sta SCREEN+$200,x
        lda screen+$2e8,x
        sta SCREEN+$2e8,x
        lda colours,x
        sta COLRAM,x
        lda colours+$100,x
        sta COLRAM+$100,x
        lda colours+$200,x
        sta COLRAM+$200,x
        lda colours+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #$1e                ; the screen at $0400, the letters at $3800
        sta MEMPTR
        lda #$08                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #0
        sta frames
        sta flag
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #<birq              ; the first interrupt
        sta $fffe
        lda #>birq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens

; ---- the main program: a frame's work, after line 251
main    lda flag                ; the frame's interrupt has run?
        beq main
        lda #0
        sta flag
        jsr plasma
        jmp main

; plasma: the sums of the next frame. x(c) and y(r), each two sines;
; then for each cell the shade of x(c) + y(r), at most 252: no carry
plasma  ldx #39                 ; x(c): sine(3c + f) + sine(2c + 3f)
        lda frames
        sta tmp                 ; f
        asl
        clc
        adc tmp
        sta phase               ; 3f
-       txa
        asl
        sta src                 ; 2c
        txa
        clc
        adc src                 ; 3c
        clc
        adc tmp
        and #63                 ; 3c + f
        tay
        lda sine,y
        sta src+1
        lda src
        clc
        adc phase
        and #63                 ; 2c + 3f
        tay
        lda sine,y
        clc
        adc src+1
        sta xbuf,x
        dex
        bpl -
        ldx #11                 ; y(r): sine(5r + 2f) + sine(3r + f)
-       stx src                 ; r
        txa
        asl
        asl
        clc
        adc src                 ; 5r
        clc
        adc tmp
        clc
        adc tmp
        and #63                 ; 5r + 2f
        tay
        lda sine,y
        sta src+1
        txa
        asl
        clc
        adc src                 ; 3r
        clc
        adc tmp
        and #63                 ; 3r + f
        tay
        lda sine,y
        clc
        adc src+1
        sta ybuf,x
        dex
        bpl -
        lda ybuf+0              ; row 12: y(r) into its ADC
        sta .y0+1
        ldx #39
        clc
.c0     lda xbuf,x
.y0     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+480,x
        dex
        bpl .c0
        lda ybuf+1              ; row 13: y(r) into its ADC
        sta .y1+1
        ldx #39
        clc
.c1     lda xbuf,x
.y1     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+520,x
        dex
        bpl .c1
        lda ybuf+2              ; row 14: y(r) into its ADC
        sta .y2+1
        ldx #39
        clc
.c2     lda xbuf,x
.y2     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+560,x
        dex
        bpl .c2
        lda ybuf+3              ; row 15: y(r) into its ADC
        sta .y3+1
        ldx #39
        clc
.c3     lda xbuf,x
.y3     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+600,x
        dex
        bpl .c3
        lda ybuf+4              ; row 16: y(r) into its ADC
        sta .y4+1
        ldx #39
        clc
.c4     lda xbuf,x
.y4     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+640,x
        dex
        bpl .c4
        lda ybuf+5              ; row 17: y(r) into its ADC
        sta .y5+1
        ldx #39
        clc
.c5     lda xbuf,x
.y5     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+680,x
        dex
        bpl .c5
        lda ybuf+6              ; row 18: y(r) into its ADC
        sta .y6+1
        ldx #39
        clc
.c6     lda xbuf,x
.y6     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+720,x
        dex
        bpl .c6
        lda ybuf+7              ; row 19: y(r) into its ADC
        sta .y7+1
        ldx #39
        clc
.c7     lda xbuf,x
.y7     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+760,x
        dex
        bpl .c7
        lda ybuf+8              ; row 20: y(r) into its ADC
        sta .y8+1
        ldx #39
        clc
.c8     lda xbuf,x
.y8     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+800,x
        dex
        bpl .c8
        lda ybuf+9              ; row 21: y(r) into its ADC
        sta .y9+1
        ldx #39
        clc
.c9     lda xbuf,x
.y9     adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+840,x
        dex
        bpl .c9
        lda ybuf+10             ; row 22: y(r) into its ADC
        sta .y10+1
        ldx #39
        clc
.c10    lda xbuf,x
.y10    adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+880,x
        dex
        bpl .c10
        lda ybuf+11             ; row 23: y(r) into its ADC
        sta .y11+1
        ldx #39
        clc
.c11    lda xbuf,x
.y11    adc #0                  ; y(r), written above
        tay
        lda shade,y
        sta SCREEN+920,x
        dex
        bpl .c11
plasmaed rts

; ---- the frame's interrupt, line 251
birq    pha
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #1                  ; the main program may go
        sta flag
        lda #1                  ; acknowledged
        sta IRR
        pla
        rti
nmi     rti                     ; RESTORE: back at once

; ---- the tables
!align 255, 0
; shade: the sum's character
shade   !byte 64, 64, 64, 64, 64, 64, 64, 64, 65, 65, 65, 65, 65, 65, 65, 65, 66
        !byte 66, 66, 66, 66, 66, 66, 66, 67, 67, 67, 67, 67, 67, 67, 67, 68, 68
        !byte 68, 68, 68, 68, 68, 68, 69, 69, 69, 69, 69, 69, 69, 69, 70, 70, 70
        !byte 70, 70, 70, 70, 70, 71, 71, 71, 71, 71, 71, 71, 71, 72, 72, 72, 72
        !byte 72, 72, 72, 72, 73, 73, 73, 73, 73, 73, 73, 73, 74, 74, 74, 74, 74
        !byte 74, 74, 74, 75, 75, 75, 75, 75, 75, 75, 75, 76, 76, 76, 76, 76, 76
        !byte 76, 76, 77, 77, 77, 77, 77, 77, 77, 77, 78, 78, 78, 78, 78, 78, 78
        !byte 78, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79, 79
        !byte 78, 78, 78, 78, 78, 78, 78, 78, 77, 77, 77, 77, 77, 77, 77, 77, 76
        !byte 76, 76, 76, 76, 76, 76, 76, 75, 75, 75, 75, 75, 75, 75, 75, 74, 74
        !byte 74, 74, 74, 74, 74, 74, 73, 73, 73, 73, 73, 73, 73, 73, 72, 72, 72
        !byte 72, 72, 72, 72, 72, 71, 71, 71, 71, 71, 71, 71, 71, 70, 70, 70, 70
        !byte 70, 70, 70, 70, 69, 69, 69, 69, 69, 69, 69, 69, 68, 68, 68, 68, 68
        !byte 68, 68, 68, 67, 67, 67, 67, 67, 67, 67, 67, 66, 66, 66, 66, 66, 66
        !byte 66, 66, 65, 65, 65, 65, 65, 65, 65, 65, 64, 64, 64, 64, 64, 64, 64
        !byte 64
; sine: 64 steps, 0-63
sine    !byte 32, 35, 38, 41, 44, 46, 49, 51, 54, 56, 58, 59, 61, 62, 62, 63, 63
        !byte 63, 62, 62, 61, 59, 58, 56, 54, 51, 49, 46, 44, 41, 38, 35, 32, 28
        !byte 25, 22, 19, 17, 14, 12, 9, 7, 5, 4, 2, 1, 1, 0, 0, 0, 1, 1, 2, 4, 5
        !byte 7, 9, 12, 14, 17, 19, 22, 25, 28
xbuf    !fill 40, 0             ; x(c)
ybuf    !fill 12, 0             ; y(r)
; screen: the screen, 1,000 bytes
screen  !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 12, 1, 19, 13
        !byte 1, 43, 0, 19, 9, 24, 20, 5, 5, 14, 0, 19, 8, 1, 4, 5, 19, 0, 13, 1
        !byte 4, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 6, 0, 3, 8, 1, 18, 1, 3
        !byte 20, 5, 18, 19, 38, 0, 1, 14, 4, 0, 6, 15, 18, 0, 5, 1, 3, 8, 0, 3, 5
        !byte 12, 12, 0, 0, 0, 0, 0, 0, 0, 0, 20, 8, 5, 0, 19, 21, 13, 0, 15, 6, 0
        !byte 20, 23, 15, 0, 20, 1, 2, 12, 5, 19, 0, 15, 6, 0, 19, 9, 14, 5, 19
        !byte 43, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 20, 8, 5, 0, 19, 8, 1, 4, 5, 0, 15, 6, 0
        !byte 24, 0, 16, 12, 21, 19, 0, 25, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 8, 1, 16
        !byte 20, 5, 18, 0, 30, 30, 43, 0, 16, 12, 1, 19, 13, 1, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64
        !byte 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
; colours: Color RAM, 1,000 bytes
colours !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 4, 4, 4
        !byte 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4
        !byte 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4
        !byte 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1

* = $3800
        !binary "plasmacs.bin"  ; the characters
