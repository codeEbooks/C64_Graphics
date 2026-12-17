; open64.asm -- chapter 24: open.asm without sprites, for the 6567R56A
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
        jsr sync                ; line 40, cycle 19

; ---- the frame: no branch in it, so no page to keep to
; line 40: once
        lda #$0b                ; DEN off before line 48: no bad lines
        sta CTRL1
frame                           ; line 40, cycle 25: every frame from here
; line 40
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 41
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 42
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 43
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 44
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 45
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 46
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 47
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 48
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 49
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 50
        lda #$1b
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        sta CTRL1               ; DEN on: line 51 opens the window...
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 51
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 52
        lda #$0b
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        sta CTRL1               ; ...and off: no bad lines, ever
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 53
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 54
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 55
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 56
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 57
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 58
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 59
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 60
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 61
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 62
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 63
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 64
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 65
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 66
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 67
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 68
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 69
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 70
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 71
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 72
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 73
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 74
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 75
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 76
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 77
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 78
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 79
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 80
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 81
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 82
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 83
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 84
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 85
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 86
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 87
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 88
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 89
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 90
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 91
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 92
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 93
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 94
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 95
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 96
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 97
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 98
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 99
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 100
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 101
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 102
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 103
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 104
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 105
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 106
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 107
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 108
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 109
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 110
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 111
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 112
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 113
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 114
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 115
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 116
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 117
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 118
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 119
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 120
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 121
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 122
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 123
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 124
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 125
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 126
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 127
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 128
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 129
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 130
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 131
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 132
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 133
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 134
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 135
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 136
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 137
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 138
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 139
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 140
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 141
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 142
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 143
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 144
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 145
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 146
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 147
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 148
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 149
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 150
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 151
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 152
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 153
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 154
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 155
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 156
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 157
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 158
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 159
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 160
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 161
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 162
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 163
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 164
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 165
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 166
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 167
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 168
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 169
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 170
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 171
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 172
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 173
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 174
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 175
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 176
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 177
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 178
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 179
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 180
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 181
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 182
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 183
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 184
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 185
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 186
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 187
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 188
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 189
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 190
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 191
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 192
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 193
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 194
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 195
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 196
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 197
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 198
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 199
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 200
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 201
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 202
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 203
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 204
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 205
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 206
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 207
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 208
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 209
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 210
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 211
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 212
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 213
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 214
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 215
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 216
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 217
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 218
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 219
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 220
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 221
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 222
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 223
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 224
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 225
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 226
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 227
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 228
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 229
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 230
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 231
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 232
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 233
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 234
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 235
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 236
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 237
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 238
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 239
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 240
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 241
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 242
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 243
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 244
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 245
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 246
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 247
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 248
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 249
        lda #$03
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        sta CTRL1               ; 24 rows: line 251 is not the bottom
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 250
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 251
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 252
        lda #$0b
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        sta CTRL1               ; 25 rows again
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 253
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 254
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 255
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 256
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 257
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 258
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 259
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 260
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 261
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 0
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 1
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 2
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 3
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 4
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 5
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 6
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 7
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 8
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 9
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 10
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 11
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 12
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 13
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 14
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 15
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 16
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 17
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 18
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 19
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 20
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 21
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 22
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 23
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 24
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 25
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 26
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 27
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 28
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 29
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 30
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 31
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 32
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 33
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 34
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 35
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 36
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 37
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 38
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 39
        !fill 26, $ea           ; 26 NOPs: 52 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
        jmp * + 3               ; 3 cycles
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        jmp frame               ; one frame exactly
nmi     rti                     ; RESTORE: back at once

+stable_code
