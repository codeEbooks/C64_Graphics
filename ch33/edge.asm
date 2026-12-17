; edge.asm -- chapter 33: fld.asm's rows, each line's store placed by a kernel
; in its last cycle, 63, after the stable raster at line 44
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 14
PAPER   = 6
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
        jsr stable_init         ; timer A in step with the lines (screen off)
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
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
        jmp main

; ---- the kernel's interrupt: line 44
!align 255, 0
kirq    +stable za, zx          ; the handler's first instructions: cycle 42
; line 47
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 101, $ea          ; 101 NOPs: 202 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 48
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 49
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 50
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 51
        lda #$1b                ; YSCROLL 3
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 52
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 53
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 54
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 55
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 56
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 57
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 58
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 59
        lda #$1b                ; YSCROLL 3
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 60
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 61
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 62
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 63
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 64
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 65
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 66
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 67
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 68
        lda #$1c                ; YSCROLL 4
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 69
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 70
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 71
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 72
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 73
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 74
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 75
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 76
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 77
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 78
        lda #$1e                ; YSCROLL 6
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 79
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 80
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 81
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 82
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 83
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 84
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 85
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 86
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 87
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 88
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 89
        lda #$19                ; YSCROLL 1
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 90
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 91
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 92
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 93
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 94
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 95
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 96
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 97
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 98
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 99
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 100
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 101
        lda #$1d                ; YSCROLL 5
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 102
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 103
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 104
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 105
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 106
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 107
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 108
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 109
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 110
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 111
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 112
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 113
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 114
        lda #$1a                ; YSCROLL 2
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 115
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 116
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 117
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 118
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 119
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 120
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 121
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 122
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 123
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 124
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 125
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 126
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 127
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 128
        lda #$18                ; YSCROLL 0
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 129
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 130
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 131
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 132
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 133
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 134
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 135
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 136
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 137
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 138
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 139
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 140
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 141
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 142
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 143
        lda #$1f                ; YSCROLL 7
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 144
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 145
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 146
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 147
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 148
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 149
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 150
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 151
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 152
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 153
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 154
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 155
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 156
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 157
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 158
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 159
        lda #$1f                ; YSCROLL 7
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 160
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 161
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 162
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 163
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 164
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 165
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 166
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 167
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 168
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 169
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 170
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 171
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 172
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 173
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 174
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 175
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 176
        lda #$18                ; YSCROLL 0
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 177
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 178
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 179
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 180
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 181
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 182
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 183
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 184
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 185
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 186
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 187
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 188
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 189
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 190
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 191
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 192
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 193
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 63: the line's last
; line 194
        lda #$1a                ; YSCROLL 2
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 63: the line's last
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
        lda #$1b                ; YSCROLL 3 again, for the next frame's top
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
screen  !byte 0, 0, 18, 15, 23, 0, 27, 43, 0, 27, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 28, 43, 0, 28, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 29, 43, 0, 29, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 30, 43, 0, 30, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 31, 43, 0, 31, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 32, 43, 0, 32, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 33, 43, 0, 33, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 34, 43, 0, 34, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 35, 43, 0, 35, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 36, 43, 0, 36, 0, 5, 13, 16, 20, 25, 0, 12, 9
        !byte 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 28, 27, 43, 0, 28, 27, 0, 5, 13, 16, 20, 25, 0
        !byte 12, 9, 14, 5, 19, 0, 21, 14, 4, 5, 18, 0, 9, 20, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 18, 15, 23, 0, 28, 28, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18
        !byte 15, 23, 0, 28, 29, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28
        !byte 30, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 31, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 32, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 18, 15, 23, 0, 28, 33, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 18, 15, 23, 0, 28, 34, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23
        !byte 0, 28, 35, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 28, 36
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29, 27, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29, 28, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 18, 15, 23, 0, 29, 29, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18
        !byte 15, 23, 0, 29, 30, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 18, 15, 23, 0, 29
        !byte 31, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
; colours: Color RAM, 1,000 bytes
colours !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1

+stable_code

* = $3800
        !binary "edgecs.bin"    ; the characters
