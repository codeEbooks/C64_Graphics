; open.asm -- chapter 24: every border open on every line, with the eight
; sprites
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
        ldx #15                 ; the eight sprites' places, from the table
-       lda places,x
        sta SP0X,x
        dex
        bpl -
        lda #%11110100          ; the ninth bits of X
        sta MSIGX
        ldx #7                  ; all of them from block 13, $0340...
-       lda #13
        sta SCREEN+$3f8,x
        lda #12                 ; ...in grey
        sta SP0COL,x
        dex
        bpl -
        lda #$ff                ; and block 13 solid
        ldx #62
-       sta $0340,x
        dex
        bpl -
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
        lda #$ff                ; the sprites on
        sta SPENA
frame                           ; line 40, cycle 31: every frame from here
; line 40
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 41
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 42
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 43
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 44
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 45
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 46
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 47
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 48
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 49
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 50
        lda #$1b
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        sta CTRL1               ; DEN on: line 51 opens the window...
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 51
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 52
        lda #$0b
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        sta CTRL1               ; ...and off: no bad lines, ever
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 53
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 54
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 55
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 56
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 57
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 58
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 59
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 60
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 61
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 62
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 63
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 64
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 65
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 66
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 67
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 68
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 69
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 70
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 71
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 72
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 73
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 74
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 75
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 76
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 77
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 78
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 79
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 80
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 81
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 82
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 83
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 84
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 85
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 86
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 87
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 88
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 89
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 90
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 91
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 92
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 93
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 94
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 95
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 96
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 97
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 98
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 99
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 100
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 101
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 102
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 103
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 104
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 105
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 106
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 107
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 108
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 109
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 110
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 111
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 112
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 113
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 114
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 115
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 116
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 117
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 118
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 119
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 120
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 121
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 122
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 123
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 124
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 125
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 126
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 127
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 128
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 129
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 130
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 131
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 132
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 133
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 134
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 135
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 136
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 137
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 138
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 139
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 140
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 141
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 142
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 143
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 144
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 145
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 146
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 147
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 148
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 149
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 150
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 151
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 152
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 153
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 154
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 155
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 156
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 157
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 158
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 159
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 160
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 161
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 162
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 163
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 164
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 165
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 166
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 167
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 168
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 169
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 170
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 171
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 172
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 173
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 174
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 175
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 176
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 177
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 178
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 179
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 180
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 181
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 182
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 183
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 184
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 185
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 186
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 187
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 188
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 189
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 190
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 191
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 192
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 193
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 194
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 195
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 196
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 197
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 198
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 199
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 200
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 201
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 202
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 203
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 204
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 205
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 206
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 207
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 208
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 209
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 210
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 211
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 212
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 213
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 214
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 215
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 216
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 217
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 218
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 219
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 220
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 221
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 222
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 223
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 224
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 225
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 226
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 227
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 228
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 229
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 230
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 231
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 232
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 233
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 234
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 235
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 236
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 237
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 238
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 239
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 240
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 241
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 242
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 243
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 244
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 245
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 246
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 247
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 248
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 249
        lda #$03
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        sta CTRL1               ; 24 rows: line 251 is not the bottom
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 250
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 251
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 252
        lda #$0b
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        sta CTRL1               ; 25 rows again
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 253
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 254
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 255
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 256
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 257
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 258
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 259
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 260
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 261
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 262
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 263
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 264
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 265
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 266
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 267
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 268
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 269
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 270
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 271
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 272
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 273
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 274
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 275
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 276
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 277
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 278
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 279
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 280
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 281
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 282
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 283
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 284
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 285
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 286
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 287
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 288
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 289
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 290
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 291
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 292
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 293
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 294
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 295
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 296
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 297
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 298
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 299
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 300
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 301
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 302
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 303
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 304
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 305
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 306
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 307
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 308
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 309
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 310
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 311
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 0
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 1
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 2
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 3
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 4
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 5
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 6
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 7
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 8
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 9
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 10
        jmp * + 3               ; 3 cycles
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 11
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 12
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 13
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 14
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 15
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 16
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 17
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 18
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 19
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 20
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 21
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 22
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 23
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 24
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 25
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 26
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 27
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 28
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 29
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 30
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 31
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 32
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 33
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 34
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 35
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 36
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 37
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 38
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
; line 39
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        dec CTRL2               ; 38 columns: cycle 56
        inc CTRL2               ; 40 again
        jmp * + 3               ; 3 cycles
        !fill 11, $ea           ; 11 NOPs: 22 cycles
        jmp frame               ; one frame exactly
nmi     rti                     ; RESTORE: back at once

+stable_code
places  !byte 60, 20, 200, 240, 24, 40, 4, 120
        !byte 84, 120, 247, 160, 248, 160, 94, 10   ; X (low eight bits) and Y of each
