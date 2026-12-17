; sidecycle.asm -- chapter 24: 38 columns written in cycles 53 to 59, sixteen
; lines each
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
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
        !fill 21, $ea           ; 21 NOPs: 42 cycles
        sta CTRL1               ; DEN on: line 51 opens the window...
        lda #$00                ; A: 38 columns again
; line 52
        lda #$0b
        !fill 59, $ea           ; 59 NOPs: 118 cycles
        sta CTRL1               ; ...and off: no bad lines, ever
        lda #$00                ; A: 38 columns again
; line 53
        !fill 40, $ea           ; 40 NOPs: 80 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 54
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 55
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 56
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 57
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 58
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 59
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 60
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 61
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 62
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 63
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 64
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 65
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 66
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 67
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 68
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 53
        stx CTRL2               ; 40 again
; line 69
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 70
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 71
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 72
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 73
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 74
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 75
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 76
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 77
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 78
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 79
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 80
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 81
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 82
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 83
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 84
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 54
        stx CTRL2               ; 40 again
; line 85
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 86
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 87
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 88
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 89
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 90
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 91
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 92
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 93
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 94
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 95
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 96
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 97
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 98
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 99
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 100
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 55
        stx CTRL2               ; 40 again
; line 101
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 102
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 103
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 104
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 105
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 106
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 107
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 108
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 109
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 110
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 111
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 112
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 113
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 114
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 115
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 116
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 56
        stx CTRL2               ; 40 again
; line 117
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 118
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 119
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 120
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 121
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 122
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 123
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 124
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 125
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 126
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 127
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 128
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 129
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 130
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 131
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 132
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 57
        stx CTRL2               ; 40 again
; line 133
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 134
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 135
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 136
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 137
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 138
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 139
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 140
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 141
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 142
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 143
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 144
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 145
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 146
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 147
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 148
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 58
        stx CTRL2               ; 40 again
; line 149
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 150
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 151
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 152
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 153
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 154
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 155
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 156
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 157
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 158
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 159
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 160
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 161
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 162
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 163
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
; line 164
        jmp * + 3               ; 3 cycles
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        sta CTRL2               ; 38 columns: cycle 59
        stx CTRL2               ; 40 again
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
back    rti
nmi     rti                     ; RESTORE: back at once

+stable_code
