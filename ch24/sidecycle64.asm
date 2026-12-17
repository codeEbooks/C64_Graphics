; sidecycle64.asm -- chapter 24: sidecycle.asm for the 6567R56A
; Counted for the 6567R56A: 64 cycles a line, 262 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable64.inc"            ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 15              ; light grey
za      = $30                   ; the handler keeps A here...
zx      = $31                   ; ...and X
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites, for now
        sta SPENA
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white background
        sta BACKGROUND
        lda #$20                ; an empty screen: spaces
        ldx #0
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #$15                ; the screen at $0400, the ROM's set
        sta MEMPTR
        lda #$00                ; the ghost byte: what the idle chip shows
        sta $3fff
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        jsr stable_init         ; timer A started, in step with the lines
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #49                 ; the interrupt's line, below 256
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing

!align 255, 0, $ea
; ---- the handler
irq     +stable za, zx          ; the handler's first instructions: cycle 42
        lda #$00                ; A: 38 columns
        ldx #$08                ; X: 40 columns
; line 50
        lda #$1b
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        sta CTRL1               ; DEN on: line 51 opens the window...
        lda #$00                ; A: 38 columns again
; line 52
        lda #$0b
        !fill 60, $ea           ; 60 NOPs: 120 cycles
        sta CTRL1               ; ...and off: no bad lines, ever
        lda #$00                ; A: 38 columns again
; line 53
        jmp * + 3               ; 3 cycles
        !fill 39, $ea           ; 39 NOPs: 78 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 54
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 55
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 56
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 57
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 58
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 59
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 60
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 61
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 62
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 63
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 64
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 65
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 66
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 67
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 68
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 69
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 70
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 71
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 72
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 73
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 74
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 75
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 76
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 77
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 78
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 79
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 80
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 81
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 82
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 83
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 84
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 85
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 86
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 87
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 88
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 89
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 90
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 91
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 92
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 93
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 94
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 95
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 96
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 97
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 98
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 99
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 100
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 101
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 102
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 103
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 104
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 105
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 106
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 107
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 108
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 109
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 110
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 111
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 112
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 113
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 114
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 115
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 116
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 117
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 118
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 119
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 120
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 121
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 122
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 123
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 124
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 125
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 126
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 127
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 128
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 129
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 130
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 131
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 132
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 133
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 134
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 135
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 136
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 137
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 138
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 139
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 140
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 141
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 142
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 143
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 144
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 145
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 146
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 147
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 148
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 149
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 150
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 151
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 152
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 153
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 154
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 155
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 156
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 157
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 158
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 159
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 160
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 161
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 162
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 163
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 164
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
back    rti
nmi     rti                     ; RESTORE: back at once

+stable_code
