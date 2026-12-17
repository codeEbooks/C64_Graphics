; meter.asm -- chapter 21: the meter, no sprites, yscroll 3
; 320 blocks of 63 cycles, each reading CIA 1's timer A once; then
; one bar for each pair of readings, as long in pixels as the cycles
; the VIC-II took between them. Sprites on: %00000000, at Y = 100.
; $D011 = $1b: YSCROLL 3, the screen on.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BITMAP  = $2000
; ---- zero page
xl      = $02                   ; plot: X, 0-319, low byte...
xh      = $03                   ; ...and high byte
yy      = $04                   ; plot: Y, 0-199
x0l     = $05                   ; line: from (x0, y0)...
x0h     = $06
y0      = $07
x1l     = $08                   ; ...to (x1, y1)
x1h     = $09
y1      = $0a
dxl     = $0b                   ; line: |x1 - x0|
dxh     = $0c
dy      = $0d                   ; line: |y1 - y0|
errl    = $0e                   ; line: the error
errh    = $0f
sx      = $10                   ; line: the step in X, 1 or -1
sy      = $11                   ; line: the step in Y, 1 or -1
cntl    = $12                   ; line: the pixels still to go
cnth    = $13
xbl     = $14                   ; span: the right end
xbh     = $15
cells   = $16                   ; span: cells from the left end to the right
lmask   = $17                   ; span: the left end's byte
rmask   = $18                   ; span: the right end's byte
cxl     = $19                   ; circle: the centre...
cxh     = $1a
cy      = $1b
rad     = $1c                   ; ...and the radius
cu      = $1d                   ; circle: the point (u, v) of the octant
cv      = $1e
du      = $1f                   ; circle: the offsets of the four points
dv      = $20
dl      = $21                   ; circle: the midpoint's decision, signed
dh      = $22
tmp     = $23
ink     = $24                   ; colour: the screen byte, ink and paper
tix     = $25                   ; btext: the next character
src     = $26                   ; btext: the glyph in the ROM, $26/$27
cptr    = $28                   ; colour: the cell in the screen, $28/$29
ptr     = $fb                   ; plot: the byte in the bitmap, $fb/$fc
txt     = $fd                   ; btext: the text, $fd/$fe
; ---- the report's own zero page, above chapter 11's
bp      = $30                   ; the earlier of two readings, $30/$31
colx    = $32                   ; the column's left end: 24 or 184
klen    = $33                   ; the cycles taken: the bar's length
left    = $34                   ; pairs of readings still to draw, $34/$35
tick    = $36                   ; the ruler: the next tick
TA_LO   = $dc04            ; CIA 1 timer A, low byte
TA_HI   = $dc05
TA_CTRL = $dc0e
buf     = $4000            ; one byte for each reading
CYC     = 63                ; the cycles of one block

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda #$ff                ; timer A: from $ffff, again and again
        sta TA_LO
        sta TA_HI
        lda #%00010001          ; load the latch, start, continuous, count cycles
        sta TA_CTRL
        lda #%00000000          ; the sprites on during the measurement
        sta SPENA
        ldx #14                 ; the eight sprites at the same place
-       lda #100
        sta SP0Y,x
        lda #40
        sta SP0X,x
        dex
        dex
        bpl -
        lda #$1b                ; YSCROLL 3, the screen on
        sta CTRL1
-       bit CTRL1               ; wait for the lower half of the frame...
        bpl -
-       bit CTRL1               ; ...then for line 0
        bmi -

; ---- the measurement: 320 blocks of 63 cycles, no loop
        lda TA_LO               ; block 0: the timer, read on the 4th cycle
        sta buf+0
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 1: the timer, read on the 4th cycle
        sta buf+1
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 2: the timer, read on the 4th cycle
        sta buf+2
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 3: the timer, read on the 4th cycle
        sta buf+3
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 4: the timer, read on the 4th cycle
        sta buf+4
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 5: the timer, read on the 4th cycle
        sta buf+5
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 6: the timer, read on the 4th cycle
        sta buf+6
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 7: the timer, read on the 4th cycle
        sta buf+7
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 8: the timer, read on the 4th cycle
        sta buf+8
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 9: the timer, read on the 4th cycle
        sta buf+9
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 10: the timer, read on the 4th cycle
        sta buf+10
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 11: the timer, read on the 4th cycle
        sta buf+11
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 12: the timer, read on the 4th cycle
        sta buf+12
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 13: the timer, read on the 4th cycle
        sta buf+13
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 14: the timer, read on the 4th cycle
        sta buf+14
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 15: the timer, read on the 4th cycle
        sta buf+15
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 16: the timer, read on the 4th cycle
        sta buf+16
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 17: the timer, read on the 4th cycle
        sta buf+17
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 18: the timer, read on the 4th cycle
        sta buf+18
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 19: the timer, read on the 4th cycle
        sta buf+19
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 20: the timer, read on the 4th cycle
        sta buf+20
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 21: the timer, read on the 4th cycle
        sta buf+21
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 22: the timer, read on the 4th cycle
        sta buf+22
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 23: the timer, read on the 4th cycle
        sta buf+23
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 24: the timer, read on the 4th cycle
        sta buf+24
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 25: the timer, read on the 4th cycle
        sta buf+25
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 26: the timer, read on the 4th cycle
        sta buf+26
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 27: the timer, read on the 4th cycle
        sta buf+27
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 28: the timer, read on the 4th cycle
        sta buf+28
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 29: the timer, read on the 4th cycle
        sta buf+29
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 30: the timer, read on the 4th cycle
        sta buf+30
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 31: the timer, read on the 4th cycle
        sta buf+31
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 32: the timer, read on the 4th cycle
        sta buf+32
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 33: the timer, read on the 4th cycle
        sta buf+33
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 34: the timer, read on the 4th cycle
        sta buf+34
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 35: the timer, read on the 4th cycle
        sta buf+35
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 36: the timer, read on the 4th cycle
        sta buf+36
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 37: the timer, read on the 4th cycle
        sta buf+37
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 38: the timer, read on the 4th cycle
        sta buf+38
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 39: the timer, read on the 4th cycle
        sta buf+39
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 40: the timer, read on the 4th cycle
        sta buf+40
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 41: the timer, read on the 4th cycle
        sta buf+41
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 42: the timer, read on the 4th cycle
        sta buf+42
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 43: the timer, read on the 4th cycle
        sta buf+43
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 44: the timer, read on the 4th cycle
        sta buf+44
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 45: the timer, read on the 4th cycle
        sta buf+45
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 46: the timer, read on the 4th cycle
        sta buf+46
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 47: the timer, read on the 4th cycle
        sta buf+47
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 48: the timer, read on the 4th cycle
        sta buf+48
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 49: the timer, read on the 4th cycle
        sta buf+49
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 50: the timer, read on the 4th cycle
        sta buf+50
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 51: the timer, read on the 4th cycle
        sta buf+51
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 52: the timer, read on the 4th cycle
        sta buf+52
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 53: the timer, read on the 4th cycle
        sta buf+53
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 54: the timer, read on the 4th cycle
        sta buf+54
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 55: the timer, read on the 4th cycle
        sta buf+55
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 56: the timer, read on the 4th cycle
        sta buf+56
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 57: the timer, read on the 4th cycle
        sta buf+57
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 58: the timer, read on the 4th cycle
        sta buf+58
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 59: the timer, read on the 4th cycle
        sta buf+59
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 60: the timer, read on the 4th cycle
        sta buf+60
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 61: the timer, read on the 4th cycle
        sta buf+61
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 62: the timer, read on the 4th cycle
        sta buf+62
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 63: the timer, read on the 4th cycle
        sta buf+63
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 64: the timer, read on the 4th cycle
        sta buf+64
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 65: the timer, read on the 4th cycle
        sta buf+65
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 66: the timer, read on the 4th cycle
        sta buf+66
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 67: the timer, read on the 4th cycle
        sta buf+67
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 68: the timer, read on the 4th cycle
        sta buf+68
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 69: the timer, read on the 4th cycle
        sta buf+69
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 70: the timer, read on the 4th cycle
        sta buf+70
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 71: the timer, read on the 4th cycle
        sta buf+71
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 72: the timer, read on the 4th cycle
        sta buf+72
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 73: the timer, read on the 4th cycle
        sta buf+73
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 74: the timer, read on the 4th cycle
        sta buf+74
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 75: the timer, read on the 4th cycle
        sta buf+75
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 76: the timer, read on the 4th cycle
        sta buf+76
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 77: the timer, read on the 4th cycle
        sta buf+77
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 78: the timer, read on the 4th cycle
        sta buf+78
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 79: the timer, read on the 4th cycle
        sta buf+79
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 80: the timer, read on the 4th cycle
        sta buf+80
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 81: the timer, read on the 4th cycle
        sta buf+81
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 82: the timer, read on the 4th cycle
        sta buf+82
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 83: the timer, read on the 4th cycle
        sta buf+83
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 84: the timer, read on the 4th cycle
        sta buf+84
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 85: the timer, read on the 4th cycle
        sta buf+85
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 86: the timer, read on the 4th cycle
        sta buf+86
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 87: the timer, read on the 4th cycle
        sta buf+87
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 88: the timer, read on the 4th cycle
        sta buf+88
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 89: the timer, read on the 4th cycle
        sta buf+89
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 90: the timer, read on the 4th cycle
        sta buf+90
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 91: the timer, read on the 4th cycle
        sta buf+91
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 92: the timer, read on the 4th cycle
        sta buf+92
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 93: the timer, read on the 4th cycle
        sta buf+93
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 94: the timer, read on the 4th cycle
        sta buf+94
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 95: the timer, read on the 4th cycle
        sta buf+95
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 96: the timer, read on the 4th cycle
        sta buf+96
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 97: the timer, read on the 4th cycle
        sta buf+97
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 98: the timer, read on the 4th cycle
        sta buf+98
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 99: the timer, read on the 4th cycle
        sta buf+99
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 100: the timer, read on the 4th cycle
        sta buf+100
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 101: the timer, read on the 4th cycle
        sta buf+101
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 102: the timer, read on the 4th cycle
        sta buf+102
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 103: the timer, read on the 4th cycle
        sta buf+103
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 104: the timer, read on the 4th cycle
        sta buf+104
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 105: the timer, read on the 4th cycle
        sta buf+105
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 106: the timer, read on the 4th cycle
        sta buf+106
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 107: the timer, read on the 4th cycle
        sta buf+107
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 108: the timer, read on the 4th cycle
        sta buf+108
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 109: the timer, read on the 4th cycle
        sta buf+109
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 110: the timer, read on the 4th cycle
        sta buf+110
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 111: the timer, read on the 4th cycle
        sta buf+111
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 112: the timer, read on the 4th cycle
        sta buf+112
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 113: the timer, read on the 4th cycle
        sta buf+113
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 114: the timer, read on the 4th cycle
        sta buf+114
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 115: the timer, read on the 4th cycle
        sta buf+115
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 116: the timer, read on the 4th cycle
        sta buf+116
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 117: the timer, read on the 4th cycle
        sta buf+117
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 118: the timer, read on the 4th cycle
        sta buf+118
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 119: the timer, read on the 4th cycle
        sta buf+119
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 120: the timer, read on the 4th cycle
        sta buf+120
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 121: the timer, read on the 4th cycle
        sta buf+121
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 122: the timer, read on the 4th cycle
        sta buf+122
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 123: the timer, read on the 4th cycle
        sta buf+123
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 124: the timer, read on the 4th cycle
        sta buf+124
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 125: the timer, read on the 4th cycle
        sta buf+125
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 126: the timer, read on the 4th cycle
        sta buf+126
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 127: the timer, read on the 4th cycle
        sta buf+127
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 128: the timer, read on the 4th cycle
        sta buf+128
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 129: the timer, read on the 4th cycle
        sta buf+129
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 130: the timer, read on the 4th cycle
        sta buf+130
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 131: the timer, read on the 4th cycle
        sta buf+131
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 132: the timer, read on the 4th cycle
        sta buf+132
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 133: the timer, read on the 4th cycle
        sta buf+133
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 134: the timer, read on the 4th cycle
        sta buf+134
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 135: the timer, read on the 4th cycle
        sta buf+135
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 136: the timer, read on the 4th cycle
        sta buf+136
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 137: the timer, read on the 4th cycle
        sta buf+137
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 138: the timer, read on the 4th cycle
        sta buf+138
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 139: the timer, read on the 4th cycle
        sta buf+139
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 140: the timer, read on the 4th cycle
        sta buf+140
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 141: the timer, read on the 4th cycle
        sta buf+141
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 142: the timer, read on the 4th cycle
        sta buf+142
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 143: the timer, read on the 4th cycle
        sta buf+143
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 144: the timer, read on the 4th cycle
        sta buf+144
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 145: the timer, read on the 4th cycle
        sta buf+145
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 146: the timer, read on the 4th cycle
        sta buf+146
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 147: the timer, read on the 4th cycle
        sta buf+147
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 148: the timer, read on the 4th cycle
        sta buf+148
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 149: the timer, read on the 4th cycle
        sta buf+149
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 150: the timer, read on the 4th cycle
        sta buf+150
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 151: the timer, read on the 4th cycle
        sta buf+151
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 152: the timer, read on the 4th cycle
        sta buf+152
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 153: the timer, read on the 4th cycle
        sta buf+153
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 154: the timer, read on the 4th cycle
        sta buf+154
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 155: the timer, read on the 4th cycle
        sta buf+155
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 156: the timer, read on the 4th cycle
        sta buf+156
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 157: the timer, read on the 4th cycle
        sta buf+157
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 158: the timer, read on the 4th cycle
        sta buf+158
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 159: the timer, read on the 4th cycle
        sta buf+159
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 160: the timer, read on the 4th cycle
        sta buf+160
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 161: the timer, read on the 4th cycle
        sta buf+161
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 162: the timer, read on the 4th cycle
        sta buf+162
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 163: the timer, read on the 4th cycle
        sta buf+163
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 164: the timer, read on the 4th cycle
        sta buf+164
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 165: the timer, read on the 4th cycle
        sta buf+165
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 166: the timer, read on the 4th cycle
        sta buf+166
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 167: the timer, read on the 4th cycle
        sta buf+167
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 168: the timer, read on the 4th cycle
        sta buf+168
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 169: the timer, read on the 4th cycle
        sta buf+169
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 170: the timer, read on the 4th cycle
        sta buf+170
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 171: the timer, read on the 4th cycle
        sta buf+171
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 172: the timer, read on the 4th cycle
        sta buf+172
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 173: the timer, read on the 4th cycle
        sta buf+173
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 174: the timer, read on the 4th cycle
        sta buf+174
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 175: the timer, read on the 4th cycle
        sta buf+175
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 176: the timer, read on the 4th cycle
        sta buf+176
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 177: the timer, read on the 4th cycle
        sta buf+177
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 178: the timer, read on the 4th cycle
        sta buf+178
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 179: the timer, read on the 4th cycle
        sta buf+179
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 180: the timer, read on the 4th cycle
        sta buf+180
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 181: the timer, read on the 4th cycle
        sta buf+181
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 182: the timer, read on the 4th cycle
        sta buf+182
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 183: the timer, read on the 4th cycle
        sta buf+183
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 184: the timer, read on the 4th cycle
        sta buf+184
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 185: the timer, read on the 4th cycle
        sta buf+185
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 186: the timer, read on the 4th cycle
        sta buf+186
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 187: the timer, read on the 4th cycle
        sta buf+187
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 188: the timer, read on the 4th cycle
        sta buf+188
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 189: the timer, read on the 4th cycle
        sta buf+189
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 190: the timer, read on the 4th cycle
        sta buf+190
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 191: the timer, read on the 4th cycle
        sta buf+191
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 192: the timer, read on the 4th cycle
        sta buf+192
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 193: the timer, read on the 4th cycle
        sta buf+193
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 194: the timer, read on the 4th cycle
        sta buf+194
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 195: the timer, read on the 4th cycle
        sta buf+195
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 196: the timer, read on the 4th cycle
        sta buf+196
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 197: the timer, read on the 4th cycle
        sta buf+197
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 198: the timer, read on the 4th cycle
        sta buf+198
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 199: the timer, read on the 4th cycle
        sta buf+199
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 200: the timer, read on the 4th cycle
        sta buf+200
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 201: the timer, read on the 4th cycle
        sta buf+201
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 202: the timer, read on the 4th cycle
        sta buf+202
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 203: the timer, read on the 4th cycle
        sta buf+203
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 204: the timer, read on the 4th cycle
        sta buf+204
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 205: the timer, read on the 4th cycle
        sta buf+205
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 206: the timer, read on the 4th cycle
        sta buf+206
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 207: the timer, read on the 4th cycle
        sta buf+207
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 208: the timer, read on the 4th cycle
        sta buf+208
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 209: the timer, read on the 4th cycle
        sta buf+209
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 210: the timer, read on the 4th cycle
        sta buf+210
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 211: the timer, read on the 4th cycle
        sta buf+211
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 212: the timer, read on the 4th cycle
        sta buf+212
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 213: the timer, read on the 4th cycle
        sta buf+213
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 214: the timer, read on the 4th cycle
        sta buf+214
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 215: the timer, read on the 4th cycle
        sta buf+215
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 216: the timer, read on the 4th cycle
        sta buf+216
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 217: the timer, read on the 4th cycle
        sta buf+217
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 218: the timer, read on the 4th cycle
        sta buf+218
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 219: the timer, read on the 4th cycle
        sta buf+219
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 220: the timer, read on the 4th cycle
        sta buf+220
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 221: the timer, read on the 4th cycle
        sta buf+221
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 222: the timer, read on the 4th cycle
        sta buf+222
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 223: the timer, read on the 4th cycle
        sta buf+223
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 224: the timer, read on the 4th cycle
        sta buf+224
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 225: the timer, read on the 4th cycle
        sta buf+225
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 226: the timer, read on the 4th cycle
        sta buf+226
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 227: the timer, read on the 4th cycle
        sta buf+227
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 228: the timer, read on the 4th cycle
        sta buf+228
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 229: the timer, read on the 4th cycle
        sta buf+229
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 230: the timer, read on the 4th cycle
        sta buf+230
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 231: the timer, read on the 4th cycle
        sta buf+231
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 232: the timer, read on the 4th cycle
        sta buf+232
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 233: the timer, read on the 4th cycle
        sta buf+233
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 234: the timer, read on the 4th cycle
        sta buf+234
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 235: the timer, read on the 4th cycle
        sta buf+235
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 236: the timer, read on the 4th cycle
        sta buf+236
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 237: the timer, read on the 4th cycle
        sta buf+237
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 238: the timer, read on the 4th cycle
        sta buf+238
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 239: the timer, read on the 4th cycle
        sta buf+239
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 240: the timer, read on the 4th cycle
        sta buf+240
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 241: the timer, read on the 4th cycle
        sta buf+241
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 242: the timer, read on the 4th cycle
        sta buf+242
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 243: the timer, read on the 4th cycle
        sta buf+243
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 244: the timer, read on the 4th cycle
        sta buf+244
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 245: the timer, read on the 4th cycle
        sta buf+245
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 246: the timer, read on the 4th cycle
        sta buf+246
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 247: the timer, read on the 4th cycle
        sta buf+247
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 248: the timer, read on the 4th cycle
        sta buf+248
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 249: the timer, read on the 4th cycle
        sta buf+249
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 250: the timer, read on the 4th cycle
        sta buf+250
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 251: the timer, read on the 4th cycle
        sta buf+251
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 252: the timer, read on the 4th cycle
        sta buf+252
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 253: the timer, read on the 4th cycle
        sta buf+253
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 254: the timer, read on the 4th cycle
        sta buf+254
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 255: the timer, read on the 4th cycle
        sta buf+255
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 256: the timer, read on the 4th cycle
        sta buf+256
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 257: the timer, read on the 4th cycle
        sta buf+257
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 258: the timer, read on the 4th cycle
        sta buf+258
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 259: the timer, read on the 4th cycle
        sta buf+259
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 260: the timer, read on the 4th cycle
        sta buf+260
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 261: the timer, read on the 4th cycle
        sta buf+261
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 262: the timer, read on the 4th cycle
        sta buf+262
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 263: the timer, read on the 4th cycle
        sta buf+263
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 264: the timer, read on the 4th cycle
        sta buf+264
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 265: the timer, read on the 4th cycle
        sta buf+265
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 266: the timer, read on the 4th cycle
        sta buf+266
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 267: the timer, read on the 4th cycle
        sta buf+267
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 268: the timer, read on the 4th cycle
        sta buf+268
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 269: the timer, read on the 4th cycle
        sta buf+269
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 270: the timer, read on the 4th cycle
        sta buf+270
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 271: the timer, read on the 4th cycle
        sta buf+271
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 272: the timer, read on the 4th cycle
        sta buf+272
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 273: the timer, read on the 4th cycle
        sta buf+273
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 274: the timer, read on the 4th cycle
        sta buf+274
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 275: the timer, read on the 4th cycle
        sta buf+275
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 276: the timer, read on the 4th cycle
        sta buf+276
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 277: the timer, read on the 4th cycle
        sta buf+277
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 278: the timer, read on the 4th cycle
        sta buf+278
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 279: the timer, read on the 4th cycle
        sta buf+279
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 280: the timer, read on the 4th cycle
        sta buf+280
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 281: the timer, read on the 4th cycle
        sta buf+281
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 282: the timer, read on the 4th cycle
        sta buf+282
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 283: the timer, read on the 4th cycle
        sta buf+283
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 284: the timer, read on the 4th cycle
        sta buf+284
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 285: the timer, read on the 4th cycle
        sta buf+285
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 286: the timer, read on the 4th cycle
        sta buf+286
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 287: the timer, read on the 4th cycle
        sta buf+287
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 288: the timer, read on the 4th cycle
        sta buf+288
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 289: the timer, read on the 4th cycle
        sta buf+289
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 290: the timer, read on the 4th cycle
        sta buf+290
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 291: the timer, read on the 4th cycle
        sta buf+291
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 292: the timer, read on the 4th cycle
        sta buf+292
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 293: the timer, read on the 4th cycle
        sta buf+293
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 294: the timer, read on the 4th cycle
        sta buf+294
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 295: the timer, read on the 4th cycle
        sta buf+295
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 296: the timer, read on the 4th cycle
        sta buf+296
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 297: the timer, read on the 4th cycle
        sta buf+297
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 298: the timer, read on the 4th cycle
        sta buf+298
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 299: the timer, read on the 4th cycle
        sta buf+299
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 300: the timer, read on the 4th cycle
        sta buf+300
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 301: the timer, read on the 4th cycle
        sta buf+301
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 302: the timer, read on the 4th cycle
        sta buf+302
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 303: the timer, read on the 4th cycle
        sta buf+303
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 304: the timer, read on the 4th cycle
        sta buf+304
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 305: the timer, read on the 4th cycle
        sta buf+305
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 306: the timer, read on the 4th cycle
        sta buf+306
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 307: the timer, read on the 4th cycle
        sta buf+307
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 308: the timer, read on the 4th cycle
        sta buf+308
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 309: the timer, read on the 4th cycle
        sta buf+309
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 310: the timer, read on the 4th cycle
        sta buf+310
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 311: the timer, read on the 4th cycle
        sta buf+311
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 312: the timer, read on the 4th cycle
        sta buf+312
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 313: the timer, read on the 4th cycle
        sta buf+313
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 314: the timer, read on the 4th cycle
        sta buf+314
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 315: the timer, read on the 4th cycle
        sta buf+315
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 316: the timer, read on the 4th cycle
        sta buf+316
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 317: the timer, read on the 4th cycle
        sta buf+317
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 318: the timer, read on the 4th cycle
        sta buf+318
        bit $02
        !fill 26, $ea           ; 26 NOP
        lda TA_LO               ; block 319: the timer, read on the 4th cycle
        sta buf+319
        bit $02
        !fill 26, $ea           ; 26 NOP
        jmp report

* = $4200

; ---- the report: a bar for each of the 319 pairs of readings
report  lda #$37                ; the KERNAL and the I/O as at power-on
        sta $01
        lda #0                  ; the sprites off
        sta SPENA
        lda #$01                ; every cell: ink 0 black, paper 1 white
        ldx #12                 ; the border: 12 grey
        jsr bmon
        lda #<t_name
        sta txt
        lda #>t_name
        sta txt+1
        ldx #0
        ldy #0
        jsr btext
        lda #<t_what
        sta txt
        lda #>t_what
        sta txt+1
        ldx #1
        ldy #0
        jsr btext
        lda #<t_left
        sta txt
        lda #>t_left
        sta txt+1
        ldx #2
        ldy #3
        jsr btext
        lda #<t_right
        sta txt
        lda #>t_right
        sta txt+1
        ldx #2
        ldy #23
        jsr btext
        lda #<t_scale
        sta txt
        lda #>t_scale
        sta txt+1
        ldx #24
        ldy #0
        jsr btext
        lda #<buf               ; the first reading
        sta bp
        lda #>buf
        sta bp+1
        lda #<319               ; 319 pairs
        sta left
        lda #>319
        sta left+1
        lda #24                 ; the first bar on line 24...
        sta yy
        lda #24                 ; ...of the left column
        sta colx
bar     ldy #0
        lda (bp),y              ; the earlier reading...
        sec
        iny
        sbc (bp),y              ; ...minus the later: the cycles between them
        sec
        sbc #CYC                ; minus the block's own: the cycles taken
        beq nobar               ; none: no bar
        sta klen
        lda colx                ; the bar's left end...
        sta xl
        lda #0
        sta xh
        lda colx                ; ...and its right end, klen - 1 further on
        clc
        adc klen
        sta xbl
        lda #0
        adc #0
        sta xbh
        lda xbl
        bne +
        dec xbh
+       dec xbl
        jsr span                ; chapter 11's span: the bar
nobar   inc bp                  ; the next pair
        bne +
        inc bp+1
+       inc yy                  ; the next line...
        lda yy
        cmp #184                ; ...after 160, the right column
        bne +
        lda #24
        sta yy
        lda #184
        sta colx
+       lda left                ; one pair fewer
        bne +
        dec left+1
+       dec left
        lda left
        ora left+1
        bne bar
        ldx #0                  ; the rulers: 56 pixels, a tick every 10 cycles
ruler   stx tick
        lda rx_lo,x
        sta xl
        sta xbl
        lda rx_hi,x
        sta xh
        sta xbh
        lda ry,x
        sta yy
        jsr span
        ldx tick
        inx
        cpx #56
        bne ruler
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

rx_lo   !byte $18, $18, $18, $18, $22, $22, $2c, $2c, $36, $36, $40, $40, $4a, $4a, $4a, $4a
        !byte $54, $54, $5e, $5e, $68, $68, $72, $72, $7c, $7c, $7c, $7c, $b8, $b8, $b8, $b8
        !byte $c2, $c2, $cc, $cc, $d6, $d6, $e0, $e0, $ea, $ea, $ea, $ea, $f4, $f4, $fe, $fe
        !byte 8, 8, $12, $12, $1c, $1c, $1c, $1c
rx_hi   !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 1, 1, 1, 1, 1, 1, 1, 1
ry      !byte $ba, $bb, $bc, $bd, $ba, $bb, $ba, $bb, $ba, $bb, $ba, $bb, $ba, $bb, $bc, $bd
        !byte $ba, $bb, $ba, $bb, $ba, $bb, $ba, $bb, $ba, $bb, $bc, $bd, $ba, $bb, $bc, $bd
        !byte $ba, $bb, $ba, $bb, $ba, $bb, $ba, $bb, $ba, $bb, $bc, $bd, $ba, $bb, $ba, $bb
        !byte $ba, $bb, $ba, $bb, $ba, $bb, $bc, $bd
t_name  !scr "meter.prg: no sprites, yscroll 3"
        !byte 0
t_what  !scr "cycles taken in each block of 63"
        !byte 0
t_left  !scr "blocks 0-159"
        !byte 0
t_right !scr "blocks 160-318"
        !byte 0
t_scale !scr "   0     50    100     0     50    100"
        !byte 0

; ---- bmon: every cell's colours (the screen at $0400) set to A, the border
; ---- to X, the bitmap cleared; then the hires bitmap mode on
bmon    stx BORDER
        ldx #0
bmfill  sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne bmfill
        jsr clear
        lda #$18                ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #$3b                ; BMM on; the screen on, 25 rows, YSCROLL 3
        sta CTRL1
        rts

; ---- clear: the 8,000 bytes of the bitmap at $2000 and the 192 after
; ---- them to 0, 32 stores in a loop that runs 256 times
clear   lda #0
fillbm  ldx #0                  ; fill: the same, with the byte in A
clear_l sta $2000,x
        sta $2100,x
        sta $2200,x
        sta $2300,x
        sta $2400,x
        sta $2500,x
        sta $2600,x
        sta $2700,x
        sta $2800,x
        sta $2900,x
        sta $2a00,x
        sta $2b00,x
        sta $2c00,x
        sta $2d00,x
        sta $2e00,x
        sta $2f00,x
        sta $3000,x
        sta $3100,x
        sta $3200,x
        sta $3300,x
        sta $3400,x
        sta $3500,x
        sta $3600,x
        sta $3700,x
        sta $3800,x
        sta $3900,x
        sta $3a00,x
        sta $3b00,x
        sta $3c00,x
        sta $3d00,x
        sta $3e00,x
        sta $3f00,x
        inx
        bne clear_l
        rts

; ---- the line Y of the bitmap: $2000 + 320 x (Y / 8) + (Y AND 7)
ylo     !for y, 0, 199 { !byte <(BITMAP + 320 * (y >> 3) + (y & 7)) }
yhi     !for y, 0, 199 { !byte >(BITMAP + 320 * (y >> 3) + (y & 7)) }
pixbit  !byte $80, $40, $20, $10, $08, $04, $02, $01

; ---- span: every pixel from X ($02/$03) to xb ($14/$15) on line Y ($04),
; ---- a byte at a time: the two ends in part, the cells between whole
span    ldy yy
        lda xl
        and #%11111000
        clc
        adc ylo,y
        sta ptr
        lda yhi,y
        adc xh
        sta ptr+1               ; the left end's byte, as plot finds it
        lda xbh
        lsr
        lda xbl
        ror
        lsr
        lsr
        sta tmp                 ; the right end's column of cells
        lda xh
        lsr
        lda xl
        ror
        lsr
        lsr                     ; the left end's
        eor #$ff
        sec
        adc tmp
        sta cells               ; how many cells from the left end to the right
        lda xl
        and #7
        tax
        lda leftb,x
        sta lmask
        lda xbl
        and #7
        tax
        lda rightb,x
        sta rmask
        ldy #0
        lda cells
        bne spanl
        lda lmask               ; one cell: the pixels both ends allow
        and rmask
        ora (ptr),y
        sta (ptr),y
        rts
spanl   lda lmask               ; the left end
        ora (ptr),y
        sta (ptr),y
        ldx cells
spanm   dex
        beq spanr
        jsr snext
        lda #$ff                ; a whole cell's line
        sta (ptr),y
        jmp spanm
spanr   jsr snext
        lda rmask               ; the right end
        ora (ptr),y
        sta (ptr),y
        rts
snext   lda ptr                 ; the next cell: 8 bytes on
        clc
        adc #8
        sta ptr
        bcc snext1
        inc ptr+1
snext1  rts
leftb   !byte $ff, $7f, $3f, $1f, $0f, $07, $03, $01
rightb  !byte $80, $c0, $e0, $f0, $f8, $fc, $fe, $ff

; ---- btext: screen codes from ($fd/$fe), up to a 0, into the bitmap from
; ---- row X, column Y; each glyph's 8 bytes from the character ROM
btext   lda #0
        sta tmp
        tya
        asl
        asl
        asl                     ; 8 x the column: bit 8 in the carry...
        rol tmp                 ; ...kept
        clc
        adc browlo,x
        sta ptr
        lda browhi,x
        adc tmp
        sta ptr+1               ; $2000 + 320 x row + 8 x column
        lda #0
        sta tix
bnext   ldy tix
        lda (txt),y
        beq bdone               ; the 0 at the end
        sta src                 ; $D000 + 8 x the code
        lda #0
        sta src+1
        asl src
        rol src+1
        asl src
        rol src+1
        asl src
        rol src+1
        lda src+1
        ora #$d0
        sta src+1
        lda #$33                ; the character ROM in, at $D000
        sta $01
        ldy #7
bcopy   lda (src),y             ; the glyph's 8 bytes are the cell's 8 bytes
        sta (ptr),y
        dey
        bpl bcopy
        lda #$37                ; the I/O back
        sta $01
        lda ptr                 ; the next cell: 8 bytes on
        clc
        adc #8
        sta ptr
        bcc bsame
        inc ptr+1
bsame   inc tix
        jmp bnext
bdone   rts
; ---- the first byte of each row of cells in the bitmap: $2000 + 320 x row
browlo  !for r, 0, 24 { !byte <(BITMAP + 320 * r) }
browhi  !for r, 0, 24 { !byte >(BITMAP + 320 * r) }
