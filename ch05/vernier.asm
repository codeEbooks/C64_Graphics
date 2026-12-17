; vernier.asm -- chapter 5: the length of a line, read like a vernier.
; With the screen off, every block below takes 64 cycles exactly:
; it reads RASTER and keeps it. If a line were 64 cycles too, every read
; would fall at the same place in its line, and the line would go up by
; one from each block to the next. If a line is shorter, each read falls
; a cycle later in its line than the one before, and once in a while a
; line is skipped; if it is longer, a line is read twice. The number of
; blocks from one skip (or repeat) to the next is the line's length.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

buf     = $4000                 ; one byte for each read
diff    = $4200                 ; the differences, later - earlier

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #$0b                ; the screen off (DEN 0): the VIC-II takes no cycles
        sta CTRL1
-       bit CTRL1               ; a whole frame with the screen off...
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
-       bit CTRL1               ; ...and the start of the next
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
; ---- 320 blocks of 64 cycles, no loop
        lda RASTER              ; block 0: 4 cycles, the read on the 4th
        sta buf+0               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 1: 4 cycles, the read on the 4th
        sta buf+1               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 2: 4 cycles, the read on the 4th
        sta buf+2               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 3: 4 cycles, the read on the 4th
        sta buf+3               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 4: 4 cycles, the read on the 4th
        sta buf+4               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 5: 4 cycles, the read on the 4th
        sta buf+5               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 6: 4 cycles, the read on the 4th
        sta buf+6               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 7: 4 cycles, the read on the 4th
        sta buf+7               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 8: 4 cycles, the read on the 4th
        sta buf+8               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 9: 4 cycles, the read on the 4th
        sta buf+9               ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 10: 4 cycles, the read on the 4th
        sta buf+10              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 11: 4 cycles, the read on the 4th
        sta buf+11              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 12: 4 cycles, the read on the 4th
        sta buf+12              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 13: 4 cycles, the read on the 4th
        sta buf+13              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 14: 4 cycles, the read on the 4th
        sta buf+14              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 15: 4 cycles, the read on the 4th
        sta buf+15              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 16: 4 cycles, the read on the 4th
        sta buf+16              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 17: 4 cycles, the read on the 4th
        sta buf+17              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 18: 4 cycles, the read on the 4th
        sta buf+18              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 19: 4 cycles, the read on the 4th
        sta buf+19              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 20: 4 cycles, the read on the 4th
        sta buf+20              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 21: 4 cycles, the read on the 4th
        sta buf+21              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 22: 4 cycles, the read on the 4th
        sta buf+22              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 23: 4 cycles, the read on the 4th
        sta buf+23              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 24: 4 cycles, the read on the 4th
        sta buf+24              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 25: 4 cycles, the read on the 4th
        sta buf+25              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 26: 4 cycles, the read on the 4th
        sta buf+26              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 27: 4 cycles, the read on the 4th
        sta buf+27              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 28: 4 cycles, the read on the 4th
        sta buf+28              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 29: 4 cycles, the read on the 4th
        sta buf+29              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 30: 4 cycles, the read on the 4th
        sta buf+30              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 31: 4 cycles, the read on the 4th
        sta buf+31              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 32: 4 cycles, the read on the 4th
        sta buf+32              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 33: 4 cycles, the read on the 4th
        sta buf+33              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 34: 4 cycles, the read on the 4th
        sta buf+34              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 35: 4 cycles, the read on the 4th
        sta buf+35              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 36: 4 cycles, the read on the 4th
        sta buf+36              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 37: 4 cycles, the read on the 4th
        sta buf+37              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 38: 4 cycles, the read on the 4th
        sta buf+38              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 39: 4 cycles, the read on the 4th
        sta buf+39              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 40: 4 cycles, the read on the 4th
        sta buf+40              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 41: 4 cycles, the read on the 4th
        sta buf+41              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 42: 4 cycles, the read on the 4th
        sta buf+42              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 43: 4 cycles, the read on the 4th
        sta buf+43              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 44: 4 cycles, the read on the 4th
        sta buf+44              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 45: 4 cycles, the read on the 4th
        sta buf+45              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 46: 4 cycles, the read on the 4th
        sta buf+46              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 47: 4 cycles, the read on the 4th
        sta buf+47              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 48: 4 cycles, the read on the 4th
        sta buf+48              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 49: 4 cycles, the read on the 4th
        sta buf+49              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 50: 4 cycles, the read on the 4th
        sta buf+50              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 51: 4 cycles, the read on the 4th
        sta buf+51              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 52: 4 cycles, the read on the 4th
        sta buf+52              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 53: 4 cycles, the read on the 4th
        sta buf+53              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 54: 4 cycles, the read on the 4th
        sta buf+54              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 55: 4 cycles, the read on the 4th
        sta buf+55              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 56: 4 cycles, the read on the 4th
        sta buf+56              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 57: 4 cycles, the read on the 4th
        sta buf+57              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 58: 4 cycles, the read on the 4th
        sta buf+58              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 59: 4 cycles, the read on the 4th
        sta buf+59              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 60: 4 cycles, the read on the 4th
        sta buf+60              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 61: 4 cycles, the read on the 4th
        sta buf+61              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 62: 4 cycles, the read on the 4th
        sta buf+62              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 63: 4 cycles, the read on the 4th
        sta buf+63              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 64: 4 cycles, the read on the 4th
        sta buf+64              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 65: 4 cycles, the read on the 4th
        sta buf+65              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 66: 4 cycles, the read on the 4th
        sta buf+66              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 67: 4 cycles, the read on the 4th
        sta buf+67              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 68: 4 cycles, the read on the 4th
        sta buf+68              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 69: 4 cycles, the read on the 4th
        sta buf+69              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 70: 4 cycles, the read on the 4th
        sta buf+70              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 71: 4 cycles, the read on the 4th
        sta buf+71              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 72: 4 cycles, the read on the 4th
        sta buf+72              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 73: 4 cycles, the read on the 4th
        sta buf+73              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 74: 4 cycles, the read on the 4th
        sta buf+74              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 75: 4 cycles, the read on the 4th
        sta buf+75              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 76: 4 cycles, the read on the 4th
        sta buf+76              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 77: 4 cycles, the read on the 4th
        sta buf+77              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 78: 4 cycles, the read on the 4th
        sta buf+78              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 79: 4 cycles, the read on the 4th
        sta buf+79              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 80: 4 cycles, the read on the 4th
        sta buf+80              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 81: 4 cycles, the read on the 4th
        sta buf+81              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 82: 4 cycles, the read on the 4th
        sta buf+82              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 83: 4 cycles, the read on the 4th
        sta buf+83              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 84: 4 cycles, the read on the 4th
        sta buf+84              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 85: 4 cycles, the read on the 4th
        sta buf+85              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 86: 4 cycles, the read on the 4th
        sta buf+86              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 87: 4 cycles, the read on the 4th
        sta buf+87              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 88: 4 cycles, the read on the 4th
        sta buf+88              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 89: 4 cycles, the read on the 4th
        sta buf+89              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 90: 4 cycles, the read on the 4th
        sta buf+90              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 91: 4 cycles, the read on the 4th
        sta buf+91              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 92: 4 cycles, the read on the 4th
        sta buf+92              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 93: 4 cycles, the read on the 4th
        sta buf+93              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 94: 4 cycles, the read on the 4th
        sta buf+94              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 95: 4 cycles, the read on the 4th
        sta buf+95              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 96: 4 cycles, the read on the 4th
        sta buf+96              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 97: 4 cycles, the read on the 4th
        sta buf+97              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 98: 4 cycles, the read on the 4th
        sta buf+98              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 99: 4 cycles, the read on the 4th
        sta buf+99              ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 100: 4 cycles, the read on the 4th
        sta buf+100             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 101: 4 cycles, the read on the 4th
        sta buf+101             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 102: 4 cycles, the read on the 4th
        sta buf+102             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 103: 4 cycles, the read on the 4th
        sta buf+103             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 104: 4 cycles, the read on the 4th
        sta buf+104             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 105: 4 cycles, the read on the 4th
        sta buf+105             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 106: 4 cycles, the read on the 4th
        sta buf+106             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 107: 4 cycles, the read on the 4th
        sta buf+107             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 108: 4 cycles, the read on the 4th
        sta buf+108             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 109: 4 cycles, the read on the 4th
        sta buf+109             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 110: 4 cycles, the read on the 4th
        sta buf+110             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 111: 4 cycles, the read on the 4th
        sta buf+111             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 112: 4 cycles, the read on the 4th
        sta buf+112             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 113: 4 cycles, the read on the 4th
        sta buf+113             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 114: 4 cycles, the read on the 4th
        sta buf+114             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 115: 4 cycles, the read on the 4th
        sta buf+115             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 116: 4 cycles, the read on the 4th
        sta buf+116             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 117: 4 cycles, the read on the 4th
        sta buf+117             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 118: 4 cycles, the read on the 4th
        sta buf+118             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 119: 4 cycles, the read on the 4th
        sta buf+119             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 120: 4 cycles, the read on the 4th
        sta buf+120             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 121: 4 cycles, the read on the 4th
        sta buf+121             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 122: 4 cycles, the read on the 4th
        sta buf+122             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 123: 4 cycles, the read on the 4th
        sta buf+123             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 124: 4 cycles, the read on the 4th
        sta buf+124             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 125: 4 cycles, the read on the 4th
        sta buf+125             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 126: 4 cycles, the read on the 4th
        sta buf+126             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 127: 4 cycles, the read on the 4th
        sta buf+127             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 128: 4 cycles, the read on the 4th
        sta buf+128             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 129: 4 cycles, the read on the 4th
        sta buf+129             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 130: 4 cycles, the read on the 4th
        sta buf+130             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 131: 4 cycles, the read on the 4th
        sta buf+131             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 132: 4 cycles, the read on the 4th
        sta buf+132             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 133: 4 cycles, the read on the 4th
        sta buf+133             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 134: 4 cycles, the read on the 4th
        sta buf+134             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 135: 4 cycles, the read on the 4th
        sta buf+135             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 136: 4 cycles, the read on the 4th
        sta buf+136             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 137: 4 cycles, the read on the 4th
        sta buf+137             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 138: 4 cycles, the read on the 4th
        sta buf+138             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 139: 4 cycles, the read on the 4th
        sta buf+139             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 140: 4 cycles, the read on the 4th
        sta buf+140             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 141: 4 cycles, the read on the 4th
        sta buf+141             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 142: 4 cycles, the read on the 4th
        sta buf+142             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 143: 4 cycles, the read on the 4th
        sta buf+143             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 144: 4 cycles, the read on the 4th
        sta buf+144             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 145: 4 cycles, the read on the 4th
        sta buf+145             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 146: 4 cycles, the read on the 4th
        sta buf+146             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 147: 4 cycles, the read on the 4th
        sta buf+147             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 148: 4 cycles, the read on the 4th
        sta buf+148             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 149: 4 cycles, the read on the 4th
        sta buf+149             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 150: 4 cycles, the read on the 4th
        sta buf+150             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 151: 4 cycles, the read on the 4th
        sta buf+151             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 152: 4 cycles, the read on the 4th
        sta buf+152             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 153: 4 cycles, the read on the 4th
        sta buf+153             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 154: 4 cycles, the read on the 4th
        sta buf+154             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 155: 4 cycles, the read on the 4th
        sta buf+155             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 156: 4 cycles, the read on the 4th
        sta buf+156             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 157: 4 cycles, the read on the 4th
        sta buf+157             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 158: 4 cycles, the read on the 4th
        sta buf+158             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 159: 4 cycles, the read on the 4th
        sta buf+159             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 160: 4 cycles, the read on the 4th
        sta buf+160             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 161: 4 cycles, the read on the 4th
        sta buf+161             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 162: 4 cycles, the read on the 4th
        sta buf+162             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 163: 4 cycles, the read on the 4th
        sta buf+163             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 164: 4 cycles, the read on the 4th
        sta buf+164             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 165: 4 cycles, the read on the 4th
        sta buf+165             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 166: 4 cycles, the read on the 4th
        sta buf+166             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 167: 4 cycles, the read on the 4th
        sta buf+167             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 168: 4 cycles, the read on the 4th
        sta buf+168             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 169: 4 cycles, the read on the 4th
        sta buf+169             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 170: 4 cycles, the read on the 4th
        sta buf+170             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 171: 4 cycles, the read on the 4th
        sta buf+171             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 172: 4 cycles, the read on the 4th
        sta buf+172             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 173: 4 cycles, the read on the 4th
        sta buf+173             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 174: 4 cycles, the read on the 4th
        sta buf+174             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 175: 4 cycles, the read on the 4th
        sta buf+175             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 176: 4 cycles, the read on the 4th
        sta buf+176             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 177: 4 cycles, the read on the 4th
        sta buf+177             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 178: 4 cycles, the read on the 4th
        sta buf+178             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 179: 4 cycles, the read on the 4th
        sta buf+179             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 180: 4 cycles, the read on the 4th
        sta buf+180             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 181: 4 cycles, the read on the 4th
        sta buf+181             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 182: 4 cycles, the read on the 4th
        sta buf+182             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 183: 4 cycles, the read on the 4th
        sta buf+183             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 184: 4 cycles, the read on the 4th
        sta buf+184             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 185: 4 cycles, the read on the 4th
        sta buf+185             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 186: 4 cycles, the read on the 4th
        sta buf+186             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 187: 4 cycles, the read on the 4th
        sta buf+187             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 188: 4 cycles, the read on the 4th
        sta buf+188             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 189: 4 cycles, the read on the 4th
        sta buf+189             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 190: 4 cycles, the read on the 4th
        sta buf+190             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 191: 4 cycles, the read on the 4th
        sta buf+191             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 192: 4 cycles, the read on the 4th
        sta buf+192             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 193: 4 cycles, the read on the 4th
        sta buf+193             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 194: 4 cycles, the read on the 4th
        sta buf+194             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 195: 4 cycles, the read on the 4th
        sta buf+195             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 196: 4 cycles, the read on the 4th
        sta buf+196             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 197: 4 cycles, the read on the 4th
        sta buf+197             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 198: 4 cycles, the read on the 4th
        sta buf+198             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 199: 4 cycles, the read on the 4th
        sta buf+199             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 200: 4 cycles, the read on the 4th
        sta buf+200             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 201: 4 cycles, the read on the 4th
        sta buf+201             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 202: 4 cycles, the read on the 4th
        sta buf+202             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 203: 4 cycles, the read on the 4th
        sta buf+203             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 204: 4 cycles, the read on the 4th
        sta buf+204             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 205: 4 cycles, the read on the 4th
        sta buf+205             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 206: 4 cycles, the read on the 4th
        sta buf+206             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 207: 4 cycles, the read on the 4th
        sta buf+207             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 208: 4 cycles, the read on the 4th
        sta buf+208             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 209: 4 cycles, the read on the 4th
        sta buf+209             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 210: 4 cycles, the read on the 4th
        sta buf+210             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 211: 4 cycles, the read on the 4th
        sta buf+211             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 212: 4 cycles, the read on the 4th
        sta buf+212             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 213: 4 cycles, the read on the 4th
        sta buf+213             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 214: 4 cycles, the read on the 4th
        sta buf+214             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 215: 4 cycles, the read on the 4th
        sta buf+215             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 216: 4 cycles, the read on the 4th
        sta buf+216             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 217: 4 cycles, the read on the 4th
        sta buf+217             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 218: 4 cycles, the read on the 4th
        sta buf+218             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 219: 4 cycles, the read on the 4th
        sta buf+219             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 220: 4 cycles, the read on the 4th
        sta buf+220             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 221: 4 cycles, the read on the 4th
        sta buf+221             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 222: 4 cycles, the read on the 4th
        sta buf+222             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 223: 4 cycles, the read on the 4th
        sta buf+223             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 224: 4 cycles, the read on the 4th
        sta buf+224             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 225: 4 cycles, the read on the 4th
        sta buf+225             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 226: 4 cycles, the read on the 4th
        sta buf+226             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 227: 4 cycles, the read on the 4th
        sta buf+227             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 228: 4 cycles, the read on the 4th
        sta buf+228             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 229: 4 cycles, the read on the 4th
        sta buf+229             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 230: 4 cycles, the read on the 4th
        sta buf+230             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 231: 4 cycles, the read on the 4th
        sta buf+231             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 232: 4 cycles, the read on the 4th
        sta buf+232             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 233: 4 cycles, the read on the 4th
        sta buf+233             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 234: 4 cycles, the read on the 4th
        sta buf+234             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 235: 4 cycles, the read on the 4th
        sta buf+235             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 236: 4 cycles, the read on the 4th
        sta buf+236             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 237: 4 cycles, the read on the 4th
        sta buf+237             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 238: 4 cycles, the read on the 4th
        sta buf+238             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 239: 4 cycles, the read on the 4th
        sta buf+239             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 240: 4 cycles, the read on the 4th
        sta buf+240             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 241: 4 cycles, the read on the 4th
        sta buf+241             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 242: 4 cycles, the read on the 4th
        sta buf+242             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 243: 4 cycles, the read on the 4th
        sta buf+243             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 244: 4 cycles, the read on the 4th
        sta buf+244             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 245: 4 cycles, the read on the 4th
        sta buf+245             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 246: 4 cycles, the read on the 4th
        sta buf+246             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 247: 4 cycles, the read on the 4th
        sta buf+247             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 248: 4 cycles, the read on the 4th
        sta buf+248             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 249: 4 cycles, the read on the 4th
        sta buf+249             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 250: 4 cycles, the read on the 4th
        sta buf+250             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 251: 4 cycles, the read on the 4th
        sta buf+251             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 252: 4 cycles, the read on the 4th
        sta buf+252             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 253: 4 cycles, the read on the 4th
        sta buf+253             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 254: 4 cycles, the read on the 4th
        sta buf+254             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 255: 4 cycles, the read on the 4th
        sta buf+255             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 256: 4 cycles, the read on the 4th
        sta buf+256             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 257: 4 cycles, the read on the 4th
        sta buf+257             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 258: 4 cycles, the read on the 4th
        sta buf+258             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 259: 4 cycles, the read on the 4th
        sta buf+259             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 260: 4 cycles, the read on the 4th
        sta buf+260             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 261: 4 cycles, the read on the 4th
        sta buf+261             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 262: 4 cycles, the read on the 4th
        sta buf+262             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 263: 4 cycles, the read on the 4th
        sta buf+263             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 264: 4 cycles, the read on the 4th
        sta buf+264             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 265: 4 cycles, the read on the 4th
        sta buf+265             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 266: 4 cycles, the read on the 4th
        sta buf+266             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 267: 4 cycles, the read on the 4th
        sta buf+267             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 268: 4 cycles, the read on the 4th
        sta buf+268             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 269: 4 cycles, the read on the 4th
        sta buf+269             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 270: 4 cycles, the read on the 4th
        sta buf+270             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 271: 4 cycles, the read on the 4th
        sta buf+271             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 272: 4 cycles, the read on the 4th
        sta buf+272             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 273: 4 cycles, the read on the 4th
        sta buf+273             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 274: 4 cycles, the read on the 4th
        sta buf+274             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 275: 4 cycles, the read on the 4th
        sta buf+275             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 276: 4 cycles, the read on the 4th
        sta buf+276             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 277: 4 cycles, the read on the 4th
        sta buf+277             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 278: 4 cycles, the read on the 4th
        sta buf+278             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 279: 4 cycles, the read on the 4th
        sta buf+279             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 280: 4 cycles, the read on the 4th
        sta buf+280             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 281: 4 cycles, the read on the 4th
        sta buf+281             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 282: 4 cycles, the read on the 4th
        sta buf+282             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 283: 4 cycles, the read on the 4th
        sta buf+283             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 284: 4 cycles, the read on the 4th
        sta buf+284             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 285: 4 cycles, the read on the 4th
        sta buf+285             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 286: 4 cycles, the read on the 4th
        sta buf+286             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 287: 4 cycles, the read on the 4th
        sta buf+287             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 288: 4 cycles, the read on the 4th
        sta buf+288             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 289: 4 cycles, the read on the 4th
        sta buf+289             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 290: 4 cycles, the read on the 4th
        sta buf+290             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 291: 4 cycles, the read on the 4th
        sta buf+291             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 292: 4 cycles, the read on the 4th
        sta buf+292             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 293: 4 cycles, the read on the 4th
        sta buf+293             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 294: 4 cycles, the read on the 4th
        sta buf+294             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 295: 4 cycles, the read on the 4th
        sta buf+295             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 296: 4 cycles, the read on the 4th
        sta buf+296             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 297: 4 cycles, the read on the 4th
        sta buf+297             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 298: 4 cycles, the read on the 4th
        sta buf+298             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 299: 4 cycles, the read on the 4th
        sta buf+299             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 300: 4 cycles, the read on the 4th
        sta buf+300             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 301: 4 cycles, the read on the 4th
        sta buf+301             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 302: 4 cycles, the read on the 4th
        sta buf+302             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 303: 4 cycles, the read on the 4th
        sta buf+303             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 304: 4 cycles, the read on the 4th
        sta buf+304             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 305: 4 cycles, the read on the 4th
        sta buf+305             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 306: 4 cycles, the read on the 4th
        sta buf+306             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 307: 4 cycles, the read on the 4th
        sta buf+307             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 308: 4 cycles, the read on the 4th
        sta buf+308             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 309: 4 cycles, the read on the 4th
        sta buf+309             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 310: 4 cycles, the read on the 4th
        sta buf+310             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 311: 4 cycles, the read on the 4th
        sta buf+311             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 312: 4 cycles, the read on the 4th
        sta buf+312             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 313: 4 cycles, the read on the 4th
        sta buf+313             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 314: 4 cycles, the read on the 4th
        sta buf+314             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 315: 4 cycles, the read on the 4th
        sta buf+315             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 316: 4 cycles, the read on the 4th
        sta buf+316             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 317: 4 cycles, the read on the 4th
        sta buf+317             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 318: 4 cycles, the read on the 4th
        sta buf+318             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        lda RASTER              ; block 319: 4 cycles, the read on the 4th
        sta buf+319             ; 4
        !fill 28, $ea           ; 28 NOPs: 56 cycles

; ---- the report: the differences, in hexadecimal
        ldx #0                  ; diff[i] = buf[i+1] - buf[i], for 319 pairs
-       lda buf+1,x
        sec
        sbc buf,x
        sta diff,x
        inx
        bne -
-       lda buf+257,x
        sec
        sbc buf+256,x
        sta diff+256,x
        inx
        cpx #63
        bne -
        jsr page
        lda #<(diff)
        sta $fb
        lda #>(diff)
        sta $fc
        lda #<(SCREEN+80)
        sta $fd
        lda #>(SCREEN+80)
        sta $fe
        lda #<319
        sta $02
        lda #>319
        sta $03
        jsr hexout
        jmp *

; ---- page: the screen of a report. Black on white, a grey border, every
; ---- cell a space, and on row 0 the key that tools/screen.py reads
page    lda #0
        sta SPENA
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #1                  ; 1 white paper
        sta BACKGROUND
        lda #12                 ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20                ; a space in every cell...
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and 0 black ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        ldx #keyend-key-1       ; row 0: the key
-       lda key,x
        sta SCREEN,x
        dex
        bpl -
        rts

; ---- hexout: ($02/$03) bytes from ($fb/$fc) as two hexadecimal digits
; ---- each, one after the other from the cell ($fd/$fe): 20 to a row
hexout  ldy #0
        lda ($fb),y
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        iny
        sta ($fd),y
        inc $fb                 ; the next byte
        bne +
        inc $fc
+       clc                     ; two cells further on
        lda $fd
        adc #2
        sta $fd
        bcc +
        inc $fe
+       lda $02                 ; one fewer to print
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne hexout
        rts

key                             ; the key: these characters, in this order
hexdig  !scr "0123456789abcdef"
        !byte $20, $a0          ; a space, a reverse space
        !scr ".x"
keyend

