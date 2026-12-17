; late.asm -- chapter 33: edge.asm with every store one cycle later: in cycle
; 1 of the next line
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
        !fill 103, $ea          ; 103 NOPs: 206 cycles
        sta CTRL1               ; cycle 1 of line 48: one late
; line 48
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 49: one late
; line 49
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 50: one late
; line 50
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 51: one late
; line 51
        lda #$1b                ; YSCROLL 3
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 52: one late
; line 52
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 53: one late
; line 53
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 54: one late
; line 54
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 55: one late
; line 55
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 56: one late
; line 56
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 57: one late
; line 57
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 58: one late
; line 58
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 59: one late
; line 59
        lda #$1b                ; YSCROLL 3
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 60: one late
; line 60
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 61: one late
; line 61
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 62: one late
; line 62
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 63: one late
; line 63
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 64: one late
; line 64
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 65: one late
; line 65
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 66: one late
; line 66
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 67: one late
; line 67
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 68: one late
; line 68
        lda #$1c                ; YSCROLL 4
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 69: one late
; line 69
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 70: one late
; line 70
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 71: one late
; line 71
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 72: one late
; line 72
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 73: one late
; line 73
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 74: one late
; line 74
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 75: one late
; line 75
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 76: one late
; line 76
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 77: one late
; line 77
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 78: one late
; line 78
        lda #$1e                ; YSCROLL 6
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 79: one late
; line 79
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 80: one late
; line 80
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 81: one late
; line 81
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 82: one late
; line 82
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 83: one late
; line 83
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 84: one late
; line 84
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 85: one late
; line 85
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 86: one late
; line 86
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 87: one late
; line 87
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 88: one late
; line 88
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 89: one late
; line 89
        lda #$19                ; YSCROLL 1
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 90: one late
; line 90
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 91: one late
; line 91
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 92: one late
; line 92
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 93: one late
; line 93
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 94: one late
; line 94
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 95: one late
; line 95
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 96: one late
; line 96
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 97: one late
; line 97
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 98: one late
; line 98
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 99: one late
; line 99
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 100: one late
; line 100
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 101: one late
; line 101
        lda #$1d                ; YSCROLL 5
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 102: one late
; line 102
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 103: one late
; line 103
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 104: one late
; line 104
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 105: one late
; line 105
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 106: one late
; line 106
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 107: one late
; line 107
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 108: one late
; line 108
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 109: one late
; line 109
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 110: one late
; line 110
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 111: one late
; line 111
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 112: one late
; line 112
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 113: one late
; line 113
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 114: one late
; line 114
        lda #$1a                ; YSCROLL 2
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 115: one late
; line 115
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 116: one late
; line 116
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 117: one late
; line 117
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 118: one late
; line 118
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 119: one late
; line 119
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 120: one late
; line 120
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 121: one late
; line 121
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 122: one late
; line 122
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 123: one late
; line 123
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 124: one late
; line 124
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 125: one late
; line 125
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 126: one late
; line 126
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 127: one late
; line 127
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 128: one late
; line 128
        lda #$18                ; YSCROLL 0
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 129: one late
; line 129
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 130: one late
; line 130
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 131: one late
; line 131
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 132: one late
; line 132
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 133: one late
; line 133
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 134: one late
; line 134
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 135: one late
; line 135
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 136: one late
; line 136
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 137: one late
; line 137
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 138: one late
; line 138
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 139: one late
; line 139
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 140: one late
; line 140
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 141: one late
; line 141
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 142: one late
; line 142
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 143: one late
; line 143
        lda #$1f                ; YSCROLL 7
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 144: one late
; line 144
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 145: one late
; line 145
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 146: one late
; line 146
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 147: one late
; line 147
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 148: one late
; line 148
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 149: one late
; line 149
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 150: one late
; line 150
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 151: one late
; line 151
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 152: one late
; line 152
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 153: one late
; line 153
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 154: one late
; line 154
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 155: one late
; line 155
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 156: one late
; line 156
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 157: one late
; line 157
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 158: one late
; line 158
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 159: one late
; line 159
        lda #$1f                ; YSCROLL 7
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 160: one late
; line 160
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 161: one late
; line 161
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 162: one late
; line 162
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 163: one late
; line 163
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 164: one late
; line 164
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 165: one late
; line 165
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 166: one late
; line 166
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 167: one late
; line 167
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 168: one late
; line 168
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 169: one late
; line 169
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 170: one late
; line 170
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 171: one late
; line 171
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 172: one late
; line 172
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 173: one late
; line 173
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 174: one late
; line 174
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 175: one late
; line 175
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 176: one late
; line 176
        lda #$18                ; YSCROLL 0
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 177: one late
; line 177
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 178: one late
; line 178
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 179: one late
; line 179
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 180: one late
; line 180
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 181: one late
; line 181
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 182: one late
; line 182
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 183: one late
; line 183
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 184: one late
; line 184
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 185: one late
; line 185
        lda #$1b                ; YSCROLL 3
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 186: one late
; line 186
        lda #$1c                ; YSCROLL 4
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 187: one late
; line 187
        lda #$1d                ; YSCROLL 5
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 188: one late
; line 188
        lda #$1e                ; YSCROLL 6
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 189: one late
; line 189
        lda #$1f                ; YSCROLL 7
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 190: one late
; line 190
        lda #$18                ; YSCROLL 0
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 191: one late
; line 191
        lda #$19                ; YSCROLL 1
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 192: one late
; line 192
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 193: one late
; line 193
        lda #$1a                ; YSCROLL 2
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL1               ; cycle 1 of line 194: one late
; line 194
        lda #$1a                ; YSCROLL 2
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta CTRL1               ; cycle 1 of line 195: one late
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
        !binary "latecs.bin"    ; the characters
