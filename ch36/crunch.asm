; crunch.asm -- chapter 36: line crunch: lines 55 to 54 + k each end their bad
; line before it starts, and take a row away; k from 0 to 24, one more every
; four frames
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 14
PAPER   = 6
frames  = $02                   ; one more each frame
flag    = $03                   ; 1: the frame's interrupt has run
za      = $04                   ; the handlers keep A here...
zx      = $05                   ; ...X here...
zy      = $06                   ; ...and Y here
kk      = $08                   ; crunch.asm: the rows to take away this frame
tmp     = $0a                   ; scratch
pos     = $0c                   ; vsp.asm: the pixels moved, 0-319 (two bytes)
spr     = $10                   ; stretch.asm: the sprite
mask    = $11                   ; ...its bit clear
cnt     = $12                   ; ...rows to go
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
        ldx #23                 ; the 24 bytes after the screen: a text...
-       lda tail,x
        sta SCREEN+1000,x
        lda #1                  ; ...in white
        sta COLRAM+1000,x
        dex
        bpl -
        lda #0                  ; no row taken away in the first frame
        sta kk
        jsr stable_init         ; timer A in step with the lines (screen off)
        lda #$1f                ; the screen on: 25 rows, YSCROLL 7
        sta CTRL1
        lda #<kirq              ; the first interrupt
        sta $fffe
        lda #>kirq
        sta $ffff
        lda #44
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
        jsr aimc
        jmp main

; aimc: the rows to take away next frame, one more every four frames
aimc    lda frames
        lsr
        lsr
-       cmp #25                 ; 0 to 24...
        bcc +
        sbc #25
        jmp -
+       sta kk                  ; ...and again
aimed   rts

; ---- the kernel's interrupt: line 44
!align 255, 0
kirq    +stable za, zx          ; the handler's first instructions: cycle 42
        lda #$1f                ; YSCROLL 7, as it is
        jmp * + 3               ; 3 cycles
        !fill 310, $ea          ; 310 NOPs: 620 cycles
        sta CTRL1               ; cycle 40: the clock's anchor
        !fill 8, $ea            ; 16 cycles: the first STA in cycle 8 of line 55
        ldx #0                  ; rows taken away so far
; a turn of 63 cycles, a line: in cycle 8 of line 55 + x the YSCROLL of
; the next line, so that this line's bad line ends before it begins
cloop   cpx kk                  ; all of them?
        beq cdone
        lda ytab,x              ; the YSCROLL of line 56 + x...
cstore  sta CTRL1               ; ...in cycle 8 of line 55 + x
        inx
        jmp * + 3               ; 45 cycles: the turn is a line long
        !fill 21, $ea           ; 21 NOPs: 42 cycles
        jmp cloop
cdone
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
        lda #$1f                ; YSCROLL 7: lines 48-54 match no row
        sta CTRL1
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
        lda #44
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        pla
        rti
nmi     rti                     ; RESTORE: back at once

; ---- the tables
!align 255, 0
; ytab: the YSCROLL of line 56 + x
ytab    !byte 24, 25, 26, 27, 28, 29, 30, 31, 24, 25, 26, 27, 28, 29, 30, 31, 24
        !byte 25, 26, 27, 28, 29, 30, 31
; tail: $07E8-$07FF
tail    !byte 29, 31, 0, 13, 15, 18, 5, 0, 2, 25, 20, 5, 19, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0
; screen: the screen, 1,000 bytes
screen  !byte 18, 15, 23, 0, 27, 27, 43, 0, 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0
        !byte 2, 25, 0, 12, 9, 14, 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0
        !byte 18, 15, 23, 0, 27, 28, 43, 0, 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38
        !byte 0, 12, 9, 14, 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18
        !byte 15, 23, 0, 27, 29, 43, 0, 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2
        !byte 25, 0, 12, 9, 14, 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18
        !byte 15, 23, 0, 27, 30, 43, 0, 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0
        !byte 12, 9, 14, 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15
        !byte 23, 0, 27, 31, 43, 0, 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0
        !byte 12, 9, 14, 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15
        !byte 23, 0, 27, 32, 43, 0, 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12
        !byte 9, 14, 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23
        !byte 0, 27, 33, 43, 0, 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12
        !byte 9, 14, 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0
        !byte 27, 34, 43, 0, 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14
        !byte 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 27
        !byte 35, 43, 0, 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14
        !byte 5, 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 27
        !byte 36, 43, 0, 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0
        !byte 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 27
        !byte 43, 0, 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5
        !byte 0, 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 28
        !byte 43, 0, 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0, 3
        !byte 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 29, 43
        !byte 0, 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5, 0
        !byte 3, 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 30, 43
        !byte 0, 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0, 3, 18
        !byte 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 31, 43, 0
        !byte 20, 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5, 0, 3
        !byte 18, 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 32, 43, 0
        !byte 1, 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0, 3, 18, 21
        !byte 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 33, 43, 0, 20
        !byte 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5, 0, 3, 18
        !byte 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 34, 43, 0, 1
        !byte 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0, 3, 18, 21
        !byte 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 35, 43, 0, 20
        !byte 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5, 0, 3, 18
        !byte 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 36, 43, 0, 1
        !byte 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0, 3, 18, 21
        !byte 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29, 27, 43, 0, 20
        !byte 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5, 0, 3, 18
        !byte 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29, 28, 43, 0, 1
        !byte 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0, 3, 18, 21
        !byte 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29, 29, 43, 0, 20
        !byte 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5, 0, 3, 18
        !byte 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29, 30, 43, 0, 1
        !byte 0, 12, 9, 14, 5, 0, 5, 1, 3, 8, 38, 0, 12, 9, 14, 5, 0, 3, 18, 21
        !byte 14, 3, 8, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29, 31, 43, 0, 20
        !byte 1, 11, 5, 14, 0, 1, 23, 1, 25, 0, 2, 25, 0, 12, 9, 14, 5, 0, 3, 18
        !byte 21, 14, 3, 8, 0, 0, 0, 0, 0, 0, 0
; colours: Color RAM, 1,000 bytes
colours !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0
        !byte 0, 0, 0, 0, 0, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 0, 0, 0, 0, 0, 0, 0, 0, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 0, 0, 0, 0, 0, 0, 0, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 0, 0, 0, 0, 0, 0, 0, 0, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 0, 0, 0
        !byte 0, 0, 0, 0, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5
        !byte 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0
        !byte 0, 0, 0, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 0, 0, 0, 0, 0, 0, 0, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 0, 0, 0, 0, 0, 0, 0, 0, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 0, 0, 0, 0, 0, 0
        !byte 0, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5
        !byte 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0, 0, 0, 0
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 0, 0, 0, 0, 0, 0, 0, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 0, 0, 0, 0, 0, 0, 0, 0, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 0, 0, 0, 0, 0, 0, 0, 5
        !byte 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5
        !byte 5, 5, 5, 5, 5, 5, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 0, 0, 0, 0, 0, 0, 0

+stable_code

* = $3800
        !binary "crunchcs.bin"  ; the characters
