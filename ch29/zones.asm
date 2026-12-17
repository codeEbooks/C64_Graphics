; zones.asm -- chapter 29: 32 objects in four zones of eight, each zone's
; sprites written in one interrupt above it: no sorting
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
frames  = $02                   ; one more each frame
tick    = $20                   ; 1: the frame's interrupt swapped the lists
tmp     = $36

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
        lda #$ff                ; eight sprites, all the time
        sta SPENA
        lda #1                  ; the main program starts at once
        sta tick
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

; ---- the main program: the objects' next places, once a frame
main    lda tick
        beq main
        lda #0
        sta tick
        jsr move
        jmp main
nmi     rti

; ---- line 251: zone 0's eight objects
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
        lda objy+0              ; object 0
        sta SP0Y+0
        lda objxl+0
        sta SP0X+0
        lda objcol+0
        sta SP0COL+0
        lda objptr+0
        sta SCREEN+$3f8+0
        lda objy+1
        sta SP0Y+2
        lda objxl+1
        sta SP0X+2
        lda objcol+1
        sta SP0COL+1
        lda objptr+1
        sta SCREEN+$3f8+1
        lda objy+2
        sta SP0Y+4
        lda objxl+2
        sta SP0X+4
        lda objcol+2
        sta SP0COL+2
        lda objptr+2
        sta SCREEN+$3f8+2
        lda objy+3
        sta SP0Y+6
        lda objxl+3
        sta SP0X+6
        lda objcol+3
        sta SP0COL+3
        lda objptr+3
        sta SCREEN+$3f8+3
        lda objy+4
        sta SP0Y+8
        lda objxl+4
        sta SP0X+8
        lda objcol+4
        sta SP0COL+4
        lda objptr+4
        sta SCREEN+$3f8+4
        lda objy+5
        sta SP0Y+10
        lda objxl+5
        sta SP0X+10
        lda objcol+5
        sta SP0COL+5
        lda objptr+5
        sta SCREEN+$3f8+5
        lda objy+6
        sta SP0Y+12
        lda objxl+6
        sta SP0X+12
        lda objcol+6
        sta SP0COL+6
        lda objptr+6
        sta SCREEN+$3f8+6
        lda objy+7
        sta SP0Y+14
        lda objxl+7
        sta SP0X+14
        lda objcol+7
        sta SP0COL+7
        lda objptr+7
        sta SCREEN+$3f8+7
        lda zmsb+0              ; the zone's ninth bits
        sta MSIGX
        lda #<z1                ; zone 1
        sta $fffe
        lda #>z1
        sta $ffff
        lda #93
        sta RASTER
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- line 93: zone 1's eight objects, above line 100
z1      pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        lda objy+8              ; object 8
        sta SP0Y+0
        lda objxl+8
        sta SP0X+0
        lda objcol+8
        sta SP0COL+0
        lda objptr+8
        sta SCREEN+$3f8+0
        lda objy+9
        sta SP0Y+2
        lda objxl+9
        sta SP0X+2
        lda objcol+9
        sta SP0COL+1
        lda objptr+9
        sta SCREEN+$3f8+1
        lda objy+10
        sta SP0Y+4
        lda objxl+10
        sta SP0X+4
        lda objcol+10
        sta SP0COL+2
        lda objptr+10
        sta SCREEN+$3f8+2
        lda objy+11
        sta SP0Y+6
        lda objxl+11
        sta SP0X+6
        lda objcol+11
        sta SP0COL+3
        lda objptr+11
        sta SCREEN+$3f8+3
        lda objy+12
        sta SP0Y+8
        lda objxl+12
        sta SP0X+8
        lda objcol+12
        sta SP0COL+4
        lda objptr+12
        sta SCREEN+$3f8+4
        lda objy+13
        sta SP0Y+10
        lda objxl+13
        sta SP0X+10
        lda objcol+13
        sta SP0COL+5
        lda objptr+13
        sta SCREEN+$3f8+5
        lda objy+14
        sta SP0Y+12
        lda objxl+14
        sta SP0X+12
        lda objcol+14
        sta SP0COL+6
        lda objptr+14
        sta SCREEN+$3f8+6
        lda objy+15
        sta SP0Y+14
        lda objxl+15
        sta SP0X+14
        lda objcol+15
        sta SP0COL+7
        lda objptr+15
        sta SCREEN+$3f8+7
        lda zmsb+1              ; the zone's ninth bits
        sta MSIGX
        lda #<z2
        sta $fffe
        lda #>z2
        sta $ffff
        lda #143
        sta RASTER
z1x     pla
        tay
        pla
        tax
        pla
        rti

; ---- line 143: zone 2's eight objects, above line 150
z2      pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        lda objy+16             ; object 16
        sta SP0Y+0
        lda objxl+16
        sta SP0X+0
        lda objcol+16
        sta SP0COL+0
        lda objptr+16
        sta SCREEN+$3f8+0
        lda objy+17
        sta SP0Y+2
        lda objxl+17
        sta SP0X+2
        lda objcol+17
        sta SP0COL+1
        lda objptr+17
        sta SCREEN+$3f8+1
        lda objy+18
        sta SP0Y+4
        lda objxl+18
        sta SP0X+4
        lda objcol+18
        sta SP0COL+2
        lda objptr+18
        sta SCREEN+$3f8+2
        lda objy+19
        sta SP0Y+6
        lda objxl+19
        sta SP0X+6
        lda objcol+19
        sta SP0COL+3
        lda objptr+19
        sta SCREEN+$3f8+3
        lda objy+20
        sta SP0Y+8
        lda objxl+20
        sta SP0X+8
        lda objcol+20
        sta SP0COL+4
        lda objptr+20
        sta SCREEN+$3f8+4
        lda objy+21
        sta SP0Y+10
        lda objxl+21
        sta SP0X+10
        lda objcol+21
        sta SP0COL+5
        lda objptr+21
        sta SCREEN+$3f8+5
        lda objy+22
        sta SP0Y+12
        lda objxl+22
        sta SP0X+12
        lda objcol+22
        sta SP0COL+6
        lda objptr+22
        sta SCREEN+$3f8+6
        lda objy+23
        sta SP0Y+14
        lda objxl+23
        sta SP0X+14
        lda objcol+23
        sta SP0COL+7
        lda objptr+23
        sta SCREEN+$3f8+7
        lda zmsb+2              ; the zone's ninth bits
        sta MSIGX
        lda #<z3
        sta $fffe
        lda #>z3
        sta $ffff
        lda #193
        sta RASTER
z2x     pla
        tay
        pla
        tax
        pla
        rti

; ---- line 193: zone 3's eight objects, above line 200
z3      pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        lda objy+24             ; object 24
        sta SP0Y+0
        lda objxl+24
        sta SP0X+0
        lda objcol+24
        sta SP0COL+0
        lda objptr+24
        sta SCREEN+$3f8+0
        lda objy+25
        sta SP0Y+2
        lda objxl+25
        sta SP0X+2
        lda objcol+25
        sta SP0COL+1
        lda objptr+25
        sta SCREEN+$3f8+1
        lda objy+26
        sta SP0Y+4
        lda objxl+26
        sta SP0X+4
        lda objcol+26
        sta SP0COL+2
        lda objptr+26
        sta SCREEN+$3f8+2
        lda objy+27
        sta SP0Y+6
        lda objxl+27
        sta SP0X+6
        lda objcol+27
        sta SP0COL+3
        lda objptr+27
        sta SCREEN+$3f8+3
        lda objy+28
        sta SP0Y+8
        lda objxl+28
        sta SP0X+8
        lda objcol+28
        sta SP0COL+4
        lda objptr+28
        sta SCREEN+$3f8+4
        lda objy+29
        sta SP0Y+10
        lda objxl+29
        sta SP0X+10
        lda objcol+29
        sta SP0COL+5
        lda objptr+29
        sta SCREEN+$3f8+5
        lda objy+30
        sta SP0Y+12
        lda objxl+30
        sta SP0X+12
        lda objcol+30
        sta SP0COL+6
        lda objptr+30
        sta SCREEN+$3f8+6
        lda objy+31
        sta SP0Y+14
        lda objxl+31
        sta SP0X+14
        lda objcol+31
        sta SP0COL+7
        lda objptr+31
        sta SCREEN+$3f8+7
        lda zmsb+3              ; the zone's ninth bits
        sta MSIGX
        lda #1                  ; the main program: the next frame's places
        sta tick
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
z3x     pla
        tay
        pla
        tax
        pla
        rti

; ---- each object a step along its waves, in its zone; each zone's $D010
move    ldx #31
-       lda py,x
        clc
        adc sy,x
        sta py,x
        tay
        lda zysin,y
        clc
        adc ztop,x
        sta objy,x
        lda px,x
        clc
        adc sx,x
        sta px,x
        tay
        lda xlo,y
        sta objxl,x
        lda xhi,y
        sta objxh,x
        dex
        bpl -
        ldx #3                  ; the ninth bits
--      txa
        asl
        asl
        asl
        tay
        lda #0
        sta tmp
        lda #1
-       pha
        lda objxh,y
        beq +
        pla
        pha
        ora tmp
        sta tmp
+       pla
        iny
        asl
        bne -
        lda tmp
        sta zmsb,x
        dex
        bpl --
moved   rts

; ---- the objects, made by gen29.py
py      !byte 156, 153, 243, 164, 104, 189, 221, 197, 49, 156, 67 ; Y: a phase...
        !byte 34, 245, 56, 38, 188, 182, 143, 132, 145, 114, 163, 95, 163, 43, 114
        !byte 181, 240, 223, 253, 136, 122
sy      !byte 3, 2, 1, 3, 1, 3, 3, 3, 3, 3, 1, 1, 1, 3 ; ...and how fast it turns
        !byte 1, 2, 3, 1, 2, 2, 1, 1, 3, 1, 2, 2, 1, 2, 1, 3
        !byte 3, 3
px      !byte 5, 45, 87, 110, 135, 174, 207, 229, 5, 43, 67, 96, 151 ; X: the same
        !byte 180, 203, 231, 13, 33, 71, 98, 151, 178, 199, 233, 21, 55, 83, 116
        !byte 135, 168, 202, 243
sx      !byte 2, 2, 2, 2, 1, 1, 1, 2, 2, 1, 2, 2, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 2, 1, 2, 1, 1, 2, 1, 1, 2, 2, 2, 1
ztop    !byte 50, 50, 50, 50, 50, 50, 50, 50, 100, 100, 100, 100 ; its zone's top
        !byte 100, 100, 100, 100, 150, 150, 150, 150, 150, 150, 150, 150, 200, 200
        !byte 200, 200, 200, 200, 200, 200
objptr  !byte 240, 241, 242, 243, 240, 241, 242, 243, 240, 241, 242, 243 ; shapes
        !byte 240, 241, 242, 243, 240, 241, 242, 243, 240, 241, 242, 243, 240, 241
        !byte 242, 243, 240, 241, 242, 243
objcol  !byte 1, 7, 3, 13, 10, 14, 15, 5, 8, 12, 4, 1, 7, 3, 13, 10 ; colours
        !byte 14, 15, 5, 8, 12, 4, 1, 7, 3, 13, 10, 14, 15, 5, 8, 12
objy    !fill 32, 0
objxl   !fill 32, 0
objxh   !fill 32, 0
zmsb    !fill 4, 0
        !align 255, 0
zysin   !byte 10, 11, 11, 11, 12, 12, 12, 12, 13, 13, 13, 13, 14, 14 ; 0-21 lines
        !byte 14, 14, 15, 15, 15, 15, 15, 16, 16, 16, 16, 17, 17, 17, 17, 17
        !byte 18, 18, 18, 18, 18, 18, 19, 19, 19, 19, 19, 19, 20, 20, 20, 20
        !byte 20, 20, 20, 20, 20, 20, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21
        !byte 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 20
        !byte 20, 20, 20, 20, 20, 20, 20, 20, 20, 19, 19, 19, 19, 19, 19, 18
        !byte 18, 18, 18, 18, 18, 17, 17, 17, 17, 17, 16, 16, 16, 16, 15, 15
        !byte 15, 15, 15, 14, 14, 14, 14, 13, 13, 13, 13, 12, 12, 12, 12, 11
        !byte 11, 11, 11, 10, 10, 10, 9, 9, 9, 9, 8, 8, 8, 8, 7, 7
        !byte 7, 7, 6, 6, 6, 6, 6, 5, 5, 5, 5, 4, 4, 4, 4, 4
        !byte 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3
        !byte 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 5, 5, 5, 5, 6, 6
        !byte 6, 6, 6, 7, 7, 7, 7, 8, 8, 8, 8, 9, 9, 9, 9, 10
        !byte 10, 10
xlo     !byte 64, 64, 64, 64, 63, 63, 62, 62, 61, 60, 60, 59, 58, 57, 55, 54
        !byte 53, 51, 50, 48, 47, 45, 43, 41, 39, 37, 35, 33, 30, 28, 26, 23
        !byte 21, 18, 15, 13, 10, 7, 4, 1, 254, 251, 248, 245, 242, 239, 235, 232
        !byte 229, 225, 222, 218, 215, 211, 208, 204, 201, 197, 194, 190, 187, 183
        !byte 179, 176, 172, 168, 165, 161, 157, 154, 150, 147, 143, 140, 136, 133
        !byte 129, 126, 122, 119, 115, 112, 109, 105, 102, 99, 96, 93, 90, 87, 84
        !byte 81, 78, 75, 73, 70, 67, 65, 62, 60, 58, 55, 53, 51, 49, 47, 45
        !byte 43, 41, 40, 38, 37, 35, 34, 33, 31, 30, 29, 28, 28, 27, 26, 26
        !byte 25, 25, 24, 24, 24, 24, 24, 24, 24, 25, 25, 26, 26, 27, 28, 28
        !byte 29, 30, 31, 33, 34, 35, 37, 38, 40, 41, 43, 45, 47, 49, 51, 53
        !byte 55, 58, 60, 62, 65, 67, 70, 73, 75, 78, 81, 84, 87, 90, 93, 96
        !byte 99, 102, 105, 109, 112, 115, 119, 122, 126, 129, 133, 136, 140, 143
        !byte 147, 150, 154, 157, 161, 165, 168, 172, 176, 179, 183, 187, 190, 194
        !byte 197, 201, 204, 208, 211, 215, 218, 222, 225, 229, 232, 235, 239, 242
        !byte 245, 248, 251, 254, 1, 4, 7, 10, 13, 15, 18, 21, 23, 26, 28, 30
        !byte 33, 35, 37, 39, 41, 43, 45, 47, 48, 50, 51, 53, 54, 55, 57, 58
        !byte 59, 60, 60, 61, 62, 62, 63, 63, 64, 64, 64
xhi     !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1

!if * > $1fff { !error "the code reaches the character set" }
; ---- the character set at $2000: empty, so every cell shows the background
        * = $2000
        !fill $800, 0

; ---- the shapes, blocks 240-244
        * = $3c00
        !binary "shapes.bin"    ; orb, ring, diamond, star, ship
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte: idle lines black
