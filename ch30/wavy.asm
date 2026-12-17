; wavy.asm -- chapter 30: intro.asm with the logo waving: XSCROLL written for
; every line of it
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 11              ; dark grey
PAPER   = 0                     ; black
frames  = $02                   ; one more each frame
flag    = $03                   ; 1: the frame's interrupt has run
xs      = $04                   ; the scroller's XSCROLL, 0-7
txt     = $05                   ; the next letter (two bytes)
half    = $07                   ; 0: its left half next, 1: its right half
za      = $08                   ; the stable handler keeps A here...
zx      = $09                   ; ...and X here
zy      = $0a                   ; Y, while the song plays
tmp     = $0b                   ; scratch
ROW17   = $06a8                 ; the scroller's rows
ROW18   = $06d0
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
        lda #0                  ; no sprites yet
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
        lda #$10                ; multicolour, 38 columns, XSCROLL 0
        sta CTRL2
        lda #1                  ; the big letters: the highlight...
        sta BG1
        lda #8                  ; ...and the shadow
        sta BG2
        lda #0
        sta frames
        sta flag
        lda #6                  ; XSCROLL 6: the first step makes it 4
        sta xs
        lda #0                  ; the left half first
        sta half
        lda #<text              ; the first letter
        sta txt
        lda #>text
        sta txt+1
        lda #0                  ; song 0...
        jsr INIT                ; ...from its start (init names the machine)
        lda #$1e                ; the screen at $0400, the letters at $3800
        sta MEMPTR
        jsr stable_init         ; timer A in step with the lines (screen off)
        ldx #7                  ; the sprites: letters from blocks 192-199
-       txa
        clc
        adc #192
        sta SCREEN+$3f8,x
        lda scol,x              ; each its own colour
        sta SP0COL,x
        dex
        bpl -
        ldx #15                 ; their places
-       lda places,x
        sta SP0X,x
        dex
        bpl -
        lda #%10000000          ; the ninth bits of X
        sta MSIGX
        lda #$ff                ; all multicolour
        sta SPMC
        lda #1                  ; the highlight, white...
        sta SPMC0
        lda #11                 ; ...the shadow, dark grey
        sta SPMC1
        lda #$ff                ; the sprites on
        sta SPENA
        lda #$1b                ; the screen on: text mode until line 44
        sta CTRL1
        lda #<kirq              ; the first interrupt: the kernel's
        sta $fffe
        lda #>kirq
        sta $ffff
        lda #44
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens

; ---- the main program: a frame's work, after line 252
main    lda flag                ; the frame's interrupt has run?
        beq main
        lda #0
        sta flag
        jsr scroll
        jsr wave
        jsr bars
        jsr waving
        jmp main

; scroll: XSCROLL two pixels on; past 0, eight more and every character
; a column on, and a new column at the right: half a big letter
scroll  lda xs
        sec
        sbc #2
        bmi +                   ; past 0?
        sta xs
        rts
+       and #7                  ; eight more
        sta xs
        ldx #0
-       lda ROW17+1,x           ; both rows a column left
        sta ROW17,x
        lda ROW18+1,x
        sta ROW18,x
        inx
        cpx #39
        bne -
        ldy #0
        lda (txt),y             ; the letter
        bpl +                   ; $ff: the end of the text...
        lda #<text              ; ...from the start again
        sta txt
        lda #>text
        sta txt+1
        lda (txt),y
+       asl                     ; four characters a letter
        asl
        ora half                ; the left or the right half
        sta ROW17+39            ; the top...
        ora #2
        sta ROW18+39            ; ...and the bottom
        lda half
        eor #1
        sta half
        bne +                   ; the right half next: the same letter
        inc txt                 ; the next letter
        bne +
        inc txt+1
+       rts

; wave: each sprite's Y from the wave, eight steps after the one before
wave
        lda frames              ; sprite 0
        and #63
        tax
        lda ys,x
        sta SP0Y+0
        lda frames              ; sprite 1
        clc
        adc #8
        and #63
        tax
        lda ys,x
        sta SP0Y+2
        lda frames              ; sprite 2
        clc
        adc #16
        and #63
        tax
        lda ys,x
        sta SP0Y+4
        lda frames              ; sprite 3
        clc
        adc #24
        and #63
        tax
        lda ys,x
        sta SP0Y+6
        lda frames              ; sprite 4
        clc
        adc #32
        and #63
        tax
        lda ys,x
        sta SP0Y+8
        lda frames              ; sprite 5
        clc
        adc #40
        and #63
        tax
        lda ys,x
        sta SP0Y+10
        lda frames              ; sprite 6
        clc
        adc #48
        and #63
        tax
        lda ys,x
        sta SP0Y+12
        lda frames              ; sprite 7
        clc
        adc #56
        and #63
        tax
        lda ys,x
        sta SP0Y+14
        rts

; waving: each line of the logo its XSCROLL, the wave a step on each frame
waving  lda frames
        sta tmp
        ldx #0
-       lda tmp
        and #31
        tay
        lda xwave,y
        ora #$10
        sta waves,x
        inc tmp
        inx
        cpx #80
        bne -
        rts

; bars: the table of the next frame's colours, one a line: black, then
; three bars, each where its path is
bars    lda #PAPER
        ldx #79
-       sta table,x
        dex
        bpl -
        lda frames              ; bar 0: the path's step...
        clc
        adc #0
        and #63
        tay
        ldx path,y              ; its first line
        ldy #0
-       lda bar0,y
        sta table,x
        inx
        iny
        cpy #14
        bne -
        lda frames              ; bar 1: the path's step...
        asl                     ; ...two a frame
        clc
        adc #21
        and #63
        tay
        ldx path,y              ; its first line
        ldy #0
-       lda bar1,y
        sta table,x
        inx
        iny
        cpy #14
        bne -
        lda frames              ; bar 2: the path's step...
        asl                     ; ...three a frame
        clc
        adc frames
        clc
        adc #42
        and #63
        tay
        ldx path,y              ; its first line
        ldy #0
-       lda bar2,y
        sta table,x
        inx
        iny
        cpy #14
        bne -
        rts

; ---- the kernel's interrupt: line 44 to 131
!align 255, 0
kirq    +stable za, zx          ; the handler's first instructions: cycle 42
; line 44
        lda #$3b                ; bitmap mode
        sta CTRL1
        lda #$18                ; the bitmap at $2000
        sta MEMPTR
; line 51, a bad line
        lda table+0             ; this line's colour
        !fill 192, $ea          ; 192 NOPs: 384 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+0             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 52
        lda table+1             ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+1             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 53
        lda table+2             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+2             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 54
        lda table+3             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+3             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 55
        lda table+4             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+4             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 56
        lda table+5             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+5             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 57
        lda table+6             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+6             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 58
        lda table+7             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+7             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 59, a bad line
        lda table+8             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+8             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 60
        lda table+9             ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+9             ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 61
        lda table+10            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+10            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 62
        lda table+11            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+11            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 63
        lda table+12            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+12            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 64
        lda table+13            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+13            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 65
        lda table+14            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+14            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 66
        lda table+15            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+15            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 67, a bad line
        lda table+16            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+16            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 68
        lda table+17            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+17            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 69
        lda table+18            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+18            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 70
        lda table+19            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+19            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 71
        lda table+20            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+20            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 72
        lda table+21            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+21            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 73
        lda table+22            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+22            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 74
        lda table+23            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+23            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 75, a bad line
        lda table+24            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+24            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 76
        lda table+25            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+25            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 77
        lda table+26            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+26            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 78
        lda table+27            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+27            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 79
        lda table+28            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+28            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 80
        lda table+29            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+29            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 81
        lda table+30            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+30            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 82
        lda table+31            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+31            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 83, a bad line
        lda table+32            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+32            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 84
        lda table+33            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+33            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 85
        lda table+34            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+34            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 86
        lda table+35            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+35            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 87
        lda table+36            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+36            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 88
        lda table+37            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+37            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 89
        lda table+38            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+38            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 90
        lda table+39            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+39            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 91, a bad line
        lda table+40            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+40            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 92
        lda table+41            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+41            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 93
        lda table+42            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+42            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 94
        lda table+43            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+43            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 95
        lda table+44            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+44            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 96
        lda table+45            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+45            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 97
        lda table+46            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+46            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 98
        lda table+47            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+47            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 99, a bad line
        lda table+48            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+48            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 100
        lda table+49            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+49            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 101
        lda table+50            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+50            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 102
        lda table+51            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+51            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 103
        lda table+52            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+52            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 104
        lda table+53            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+53            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 105
        lda table+54            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+54            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 106
        lda table+55            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+55            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 107, a bad line
        lda table+56            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+56            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 108
        lda table+57            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+57            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 109
        lda table+58            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+58            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 110
        lda table+59            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+59            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 111
        lda table+60            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+60            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 112
        lda table+61            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+61            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 113
        lda table+62            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+62            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 114
        lda table+63            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+63            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 115, a bad line
        lda table+64            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+64            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 116
        lda table+65            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+65            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 117
        lda table+66            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+66            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 118
        lda table+67            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+67            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 119
        lda table+68            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+68            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 120
        lda table+69            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+69            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 121
        lda table+70            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+70            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 122
        lda table+71            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+71            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 123, a bad line
        lda table+72            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+72            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 124
        lda table+73            ; this line's colour
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+73            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 125
        lda table+74            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+74            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 126
        lda table+75            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+75            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 127
        lda table+76            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+76            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 128
        lda table+77            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+77            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 129
        lda table+78            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+78            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 130
        lda table+79            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta BACKGROUND          ; cycle 4
        lda waves+79            ; XSCROLL for this line
        sta CTRL2               ; cycle 12
; line 131, a bad line
        lda #PAPER              ; black again
        jmp * + 3               ; 3 cycles
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        sta BACKGROUND          ; cycle 4
        lda #$10                ; XSCROLL 0 again
        sta CTRL2
        lda #$1b                ; text mode: row 10 is empty in both
        sta CTRL1
        lda #$1e                ; the letters at $3800
        sta MEMPTR
        sty zy
music   jsr PLAY                ; the song: a tick
played
        lda #<sirq              ; the next interrupt
        sta $fffe
        lda #>sirq
        sta $ffff
        lda #184
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldy zy
        ldx zx
        lda za
kout    rti

; ---- the scroller's XSCROLL, in row 16, and 0 again in row 19
sirq    pha
        lda xs
        ora #$10                ; multicolour, 38 columns
        sta CTRL2
        lda #<eirq
        sta $fffe
        lda #>eirq
        sta $ffff
        lda #204
        sta RASTER
        lda #1
        sta IRR
        pla
        rti
eirq    pha
        lda #$10                ; XSCROLL 0
        sta CTRL2
        lda #<birq
        sta $fffe
        lda #>birq
        sta $ffff
        lda #249
        sta RASTER
        lda #1
        sta IRR
        pla
        rti

; ---- the frame's interrupt, line 249
birq    pha
        lda #$13                ; 24 rows: the border stays open
        sta CTRL1
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #252
-       cmp RASTER              ; wait for line 252
        bne -
        lda #$1b                ; 25 rows again, for the next frame
        sta CTRL1
        lda #1                  ; the main program may go
        sta flag
        lda #<kirq
        sta $fffe
        lda #>kirq
        sta $ffff
        lda #44
        sta RASTER
        lda #1
        sta IRR
        pla
        rti
nmi     rti                     ; RESTORE: back at once

; ---- the tables
!align 255, 0
table   !fill 80, 0             ; the colours of lines 51-130, one a line
waves   !fill 80, 16            ; the logo's $D016, one a line
; xwave: XSCROLL, a wave of 32 steps
xwave   !byte 4, 4, 5, 5, 6, 6, 7, 7, 7, 7, 7, 6, 6, 5, 5, 4, 4, 3, 2, 2, 1, 1, 0
        !byte 0, 0, 0, 0, 1, 1, 2, 2, 3
; path: a bar's first line, 64 steps
path    !byte 33, 36, 39, 43, 46, 49, 51, 54, 56, 59, 60, 62, 63, 65, 65, 66, 66
        !byte 66, 65, 65, 63, 62, 60, 59, 56, 54, 51, 49, 46, 43, 39, 36, 33, 30
        !byte 27, 23, 20, 17, 15, 12, 10, 7, 6, 4, 3, 1, 1, 0, 0, 0, 1, 1, 3, 4, 6
        !byte 7, 10, 12, 15, 17, 20, 23, 27, 30
bar0    !byte 6, 6, 14, 14, 3, 3, 1, 1, 3, 3, 14, 14, 6, 6 ; bar 0's colours
bar1    !byte 9, 9, 2, 2, 10, 10, 1, 1, 10, 10, 2, 2, 9, 9 ; bar 1's colours
bar2    !byte 11, 11, 5, 5, 13, 13, 1, 1, 13, 13, 5, 5, 11, 11 ; bar 2's colours
; ys: the sprites' Y, 64 steps
ys      !byte 248, 249, 249, 250, 251, 251, 252, 252, 253, 253, 254, 254, 254, 255
        !byte 255, 255, 255, 255, 255, 255, 254, 254, 254, 253, 253, 252, 252, 251
        !byte 251, 250, 249, 249, 248, 247, 247, 246, 245, 245, 244, 244, 243, 243
        !byte 242, 242, 242, 241, 241, 241, 241, 241, 241, 241, 242, 242, 242, 243
        !byte 243, 244, 244, 245, 245, 246, 247, 247
; places: X (low eight bits) and Y of each
places  !byte 56, 248, 88, 253, 120, 255, 152, 253, 184, 248, 216, 243, 248, 241
        !byte 24, 243
scol    !byte 2, 8, 7, 5, 3, 14, 4, 10 ; their colours
; text: the scroller's letters, $ff the end
text    !byte 8, 5, 12, 12, 15, 0, 6, 18, 15, 13, 0, 3, 8, 1, 16, 20, 5, 18, 0, 30
        !byte 27, 0, 15, 6, 0, 3, 33, 31, 0, 22, 9, 3, 41, 9, 9, 0, 7, 18, 1, 16
        !byte 8, 9, 3, 19, 37, 0, 15, 14, 0, 20, 8, 9, 19, 0, 19, 3, 18, 5, 5, 14
        !byte 43, 0, 1, 0, 12, 15, 7, 15, 0, 9, 14, 0, 13, 21, 12, 20, 9, 3, 15
        !byte 12, 15, 21, 18, 0, 2, 9, 20, 13, 1, 16, 38, 0, 2, 1, 18, 19, 0, 2, 5
        !byte 8, 9, 14, 4, 0, 9, 20, 38, 0, 20, 8, 9, 19, 0, 19, 3, 18, 15, 12, 12
        !byte 5, 18, 38, 0, 19, 16, 18, 9, 20, 5, 19, 0, 9, 14, 0, 20, 8, 5, 0, 15
        !byte 16, 5, 14, 0, 2, 15, 18, 4, 5, 18, 0, 1, 14, 4, 0, 1, 0, 19, 15, 14
        !byte 7, 0, 6, 18, 15, 13, 0, 3, 33, 31, 0, 19, 9, 4, 0, 1, 21, 4, 9, 15
        !byte 37, 0, 5, 22, 5, 18, 25, 0, 16, 9, 24, 5, 12, 0, 9, 19, 0, 16, 8, 15
        !byte 20, 15, 7, 18, 1, 16, 8, 5, 4, 38, 0, 1, 14, 4, 0, 16, 1, 9, 14, 20
        !byte 5, 4, 0, 1, 7, 1, 9, 14, 0, 2, 25, 0, 20, 8, 5, 0, 2, 15, 15, 11, 42
        !byte 19, 0, 13, 15, 4, 5, 12, 37, 0, 0, 0, 0, 0, 0, 255
; screen: the screen, 1,000 bytes
screen  !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 112
        !byte 16, 16, 23, 0, 0, 16, 16, 97, 118, 16, 97, 16, 16, 16, 16, 16, 16
        !byte 16, 16, 0, 0, 0, 0, 0, 0, 16, 16, 0, 16, 16, 113, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 16, 0, 113, 0, 0, 16, 0, 112, 112, 0, 96, 96, 0, 0, 112
        !byte 112, 112, 112, 112, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 0, 112, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 16, 0, 97, 0, 16, 0, 96, 0, 160, 0, 96, 96, 0, 0
        !byte 160, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0, 0, 0, 16, 0, 160, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 16, 0, 26, 16, 0, 160, 0, 160, 0, 96, 96, 0, 0
        !byte 160, 0, 0, 0, 0, 0, 0, 0, 0, 96, 96, 0, 0, 0, 16, 0, 160, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 16, 0, 97, 16, 96, 128, 0, 128, 0, 96, 96, 0, 0
        !byte 128, 0, 0, 0, 0, 0, 0, 0, 0, 0, 96, 0, 0, 0, 16, 0, 128, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 128, 0, 16, 0, 96, 0, 0, 128, 0, 96, 96, 0, 0, 129
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 0, 128, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 16, 0, 0, 32, 0, 0, 32, 0, 96, 16, 97, 16, 16, 16, 16
        !byte 16, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 0, 32, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 33, 32, 32, 32, 32, 32, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 179, 209, 207, 176, 198, 185, 179, 217, 185
        !byte 185, 176, 183, 194, 177, 192, 184, 185, 179, 195, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 179, 184, 177, 192, 196, 181, 194, 176, 206
        !byte 203, 219, 176, 177, 176, 180, 181, 189, 191, 176, 185, 190, 196, 194
        !byte 191, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 189, 197, 195, 185, 179, 176, 182, 194, 191, 189, 176
        !byte 179, 209, 207, 176, 195, 185, 180, 176, 177, 197, 180, 185, 191, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
; colours: Color RAM, 1,000 bytes
colours !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 7
        !byte 7, 6, 0, 0, 7, 7, 7, 1, 7, 7, 6, 7, 7, 7, 7, 7, 7, 7, 6, 0, 0, 0, 0
        !byte 1, 7, 7, 6, 7, 7, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 7, 6, 0, 1, 7, 7
        !byte 6, 1, 7, 7, 1, 7, 7, 6, 6, 6, 6, 6, 6, 0, 0, 0, 0, 1, 7, 7, 6, 7, 7
        !byte 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 10, 10, 6, 10, 10, 10, 6, 1, 10
        !byte 10, 1, 10, 10, 6, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 10, 10, 6, 10, 10, 6
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 10, 10, 6, 10, 10, 6, 6, 1, 10, 10, 1
        !byte 10, 10, 6, 0, 0, 0, 0, 1, 10, 10, 10, 10, 1, 10, 10, 6, 10, 10, 6, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 8, 8, 8, 8, 8, 6, 0, 1, 8, 8, 1, 8, 8, 6
        !byte 0, 0, 0, 0, 0, 6, 6, 6, 6, 1, 8, 8, 6, 8, 8, 6, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 1, 8, 8, 8, 8, 6, 0, 1, 8, 8, 1, 8, 8, 6, 1, 1, 1, 1, 0, 0
        !byte 0, 0, 0, 1, 8, 8, 6, 8, 8, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2
        !byte 2, 6, 0, 0, 1, 2, 2, 6, 2, 2, 2, 2, 2, 2, 2, 6, 0, 0, 0, 0, 1, 2, 2
        !byte 6, 2, 2, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 6, 6, 6, 0, 0, 6, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 0, 0, 0, 0, 0, 6, 6, 6, 6, 6, 6, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5
        !byte 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0

+stable_code

* = $1000
INIT    = $1000                 ; song.sid's init: song A
PLAY    = $11b6                 ; song.sid's play: a tick
; C64 SID Audio, chapter 31: song.sid after its header and load address
        !binary "song.sid",, $7e

* = $2000
        !binary "bitmap.bin"    ; the logo's bitmap, rows 0-9

* = $3000
        !binary "sprites.bin"   ; the sprites' letters: SPRITES!

* = $3800
        !binary "letters.bin"   ; the letters: big, then small
