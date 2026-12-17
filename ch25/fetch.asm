; fetch.asm -- chapter 25: when does each sprite take the bus on the 6569? A
; read of the timer, one cycle later each frame, round the sprite's accesses
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
!source "stable.inc"              ; chapter 22's routine: symbols and macros
vec     = $32                   ; the next event's code
done    = $34                   ; 1 when the reads are over
za      = $30                   ; the handler keeps A here...
zx      = $31                   ; ...and X
GOT     = $c000                 ; the timer's values: 72 bytes
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white window
        sta BACKGROUND
        ldx #0                  ; the screen: spaces in black
-       lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #$15                ; the screen at $0400, the ROM's capitals
        sta MEMPTR
        lda #$0b                ; screen off: no bad lines
        sta CTRL1
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        jsr stable_init         ; timer A started, in step with the lines
        ldx #15                 ; sprite n at Y 40 + 24n: 21 lines each
-       lda places,x
        sta SP0X,x
        dex
        bpl -
        lda #0
        sta MSIGX
        sta done
        lda #$ff                ; all eight on, and never off
        sta SPENA
        lda #<e0                ; the first event
        sta vec
        lda #>e0
        sta vec+1
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #40                 ; the interrupt's line, below 256
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
idle    lda done                ; the main program: wait...
        beq idle
        sei                     ; ...then the report
        lda #<ttitle
        sta $fb
        lda #>ttitle
        sta $fc
        ldx #0
        ldy #0
        jsr print
        ldx #0                  ; X: the read, 0-71, sprite by sprite
row     txa                     ; the row: 2 + 2n, for sprite n = X / 9
        ldy #0
-       cmp #9
        bcc +
        sbc #9
        iny
        bne -
+       sta $06                 ; the read within the sprite's nine
        sty $07                 ; the sprite
        tya
        asl
        adc #2
        sta $08                 ; its row
        lda $06                 ; the column: 9 + 3k
        sta $09
        asl
        adc $09
        adc #9
        sta $09
        lda $06                 ; first read of a sprite: its labels
        bne +
        stx $0a
        lda #<tasked
        sta $fb
        lda #>tasked
        sta $fc
        ldx $08
        ldy #0
        jsr print
        lda #<tgot
        sta $fb
        lda #>tgot
        sta $fc
        ldx $08
        inx
        ldy #0
        jsr print
        ldx $08
        ldy #1
        jsr at
        lda $07                 ; the sprite's number
        ora #$30
        ldy #0
        sta ($fd),y
        ldx $0a
+       stx $0a                 ; X kept
        ldx $08                 ; asked: from the table
        ldy $09
        jsr at
        ldx $0a
        lda asked,x
        ldy #0
        jsr dec2
        ldx $08                 ; got: from the timer
        inx
        ldy $09
        jsr at
        ldx $0a
        lda #22 + CYC           ; the cycle (from 1) of a read that saw this count
        sec
        sbc GOT,x
        cmp #CYC + 1
        bcc +
        sbc #CYC
+       ldy #0
        jsr dec2
        ldx $0a
        inx
        cpx #72
        beq +
        jmp row
+
        lda #<tkey
        sta $fb
        lda #>tkey
        sta $fc
        ldx #24
        ldy #0
        jsr print
        lda #0                  ; the sprites off...
        sta SPENA
        lda #$1b                ; ...and the screen on: the report shows
        sta CTRL1
stop    jmp stop

; ---- the handler: the same cycle every time, then the event's own code
irq     +stable za, zx          ; the next instruction in cycle 42
        jmp (vec)               ; 5 cycles
; ---- event 0: frame 0 of the reads, sprite 0, line 40
e0      nop                     ; 2 cycles
        lda TA_LO               ; sprite 0: cycle 52 of line 40
        sta GOT+0               ; kept for the report: sprite by sprite
        lda #<e1                ; the next event...
        sta vec
        lda #>e1
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 1: frame 0 of the reads, sprite 1, line 64
e1      !fill 2, $ea            ; 2 NOPs: 4 cycles
        lda TA_LO               ; sprite 1: cycle 54 of line 64
        sta GOT+9               ; kept for the report: sprite by sprite
        lda #<e2                ; the next event...
        sta vec
        lda #>e2
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 2: frame 0 of the reads, sprite 2, line 88
e2      !fill 3, $ea            ; 3 NOPs: 6 cycles
        lda TA_LO               ; sprite 2: cycle 56 of line 88
        sta GOT+18              ; kept for the report: sprite by sprite
        lda #<e3                ; the next event...
        sta vec
        lda #>e3
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 3: frame 0 of the reads, sprite 3, line 112
e3      !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 3: cycle 58 of line 112
        sta GOT+27              ; kept for the report: sprite by sprite
        lda #<e4                ; the next event...
        sta vec
        lda #>e4
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 4: frame 0 of the reads, sprite 4, line 136
e4      !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 4: cycle 60 of line 136
        sta GOT+36              ; kept for the report: sprite by sprite
        lda #<e5                ; the next event...
        sta vec
        lda #>e5
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 5: frame 0 of the reads, sprite 5, line 160
e5      !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 5: cycle 62 of line 160
        sta GOT+45              ; kept for the report: sprite by sprite
        lda #<e6                ; the next event...
        sta vec
        lda #>e6
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 6: frame 0 of the reads, sprite 6, line 184
e6      !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 6: cycle 64 of line 184, or 1 of 185
        sta GOT+54              ; kept for the report: sprite by sprite
        lda #<e7                ; the next event...
        sta vec
        lda #>e7
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 7: frame 0 of the reads, sprite 7, line 208
e7      !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 7: cycle 66 of line 208, or 3 of 209
        sta GOT+63              ; kept for the report: sprite by sprite
        lda #<e8                ; the next event...
        sta vec
        lda #>e8
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 8: frame 1 of the reads, sprite 0, line 40
e8      jmp * + 3               ; 3 cycles
        lda TA_LO               ; sprite 0: cycle 53 of line 40
        sta GOT+1               ; kept for the report: sprite by sprite
        lda #<e9                ; the next event...
        sta vec
        lda #>e9
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 9: frame 1 of the reads, sprite 1, line 64
e9      jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        lda TA_LO               ; sprite 1: cycle 55 of line 64
        sta GOT+10              ; kept for the report: sprite by sprite
        lda #<e10               ; the next event...
        sta vec
        lda #>e10
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 10: frame 1 of the reads, sprite 2, line 88
e10     jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
        lda TA_LO               ; sprite 2: cycle 57 of line 88
        sta GOT+19              ; kept for the report: sprite by sprite
        lda #<e11               ; the next event...
        sta vec
        lda #>e11
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 11: frame 1 of the reads, sprite 3, line 112
e11     jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        lda TA_LO               ; sprite 3: cycle 59 of line 112
        sta GOT+28              ; kept for the report: sprite by sprite
        lda #<e12               ; the next event...
        sta vec
        lda #>e12
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 12: frame 1 of the reads, sprite 4, line 136
e12     jmp * + 3               ; 3 cycles
        !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 4: cycle 61 of line 136
        sta GOT+37              ; kept for the report: sprite by sprite
        lda #<e13               ; the next event...
        sta vec
        lda #>e13
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 13: frame 1 of the reads, sprite 5, line 160
e13     jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 5: cycle 63 of line 160
        sta GOT+46              ; kept for the report: sprite by sprite
        lda #<e14               ; the next event...
        sta vec
        lda #>e14
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 14: frame 1 of the reads, sprite 6, line 184
e14     jmp * + 3               ; 3 cycles
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 6: cycle 65 of line 184, or 2 of 185
        sta GOT+55              ; kept for the report: sprite by sprite
        lda #<e15               ; the next event...
        sta vec
        lda #>e15
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 15: frame 1 of the reads, sprite 7, line 208
e15     jmp * + 3               ; 3 cycles
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 7: cycle 67 of line 208, or 4 of 209
        sta GOT+64              ; kept for the report: sprite by sprite
        lda #<e16               ; the next event...
        sta vec
        lda #>e16
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 16: frame 2 of the reads, sprite 0, line 40
e16     !fill 2, $ea            ; 2 NOPs: 4 cycles
        lda TA_LO               ; sprite 0: cycle 54 of line 40
        sta GOT+2               ; kept for the report: sprite by sprite
        lda #<e17               ; the next event...
        sta vec
        lda #>e17
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 17: frame 2 of the reads, sprite 1, line 64
e17     !fill 3, $ea            ; 3 NOPs: 6 cycles
        lda TA_LO               ; sprite 1: cycle 56 of line 64
        sta GOT+11              ; kept for the report: sprite by sprite
        lda #<e18               ; the next event...
        sta vec
        lda #>e18
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 18: frame 2 of the reads, sprite 2, line 88
e18     !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 2: cycle 58 of line 88
        sta GOT+20              ; kept for the report: sprite by sprite
        lda #<e19               ; the next event...
        sta vec
        lda #>e19
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 19: frame 2 of the reads, sprite 3, line 112
e19     !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 3: cycle 60 of line 112
        sta GOT+29              ; kept for the report: sprite by sprite
        lda #<e20               ; the next event...
        sta vec
        lda #>e20
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 20: frame 2 of the reads, sprite 4, line 136
e20     !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 4: cycle 62 of line 136
        sta GOT+38              ; kept for the report: sprite by sprite
        lda #<e21               ; the next event...
        sta vec
        lda #>e21
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 21: frame 2 of the reads, sprite 5, line 160
e21     !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 5: cycle 64 of line 160, or 1 of 161
        sta GOT+47              ; kept for the report: sprite by sprite
        lda #<e22               ; the next event...
        sta vec
        lda #>e22
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 22: frame 2 of the reads, sprite 6, line 184
e22     !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 6: cycle 66 of line 184, or 3 of 185
        sta GOT+56              ; kept for the report: sprite by sprite
        lda #<e23               ; the next event...
        sta vec
        lda #>e23
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 23: frame 2 of the reads, sprite 7, line 208
e23     !fill 9, $ea            ; 9 NOPs: 18 cycles
        lda TA_LO               ; sprite 7: cycle 68 of line 208, or 5 of 209
        sta GOT+65              ; kept for the report: sprite by sprite
        lda #<e24               ; the next event...
        sta vec
        lda #>e24
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 24: frame 3 of the reads, sprite 0, line 40
e24     jmp * + 3               ; 3 cycles
        nop                     ; 2 cycles
        lda TA_LO               ; sprite 0: cycle 55 of line 40
        sta GOT+3               ; kept for the report: sprite by sprite
        lda #<e25               ; the next event...
        sta vec
        lda #>e25
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 25: frame 3 of the reads, sprite 1, line 64
e25     jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
        lda TA_LO               ; sprite 1: cycle 57 of line 64
        sta GOT+12              ; kept for the report: sprite by sprite
        lda #<e26               ; the next event...
        sta vec
        lda #>e26
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 26: frame 3 of the reads, sprite 2, line 88
e26     jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        lda TA_LO               ; sprite 2: cycle 59 of line 88
        sta GOT+21              ; kept for the report: sprite by sprite
        lda #<e27               ; the next event...
        sta vec
        lda #>e27
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 27: frame 3 of the reads, sprite 3, line 112
e27     jmp * + 3               ; 3 cycles
        !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 3: cycle 61 of line 112
        sta GOT+30              ; kept for the report: sprite by sprite
        lda #<e28               ; the next event...
        sta vec
        lda #>e28
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 28: frame 3 of the reads, sprite 4, line 136
e28     jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 4: cycle 63 of line 136
        sta GOT+39              ; kept for the report: sprite by sprite
        lda #<e29               ; the next event...
        sta vec
        lda #>e29
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 29: frame 3 of the reads, sprite 5, line 160
e29     jmp * + 3               ; 3 cycles
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 5: cycle 65 of line 160, or 2 of 161
        sta GOT+48              ; kept for the report: sprite by sprite
        lda #<e30               ; the next event...
        sta vec
        lda #>e30
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 30: frame 3 of the reads, sprite 6, line 184
e30     jmp * + 3               ; 3 cycles
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 6: cycle 67 of line 184, or 4 of 185
        sta GOT+57              ; kept for the report: sprite by sprite
        lda #<e31               ; the next event...
        sta vec
        lda #>e31
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 31: frame 3 of the reads, sprite 7, line 208
e31     jmp * + 3               ; 3 cycles
        !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 7: cycle 69 of line 208, or 6 of 209
        sta GOT+66              ; kept for the report: sprite by sprite
        lda #<e32               ; the next event...
        sta vec
        lda #>e32
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 32: frame 4 of the reads, sprite 0, line 40
e32     !fill 3, $ea            ; 3 NOPs: 6 cycles
        lda TA_LO               ; sprite 0: cycle 56 of line 40
        sta GOT+4               ; kept for the report: sprite by sprite
        lda #<e33               ; the next event...
        sta vec
        lda #>e33
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 33: frame 4 of the reads, sprite 1, line 64
e33     !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 1: cycle 58 of line 64
        sta GOT+13              ; kept for the report: sprite by sprite
        lda #<e34               ; the next event...
        sta vec
        lda #>e34
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 34: frame 4 of the reads, sprite 2, line 88
e34     !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 2: cycle 60 of line 88
        sta GOT+22              ; kept for the report: sprite by sprite
        lda #<e35               ; the next event...
        sta vec
        lda #>e35
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 35: frame 4 of the reads, sprite 3, line 112
e35     !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 3: cycle 62 of line 112
        sta GOT+31              ; kept for the report: sprite by sprite
        lda #<e36               ; the next event...
        sta vec
        lda #>e36
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 36: frame 4 of the reads, sprite 4, line 136
e36     !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 4: cycle 64 of line 136, or 1 of 137
        sta GOT+40              ; kept for the report: sprite by sprite
        lda #<e37               ; the next event...
        sta vec
        lda #>e37
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 37: frame 4 of the reads, sprite 5, line 160
e37     !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 5: cycle 66 of line 160, or 3 of 161
        sta GOT+49              ; kept for the report: sprite by sprite
        lda #<e38               ; the next event...
        sta vec
        lda #>e38
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 38: frame 4 of the reads, sprite 6, line 184
e38     !fill 9, $ea            ; 9 NOPs: 18 cycles
        lda TA_LO               ; sprite 6: cycle 68 of line 184, or 5 of 185
        sta GOT+58              ; kept for the report: sprite by sprite
        lda #<e39               ; the next event...
        sta vec
        lda #>e39
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 39: frame 4 of the reads, sprite 7, line 208
e39     !fill 10, $ea           ; 10 NOPs: 20 cycles
        lda TA_LO               ; sprite 7: cycle 70 of line 208, or 7 of 209
        sta GOT+67              ; kept for the report: sprite by sprite
        lda #<e40               ; the next event...
        sta vec
        lda #>e40
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 40: frame 5 of the reads, sprite 0, line 40
e40     jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
        lda TA_LO               ; sprite 0: cycle 57 of line 40
        sta GOT+5               ; kept for the report: sprite by sprite
        lda #<e41               ; the next event...
        sta vec
        lda #>e41
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 41: frame 5 of the reads, sprite 1, line 64
e41     jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        lda TA_LO               ; sprite 1: cycle 59 of line 64
        sta GOT+14              ; kept for the report: sprite by sprite
        lda #<e42               ; the next event...
        sta vec
        lda #>e42
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 42: frame 5 of the reads, sprite 2, line 88
e42     jmp * + 3               ; 3 cycles
        !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 2: cycle 61 of line 88
        sta GOT+23              ; kept for the report: sprite by sprite
        lda #<e43               ; the next event...
        sta vec
        lda #>e43
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 43: frame 5 of the reads, sprite 3, line 112
e43     jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 3: cycle 63 of line 112
        sta GOT+32              ; kept for the report: sprite by sprite
        lda #<e44               ; the next event...
        sta vec
        lda #>e44
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 44: frame 5 of the reads, sprite 4, line 136
e44     jmp * + 3               ; 3 cycles
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 4: cycle 65 of line 136, or 2 of 137
        sta GOT+41              ; kept for the report: sprite by sprite
        lda #<e45               ; the next event...
        sta vec
        lda #>e45
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 45: frame 5 of the reads, sprite 5, line 160
e45     jmp * + 3               ; 3 cycles
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 5: cycle 67 of line 160, or 4 of 161
        sta GOT+50              ; kept for the report: sprite by sprite
        lda #<e46               ; the next event...
        sta vec
        lda #>e46
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 46: frame 5 of the reads, sprite 6, line 184
e46     jmp * + 3               ; 3 cycles
        !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 6: cycle 69 of line 184, or 6 of 185
        sta GOT+59              ; kept for the report: sprite by sprite
        lda #<e47               ; the next event...
        sta vec
        lda #>e47
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 47: frame 5 of the reads, sprite 7, line 208
e47     jmp * + 3               ; 3 cycles
        !fill 9, $ea            ; 9 NOPs: 18 cycles
        lda TA_LO               ; sprite 7: cycle 71 of line 208, or 8 of 209
        sta GOT+68              ; kept for the report: sprite by sprite
        lda #<e48               ; the next event...
        sta vec
        lda #>e48
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 48: frame 6 of the reads, sprite 0, line 40
e48     !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 0: cycle 58 of line 40
        sta GOT+6               ; kept for the report: sprite by sprite
        lda #<e49               ; the next event...
        sta vec
        lda #>e49
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 49: frame 6 of the reads, sprite 1, line 64
e49     !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 1: cycle 60 of line 64
        sta GOT+15              ; kept for the report: sprite by sprite
        lda #<e50               ; the next event...
        sta vec
        lda #>e50
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 50: frame 6 of the reads, sprite 2, line 88
e50     !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 2: cycle 62 of line 88
        sta GOT+24              ; kept for the report: sprite by sprite
        lda #<e51               ; the next event...
        sta vec
        lda #>e51
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 51: frame 6 of the reads, sprite 3, line 112
e51     !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 3: cycle 64 of line 112, or 1 of 113
        sta GOT+33              ; kept for the report: sprite by sprite
        lda #<e52               ; the next event...
        sta vec
        lda #>e52
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 52: frame 6 of the reads, sprite 4, line 136
e52     !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 4: cycle 66 of line 136, or 3 of 137
        sta GOT+42              ; kept for the report: sprite by sprite
        lda #<e53               ; the next event...
        sta vec
        lda #>e53
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 53: frame 6 of the reads, sprite 5, line 160
e53     !fill 9, $ea            ; 9 NOPs: 18 cycles
        lda TA_LO               ; sprite 5: cycle 68 of line 160, or 5 of 161
        sta GOT+51              ; kept for the report: sprite by sprite
        lda #<e54               ; the next event...
        sta vec
        lda #>e54
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 54: frame 6 of the reads, sprite 6, line 184
e54     !fill 10, $ea           ; 10 NOPs: 20 cycles
        lda TA_LO               ; sprite 6: cycle 70 of line 184, or 7 of 185
        sta GOT+60              ; kept for the report: sprite by sprite
        lda #<e55               ; the next event...
        sta vec
        lda #>e55
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 55: frame 6 of the reads, sprite 7, line 208
e55     !fill 11, $ea           ; 11 NOPs: 22 cycles
        lda TA_LO               ; sprite 7: cycle 72 of line 208, or 9 of 209
        sta GOT+69              ; kept for the report: sprite by sprite
        lda #<e56               ; the next event...
        sta vec
        lda #>e56
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 56: frame 7 of the reads, sprite 0, line 40
e56     jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        lda TA_LO               ; sprite 0: cycle 59 of line 40
        sta GOT+7               ; kept for the report: sprite by sprite
        lda #<e57               ; the next event...
        sta vec
        lda #>e57
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 57: frame 7 of the reads, sprite 1, line 64
e57     jmp * + 3               ; 3 cycles
        !fill 4, $ea            ; 4 NOPs: 8 cycles
        lda TA_LO               ; sprite 1: cycle 61 of line 64
        sta GOT+16              ; kept for the report: sprite by sprite
        lda #<e58               ; the next event...
        sta vec
        lda #>e58
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 58: frame 7 of the reads, sprite 2, line 88
e58     jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 2: cycle 63 of line 88
        sta GOT+25              ; kept for the report: sprite by sprite
        lda #<e59               ; the next event...
        sta vec
        lda #>e59
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 59: frame 7 of the reads, sprite 3, line 112
e59     jmp * + 3               ; 3 cycles
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 3: cycle 65 of line 112, or 2 of 113
        sta GOT+34              ; kept for the report: sprite by sprite
        lda #<e60               ; the next event...
        sta vec
        lda #>e60
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 60: frame 7 of the reads, sprite 4, line 136
e60     jmp * + 3               ; 3 cycles
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 4: cycle 67 of line 136, or 4 of 137
        sta GOT+43              ; kept for the report: sprite by sprite
        lda #<e61               ; the next event...
        sta vec
        lda #>e61
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 61: frame 7 of the reads, sprite 5, line 160
e61     jmp * + 3               ; 3 cycles
        !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 5: cycle 69 of line 160, or 6 of 161
        sta GOT+52              ; kept for the report: sprite by sprite
        lda #<e62               ; the next event...
        sta vec
        lda #>e62
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 62: frame 7 of the reads, sprite 6, line 184
e62     jmp * + 3               ; 3 cycles
        !fill 9, $ea            ; 9 NOPs: 18 cycles
        lda TA_LO               ; sprite 6: cycle 71 of line 184, or 8 of 185
        sta GOT+61              ; kept for the report: sprite by sprite
        lda #<e63               ; the next event...
        sta vec
        lda #>e63
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 63: frame 7 of the reads, sprite 7, line 208
e63     jmp * + 3               ; 3 cycles
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        lda TA_LO               ; sprite 7: cycle 73 of line 208, or 10 of 209
        sta GOT+70              ; kept for the report: sprite by sprite
        lda #<e64               ; the next event...
        sta vec
        lda #>e64
        sta vec+1
        lda #40                 ; ...in line 40
        sta RASTER
        jmp tail
; ---- event 64: frame 8 of the reads, sprite 0, line 40
e64     !fill 5, $ea            ; 5 NOPs: 10 cycles
        lda TA_LO               ; sprite 0: cycle 60 of line 40
        sta GOT+8               ; kept for the report: sprite by sprite
        lda #<e65               ; the next event...
        sta vec
        lda #>e65
        sta vec+1
        lda #64                 ; ...in line 64
        sta RASTER
        jmp tail
; ---- event 65: frame 8 of the reads, sprite 1, line 64
e65     !fill 6, $ea            ; 6 NOPs: 12 cycles
        lda TA_LO               ; sprite 1: cycle 62 of line 64
        sta GOT+17              ; kept for the report: sprite by sprite
        lda #<e66               ; the next event...
        sta vec
        lda #>e66
        sta vec+1
        lda #88                 ; ...in line 88
        sta RASTER
        jmp tail
; ---- event 66: frame 8 of the reads, sprite 2, line 88
e66     !fill 7, $ea            ; 7 NOPs: 14 cycles
        lda TA_LO               ; sprite 2: cycle 64 of line 88, or 1 of 89
        sta GOT+26              ; kept for the report: sprite by sprite
        lda #<e67               ; the next event...
        sta vec
        lda #>e67
        sta vec+1
        lda #112                ; ...in line 112
        sta RASTER
        jmp tail
; ---- event 67: frame 8 of the reads, sprite 3, line 112
e67     !fill 8, $ea            ; 8 NOPs: 16 cycles
        lda TA_LO               ; sprite 3: cycle 66 of line 112, or 3 of 113
        sta GOT+35              ; kept for the report: sprite by sprite
        lda #<e68               ; the next event...
        sta vec
        lda #>e68
        sta vec+1
        lda #136                ; ...in line 136
        sta RASTER
        jmp tail
; ---- event 68: frame 8 of the reads, sprite 4, line 136
e68     !fill 9, $ea            ; 9 NOPs: 18 cycles
        lda TA_LO               ; sprite 4: cycle 68 of line 136, or 5 of 137
        sta GOT+44              ; kept for the report: sprite by sprite
        lda #<e69               ; the next event...
        sta vec
        lda #>e69
        sta vec+1
        lda #160                ; ...in line 160
        sta RASTER
        jmp tail
; ---- event 69: frame 8 of the reads, sprite 5, line 160
e69     !fill 10, $ea           ; 10 NOPs: 20 cycles
        lda TA_LO               ; sprite 5: cycle 70 of line 160, or 7 of 161
        sta GOT+53              ; kept for the report: sprite by sprite
        lda #<e70               ; the next event...
        sta vec
        lda #>e70
        sta vec+1
        lda #184                ; ...in line 184
        sta RASTER
        jmp tail
; ---- event 70: frame 8 of the reads, sprite 6, line 184
e70     !fill 11, $ea           ; 11 NOPs: 22 cycles
        lda TA_LO               ; sprite 6: cycle 72 of line 184, or 9 of 185
        sta GOT+62              ; kept for the report: sprite by sprite
        lda #<e71               ; the next event...
        sta vec
        lda #>e71
        sta vec+1
        lda #208                ; ...in line 208
        sta RASTER
        jmp tail
; ---- event 71: frame 8 of the reads, sprite 7, line 208
e71     !fill 12, $ea           ; 12 NOPs: 24 cycles
        lda TA_LO               ; sprite 7: cycle 74 of line 208, or 11 of 209
        sta GOT+71              ; kept for the report: sprite by sprite
        lda #0                  ; the last: no more interrupts
        sta IMR
        inc done                ; and the report
        jmp tail
tail    lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
        rti
nmi     rti                     ; RESTORE: back at once

; ---- dec2: A (0-99) as two digits at ($fd/$fe) + Y, a space in front of one
dec2    ldx #$2f                ; the tens, as a screen code: '0' - 1...
        sec
-       inx                     ; ...counted up
        sbc #10
        bcs -
        adc #$3a                ; the units: back by 10, as a screen code
        cpx #$30
        bne +
        ldx #$20                ; no tens: a space
+       pha
        txa
        sta ($fd),y
        iny
        pla
        sta ($fd),y
        rts
; ---- the cycles asked, read by read (from 1, within the line)
asked   !byte 52, 53, 54, 55, 56, 57, 58, 59, 60
        !byte 54, 55, 56, 57, 58, 59, 60, 61, 62
        !byte 56, 57, 58, 59, 60, 61, 62, 63, 1
        !byte 58, 59, 60, 61, 62, 63, 1, 2, 3
        !byte 60, 61, 62, 63, 1, 2, 3, 4, 5
        !byte 62, 63, 1, 2, 3, 4, 5, 6, 7
        !byte 1, 2, 3, 4, 5, 6, 7, 8, 9
        !byte 3, 4, 5, 6, 7, 8, 9, 10, 11
places  !byte 120, 40, 132, 64, 144, 88, 156, 112
        !byte 168, 136, 180, 160, 192, 184, 204, 208   ; X and Y
ttitle  !scr "reads round the sprites, 6569", 0
tasked  !scr "s  asked", 0
tgot    !scr "   got", 0
tkey    !scr "0123456789 ", 0
; ---- the rows: the address of each row's first cell, in the screen and in
; ---- Color RAM. The low bytes are the same: $0400 and $D800 both end in $00
rowlo   !for r, 0, 24 { !byte <(SCREEN + 40 * r) }
rowhi   !for r, 0, 24 { !byte >(SCREEN + 40 * r) }
colhi   !for r, 0, 24 { !byte >(COLRAM + 40 * r) }

; ---- at: the cell at row X, column Y -> ($fd/$fe)
at      tya
        clc
        adc rowlo,x             ; the row's first cell, plus the column
        sta $fd
        lda rowhi,x
        adc #0                  ; the carry, into the high byte
        sta $fe
        rts
; ---- print: screen codes from ($fb/$fc), up to a 0, at row X, column Y
print   jsr at
        ldy #0
-       lda ($fb),y
        beq +                   ; the 0 at the end
        sta ($fd),y
        iny
        bne -
+       rts

; ---- dec16: the number in $02/$03 as five digits, from the cell ($fd/$fe);
; ---- zeros in front become spaces
dec16   ldy #0                  ; the cell
        ldx #0                  ; the power of ten: 10000, 1000, 100, 10
        stx $04                 ; 0 until a digit other than 0 is printed
power   lda #$30                ; the digit, as a screen code: "0"
        sta $05
-       lda $02                 ; does the power fit?
        cmp plo,x
        lda $03
        sbc phi,x
        bcc +                   ; no: the digit is done
        sta $03                 ; yes: subtract it...
        lda $02
        sbc plo,x
        sta $02
        inc $05                 ; ...and count it
        bne -
+       lda $05
        ora $04                 ; "0" with nothing in front of it...
        cmp #$30
        bne +
        lda #$20                ; ...becomes a space
        sta ($fd),y
        bne next
+       lda $05
        sta ($fd),y
        sta $04
next    iny
        inx
        cpx #4
        bne power
        lda $02                 ; the units, always
        ora #$30
        sta ($fd),y
        rts
plo     !byte <10000, <1000, <100, <10
phi     !byte >10000, >1000, >100, >10

; ---- hex8: A as two hexadecimal digits, at ($fd/$fe) + Y; Y moves on two
hex8    pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        iny
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        sta ($fd),y
        iny
        rts
hexdig  !scr "0123456789abcdef"

+stable_code
