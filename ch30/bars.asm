; bars.asm -- chapter 30: logo.asm with bars behind it: a stable interrupt at
; line 44 and a kernel that writes the background in cycle 4 of lines 51-131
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
        lda #$1e                ; the screen at $0400, the letters at $3800
        sta MEMPTR
        jsr stable_init         ; timer A in step with the lines (screen off)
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

; ---- the main program: a frame's work, after line 249
main    lda flag                ; the frame's interrupt has run?
        beq main
        lda #0
        sta flag
        jsr bars
        jmp main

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
; line 52
        lda table+1             ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 53
        lda table+2             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 54
        lda table+3             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 55
        lda table+4             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 56
        lda table+5             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 57
        lda table+6             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 58
        lda table+7             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 59, a bad line
        lda table+8             ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 60
        lda table+9             ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 61
        lda table+10            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 62
        lda table+11            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 63
        lda table+12            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 64
        lda table+13            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 65
        lda table+14            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 66
        lda table+15            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 67, a bad line
        lda table+16            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 68
        lda table+17            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 69
        lda table+18            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 70
        lda table+19            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 71
        lda table+20            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 72
        lda table+21            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 73
        lda table+22            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 74
        lda table+23            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 75, a bad line
        lda table+24            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 76
        lda table+25            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 77
        lda table+26            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 78
        lda table+27            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 79
        lda table+28            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 80
        lda table+29            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 81
        lda table+30            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 82
        lda table+31            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 83, a bad line
        lda table+32            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 84
        lda table+33            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 85
        lda table+34            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 86
        lda table+35            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 87
        lda table+36            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 88
        lda table+37            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 89
        lda table+38            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 90
        lda table+39            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 91, a bad line
        lda table+40            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 92
        lda table+41            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 93
        lda table+42            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 94
        lda table+43            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 95
        lda table+44            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 96
        lda table+45            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 97
        lda table+46            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 98
        lda table+47            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 99, a bad line
        lda table+48            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 100
        lda table+49            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 101
        lda table+50            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 102
        lda table+51            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 103
        lda table+52            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 104
        lda table+53            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 105
        lda table+54            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 106
        lda table+55            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 107, a bad line
        lda table+56            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 108
        lda table+57            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 109
        lda table+58            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 110
        lda table+59            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 111
        lda table+60            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 112
        lda table+61            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 113
        lda table+62            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 114
        lda table+63            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 115, a bad line
        lda table+64            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 116
        lda table+65            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 117
        lda table+66            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 118
        lda table+67            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 119
        lda table+68            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 120
        lda table+69            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 121
        lda table+70            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 122
        lda table+71            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 123, a bad line
        lda table+72            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 124
        lda table+73            ; this line's colour
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta BACKGROUND          ; cycle 4
; line 125
        lda table+74            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 126
        lda table+75            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 127
        lda table+76            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 128
        lda table+77            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 129
        lda table+78            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 130
        lda table+79            ; this line's colour
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta BACKGROUND          ; cycle 4
; line 131, a bad line
        lda #PAPER              ; black again
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta BACKGROUND          ; cycle 4
        lda #$1b                ; text mode: row 10 is empty in both
        sta CTRL1
        lda #$1e                ; the letters at $3800
        sta MEMPTR
        sty zy
        lda #<birq              ; the next interrupt
        sta $fffe
        lda #>birq
        sta $ffff
        lda #249
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldy zy
        ldx zx
        lda za
kout    rti

; ---- the frame's interrupt, line 249
birq    pha
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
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
; path: a bar's first line, 64 steps
path    !byte 33, 36, 39, 43, 46, 49, 51, 54, 56, 59, 60, 62, 63, 65, 65, 66, 66
        !byte 66, 65, 65, 63, 62, 60, 59, 56, 54, 51, 49, 46, 43, 39, 36, 33, 30
        !byte 27, 23, 20, 17, 15, 12, 10, 7, 6, 4, 3, 1, 1, 0, 0, 0, 1, 1, 3, 4, 6
        !byte 7, 10, 12, 15, 17, 20, 23, 27, 30
bar0    !byte 6, 6, 14, 14, 3, 3, 1, 1, 3, 3, 14, 14, 6, 6 ; bar 0's colours
bar1    !byte 9, 9, 2, 2, 10, 10, 1, 1, 10, 10, 2, 2, 9, 9 ; bar 1's colours
bar2    !byte 11, 11, 5, 5, 13, 13, 1, 1, 13, 13, 5, 5, 11, 11 ; bar 2's colours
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
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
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
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

+stable_code

* = $2000
        !binary "bitmap.bin"    ; the logo's bitmap, rows 0-9

* = $3800
        !binary "letters.bin"   ; the letters: big, then small
