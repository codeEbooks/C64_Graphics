; reuse.asm -- chapter 29: four sprites used again and again down the frame:
; sprite 0 given a Y 21 lines on, sprite 1 20 lines on, sprite 2 21 lines on
; written a line before it is needed, sprite 3 21 lines on written in the line
; itself, later each frame
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
frames  = $02                   ; one more each frame
dly     = $38                   ; reuse.asm: where sprite 3's wait starts

start   sei                     ; no interrupts from the processor's side...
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
        lda #$1b                ; screen on, YSCROLL 3; bit 7, the ninth bit
        sta CTRL1               ; of the interrupt's line, 0
        lda #$18                ; SCREEN, and an empty set at $2000
        sta MEMPTR
        lda #BORDER_COLOUR
        sta BORDER
        lda #0
        sta BACKGROUND
        lda #0
        sta frames
        ldx #3                  ; four sprites, all orbs
-       lda #240
        sta SCREEN+$3f8,x
        lda colours,x
        sta SP0COL,x
        txa
        asl
        tay
        lda xs,x
        sta SP0X,y
        lda ys,x
        sta SP0Y,y
        dex
        bpl -
        lda #0
        sta MSIGX
        lda #%00001111
        sta SPENA
        lda #<irq               ; the frame's interrupt
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        lda #1
        sta IMR
        sta IRR
        cli
hold    jmp hold                ; the main program: nothing
nmi     rti

; ---- line 251: each sprite back to its first Y
irq     pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        ldx #3
-       txa
        asl
        tay
        lda ys,x
        sta SP0Y,y
        dex
        bpl -
        lda frames              ; sprite 3's wait: 11-4 cycles, a cycle less
        and #7                  ; each frame
        clc
        adc #<slide
        sta dly
        lda #>slide
        adc #0
        sta dly+1
        lda #<h1                ; the first new Y
        sta $fffe
        lda #>h1
        sta $ffff
        lda #51
        sta RASTER
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- line 51: sprite 1 Y 70, sprite 0 Y 71
h1      pha
        txa
        pha
        lda #70
        sta SP0Y+2              ; sprite 1
        lda #71
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h2
        sta $fffe
        lda #>h2
        sta $ffff
        lda #76
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 76: sprite 2 Y 77, sprite 1 Y 90, sprite 0 Y 92
h2      pha
        txa
        pha
        lda #77
        sta SP0Y+4              ; sprite 2
        lda #90
        sta SP0Y+2              ; sprite 1
        lda #92
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h3
        sta $fffe
        lda #>h3
        sta $ffff
        lda #83
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 83: sprite 3 Y 83
h3      pha
        txa
        pha
        nop                     ; wait...
        nop
        nop
        nop
        jsr wait
        lda #83
late3   sta SP0Y+6              ; ...then sprite 3's Y, in its own line
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h4
        sta $fffe
        lda #>h4
        sta $ffff
        lda #97
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 97: sprite 2 Y 98, sprite 1 Y 110, sprite 0 Y 113
h4      pha
        txa
        pha
        lda #98
        sta SP0Y+4              ; sprite 2
        lda #110
        sta SP0Y+2              ; sprite 1
        lda #113
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h5
        sta $fffe
        lda #>h5
        sta $ffff
        lda #104
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 104: sprite 3 Y 104
h5      pha
        txa
        pha
        nop                     ; wait...
        nop
        nop
        nop
        jsr wait
        lda #104
late5   sta SP0Y+6              ; ...then sprite 3's Y, in its own line
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h6
        sta $fffe
        lda #>h6
        sta $ffff
        lda #118
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 118: sprite 2 Y 119, sprite 1 Y 130, sprite 0 Y 134
h6      pha
        txa
        pha
        lda #119
        sta SP0Y+4              ; sprite 2
        lda #130
        sta SP0Y+2              ; sprite 1
        lda #134
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h7
        sta $fffe
        lda #>h7
        sta $ffff
        lda #125
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 125: sprite 3 Y 125
h7      pha
        txa
        pha
        nop                     ; wait...
        nop
        nop
        nop
        jsr wait
        lda #125
late7   sta SP0Y+6              ; ...then sprite 3's Y, in its own line
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h8
        sta $fffe
        lda #>h8
        sta $ffff
        lda #139
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 139: sprite 2 Y 140, sprite 1 Y 150, sprite 0 Y 155
h8      pha
        txa
        pha
        lda #140
        sta SP0Y+4              ; sprite 2
        lda #150
        sta SP0Y+2              ; sprite 1
        lda #155
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h9
        sta $fffe
        lda #>h9
        sta $ffff
        lda #146
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 146: sprite 3 Y 146
h9      pha
        txa
        pha
        nop                     ; wait...
        nop
        nop
        nop
        jsr wait
        lda #146
late9   sta SP0Y+6              ; ...then sprite 3's Y, in its own line
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h10
        sta $fffe
        lda #>h10
        sta $ffff
        lda #160
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 160: sprite 2 Y 161, sprite 1 Y 170, sprite 0 Y 176
h10     pha
        txa
        pha
        lda #161
        sta SP0Y+4              ; sprite 2
        lda #170
        sta SP0Y+2              ; sprite 1
        lda #176
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h11
        sta $fffe
        lda #>h11
        sta $ffff
        lda #167
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 167: sprite 3 Y 167
h11     pha
        txa
        pha
        nop                     ; wait...
        nop
        nop
        nop
        jsr wait
        lda #167
late11  sta SP0Y+6              ; ...then sprite 3's Y, in its own line
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h12
        sta $fffe
        lda #>h12
        sta $ffff
        lda #181
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 181: sprite 2 Y 182, sprite 1 Y 190, sprite 0 Y 197
h12     pha
        txa
        pha
        lda #182
        sta SP0Y+4              ; sprite 2
        lda #190
        sta SP0Y+2              ; sprite 1
        lda #197
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h13
        sta $fffe
        lda #>h13
        sta $ffff
        lda #188
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 188: sprite 3 Y 188
h13     pha
        txa
        pha
        nop                     ; wait...
        nop
        nop
        nop
        jsr wait
        lda #188
late13  sta SP0Y+6              ; ...then sprite 3's Y, in its own line
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h14
        sta $fffe
        lda #>h14
        sta $ffff
        lda #202
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 202: sprite 2 Y 203, sprite 1 Y 210, sprite 0 Y 218
h14     pha
        txa
        pha
        lda #203
        sta SP0Y+4              ; sprite 2
        lda #210
        sta SP0Y+2              ; sprite 1
        lda #218
        sta SP0Y+0              ; sprite 0
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h15
        sta $fffe
        lda #>h15
        sta $ffff
        lda #209
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 209: sprite 3 Y 209
h15     pha
        txa
        pha
        nop                     ; wait...
        nop
        nop
        nop
        jsr wait
        lda #209
late15  sta SP0Y+6              ; ...then sprite 3's Y, in its own line
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<h16
        sta $fffe
        lda #>h16
        sta $ffff
        lda #223
        sta RASTER
        pla
        tax
        pla
        rti

; ---- line 223: sprite 2 Y 224
h16     pha
        txa
        pha
        lda #224
        sta SP0Y+4              ; sprite 2
        lda #1                  ; the interrupt answered
        sta IRR
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        pla
        tax
        pla
        rti

; ---- 11 - p cycles from byte p of the slide, then back
wait    jmp (dly)
slide   !byte $a9, $a9, $a9, $a9, $a9, $a9, $a9, $a9 ; lda #$a9: two cycles each
        !byte $a5, $ea          ; lda $ea: three; or lda #$a5, nop: four
        rts

xs      !byte 56, 120, 184, 248 ; each sprite's X
ys      !byte 50, 50, 56, 62    ; its first Y
colours !byte 1, 7, 3, 13

!if * > $1fff { !error "the code reaches the character set" }
; ---- the character set at $2000: empty, so every cell shows the background
        * = $2000
        !fill $800, 0

; ---- the shapes, blocks 240-244
        * = $3c00
        !binary "shapes.bin"    ; orb, ring, diamond, star, ship
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte: idle lines black
