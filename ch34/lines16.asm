; lines16.asm -- chapter 34: lines.asm with the $D011 stores in cycle 16, and
; $D018's in 10
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 11              ; dark grey
COLOURS = $3c00                 ; the FLI file: the Color RAM's copy...
SCREEN0 = $4000                 ; ...the eight screens, $400 apart...
BITMAP  = $6000                 ; ...the bitmap...
BACK    = $7f40                 ; ...and the background
frames  = $02                   ; one more each frame
za      = $08                   ; the stable handler keeps A here...
zx      = $09                   ; ...and X here
        * = $0810
start   jmp setup               ; the program is at $1000

* = $1000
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
        lda #$2b                ; the screen off while it is set up
        sta CTRL1
        lda #BORDER_COLOUR
        sta BORDER
        lda BACK                ; the picture's background
        sta BACKGROUND
        lda #0                  ; no sprites
        sta SPENA
        sta $7fff               ; what the chip shows where it shows no row
        ldx #0                  ; Color RAM, from its copy
-       lda COLOURS,x
        sta COLRAM,x
        lda COLOURS+$100,x
        sta COLRAM+$100,x
        lda COLOURS+$200,x
        sta COLRAM+$200,x
        lda COLOURS+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda CIA2PRA             ; the VIC-II's bank...
        and #%11111100
        ora #%00000010          ; ...1: $4000-$7FFF
        sta CIA2PRA
        lda #$08                ; screen 0 at $4000, the bitmap at $6000
        sta MEMPTR
        lda #$18                ; multicolour, 40 columns, XSCROLL 0
        sta CTRL2
        lda #0
        sta frames
        jsr stable_init         ; timer A in step with the lines (screen off)
        lda #$3b                ; the bitmap on: 25 rows, YSCROLL 3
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

; ---- the main program: nothing; the picture stands still
main    jmp main

; ---- the kernel's interrupt: line 44
!align 255, 0
kirq    +stable za, zx          ; the handler's first instructions: cycle 42
; line 52: screen 1, YSCROLL 4
        lda #$18
        !fill 212, $ea          ; 212 NOPs: 424 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 53: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 54: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 55: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 56: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 57: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 58: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 59: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 60: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 61: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 62: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 63: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 64: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 65: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 66: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 67: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 68: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 69: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 70: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 71: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 72: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 73: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 74: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 75: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 76: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 77: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 78: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 79: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 80: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 81: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 82: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 83: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 84: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 85: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 86: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 87: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 88: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 89: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 90: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 91: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 92: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 93: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 94: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 95: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 96: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 97: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 98: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 99: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 100: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 101: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 102: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 103: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 104: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 105: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 106: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 107: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 108: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 109: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 110: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 111: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 112: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 113: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 114: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 115: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 116: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 117: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 118: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 119: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 120: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 121: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 122: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 123: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 124: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 125: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 126: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 127: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 128: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 129: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 130: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 131: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 132: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 133: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 134: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 135: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 136: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 137: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 138: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 139: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 140: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 141: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 142: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 143: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 144: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 145: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 146: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 147: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 148: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 149: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 150: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 151: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 152: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 153: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 154: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 155: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 156: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 157: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 158: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 159: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 160: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 161: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 162: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 163: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 164: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 165: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 166: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 167: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 168: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 169: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 170: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 171: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 172: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 173: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 174: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 175: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 176: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 177: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 178: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 179: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 180: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 181: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 182: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 183: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 184: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 185: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 186: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 187: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 188: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 189: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 190: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 191: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 192: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 193: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 194: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 195: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 196: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 197: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 198: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 199: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 200: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 201: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 202: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 203: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 204: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 205: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 206: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 207: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 208: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 209: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 210: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 211: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 212: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 213: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 214: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 215: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 216: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 217: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 218: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 219: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 220: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 221: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 222: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 223: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 224: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 225: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 226: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 227: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 228: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 229: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 230: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 231: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 232: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 233: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 234: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 235: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 236: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 237: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 238: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 239: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
; line 240: screen 5, YSCROLL 0
        lda #$58
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$38
        sta CTRL1               ; cycle 16: a bad line from here
; line 241: screen 6, YSCROLL 1
        lda #$68
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$39
        sta CTRL1               ; cycle 16: a bad line from here
; line 242: screen 7, YSCROLL 2
        lda #$78
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3a
        sta CTRL1               ; cycle 16: a bad line from here
; line 243: screen 0, YSCROLL 3
        lda #$08
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3b
        sta CTRL1               ; cycle 16: a bad line from here
; line 244: screen 1, YSCROLL 4
        lda #$18
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3c
        sta CTRL1               ; cycle 16: a bad line from here
; line 245: screen 2, YSCROLL 5
        lda #$28
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3d
        sta CTRL1               ; cycle 16: a bad line from here
; line 246: screen 3, YSCROLL 6
        lda #$38
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3e
        sta CTRL1               ; cycle 16: a bad line from here
; line 247: screen 4, YSCROLL 7
        lda #$48
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta MEMPTR              ; cycle 10
        lda #$3f
        sta CTRL1               ; cycle 16: a bad line from here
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
        lda #$3b                ; YSCROLL 3 again, for line 51...
        sta CTRL1
        lda #$08                ; ...and screen 0
        sta MEMPTR
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$7FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #<kirq              ; the next interrupt
        sta $fffe
        lda #>kirq
        sta $ffff
        lda #44
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        pla
bout    rti
nmi     rti                     ; RESTORE: back at once

!align 255, 0                  ; stable_init's loop must not cross a page
+stable_code

; ---- the picture: the book's FLI file, 17219 bytes, in place
* = $3c00
        !binary "lines.fli",,2  ; without its load address
