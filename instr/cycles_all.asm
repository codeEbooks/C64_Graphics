; cycles_all.asm -- the cycle instrument (written by gen_cycles.py).
; Sprites on during the measurement: %11111111, all at Y = 100.
; Every block below costs 63 processor cycles; the differences between
; the timer readings it keeps are 63 plus the cycles the VIC-II took.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

TA_LO   = $dc04            ; CIA 1 timer A, low byte
TA_HI   = $dc05
TA_CTRL = $dc0e
buf     = $4000            ; one byte for each reading
SAMPLES = 320

start   sei
        lda #$7f           ; no interrupts from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda #$ff           ; timer A: from $ffff, again and again
        sta TA_LO
        sta TA_HI
        lda #%00010001     ; load the latch, start, continuous, count cycles
        sta TA_CTRL
        lda #255
        sta SPENA
        ldx #14            ; the eight sprites at the same Y
-       lda #100
        sta SP0Y,x
        lda #40
        sta SP0X,x
        dex
        dex
        bpl -
-       bit CTRL1          ; wait for the lower half of the frame...
        bpl -
-       bit CTRL1          ; ...then for line 0
        bmi -

; ---- the measurement: SAMPLES blocks of 63 cycles, no loop
        lda TA_LO          ; block 0
        sta buf+0
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 1
        sta buf+1
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 2
        sta buf+2
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 3
        sta buf+3
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 4
        sta buf+4
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 5
        sta buf+5
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 6
        sta buf+6
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 7
        sta buf+7
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 8
        sta buf+8
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 9
        sta buf+9
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 10
        sta buf+10
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 11
        sta buf+11
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 12
        sta buf+12
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 13
        sta buf+13
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 14
        sta buf+14
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 15
        sta buf+15
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 16
        sta buf+16
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 17
        sta buf+17
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 18
        sta buf+18
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 19
        sta buf+19
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 20
        sta buf+20
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 21
        sta buf+21
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 22
        sta buf+22
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 23
        sta buf+23
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 24
        sta buf+24
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 25
        sta buf+25
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 26
        sta buf+26
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 27
        sta buf+27
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 28
        sta buf+28
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 29
        sta buf+29
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 30
        sta buf+30
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 31
        sta buf+31
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 32
        sta buf+32
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 33
        sta buf+33
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 34
        sta buf+34
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 35
        sta buf+35
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 36
        sta buf+36
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 37
        sta buf+37
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 38
        sta buf+38
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 39
        sta buf+39
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 40
        sta buf+40
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 41
        sta buf+41
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 42
        sta buf+42
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 43
        sta buf+43
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 44
        sta buf+44
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 45
        sta buf+45
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 46
        sta buf+46
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 47
        sta buf+47
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 48
        sta buf+48
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 49
        sta buf+49
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 50
        sta buf+50
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 51
        sta buf+51
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 52
        sta buf+52
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 53
        sta buf+53
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 54
        sta buf+54
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 55
        sta buf+55
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 56
        sta buf+56
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 57
        sta buf+57
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 58
        sta buf+58
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 59
        sta buf+59
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 60
        sta buf+60
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 61
        sta buf+61
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 62
        sta buf+62
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 63
        sta buf+63
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 64
        sta buf+64
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 65
        sta buf+65
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 66
        sta buf+66
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 67
        sta buf+67
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 68
        sta buf+68
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 69
        sta buf+69
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 70
        sta buf+70
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 71
        sta buf+71
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 72
        sta buf+72
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 73
        sta buf+73
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 74
        sta buf+74
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 75
        sta buf+75
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 76
        sta buf+76
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 77
        sta buf+77
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 78
        sta buf+78
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 79
        sta buf+79
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 80
        sta buf+80
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 81
        sta buf+81
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 82
        sta buf+82
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 83
        sta buf+83
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 84
        sta buf+84
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 85
        sta buf+85
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 86
        sta buf+86
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 87
        sta buf+87
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 88
        sta buf+88
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 89
        sta buf+89
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 90
        sta buf+90
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 91
        sta buf+91
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 92
        sta buf+92
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 93
        sta buf+93
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 94
        sta buf+94
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 95
        sta buf+95
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 96
        sta buf+96
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 97
        sta buf+97
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 98
        sta buf+98
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 99
        sta buf+99
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 100
        sta buf+100
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 101
        sta buf+101
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 102
        sta buf+102
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 103
        sta buf+103
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 104
        sta buf+104
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 105
        sta buf+105
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 106
        sta buf+106
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 107
        sta buf+107
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 108
        sta buf+108
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 109
        sta buf+109
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 110
        sta buf+110
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 111
        sta buf+111
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 112
        sta buf+112
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 113
        sta buf+113
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 114
        sta buf+114
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 115
        sta buf+115
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 116
        sta buf+116
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 117
        sta buf+117
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 118
        sta buf+118
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 119
        sta buf+119
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 120
        sta buf+120
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 121
        sta buf+121
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 122
        sta buf+122
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 123
        sta buf+123
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 124
        sta buf+124
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 125
        sta buf+125
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 126
        sta buf+126
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 127
        sta buf+127
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 128
        sta buf+128
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 129
        sta buf+129
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 130
        sta buf+130
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 131
        sta buf+131
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 132
        sta buf+132
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 133
        sta buf+133
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 134
        sta buf+134
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 135
        sta buf+135
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 136
        sta buf+136
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 137
        sta buf+137
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 138
        sta buf+138
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 139
        sta buf+139
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 140
        sta buf+140
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 141
        sta buf+141
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 142
        sta buf+142
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 143
        sta buf+143
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 144
        sta buf+144
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 145
        sta buf+145
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 146
        sta buf+146
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 147
        sta buf+147
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 148
        sta buf+148
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 149
        sta buf+149
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 150
        sta buf+150
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 151
        sta buf+151
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 152
        sta buf+152
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 153
        sta buf+153
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 154
        sta buf+154
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 155
        sta buf+155
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 156
        sta buf+156
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 157
        sta buf+157
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 158
        sta buf+158
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 159
        sta buf+159
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 160
        sta buf+160
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 161
        sta buf+161
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 162
        sta buf+162
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 163
        sta buf+163
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 164
        sta buf+164
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 165
        sta buf+165
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 166
        sta buf+166
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 167
        sta buf+167
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 168
        sta buf+168
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 169
        sta buf+169
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 170
        sta buf+170
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 171
        sta buf+171
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 172
        sta buf+172
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 173
        sta buf+173
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 174
        sta buf+174
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 175
        sta buf+175
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 176
        sta buf+176
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 177
        sta buf+177
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 178
        sta buf+178
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 179
        sta buf+179
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 180
        sta buf+180
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 181
        sta buf+181
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 182
        sta buf+182
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 183
        sta buf+183
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 184
        sta buf+184
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 185
        sta buf+185
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 186
        sta buf+186
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 187
        sta buf+187
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 188
        sta buf+188
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 189
        sta buf+189
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 190
        sta buf+190
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 191
        sta buf+191
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 192
        sta buf+192
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 193
        sta buf+193
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 194
        sta buf+194
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 195
        sta buf+195
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 196
        sta buf+196
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 197
        sta buf+197
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 198
        sta buf+198
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 199
        sta buf+199
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 200
        sta buf+200
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 201
        sta buf+201
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 202
        sta buf+202
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 203
        sta buf+203
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 204
        sta buf+204
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 205
        sta buf+205
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 206
        sta buf+206
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 207
        sta buf+207
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 208
        sta buf+208
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 209
        sta buf+209
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 210
        sta buf+210
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 211
        sta buf+211
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 212
        sta buf+212
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 213
        sta buf+213
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 214
        sta buf+214
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 215
        sta buf+215
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 216
        sta buf+216
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 217
        sta buf+217
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 218
        sta buf+218
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 219
        sta buf+219
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 220
        sta buf+220
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 221
        sta buf+221
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 222
        sta buf+222
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 223
        sta buf+223
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 224
        sta buf+224
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 225
        sta buf+225
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 226
        sta buf+226
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 227
        sta buf+227
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 228
        sta buf+228
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 229
        sta buf+229
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 230
        sta buf+230
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 231
        sta buf+231
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 232
        sta buf+232
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 233
        sta buf+233
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 234
        sta buf+234
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 235
        sta buf+235
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 236
        sta buf+236
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 237
        sta buf+237
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 238
        sta buf+238
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 239
        sta buf+239
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 240
        sta buf+240
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 241
        sta buf+241
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 242
        sta buf+242
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 243
        sta buf+243
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 244
        sta buf+244
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 245
        sta buf+245
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 246
        sta buf+246
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 247
        sta buf+247
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 248
        sta buf+248
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 249
        sta buf+249
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 250
        sta buf+250
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 251
        sta buf+251
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 252
        sta buf+252
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 253
        sta buf+253
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 254
        sta buf+254
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 255
        sta buf+255
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 256
        sta buf+256
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 257
        sta buf+257
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 258
        sta buf+258
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 259
        sta buf+259
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 260
        sta buf+260
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 261
        sta buf+261
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 262
        sta buf+262
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 263
        sta buf+263
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 264
        sta buf+264
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 265
        sta buf+265
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 266
        sta buf+266
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 267
        sta buf+267
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 268
        sta buf+268
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 269
        sta buf+269
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 270
        sta buf+270
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 271
        sta buf+271
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 272
        sta buf+272
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 273
        sta buf+273
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 274
        sta buf+274
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 275
        sta buf+275
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 276
        sta buf+276
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 277
        sta buf+277
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 278
        sta buf+278
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 279
        sta buf+279
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 280
        sta buf+280
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 281
        sta buf+281
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 282
        sta buf+282
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 283
        sta buf+283
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 284
        sta buf+284
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 285
        sta buf+285
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 286
        sta buf+286
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 287
        sta buf+287
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 288
        sta buf+288
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 289
        sta buf+289
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 290
        sta buf+290
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 291
        sta buf+291
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 292
        sta buf+292
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 293
        sta buf+293
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 294
        sta buf+294
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 295
        sta buf+295
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 296
        sta buf+296
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 297
        sta buf+297
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 298
        sta buf+298
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 299
        sta buf+299
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 300
        sta buf+300
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 301
        sta buf+301
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 302
        sta buf+302
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 303
        sta buf+303
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 304
        sta buf+304
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 305
        sta buf+305
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 306
        sta buf+306
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 307
        sta buf+307
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 308
        sta buf+308
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 309
        sta buf+309
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 310
        sta buf+310
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 311
        sta buf+311
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 312
        sta buf+312
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 313
        sta buf+313
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 314
        sta buf+314
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 315
        sta buf+315
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 316
        sta buf+316
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 317
        sta buf+317
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 318
        sta buf+318
        bit $02
        !fill 26, $ea      ; 26 nop
        lda TA_LO          ; block 319
        sta buf+319
        bit $02
        !fill 26, $ea      ; 26 nop

; ---- the report: every difference, in hexadecimal, on the screen
        lda #0
        sta SPENA
        lda #1             ; for the printed page: black on white
        sta BACKGROUND
        lda #12            ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20           ; clear the screen: spaces
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0             ; 0 black ink everywhere
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        ldx #15            ; row 0: the key, 0-9 and A-F
-       lda hexdig,x
        sta SCREEN,x
        dex
        bpl -
        lda #<buf          ; $fb/$fc: the reading before
        sta $fb
        lda #>buf
        sta $fc
        lda #<(SCREEN+80)  ; $fd/$fe: where the next digits go
        sta $fd
        lda #>(SCREEN+80)
        sta $fe
        lda #<(320-1)  ; $02/$03: differences still to print
        sta $02
        lda #>(320-1)
        sta $03
next    ldy #0
        lda ($fb),y        ; earlier reading - later reading
        sec
        iny
        sbc ($fb),y
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x
        ldy #0
        sta ($fd),y
        pla
        and #$0f
        tax
        lda hexdig,x
        iny
        sta ($fd),y
        inc $fb            ; the next pair of readings
        bne +
        inc $fc
+       clc                ; two cells further on the screen
        lda $fd
        adc #2
        sta $fd
        bcc +
        inc $fe
+       lda $02            ; one fewer to print
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne next
        jmp *

hexdig  !scr "0123456789abcdef"   ; screen codes: digits, then A-F
