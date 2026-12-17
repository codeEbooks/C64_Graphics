; techtech.asm -- chapter 33: a logo waving sideways: a character set and an
; XSCROLL for each of its 32 lines, written by a kernel after the stable
; raster at line 110
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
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
        lda #$18                ; the screen at $0400, the letters at $2000
        sta MEMPTR
        lda #$08                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #0
        sta frames
        sta flag
        jsr stable_init         ; timer A in step with the lines (screen off)
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #<kirq              ; the first interrupt
        sta $fffe
        lda #>kirq
        sta $ffff
        lda #110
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
        jsr tech
        jmp main

; tech: the 32 lines' character sets and XSCROLLs for the next frame,
; from the wave, two steps further each frame
tech    lda frames
        asl
        sta phase
        ldx #0
-       txa
        clc
        adc phase
        and #127
        tay
        lda msets,y             ; the set: offset / 8
        sta mtab,x
        lda xsets,y             ; XSCROLL: offset and 7
        sta xtab,x
        inx
        cpx #32
        bne -
teched  rts

; ---- the kernel's interrupt: line 110
!align 255, 0
kirq    +stable za, zx          ; the handler's first instructions: cycle 42
; line 115, a bad line
        lda mtab+0              ; this line's character set...
        ldx xtab+0              ; ...and its XSCROLL
        !fill 135, $ea          ; 135 NOPs: 270 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 116
        lda mtab+1              ; this line's character set...
        ldx xtab+1              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 117
        lda mtab+2              ; this line's character set...
        ldx xtab+2              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 118
        lda mtab+3              ; this line's character set...
        ldx xtab+3              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 119
        lda mtab+4              ; this line's character set...
        ldx xtab+4              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 120
        lda mtab+5              ; this line's character set...
        ldx xtab+5              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 121
        lda mtab+6              ; this line's character set...
        ldx xtab+6              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 122
        lda mtab+7              ; this line's character set...
        ldx xtab+7              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 123, a bad line
        lda mtab+8              ; this line's character set...
        ldx xtab+8              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 124
        lda mtab+9              ; this line's character set...
        ldx xtab+9              ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 125
        lda mtab+10             ; this line's character set...
        ldx xtab+10             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 126
        lda mtab+11             ; this line's character set...
        ldx xtab+11             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 127
        lda mtab+12             ; this line's character set...
        ldx xtab+12             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 128
        lda mtab+13             ; this line's character set...
        ldx xtab+13             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 129
        lda mtab+14             ; this line's character set...
        ldx xtab+14             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 130
        lda mtab+15             ; this line's character set...
        ldx xtab+15             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 131, a bad line
        lda mtab+16             ; this line's character set...
        ldx xtab+16             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 132
        lda mtab+17             ; this line's character set...
        ldx xtab+17             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 133
        lda mtab+18             ; this line's character set...
        ldx xtab+18             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 134
        lda mtab+19             ; this line's character set...
        ldx xtab+19             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 135
        lda mtab+20             ; this line's character set...
        ldx xtab+20             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 136
        lda mtab+21             ; this line's character set...
        ldx xtab+21             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 137
        lda mtab+22             ; this line's character set...
        ldx xtab+22             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 138
        lda mtab+23             ; this line's character set...
        ldx xtab+23             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 139, a bad line
        lda mtab+24             ; this line's character set...
        ldx xtab+24             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 140
        lda mtab+25             ; this line's character set...
        ldx xtab+25             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 141
        lda mtab+26             ; this line's character set...
        ldx xtab+26             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 142
        lda mtab+27             ; this line's character set...
        ldx xtab+27             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 143
        lda mtab+28             ; this line's character set...
        ldx xtab+28             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 144
        lda mtab+29             ; this line's character set...
        ldx xtab+29             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 145
        lda mtab+30             ; this line's character set...
        ldx xtab+30             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 146
        lda mtab+31             ; this line's character set...
        ldx xtab+31             ; ...and its XSCROLL
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
; line 147, a bad line
        lda #$18                ; the text again: set 0...
        ldx #$08                ; ...XSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        sta MEMPTR              ; cycle 8
        stx CTRL2               ; cycle 12
        lda #<birq              ; the frame's interrupt next
        sta $fffe
        lda #>birq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
kout    rti

; ---- the frame's interrupt, line 251
birq    pha
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #1                  ; the main program may go
        sta flag
        lda #<kirq              ; the next interrupt
        sta $fffe
        lda #>kirq
        sta $ffff
        lda #110
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        pla
        rti
nmi     rti                     ; RESTORE: back at once

; ---- the tables
!align 255, 0
mtab    !fill 32, $18           ; each line's $D018, the next frame's
xtab    !fill 32, $08           ; ...and its $D016
; msets: the wave: the set...
msets   !byte 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 30, 30, 30, 30, 30
        !byte 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30
        !byte 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30
        !byte 30, 30, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 26, 26, 26
        !byte 26, 26, 26, 26, 26, 26, 26, 26, 24, 24, 24, 24, 24, 24, 24, 24, 24
        !byte 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24
        !byte 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 26, 26
        !byte 26, 26, 26, 26, 26, 26, 26, 26, 26
; xsets: ...and XSCROLL
xsets   !byte 8, 8, 9, 10, 11, 11, 12, 13, 13, 14, 15, 15, 8, 9, 9, 10, 10, 11, 11
        !byte 12, 12, 13, 13, 14, 14, 14, 14, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 14, 14, 14, 14, 13, 13, 12, 12, 11, 11, 10, 10, 9, 9, 8, 15
        !byte 15, 14, 13, 13, 12, 11, 11, 10, 9, 8, 8, 15, 14, 13, 12, 12, 11, 10
        !byte 10, 9, 8, 8, 15, 14, 14, 13, 13, 12, 12, 11, 11, 10, 10, 9, 9, 9, 9
        !byte 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 9, 9, 9, 9, 10, 10, 11, 11, 12, 12
        !byte 13, 13, 14, 14, 15, 8, 8, 9, 10, 10, 11, 12, 12, 13, 14, 15
; screen: the screen, 1,000 bytes
screen  !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 20, 5, 3, 8, 41, 20, 5, 3, 8, 43, 0, 5, 22, 5, 18, 25, 0, 12, 9, 14
        !byte 5, 0, 15, 6, 0, 20, 8, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 12, 15, 7, 15, 0, 13, 15, 22, 5, 4, 0, 15, 14, 0, 9, 20, 19, 0
        !byte 15, 23, 14, 38, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 27, 0, 20, 15, 0, 30, 28, 0, 16, 9, 24, 5, 12, 19, 43, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 19, 3, 18, 15, 12, 12, 0, 6, 15, 18
        !byte 0, 20, 8, 5, 0, 12, 1, 19, 20, 0, 20, 8, 18, 5, 5, 0, 2, 9, 20, 19
        !byte 38, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 3, 8, 1, 18, 1, 3, 20, 5, 18, 0
        !byte 19, 5, 20, 0, 6, 15, 18, 0, 20, 8, 5, 0, 18, 5, 19, 20, 37, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78
        !byte 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103
        !byte 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117
        !byte 118, 119, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 120, 121, 122, 123
        !byte 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137
        !byte 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157
        !byte 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171
        !byte 172, 173, 174, 175, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 6, 15, 21, 18, 0, 19, 5, 20, 19, 0, 15, 6, 0, 3, 8, 1, 18, 1, 3
        !byte 20, 5, 18, 19, 43, 0, 9, 14, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 19, 5, 20, 0, 11, 0, 20, 8, 5, 0, 12, 15, 7, 15, 0, 19, 20, 1
        !byte 14, 4, 19, 0, 11, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 3, 15, 12, 21, 13, 14, 19, 0, 20, 15, 0, 20, 8, 5, 0, 18, 9, 7, 8
        !byte 20, 37, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 33, 31, 0, 22, 9, 3, 41, 9, 9, 0
        !byte 7, 18, 1, 16, 8, 9, 3, 19, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 3, 8, 1, 16, 20, 5, 18, 0, 30, 30, 43, 0, 20, 5, 3, 8, 41, 20, 5, 3
        !byte 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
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
        !byte 1, 1, 1, 1, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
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
        !byte 1, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1

+stable_code

* = $2000
        !binary "tt0.bin"       ; a character set

* = $2800
        !binary "tt1.bin"       ; a character set

* = $3000
        !binary "tt2.bin"       ; a character set

* = $3800
        !binary "tt3.bin"       ; a character set
