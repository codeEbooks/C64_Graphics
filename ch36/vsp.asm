; vsp.asm -- chapter 36: the DMA delay: the bad line of line 55 in cycle 15 +
; d, the screen moved d columns and XSCROLL pixels, a pixel a frame, 0 to 319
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
        sta pos                 ; nothing moved yet
        sta pos+1
        lda #$08
        sta xsv
        lda #<slide+39          ; d = 0
        sta aim+1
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
        jsr aimv
        jmp main

; aimv: a pixel further, 0-319; d = pos / 8 into the slide's entry,
; pos and 7 into XSCROLL
aimv    inc pos
        bne +
        inc pos+1
+       lda pos+1
        beq +                   ; below 256
        lda pos
        cmp #64                 ; 320 = 256 + 64
        bcc +
        lda #0                  ; back to 0
        sta pos
        sta pos+1
+       lda pos
        and #7
        ora #$08
        sta xsv                 ; $D016: XSCROLL
        lda pos+1               ; d = pos / 8: the high byte's bit...
        lsr
        lda pos
        ror                     ; ...into the low byte's top
        lsr
        lsr
        sta tmp                 ; d
        lda #<slide+39          ; the entry: slide + 39 - d
        sec
        sbc tmp
        sta aim+1
aimed   rts
xsv     !byte $08               ; $D016 for the next frame

; ---- the kernel's interrupt: line 44
!align 255, 0
kirq    +stable za, zx          ; the handler's first instructions: cycle 42
        lda xsv                 ; this frame's XSCROLL...
        sta CTRL2               ; ...for all its lines
; line 54: YSCROLL 0, so that line 55 is no bad line in cycle 14
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 311, $ea          ; 311 NOPs: 622 cycles
        sta CTRL1               ; cycle 50
; then 17 cycles, the JMP into the slide (3), d + 3 cycles of it, and
; the store of YSCROLL 7: in cycle 14 + d of line 55
        ldx #$1f                ; YSCROLL 7: 2 cycles
        jmp * + 3               ; 3 cycles
        !fill 6, $ea            ; 6 NOPs: 12 cycles
aim     jmp slide+39            ; the main program writes the low byte

; the slide: CMP #$C9 (2 cycles) for each two bytes; entered at an odd
; place it ends in CMP #$C5, then NOP: every entry is a cycle more than
; the next one
!align 255, 0
slide   !fill 39, $c9           ; 39 bytes: CMP #$C9...
        !byte $c5, $ea          ; ...CMP $EA, or CMP #$C5 and NOP
vstore  stx CTRL1               ; YSCROLL 7: the bad line starts now
vsped   nop                     ; the chip has the bus: the processor waits here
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
; screen: the screen, 1,000 bytes
screen  !byte 27, 27, 0, 20, 8, 5, 0, 19, 3, 18, 5, 5, 14, 0, 13, 15, 22, 5, 19
        !byte 38, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 27, 27, 27
        !byte 28, 0, 20, 8, 5, 0, 2, 25, 20, 5, 19, 0, 19, 20, 1, 25, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 27, 28, 27, 29, 0
        !byte 1, 0, 12, 1, 20, 5, 0, 2, 1, 4, 0, 12, 9, 14, 5, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 27, 29, 27, 30, 0, 3, 25, 3
        !byte 12, 5, 0, 28, 32, 0, 16, 12, 21, 19, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 27, 30, 27, 31, 0, 14, 15, 0, 3, 15
        !byte 16, 25, 0, 1, 20, 0, 1, 12, 12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 27, 31, 27, 32, 0, 4, 0, 3, 15, 12, 21
        !byte 13, 14, 19, 0, 18, 9, 7, 8, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 27, 32, 27, 33, 0, 20, 8, 5, 0, 19, 3, 18, 5
        !byte 5, 14, 0, 13, 15, 22, 5, 19, 38, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 27, 33, 27, 34, 0, 20, 8, 5, 0, 2, 25, 20, 5, 19
        !byte 0, 19, 20, 1, 25, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 27, 34, 27, 35, 0, 1, 0, 12, 1, 20, 5, 0, 2, 1, 4, 0, 12
        !byte 9, 14, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 27, 35, 27, 36, 0, 3, 25, 3, 12, 5, 0, 28, 32, 0, 16, 12, 21, 19, 0
        !byte 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 27
        !byte 36, 28, 27, 0, 14, 15, 0, 3, 15, 16, 25, 0, 1, 20, 0, 1, 12, 12, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 27
        !byte 28, 28, 0, 4, 0, 3, 15, 12, 21, 13, 14, 19, 0, 18, 9, 7, 8, 20, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 28, 28, 29
        !byte 0, 20, 8, 5, 0, 19, 3, 18, 5, 5, 14, 0, 13, 15, 22, 5, 19, 38, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 29, 28, 30, 0
        !byte 20, 8, 5, 0, 2, 25, 20, 5, 19, 0, 19, 20, 1, 25, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 30, 28, 31, 0, 1, 0
        !byte 12, 1, 20, 5, 0, 2, 1, 4, 0, 12, 9, 14, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 31, 28, 32, 0, 3, 25, 3, 12, 5
        !byte 0, 28, 32, 0, 16, 12, 21, 19, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 28, 32, 28, 33, 0, 14, 15, 0, 3, 15, 16
        !byte 25, 0, 1, 20, 0, 1, 12, 12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 28, 33, 28, 34, 0, 4, 0, 3, 15, 12, 21, 13, 14
        !byte 19, 0, 18, 9, 7, 8, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 28, 34, 28, 35, 0, 20, 8, 5, 0, 19, 3, 18, 5, 5, 14
        !byte 0, 13, 15, 22, 5, 19, 38, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 28, 35, 28, 36, 0, 20, 8, 5, 0, 2, 25, 20, 5, 19, 0, 19
        !byte 20, 1, 25, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 28, 36, 29, 27, 0, 1, 0, 12, 1, 20, 5, 0, 2, 1, 4, 0, 12, 9
        !byte 14, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 29, 27, 29, 28, 0, 3, 25, 3, 12, 5, 0, 28, 32, 0, 16, 12, 21, 19, 0
        !byte 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 29
        !byte 28, 29, 29, 0, 14, 15, 0, 3, 15, 16, 25, 0, 1, 20, 0, 1, 12, 12, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 29, 29
        !byte 29, 30, 0, 4, 0, 3, 15, 12, 21, 13, 14, 19, 0, 18, 9, 7, 8, 20, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 29, 30, 29, 31
        !byte 0, 20, 8, 5, 0, 19, 3, 18, 5, 5, 14, 0, 13, 15, 22, 5, 19, 38, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 29, 31
; colours: Color RAM, 1,000 bytes
colours !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 10, 10, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1

+stable_code

* = $3800
        !binary "vspcs.bin"     ; the characters
