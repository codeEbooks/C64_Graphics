; stuck.asm -- chapter 26: the town in colour, the screen copied and the Color
; RAM left where it is
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
frames  = $02                   ; one more each frame
scroll  = $03                   ; XSCROLL or YSCROLL, 0-7
mapidx  = $04                   ; the map's next column

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        sta frames              ; no frames yet
        sta $3fff               ; ghost byte: idle lines show the paper
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white window
        sta BACKGROUND
        ldx #0                  ; the screen: spaces
-       lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; and their colour
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #$15                ; the screen at $0400, the ROM's capitals
        sta MEMPTR
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        ldx #0                  ; the first 40 columns of the map
-       txa                     ; map column x...
        jsr colinit             ; ...into screen column x, colours too
        inx
        cpx #40
        bne -
        lda #40                 ; the map's next column: 40
        sta mapidx
        lda #7                  ; XSCROLL 7
        sta scroll
        ora #$c0                ; 38 columns
        sta CTRL2
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251                ; the interrupt's line
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing
nmi     rti

; ---- line 251, below the window: once a frame
irq     pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$07FF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        dec scroll              ; one pixel further left
        bmi +                   ; past 0: the coarse step
        jmp fine
+       lda #7                  ; XSCROLL 7...
        sta scroll
        ora #$c0
        sta CTRL2               ; ...for the next frame
copy                            ; the screen a character left
        lda SCREEN+1            ; row 0
        sta SCREEN
        lda SCREEN+2
        sta SCREEN+1
        lda SCREEN+3
        sta SCREEN+2
        lda SCREEN+4
        sta SCREEN+3
        lda SCREEN+5
        sta SCREEN+4
        lda SCREEN+6
        sta SCREEN+5
        lda SCREEN+7
        sta SCREEN+6
        lda SCREEN+8
        sta SCREEN+7
        lda SCREEN+9
        sta SCREEN+8
        lda SCREEN+10
        sta SCREEN+9
        lda SCREEN+11
        sta SCREEN+10
        lda SCREEN+12
        sta SCREEN+11
        lda SCREEN+13
        sta SCREEN+12
        lda SCREEN+14
        sta SCREEN+13
        lda SCREEN+15
        sta SCREEN+14
        lda SCREEN+16
        sta SCREEN+15
        lda SCREEN+17
        sta SCREEN+16
        lda SCREEN+18
        sta SCREEN+17
        lda SCREEN+19
        sta SCREEN+18
        lda SCREEN+20
        sta SCREEN+19
        lda SCREEN+21
        sta SCREEN+20
        lda SCREEN+22
        sta SCREEN+21
        lda SCREEN+23
        sta SCREEN+22
        lda SCREEN+24
        sta SCREEN+23
        lda SCREEN+25
        sta SCREEN+24
        lda SCREEN+26
        sta SCREEN+25
        lda SCREEN+27
        sta SCREEN+26
        lda SCREEN+28
        sta SCREEN+27
        lda SCREEN+29
        sta SCREEN+28
        lda SCREEN+30
        sta SCREEN+29
        lda SCREEN+31
        sta SCREEN+30
        lda SCREEN+32
        sta SCREEN+31
        lda SCREEN+33
        sta SCREEN+32
        lda SCREEN+34
        sta SCREEN+33
        lda SCREEN+35
        sta SCREEN+34
        lda SCREEN+36
        sta SCREEN+35
        lda SCREEN+37
        sta SCREEN+36
        lda SCREEN+38
        sta SCREEN+37
        lda SCREEN+39
        sta SCREEN+38
        lda SCREEN+40+1         ; row 1
        sta SCREEN+40
        lda SCREEN+40+2
        sta SCREEN+40+1
        lda SCREEN+40+3
        sta SCREEN+40+2
        lda SCREEN+40+4
        sta SCREEN+40+3
        lda SCREEN+40+5
        sta SCREEN+40+4
        lda SCREEN+40+6
        sta SCREEN+40+5
        lda SCREEN+40+7
        sta SCREEN+40+6
        lda SCREEN+40+8
        sta SCREEN+40+7
        lda SCREEN+40+9
        sta SCREEN+40+8
        lda SCREEN+40+10
        sta SCREEN+40+9
        lda SCREEN+40+11
        sta SCREEN+40+10
        lda SCREEN+40+12
        sta SCREEN+40+11
        lda SCREEN+40+13
        sta SCREEN+40+12
        lda SCREEN+40+14
        sta SCREEN+40+13
        lda SCREEN+40+15
        sta SCREEN+40+14
        lda SCREEN+40+16
        sta SCREEN+40+15
        lda SCREEN+40+17
        sta SCREEN+40+16
        lda SCREEN+40+18
        sta SCREEN+40+17
        lda SCREEN+40+19
        sta SCREEN+40+18
        lda SCREEN+40+20
        sta SCREEN+40+19
        lda SCREEN+40+21
        sta SCREEN+40+20
        lda SCREEN+40+22
        sta SCREEN+40+21
        lda SCREEN+40+23
        sta SCREEN+40+22
        lda SCREEN+40+24
        sta SCREEN+40+23
        lda SCREEN+40+25
        sta SCREEN+40+24
        lda SCREEN+40+26
        sta SCREEN+40+25
        lda SCREEN+40+27
        sta SCREEN+40+26
        lda SCREEN+40+28
        sta SCREEN+40+27
        lda SCREEN+40+29
        sta SCREEN+40+28
        lda SCREEN+40+30
        sta SCREEN+40+29
        lda SCREEN+40+31
        sta SCREEN+40+30
        lda SCREEN+40+32
        sta SCREEN+40+31
        lda SCREEN+40+33
        sta SCREEN+40+32
        lda SCREEN+40+34
        sta SCREEN+40+33
        lda SCREEN+40+35
        sta SCREEN+40+34
        lda SCREEN+40+36
        sta SCREEN+40+35
        lda SCREEN+40+37
        sta SCREEN+40+36
        lda SCREEN+40+38
        sta SCREEN+40+37
        lda SCREEN+40+39
        sta SCREEN+40+38
        lda SCREEN+80+1         ; row 2
        sta SCREEN+80
        lda SCREEN+80+2
        sta SCREEN+80+1
        lda SCREEN+80+3
        sta SCREEN+80+2
        lda SCREEN+80+4
        sta SCREEN+80+3
        lda SCREEN+80+5
        sta SCREEN+80+4
        lda SCREEN+80+6
        sta SCREEN+80+5
        lda SCREEN+80+7
        sta SCREEN+80+6
        lda SCREEN+80+8
        sta SCREEN+80+7
        lda SCREEN+80+9
        sta SCREEN+80+8
        lda SCREEN+80+10
        sta SCREEN+80+9
        lda SCREEN+80+11
        sta SCREEN+80+10
        lda SCREEN+80+12
        sta SCREEN+80+11
        lda SCREEN+80+13
        sta SCREEN+80+12
        lda SCREEN+80+14
        sta SCREEN+80+13
        lda SCREEN+80+15
        sta SCREEN+80+14
        lda SCREEN+80+16
        sta SCREEN+80+15
        lda SCREEN+80+17
        sta SCREEN+80+16
        lda SCREEN+80+18
        sta SCREEN+80+17
        lda SCREEN+80+19
        sta SCREEN+80+18
        lda SCREEN+80+20
        sta SCREEN+80+19
        lda SCREEN+80+21
        sta SCREEN+80+20
        lda SCREEN+80+22
        sta SCREEN+80+21
        lda SCREEN+80+23
        sta SCREEN+80+22
        lda SCREEN+80+24
        sta SCREEN+80+23
        lda SCREEN+80+25
        sta SCREEN+80+24
        lda SCREEN+80+26
        sta SCREEN+80+25
        lda SCREEN+80+27
        sta SCREEN+80+26
        lda SCREEN+80+28
        sta SCREEN+80+27
        lda SCREEN+80+29
        sta SCREEN+80+28
        lda SCREEN+80+30
        sta SCREEN+80+29
        lda SCREEN+80+31
        sta SCREEN+80+30
        lda SCREEN+80+32
        sta SCREEN+80+31
        lda SCREEN+80+33
        sta SCREEN+80+32
        lda SCREEN+80+34
        sta SCREEN+80+33
        lda SCREEN+80+35
        sta SCREEN+80+34
        lda SCREEN+80+36
        sta SCREEN+80+35
        lda SCREEN+80+37
        sta SCREEN+80+36
        lda SCREEN+80+38
        sta SCREEN+80+37
        lda SCREEN+80+39
        sta SCREEN+80+38
        lda SCREEN+120+1        ; row 3
        sta SCREEN+120
        lda SCREEN+120+2
        sta SCREEN+120+1
        lda SCREEN+120+3
        sta SCREEN+120+2
        lda SCREEN+120+4
        sta SCREEN+120+3
        lda SCREEN+120+5
        sta SCREEN+120+4
        lda SCREEN+120+6
        sta SCREEN+120+5
        lda SCREEN+120+7
        sta SCREEN+120+6
        lda SCREEN+120+8
        sta SCREEN+120+7
        lda SCREEN+120+9
        sta SCREEN+120+8
        lda SCREEN+120+10
        sta SCREEN+120+9
        lda SCREEN+120+11
        sta SCREEN+120+10
        lda SCREEN+120+12
        sta SCREEN+120+11
        lda SCREEN+120+13
        sta SCREEN+120+12
        lda SCREEN+120+14
        sta SCREEN+120+13
        lda SCREEN+120+15
        sta SCREEN+120+14
        lda SCREEN+120+16
        sta SCREEN+120+15
        lda SCREEN+120+17
        sta SCREEN+120+16
        lda SCREEN+120+18
        sta SCREEN+120+17
        lda SCREEN+120+19
        sta SCREEN+120+18
        lda SCREEN+120+20
        sta SCREEN+120+19
        lda SCREEN+120+21
        sta SCREEN+120+20
        lda SCREEN+120+22
        sta SCREEN+120+21
        lda SCREEN+120+23
        sta SCREEN+120+22
        lda SCREEN+120+24
        sta SCREEN+120+23
        lda SCREEN+120+25
        sta SCREEN+120+24
        lda SCREEN+120+26
        sta SCREEN+120+25
        lda SCREEN+120+27
        sta SCREEN+120+26
        lda SCREEN+120+28
        sta SCREEN+120+27
        lda SCREEN+120+29
        sta SCREEN+120+28
        lda SCREEN+120+30
        sta SCREEN+120+29
        lda SCREEN+120+31
        sta SCREEN+120+30
        lda SCREEN+120+32
        sta SCREEN+120+31
        lda SCREEN+120+33
        sta SCREEN+120+32
        lda SCREEN+120+34
        sta SCREEN+120+33
        lda SCREEN+120+35
        sta SCREEN+120+34
        lda SCREEN+120+36
        sta SCREEN+120+35
        lda SCREEN+120+37
        sta SCREEN+120+36
        lda SCREEN+120+38
        sta SCREEN+120+37
        lda SCREEN+120+39
        sta SCREEN+120+38
        lda SCREEN+160+1        ; row 4
        sta SCREEN+160
        lda SCREEN+160+2
        sta SCREEN+160+1
        lda SCREEN+160+3
        sta SCREEN+160+2
        lda SCREEN+160+4
        sta SCREEN+160+3
        lda SCREEN+160+5
        sta SCREEN+160+4
        lda SCREEN+160+6
        sta SCREEN+160+5
        lda SCREEN+160+7
        sta SCREEN+160+6
        lda SCREEN+160+8
        sta SCREEN+160+7
        lda SCREEN+160+9
        sta SCREEN+160+8
        lda SCREEN+160+10
        sta SCREEN+160+9
        lda SCREEN+160+11
        sta SCREEN+160+10
        lda SCREEN+160+12
        sta SCREEN+160+11
        lda SCREEN+160+13
        sta SCREEN+160+12
        lda SCREEN+160+14
        sta SCREEN+160+13
        lda SCREEN+160+15
        sta SCREEN+160+14
        lda SCREEN+160+16
        sta SCREEN+160+15
        lda SCREEN+160+17
        sta SCREEN+160+16
        lda SCREEN+160+18
        sta SCREEN+160+17
        lda SCREEN+160+19
        sta SCREEN+160+18
        lda SCREEN+160+20
        sta SCREEN+160+19
        lda SCREEN+160+21
        sta SCREEN+160+20
        lda SCREEN+160+22
        sta SCREEN+160+21
        lda SCREEN+160+23
        sta SCREEN+160+22
        lda SCREEN+160+24
        sta SCREEN+160+23
        lda SCREEN+160+25
        sta SCREEN+160+24
        lda SCREEN+160+26
        sta SCREEN+160+25
        lda SCREEN+160+27
        sta SCREEN+160+26
        lda SCREEN+160+28
        sta SCREEN+160+27
        lda SCREEN+160+29
        sta SCREEN+160+28
        lda SCREEN+160+30
        sta SCREEN+160+29
        lda SCREEN+160+31
        sta SCREEN+160+30
        lda SCREEN+160+32
        sta SCREEN+160+31
        lda SCREEN+160+33
        sta SCREEN+160+32
        lda SCREEN+160+34
        sta SCREEN+160+33
        lda SCREEN+160+35
        sta SCREEN+160+34
        lda SCREEN+160+36
        sta SCREEN+160+35
        lda SCREEN+160+37
        sta SCREEN+160+36
        lda SCREEN+160+38
        sta SCREEN+160+37
        lda SCREEN+160+39
        sta SCREEN+160+38
        lda SCREEN+200+1        ; row 5
        sta SCREEN+200
        lda SCREEN+200+2
        sta SCREEN+200+1
        lda SCREEN+200+3
        sta SCREEN+200+2
        lda SCREEN+200+4
        sta SCREEN+200+3
        lda SCREEN+200+5
        sta SCREEN+200+4
        lda SCREEN+200+6
        sta SCREEN+200+5
        lda SCREEN+200+7
        sta SCREEN+200+6
        lda SCREEN+200+8
        sta SCREEN+200+7
        lda SCREEN+200+9
        sta SCREEN+200+8
        lda SCREEN+200+10
        sta SCREEN+200+9
        lda SCREEN+200+11
        sta SCREEN+200+10
        lda SCREEN+200+12
        sta SCREEN+200+11
        lda SCREEN+200+13
        sta SCREEN+200+12
        lda SCREEN+200+14
        sta SCREEN+200+13
        lda SCREEN+200+15
        sta SCREEN+200+14
        lda SCREEN+200+16
        sta SCREEN+200+15
        lda SCREEN+200+17
        sta SCREEN+200+16
        lda SCREEN+200+18
        sta SCREEN+200+17
        lda SCREEN+200+19
        sta SCREEN+200+18
        lda SCREEN+200+20
        sta SCREEN+200+19
        lda SCREEN+200+21
        sta SCREEN+200+20
        lda SCREEN+200+22
        sta SCREEN+200+21
        lda SCREEN+200+23
        sta SCREEN+200+22
        lda SCREEN+200+24
        sta SCREEN+200+23
        lda SCREEN+200+25
        sta SCREEN+200+24
        lda SCREEN+200+26
        sta SCREEN+200+25
        lda SCREEN+200+27
        sta SCREEN+200+26
        lda SCREEN+200+28
        sta SCREEN+200+27
        lda SCREEN+200+29
        sta SCREEN+200+28
        lda SCREEN+200+30
        sta SCREEN+200+29
        lda SCREEN+200+31
        sta SCREEN+200+30
        lda SCREEN+200+32
        sta SCREEN+200+31
        lda SCREEN+200+33
        sta SCREEN+200+32
        lda SCREEN+200+34
        sta SCREEN+200+33
        lda SCREEN+200+35
        sta SCREEN+200+34
        lda SCREEN+200+36
        sta SCREEN+200+35
        lda SCREEN+200+37
        sta SCREEN+200+36
        lda SCREEN+200+38
        sta SCREEN+200+37
        lda SCREEN+200+39
        sta SCREEN+200+38
        lda SCREEN+240+1        ; row 6
        sta SCREEN+240
        lda SCREEN+240+2
        sta SCREEN+240+1
        lda SCREEN+240+3
        sta SCREEN+240+2
        lda SCREEN+240+4
        sta SCREEN+240+3
        lda SCREEN+240+5
        sta SCREEN+240+4
        lda SCREEN+240+6
        sta SCREEN+240+5
        lda SCREEN+240+7
        sta SCREEN+240+6
        lda SCREEN+240+8
        sta SCREEN+240+7
        lda SCREEN+240+9
        sta SCREEN+240+8
        lda SCREEN+240+10
        sta SCREEN+240+9
        lda SCREEN+240+11
        sta SCREEN+240+10
        lda SCREEN+240+12
        sta SCREEN+240+11
        lda SCREEN+240+13
        sta SCREEN+240+12
        lda SCREEN+240+14
        sta SCREEN+240+13
        lda SCREEN+240+15
        sta SCREEN+240+14
        lda SCREEN+240+16
        sta SCREEN+240+15
        lda SCREEN+240+17
        sta SCREEN+240+16
        lda SCREEN+240+18
        sta SCREEN+240+17
        lda SCREEN+240+19
        sta SCREEN+240+18
        lda SCREEN+240+20
        sta SCREEN+240+19
        lda SCREEN+240+21
        sta SCREEN+240+20
        lda SCREEN+240+22
        sta SCREEN+240+21
        lda SCREEN+240+23
        sta SCREEN+240+22
        lda SCREEN+240+24
        sta SCREEN+240+23
        lda SCREEN+240+25
        sta SCREEN+240+24
        lda SCREEN+240+26
        sta SCREEN+240+25
        lda SCREEN+240+27
        sta SCREEN+240+26
        lda SCREEN+240+28
        sta SCREEN+240+27
        lda SCREEN+240+29
        sta SCREEN+240+28
        lda SCREEN+240+30
        sta SCREEN+240+29
        lda SCREEN+240+31
        sta SCREEN+240+30
        lda SCREEN+240+32
        sta SCREEN+240+31
        lda SCREEN+240+33
        sta SCREEN+240+32
        lda SCREEN+240+34
        sta SCREEN+240+33
        lda SCREEN+240+35
        sta SCREEN+240+34
        lda SCREEN+240+36
        sta SCREEN+240+35
        lda SCREEN+240+37
        sta SCREEN+240+36
        lda SCREEN+240+38
        sta SCREEN+240+37
        lda SCREEN+240+39
        sta SCREEN+240+38
        lda SCREEN+280+1        ; row 7
        sta SCREEN+280
        lda SCREEN+280+2
        sta SCREEN+280+1
        lda SCREEN+280+3
        sta SCREEN+280+2
        lda SCREEN+280+4
        sta SCREEN+280+3
        lda SCREEN+280+5
        sta SCREEN+280+4
        lda SCREEN+280+6
        sta SCREEN+280+5
        lda SCREEN+280+7
        sta SCREEN+280+6
        lda SCREEN+280+8
        sta SCREEN+280+7
        lda SCREEN+280+9
        sta SCREEN+280+8
        lda SCREEN+280+10
        sta SCREEN+280+9
        lda SCREEN+280+11
        sta SCREEN+280+10
        lda SCREEN+280+12
        sta SCREEN+280+11
        lda SCREEN+280+13
        sta SCREEN+280+12
        lda SCREEN+280+14
        sta SCREEN+280+13
        lda SCREEN+280+15
        sta SCREEN+280+14
        lda SCREEN+280+16
        sta SCREEN+280+15
        lda SCREEN+280+17
        sta SCREEN+280+16
        lda SCREEN+280+18
        sta SCREEN+280+17
        lda SCREEN+280+19
        sta SCREEN+280+18
        lda SCREEN+280+20
        sta SCREEN+280+19
        lda SCREEN+280+21
        sta SCREEN+280+20
        lda SCREEN+280+22
        sta SCREEN+280+21
        lda SCREEN+280+23
        sta SCREEN+280+22
        lda SCREEN+280+24
        sta SCREEN+280+23
        lda SCREEN+280+25
        sta SCREEN+280+24
        lda SCREEN+280+26
        sta SCREEN+280+25
        lda SCREEN+280+27
        sta SCREEN+280+26
        lda SCREEN+280+28
        sta SCREEN+280+27
        lda SCREEN+280+29
        sta SCREEN+280+28
        lda SCREEN+280+30
        sta SCREEN+280+29
        lda SCREEN+280+31
        sta SCREEN+280+30
        lda SCREEN+280+32
        sta SCREEN+280+31
        lda SCREEN+280+33
        sta SCREEN+280+32
        lda SCREEN+280+34
        sta SCREEN+280+33
        lda SCREEN+280+35
        sta SCREEN+280+34
        lda SCREEN+280+36
        sta SCREEN+280+35
        lda SCREEN+280+37
        sta SCREEN+280+36
        lda SCREEN+280+38
        sta SCREEN+280+37
        lda SCREEN+280+39
        sta SCREEN+280+38
        lda SCREEN+320+1        ; row 8
        sta SCREEN+320
        lda SCREEN+320+2
        sta SCREEN+320+1
        lda SCREEN+320+3
        sta SCREEN+320+2
        lda SCREEN+320+4
        sta SCREEN+320+3
        lda SCREEN+320+5
        sta SCREEN+320+4
        lda SCREEN+320+6
        sta SCREEN+320+5
        lda SCREEN+320+7
        sta SCREEN+320+6
        lda SCREEN+320+8
        sta SCREEN+320+7
        lda SCREEN+320+9
        sta SCREEN+320+8
        lda SCREEN+320+10
        sta SCREEN+320+9
        lda SCREEN+320+11
        sta SCREEN+320+10
        lda SCREEN+320+12
        sta SCREEN+320+11
        lda SCREEN+320+13
        sta SCREEN+320+12
        lda SCREEN+320+14
        sta SCREEN+320+13
        lda SCREEN+320+15
        sta SCREEN+320+14
        lda SCREEN+320+16
        sta SCREEN+320+15
        lda SCREEN+320+17
        sta SCREEN+320+16
        lda SCREEN+320+18
        sta SCREEN+320+17
        lda SCREEN+320+19
        sta SCREEN+320+18
        lda SCREEN+320+20
        sta SCREEN+320+19
        lda SCREEN+320+21
        sta SCREEN+320+20
        lda SCREEN+320+22
        sta SCREEN+320+21
        lda SCREEN+320+23
        sta SCREEN+320+22
        lda SCREEN+320+24
        sta SCREEN+320+23
        lda SCREEN+320+25
        sta SCREEN+320+24
        lda SCREEN+320+26
        sta SCREEN+320+25
        lda SCREEN+320+27
        sta SCREEN+320+26
        lda SCREEN+320+28
        sta SCREEN+320+27
        lda SCREEN+320+29
        sta SCREEN+320+28
        lda SCREEN+320+30
        sta SCREEN+320+29
        lda SCREEN+320+31
        sta SCREEN+320+30
        lda SCREEN+320+32
        sta SCREEN+320+31
        lda SCREEN+320+33
        sta SCREEN+320+32
        lda SCREEN+320+34
        sta SCREEN+320+33
        lda SCREEN+320+35
        sta SCREEN+320+34
        lda SCREEN+320+36
        sta SCREEN+320+35
        lda SCREEN+320+37
        sta SCREEN+320+36
        lda SCREEN+320+38
        sta SCREEN+320+37
        lda SCREEN+320+39
        sta SCREEN+320+38
        lda SCREEN+360+1        ; row 9
        sta SCREEN+360
        lda SCREEN+360+2
        sta SCREEN+360+1
        lda SCREEN+360+3
        sta SCREEN+360+2
        lda SCREEN+360+4
        sta SCREEN+360+3
        lda SCREEN+360+5
        sta SCREEN+360+4
        lda SCREEN+360+6
        sta SCREEN+360+5
        lda SCREEN+360+7
        sta SCREEN+360+6
        lda SCREEN+360+8
        sta SCREEN+360+7
        lda SCREEN+360+9
        sta SCREEN+360+8
        lda SCREEN+360+10
        sta SCREEN+360+9
        lda SCREEN+360+11
        sta SCREEN+360+10
        lda SCREEN+360+12
        sta SCREEN+360+11
        lda SCREEN+360+13
        sta SCREEN+360+12
        lda SCREEN+360+14
        sta SCREEN+360+13
        lda SCREEN+360+15
        sta SCREEN+360+14
        lda SCREEN+360+16
        sta SCREEN+360+15
        lda SCREEN+360+17
        sta SCREEN+360+16
        lda SCREEN+360+18
        sta SCREEN+360+17
        lda SCREEN+360+19
        sta SCREEN+360+18
        lda SCREEN+360+20
        sta SCREEN+360+19
        lda SCREEN+360+21
        sta SCREEN+360+20
        lda SCREEN+360+22
        sta SCREEN+360+21
        lda SCREEN+360+23
        sta SCREEN+360+22
        lda SCREEN+360+24
        sta SCREEN+360+23
        lda SCREEN+360+25
        sta SCREEN+360+24
        lda SCREEN+360+26
        sta SCREEN+360+25
        lda SCREEN+360+27
        sta SCREEN+360+26
        lda SCREEN+360+28
        sta SCREEN+360+27
        lda SCREEN+360+29
        sta SCREEN+360+28
        lda SCREEN+360+30
        sta SCREEN+360+29
        lda SCREEN+360+31
        sta SCREEN+360+30
        lda SCREEN+360+32
        sta SCREEN+360+31
        lda SCREEN+360+33
        sta SCREEN+360+32
        lda SCREEN+360+34
        sta SCREEN+360+33
        lda SCREEN+360+35
        sta SCREEN+360+34
        lda SCREEN+360+36
        sta SCREEN+360+35
        lda SCREEN+360+37
        sta SCREEN+360+36
        lda SCREEN+360+38
        sta SCREEN+360+37
        lda SCREEN+360+39
        sta SCREEN+360+38
        lda SCREEN+400+1        ; row 10
        sta SCREEN+400
        lda SCREEN+400+2
        sta SCREEN+400+1
        lda SCREEN+400+3
        sta SCREEN+400+2
        lda SCREEN+400+4
        sta SCREEN+400+3
        lda SCREEN+400+5
        sta SCREEN+400+4
        lda SCREEN+400+6
        sta SCREEN+400+5
        lda SCREEN+400+7
        sta SCREEN+400+6
        lda SCREEN+400+8
        sta SCREEN+400+7
        lda SCREEN+400+9
        sta SCREEN+400+8
        lda SCREEN+400+10
        sta SCREEN+400+9
        lda SCREEN+400+11
        sta SCREEN+400+10
        lda SCREEN+400+12
        sta SCREEN+400+11
        lda SCREEN+400+13
        sta SCREEN+400+12
        lda SCREEN+400+14
        sta SCREEN+400+13
        lda SCREEN+400+15
        sta SCREEN+400+14
        lda SCREEN+400+16
        sta SCREEN+400+15
        lda SCREEN+400+17
        sta SCREEN+400+16
        lda SCREEN+400+18
        sta SCREEN+400+17
        lda SCREEN+400+19
        sta SCREEN+400+18
        lda SCREEN+400+20
        sta SCREEN+400+19
        lda SCREEN+400+21
        sta SCREEN+400+20
        lda SCREEN+400+22
        sta SCREEN+400+21
        lda SCREEN+400+23
        sta SCREEN+400+22
        lda SCREEN+400+24
        sta SCREEN+400+23
        lda SCREEN+400+25
        sta SCREEN+400+24
        lda SCREEN+400+26
        sta SCREEN+400+25
        lda SCREEN+400+27
        sta SCREEN+400+26
        lda SCREEN+400+28
        sta SCREEN+400+27
        lda SCREEN+400+29
        sta SCREEN+400+28
        lda SCREEN+400+30
        sta SCREEN+400+29
        lda SCREEN+400+31
        sta SCREEN+400+30
        lda SCREEN+400+32
        sta SCREEN+400+31
        lda SCREEN+400+33
        sta SCREEN+400+32
        lda SCREEN+400+34
        sta SCREEN+400+33
        lda SCREEN+400+35
        sta SCREEN+400+34
        lda SCREEN+400+36
        sta SCREEN+400+35
        lda SCREEN+400+37
        sta SCREEN+400+36
        lda SCREEN+400+38
        sta SCREEN+400+37
        lda SCREEN+400+39
        sta SCREEN+400+38
        lda SCREEN+440+1        ; row 11
        sta SCREEN+440
        lda SCREEN+440+2
        sta SCREEN+440+1
        lda SCREEN+440+3
        sta SCREEN+440+2
        lda SCREEN+440+4
        sta SCREEN+440+3
        lda SCREEN+440+5
        sta SCREEN+440+4
        lda SCREEN+440+6
        sta SCREEN+440+5
        lda SCREEN+440+7
        sta SCREEN+440+6
        lda SCREEN+440+8
        sta SCREEN+440+7
        lda SCREEN+440+9
        sta SCREEN+440+8
        lda SCREEN+440+10
        sta SCREEN+440+9
        lda SCREEN+440+11
        sta SCREEN+440+10
        lda SCREEN+440+12
        sta SCREEN+440+11
        lda SCREEN+440+13
        sta SCREEN+440+12
        lda SCREEN+440+14
        sta SCREEN+440+13
        lda SCREEN+440+15
        sta SCREEN+440+14
        lda SCREEN+440+16
        sta SCREEN+440+15
        lda SCREEN+440+17
        sta SCREEN+440+16
        lda SCREEN+440+18
        sta SCREEN+440+17
        lda SCREEN+440+19
        sta SCREEN+440+18
        lda SCREEN+440+20
        sta SCREEN+440+19
        lda SCREEN+440+21
        sta SCREEN+440+20
        lda SCREEN+440+22
        sta SCREEN+440+21
        lda SCREEN+440+23
        sta SCREEN+440+22
        lda SCREEN+440+24
        sta SCREEN+440+23
        lda SCREEN+440+25
        sta SCREEN+440+24
        lda SCREEN+440+26
        sta SCREEN+440+25
        lda SCREEN+440+27
        sta SCREEN+440+26
        lda SCREEN+440+28
        sta SCREEN+440+27
        lda SCREEN+440+29
        sta SCREEN+440+28
        lda SCREEN+440+30
        sta SCREEN+440+29
        lda SCREEN+440+31
        sta SCREEN+440+30
        lda SCREEN+440+32
        sta SCREEN+440+31
        lda SCREEN+440+33
        sta SCREEN+440+32
        lda SCREEN+440+34
        sta SCREEN+440+33
        lda SCREEN+440+35
        sta SCREEN+440+34
        lda SCREEN+440+36
        sta SCREEN+440+35
        lda SCREEN+440+37
        sta SCREEN+440+36
        lda SCREEN+440+38
        sta SCREEN+440+37
        lda SCREEN+440+39
        sta SCREEN+440+38
        lda SCREEN+480+1        ; row 12
        sta SCREEN+480
        lda SCREEN+480+2
        sta SCREEN+480+1
        lda SCREEN+480+3
        sta SCREEN+480+2
        lda SCREEN+480+4
        sta SCREEN+480+3
        lda SCREEN+480+5
        sta SCREEN+480+4
        lda SCREEN+480+6
        sta SCREEN+480+5
        lda SCREEN+480+7
        sta SCREEN+480+6
        lda SCREEN+480+8
        sta SCREEN+480+7
        lda SCREEN+480+9
        sta SCREEN+480+8
        lda SCREEN+480+10
        sta SCREEN+480+9
        lda SCREEN+480+11
        sta SCREEN+480+10
        lda SCREEN+480+12
        sta SCREEN+480+11
        lda SCREEN+480+13
        sta SCREEN+480+12
        lda SCREEN+480+14
        sta SCREEN+480+13
        lda SCREEN+480+15
        sta SCREEN+480+14
        lda SCREEN+480+16
        sta SCREEN+480+15
        lda SCREEN+480+17
        sta SCREEN+480+16
        lda SCREEN+480+18
        sta SCREEN+480+17
        lda SCREEN+480+19
        sta SCREEN+480+18
        lda SCREEN+480+20
        sta SCREEN+480+19
        lda SCREEN+480+21
        sta SCREEN+480+20
        lda SCREEN+480+22
        sta SCREEN+480+21
        lda SCREEN+480+23
        sta SCREEN+480+22
        lda SCREEN+480+24
        sta SCREEN+480+23
        lda SCREEN+480+25
        sta SCREEN+480+24
        lda SCREEN+480+26
        sta SCREEN+480+25
        lda SCREEN+480+27
        sta SCREEN+480+26
        lda SCREEN+480+28
        sta SCREEN+480+27
        lda SCREEN+480+29
        sta SCREEN+480+28
        lda SCREEN+480+30
        sta SCREEN+480+29
        lda SCREEN+480+31
        sta SCREEN+480+30
        lda SCREEN+480+32
        sta SCREEN+480+31
        lda SCREEN+480+33
        sta SCREEN+480+32
        lda SCREEN+480+34
        sta SCREEN+480+33
        lda SCREEN+480+35
        sta SCREEN+480+34
        lda SCREEN+480+36
        sta SCREEN+480+35
        lda SCREEN+480+37
        sta SCREEN+480+36
        lda SCREEN+480+38
        sta SCREEN+480+37
        lda SCREEN+480+39
        sta SCREEN+480+38
        lda SCREEN+520+1        ; row 13
        sta SCREEN+520
        lda SCREEN+520+2
        sta SCREEN+520+1
        lda SCREEN+520+3
        sta SCREEN+520+2
        lda SCREEN+520+4
        sta SCREEN+520+3
        lda SCREEN+520+5
        sta SCREEN+520+4
        lda SCREEN+520+6
        sta SCREEN+520+5
        lda SCREEN+520+7
        sta SCREEN+520+6
        lda SCREEN+520+8
        sta SCREEN+520+7
        lda SCREEN+520+9
        sta SCREEN+520+8
        lda SCREEN+520+10
        sta SCREEN+520+9
        lda SCREEN+520+11
        sta SCREEN+520+10
        lda SCREEN+520+12
        sta SCREEN+520+11
        lda SCREEN+520+13
        sta SCREEN+520+12
        lda SCREEN+520+14
        sta SCREEN+520+13
        lda SCREEN+520+15
        sta SCREEN+520+14
        lda SCREEN+520+16
        sta SCREEN+520+15
        lda SCREEN+520+17
        sta SCREEN+520+16
        lda SCREEN+520+18
        sta SCREEN+520+17
        lda SCREEN+520+19
        sta SCREEN+520+18
        lda SCREEN+520+20
        sta SCREEN+520+19
        lda SCREEN+520+21
        sta SCREEN+520+20
        lda SCREEN+520+22
        sta SCREEN+520+21
        lda SCREEN+520+23
        sta SCREEN+520+22
        lda SCREEN+520+24
        sta SCREEN+520+23
        lda SCREEN+520+25
        sta SCREEN+520+24
        lda SCREEN+520+26
        sta SCREEN+520+25
        lda SCREEN+520+27
        sta SCREEN+520+26
        lda SCREEN+520+28
        sta SCREEN+520+27
        lda SCREEN+520+29
        sta SCREEN+520+28
        lda SCREEN+520+30
        sta SCREEN+520+29
        lda SCREEN+520+31
        sta SCREEN+520+30
        lda SCREEN+520+32
        sta SCREEN+520+31
        lda SCREEN+520+33
        sta SCREEN+520+32
        lda SCREEN+520+34
        sta SCREEN+520+33
        lda SCREEN+520+35
        sta SCREEN+520+34
        lda SCREEN+520+36
        sta SCREEN+520+35
        lda SCREEN+520+37
        sta SCREEN+520+36
        lda SCREEN+520+38
        sta SCREEN+520+37
        lda SCREEN+520+39
        sta SCREEN+520+38
        lda SCREEN+560+1        ; row 14
        sta SCREEN+560
        lda SCREEN+560+2
        sta SCREEN+560+1
        lda SCREEN+560+3
        sta SCREEN+560+2
        lda SCREEN+560+4
        sta SCREEN+560+3
        lda SCREEN+560+5
        sta SCREEN+560+4
        lda SCREEN+560+6
        sta SCREEN+560+5
        lda SCREEN+560+7
        sta SCREEN+560+6
        lda SCREEN+560+8
        sta SCREEN+560+7
        lda SCREEN+560+9
        sta SCREEN+560+8
        lda SCREEN+560+10
        sta SCREEN+560+9
        lda SCREEN+560+11
        sta SCREEN+560+10
        lda SCREEN+560+12
        sta SCREEN+560+11
        lda SCREEN+560+13
        sta SCREEN+560+12
        lda SCREEN+560+14
        sta SCREEN+560+13
        lda SCREEN+560+15
        sta SCREEN+560+14
        lda SCREEN+560+16
        sta SCREEN+560+15
        lda SCREEN+560+17
        sta SCREEN+560+16
        lda SCREEN+560+18
        sta SCREEN+560+17
        lda SCREEN+560+19
        sta SCREEN+560+18
        lda SCREEN+560+20
        sta SCREEN+560+19
        lda SCREEN+560+21
        sta SCREEN+560+20
        lda SCREEN+560+22
        sta SCREEN+560+21
        lda SCREEN+560+23
        sta SCREEN+560+22
        lda SCREEN+560+24
        sta SCREEN+560+23
        lda SCREEN+560+25
        sta SCREEN+560+24
        lda SCREEN+560+26
        sta SCREEN+560+25
        lda SCREEN+560+27
        sta SCREEN+560+26
        lda SCREEN+560+28
        sta SCREEN+560+27
        lda SCREEN+560+29
        sta SCREEN+560+28
        lda SCREEN+560+30
        sta SCREEN+560+29
        lda SCREEN+560+31
        sta SCREEN+560+30
        lda SCREEN+560+32
        sta SCREEN+560+31
        lda SCREEN+560+33
        sta SCREEN+560+32
        lda SCREEN+560+34
        sta SCREEN+560+33
        lda SCREEN+560+35
        sta SCREEN+560+34
        lda SCREEN+560+36
        sta SCREEN+560+35
        lda SCREEN+560+37
        sta SCREEN+560+36
        lda SCREEN+560+38
        sta SCREEN+560+37
        lda SCREEN+560+39
        sta SCREEN+560+38
        lda SCREEN+600+1        ; row 15
        sta SCREEN+600
        lda SCREEN+600+2
        sta SCREEN+600+1
        lda SCREEN+600+3
        sta SCREEN+600+2
        lda SCREEN+600+4
        sta SCREEN+600+3
        lda SCREEN+600+5
        sta SCREEN+600+4
        lda SCREEN+600+6
        sta SCREEN+600+5
        lda SCREEN+600+7
        sta SCREEN+600+6
        lda SCREEN+600+8
        sta SCREEN+600+7
        lda SCREEN+600+9
        sta SCREEN+600+8
        lda SCREEN+600+10
        sta SCREEN+600+9
        lda SCREEN+600+11
        sta SCREEN+600+10
        lda SCREEN+600+12
        sta SCREEN+600+11
        lda SCREEN+600+13
        sta SCREEN+600+12
        lda SCREEN+600+14
        sta SCREEN+600+13
        lda SCREEN+600+15
        sta SCREEN+600+14
        lda SCREEN+600+16
        sta SCREEN+600+15
        lda SCREEN+600+17
        sta SCREEN+600+16
        lda SCREEN+600+18
        sta SCREEN+600+17
        lda SCREEN+600+19
        sta SCREEN+600+18
        lda SCREEN+600+20
        sta SCREEN+600+19
        lda SCREEN+600+21
        sta SCREEN+600+20
        lda SCREEN+600+22
        sta SCREEN+600+21
        lda SCREEN+600+23
        sta SCREEN+600+22
        lda SCREEN+600+24
        sta SCREEN+600+23
        lda SCREEN+600+25
        sta SCREEN+600+24
        lda SCREEN+600+26
        sta SCREEN+600+25
        lda SCREEN+600+27
        sta SCREEN+600+26
        lda SCREEN+600+28
        sta SCREEN+600+27
        lda SCREEN+600+29
        sta SCREEN+600+28
        lda SCREEN+600+30
        sta SCREEN+600+29
        lda SCREEN+600+31
        sta SCREEN+600+30
        lda SCREEN+600+32
        sta SCREEN+600+31
        lda SCREEN+600+33
        sta SCREEN+600+32
        lda SCREEN+600+34
        sta SCREEN+600+33
        lda SCREEN+600+35
        sta SCREEN+600+34
        lda SCREEN+600+36
        sta SCREEN+600+35
        lda SCREEN+600+37
        sta SCREEN+600+36
        lda SCREEN+600+38
        sta SCREEN+600+37
        lda SCREEN+600+39
        sta SCREEN+600+38
        lda SCREEN+640+1        ; row 16
        sta SCREEN+640
        lda SCREEN+640+2
        sta SCREEN+640+1
        lda SCREEN+640+3
        sta SCREEN+640+2
        lda SCREEN+640+4
        sta SCREEN+640+3
        lda SCREEN+640+5
        sta SCREEN+640+4
        lda SCREEN+640+6
        sta SCREEN+640+5
        lda SCREEN+640+7
        sta SCREEN+640+6
        lda SCREEN+640+8
        sta SCREEN+640+7
        lda SCREEN+640+9
        sta SCREEN+640+8
        lda SCREEN+640+10
        sta SCREEN+640+9
        lda SCREEN+640+11
        sta SCREEN+640+10
        lda SCREEN+640+12
        sta SCREEN+640+11
        lda SCREEN+640+13
        sta SCREEN+640+12
        lda SCREEN+640+14
        sta SCREEN+640+13
        lda SCREEN+640+15
        sta SCREEN+640+14
        lda SCREEN+640+16
        sta SCREEN+640+15
        lda SCREEN+640+17
        sta SCREEN+640+16
        lda SCREEN+640+18
        sta SCREEN+640+17
        lda SCREEN+640+19
        sta SCREEN+640+18
        lda SCREEN+640+20
        sta SCREEN+640+19
        lda SCREEN+640+21
        sta SCREEN+640+20
        lda SCREEN+640+22
        sta SCREEN+640+21
        lda SCREEN+640+23
        sta SCREEN+640+22
        lda SCREEN+640+24
        sta SCREEN+640+23
        lda SCREEN+640+25
        sta SCREEN+640+24
        lda SCREEN+640+26
        sta SCREEN+640+25
        lda SCREEN+640+27
        sta SCREEN+640+26
        lda SCREEN+640+28
        sta SCREEN+640+27
        lda SCREEN+640+29
        sta SCREEN+640+28
        lda SCREEN+640+30
        sta SCREEN+640+29
        lda SCREEN+640+31
        sta SCREEN+640+30
        lda SCREEN+640+32
        sta SCREEN+640+31
        lda SCREEN+640+33
        sta SCREEN+640+32
        lda SCREEN+640+34
        sta SCREEN+640+33
        lda SCREEN+640+35
        sta SCREEN+640+34
        lda SCREEN+640+36
        sta SCREEN+640+35
        lda SCREEN+640+37
        sta SCREEN+640+36
        lda SCREEN+640+38
        sta SCREEN+640+37
        lda SCREEN+640+39
        sta SCREEN+640+38
        lda SCREEN+680+1        ; row 17
        sta SCREEN+680
        lda SCREEN+680+2
        sta SCREEN+680+1
        lda SCREEN+680+3
        sta SCREEN+680+2
        lda SCREEN+680+4
        sta SCREEN+680+3
        lda SCREEN+680+5
        sta SCREEN+680+4
        lda SCREEN+680+6
        sta SCREEN+680+5
        lda SCREEN+680+7
        sta SCREEN+680+6
        lda SCREEN+680+8
        sta SCREEN+680+7
        lda SCREEN+680+9
        sta SCREEN+680+8
        lda SCREEN+680+10
        sta SCREEN+680+9
        lda SCREEN+680+11
        sta SCREEN+680+10
        lda SCREEN+680+12
        sta SCREEN+680+11
        lda SCREEN+680+13
        sta SCREEN+680+12
        lda SCREEN+680+14
        sta SCREEN+680+13
        lda SCREEN+680+15
        sta SCREEN+680+14
        lda SCREEN+680+16
        sta SCREEN+680+15
        lda SCREEN+680+17
        sta SCREEN+680+16
        lda SCREEN+680+18
        sta SCREEN+680+17
        lda SCREEN+680+19
        sta SCREEN+680+18
        lda SCREEN+680+20
        sta SCREEN+680+19
        lda SCREEN+680+21
        sta SCREEN+680+20
        lda SCREEN+680+22
        sta SCREEN+680+21
        lda SCREEN+680+23
        sta SCREEN+680+22
        lda SCREEN+680+24
        sta SCREEN+680+23
        lda SCREEN+680+25
        sta SCREEN+680+24
        lda SCREEN+680+26
        sta SCREEN+680+25
        lda SCREEN+680+27
        sta SCREEN+680+26
        lda SCREEN+680+28
        sta SCREEN+680+27
        lda SCREEN+680+29
        sta SCREEN+680+28
        lda SCREEN+680+30
        sta SCREEN+680+29
        lda SCREEN+680+31
        sta SCREEN+680+30
        lda SCREEN+680+32
        sta SCREEN+680+31
        lda SCREEN+680+33
        sta SCREEN+680+32
        lda SCREEN+680+34
        sta SCREEN+680+33
        lda SCREEN+680+35
        sta SCREEN+680+34
        lda SCREEN+680+36
        sta SCREEN+680+35
        lda SCREEN+680+37
        sta SCREEN+680+36
        lda SCREEN+680+38
        sta SCREEN+680+37
        lda SCREEN+680+39
        sta SCREEN+680+38
        lda SCREEN+720+1        ; row 18
        sta SCREEN+720
        lda SCREEN+720+2
        sta SCREEN+720+1
        lda SCREEN+720+3
        sta SCREEN+720+2
        lda SCREEN+720+4
        sta SCREEN+720+3
        lda SCREEN+720+5
        sta SCREEN+720+4
        lda SCREEN+720+6
        sta SCREEN+720+5
        lda SCREEN+720+7
        sta SCREEN+720+6
        lda SCREEN+720+8
        sta SCREEN+720+7
        lda SCREEN+720+9
        sta SCREEN+720+8
        lda SCREEN+720+10
        sta SCREEN+720+9
        lda SCREEN+720+11
        sta SCREEN+720+10
        lda SCREEN+720+12
        sta SCREEN+720+11
        lda SCREEN+720+13
        sta SCREEN+720+12
        lda SCREEN+720+14
        sta SCREEN+720+13
        lda SCREEN+720+15
        sta SCREEN+720+14
        lda SCREEN+720+16
        sta SCREEN+720+15
        lda SCREEN+720+17
        sta SCREEN+720+16
        lda SCREEN+720+18
        sta SCREEN+720+17
        lda SCREEN+720+19
        sta SCREEN+720+18
        lda SCREEN+720+20
        sta SCREEN+720+19
        lda SCREEN+720+21
        sta SCREEN+720+20
        lda SCREEN+720+22
        sta SCREEN+720+21
        lda SCREEN+720+23
        sta SCREEN+720+22
        lda SCREEN+720+24
        sta SCREEN+720+23
        lda SCREEN+720+25
        sta SCREEN+720+24
        lda SCREEN+720+26
        sta SCREEN+720+25
        lda SCREEN+720+27
        sta SCREEN+720+26
        lda SCREEN+720+28
        sta SCREEN+720+27
        lda SCREEN+720+29
        sta SCREEN+720+28
        lda SCREEN+720+30
        sta SCREEN+720+29
        lda SCREEN+720+31
        sta SCREEN+720+30
        lda SCREEN+720+32
        sta SCREEN+720+31
        lda SCREEN+720+33
        sta SCREEN+720+32
        lda SCREEN+720+34
        sta SCREEN+720+33
        lda SCREEN+720+35
        sta SCREEN+720+34
        lda SCREEN+720+36
        sta SCREEN+720+35
        lda SCREEN+720+37
        sta SCREEN+720+36
        lda SCREEN+720+38
        sta SCREEN+720+37
        lda SCREEN+720+39
        sta SCREEN+720+38
        lda SCREEN+760+1        ; row 19
        sta SCREEN+760
        lda SCREEN+760+2
        sta SCREEN+760+1
        lda SCREEN+760+3
        sta SCREEN+760+2
        lda SCREEN+760+4
        sta SCREEN+760+3
        lda SCREEN+760+5
        sta SCREEN+760+4
        lda SCREEN+760+6
        sta SCREEN+760+5
        lda SCREEN+760+7
        sta SCREEN+760+6
        lda SCREEN+760+8
        sta SCREEN+760+7
        lda SCREEN+760+9
        sta SCREEN+760+8
        lda SCREEN+760+10
        sta SCREEN+760+9
        lda SCREEN+760+11
        sta SCREEN+760+10
        lda SCREEN+760+12
        sta SCREEN+760+11
        lda SCREEN+760+13
        sta SCREEN+760+12
        lda SCREEN+760+14
        sta SCREEN+760+13
        lda SCREEN+760+15
        sta SCREEN+760+14
        lda SCREEN+760+16
        sta SCREEN+760+15
        lda SCREEN+760+17
        sta SCREEN+760+16
        lda SCREEN+760+18
        sta SCREEN+760+17
        lda SCREEN+760+19
        sta SCREEN+760+18
        lda SCREEN+760+20
        sta SCREEN+760+19
        lda SCREEN+760+21
        sta SCREEN+760+20
        lda SCREEN+760+22
        sta SCREEN+760+21
        lda SCREEN+760+23
        sta SCREEN+760+22
        lda SCREEN+760+24
        sta SCREEN+760+23
        lda SCREEN+760+25
        sta SCREEN+760+24
        lda SCREEN+760+26
        sta SCREEN+760+25
        lda SCREEN+760+27
        sta SCREEN+760+26
        lda SCREEN+760+28
        sta SCREEN+760+27
        lda SCREEN+760+29
        sta SCREEN+760+28
        lda SCREEN+760+30
        sta SCREEN+760+29
        lda SCREEN+760+31
        sta SCREEN+760+30
        lda SCREEN+760+32
        sta SCREEN+760+31
        lda SCREEN+760+33
        sta SCREEN+760+32
        lda SCREEN+760+34
        sta SCREEN+760+33
        lda SCREEN+760+35
        sta SCREEN+760+34
        lda SCREEN+760+36
        sta SCREEN+760+35
        lda SCREEN+760+37
        sta SCREEN+760+36
        lda SCREEN+760+38
        sta SCREEN+760+37
        lda SCREEN+760+39
        sta SCREEN+760+38
        lda SCREEN+800+1        ; row 20
        sta SCREEN+800
        lda SCREEN+800+2
        sta SCREEN+800+1
        lda SCREEN+800+3
        sta SCREEN+800+2
        lda SCREEN+800+4
        sta SCREEN+800+3
        lda SCREEN+800+5
        sta SCREEN+800+4
        lda SCREEN+800+6
        sta SCREEN+800+5
        lda SCREEN+800+7
        sta SCREEN+800+6
        lda SCREEN+800+8
        sta SCREEN+800+7
        lda SCREEN+800+9
        sta SCREEN+800+8
        lda SCREEN+800+10
        sta SCREEN+800+9
        lda SCREEN+800+11
        sta SCREEN+800+10
        lda SCREEN+800+12
        sta SCREEN+800+11
        lda SCREEN+800+13
        sta SCREEN+800+12
        lda SCREEN+800+14
        sta SCREEN+800+13
        lda SCREEN+800+15
        sta SCREEN+800+14
        lda SCREEN+800+16
        sta SCREEN+800+15
        lda SCREEN+800+17
        sta SCREEN+800+16
        lda SCREEN+800+18
        sta SCREEN+800+17
        lda SCREEN+800+19
        sta SCREEN+800+18
        lda SCREEN+800+20
        sta SCREEN+800+19
        lda SCREEN+800+21
        sta SCREEN+800+20
        lda SCREEN+800+22
        sta SCREEN+800+21
        lda SCREEN+800+23
        sta SCREEN+800+22
        lda SCREEN+800+24
        sta SCREEN+800+23
        lda SCREEN+800+25
        sta SCREEN+800+24
        lda SCREEN+800+26
        sta SCREEN+800+25
        lda SCREEN+800+27
        sta SCREEN+800+26
        lda SCREEN+800+28
        sta SCREEN+800+27
        lda SCREEN+800+29
        sta SCREEN+800+28
        lda SCREEN+800+30
        sta SCREEN+800+29
        lda SCREEN+800+31
        sta SCREEN+800+30
        lda SCREEN+800+32
        sta SCREEN+800+31
        lda SCREEN+800+33
        sta SCREEN+800+32
        lda SCREEN+800+34
        sta SCREEN+800+33
        lda SCREEN+800+35
        sta SCREEN+800+34
        lda SCREEN+800+36
        sta SCREEN+800+35
        lda SCREEN+800+37
        sta SCREEN+800+36
        lda SCREEN+800+38
        sta SCREEN+800+37
        lda SCREEN+800+39
        sta SCREEN+800+38
        lda SCREEN+840+1        ; row 21
        sta SCREEN+840
        lda SCREEN+840+2
        sta SCREEN+840+1
        lda SCREEN+840+3
        sta SCREEN+840+2
        lda SCREEN+840+4
        sta SCREEN+840+3
        lda SCREEN+840+5
        sta SCREEN+840+4
        lda SCREEN+840+6
        sta SCREEN+840+5
        lda SCREEN+840+7
        sta SCREEN+840+6
        lda SCREEN+840+8
        sta SCREEN+840+7
        lda SCREEN+840+9
        sta SCREEN+840+8
        lda SCREEN+840+10
        sta SCREEN+840+9
        lda SCREEN+840+11
        sta SCREEN+840+10
        lda SCREEN+840+12
        sta SCREEN+840+11
        lda SCREEN+840+13
        sta SCREEN+840+12
        lda SCREEN+840+14
        sta SCREEN+840+13
        lda SCREEN+840+15
        sta SCREEN+840+14
        lda SCREEN+840+16
        sta SCREEN+840+15
        lda SCREEN+840+17
        sta SCREEN+840+16
        lda SCREEN+840+18
        sta SCREEN+840+17
        lda SCREEN+840+19
        sta SCREEN+840+18
        lda SCREEN+840+20
        sta SCREEN+840+19
        lda SCREEN+840+21
        sta SCREEN+840+20
        lda SCREEN+840+22
        sta SCREEN+840+21
        lda SCREEN+840+23
        sta SCREEN+840+22
        lda SCREEN+840+24
        sta SCREEN+840+23
        lda SCREEN+840+25
        sta SCREEN+840+24
        lda SCREEN+840+26
        sta SCREEN+840+25
        lda SCREEN+840+27
        sta SCREEN+840+26
        lda SCREEN+840+28
        sta SCREEN+840+27
        lda SCREEN+840+29
        sta SCREEN+840+28
        lda SCREEN+840+30
        sta SCREEN+840+29
        lda SCREEN+840+31
        sta SCREEN+840+30
        lda SCREEN+840+32
        sta SCREEN+840+31
        lda SCREEN+840+33
        sta SCREEN+840+32
        lda SCREEN+840+34
        sta SCREEN+840+33
        lda SCREEN+840+35
        sta SCREEN+840+34
        lda SCREEN+840+36
        sta SCREEN+840+35
        lda SCREEN+840+37
        sta SCREEN+840+36
        lda SCREEN+840+38
        sta SCREEN+840+37
        lda SCREEN+840+39
        sta SCREEN+840+38
        lda SCREEN+880+1        ; row 22
        sta SCREEN+880
        lda SCREEN+880+2
        sta SCREEN+880+1
        lda SCREEN+880+3
        sta SCREEN+880+2
        lda SCREEN+880+4
        sta SCREEN+880+3
        lda SCREEN+880+5
        sta SCREEN+880+4
        lda SCREEN+880+6
        sta SCREEN+880+5
        lda SCREEN+880+7
        sta SCREEN+880+6
        lda SCREEN+880+8
        sta SCREEN+880+7
        lda SCREEN+880+9
        sta SCREEN+880+8
        lda SCREEN+880+10
        sta SCREEN+880+9
        lda SCREEN+880+11
        sta SCREEN+880+10
        lda SCREEN+880+12
        sta SCREEN+880+11
        lda SCREEN+880+13
        sta SCREEN+880+12
        lda SCREEN+880+14
        sta SCREEN+880+13
        lda SCREEN+880+15
        sta SCREEN+880+14
        lda SCREEN+880+16
        sta SCREEN+880+15
        lda SCREEN+880+17
        sta SCREEN+880+16
        lda SCREEN+880+18
        sta SCREEN+880+17
        lda SCREEN+880+19
        sta SCREEN+880+18
        lda SCREEN+880+20
        sta SCREEN+880+19
        lda SCREEN+880+21
        sta SCREEN+880+20
        lda SCREEN+880+22
        sta SCREEN+880+21
        lda SCREEN+880+23
        sta SCREEN+880+22
        lda SCREEN+880+24
        sta SCREEN+880+23
        lda SCREEN+880+25
        sta SCREEN+880+24
        lda SCREEN+880+26
        sta SCREEN+880+25
        lda SCREEN+880+27
        sta SCREEN+880+26
        lda SCREEN+880+28
        sta SCREEN+880+27
        lda SCREEN+880+29
        sta SCREEN+880+28
        lda SCREEN+880+30
        sta SCREEN+880+29
        lda SCREEN+880+31
        sta SCREEN+880+30
        lda SCREEN+880+32
        sta SCREEN+880+31
        lda SCREEN+880+33
        sta SCREEN+880+32
        lda SCREEN+880+34
        sta SCREEN+880+33
        lda SCREEN+880+35
        sta SCREEN+880+34
        lda SCREEN+880+36
        sta SCREEN+880+35
        lda SCREEN+880+37
        sta SCREEN+880+36
        lda SCREEN+880+38
        sta SCREEN+880+37
        lda SCREEN+880+39
        sta SCREEN+880+38
        lda SCREEN+920+1        ; row 23
        sta SCREEN+920
        lda SCREEN+920+2
        sta SCREEN+920+1
        lda SCREEN+920+3
        sta SCREEN+920+2
        lda SCREEN+920+4
        sta SCREEN+920+3
        lda SCREEN+920+5
        sta SCREEN+920+4
        lda SCREEN+920+6
        sta SCREEN+920+5
        lda SCREEN+920+7
        sta SCREEN+920+6
        lda SCREEN+920+8
        sta SCREEN+920+7
        lda SCREEN+920+9
        sta SCREEN+920+8
        lda SCREEN+920+10
        sta SCREEN+920+9
        lda SCREEN+920+11
        sta SCREEN+920+10
        lda SCREEN+920+12
        sta SCREEN+920+11
        lda SCREEN+920+13
        sta SCREEN+920+12
        lda SCREEN+920+14
        sta SCREEN+920+13
        lda SCREEN+920+15
        sta SCREEN+920+14
        lda SCREEN+920+16
        sta SCREEN+920+15
        lda SCREEN+920+17
        sta SCREEN+920+16
        lda SCREEN+920+18
        sta SCREEN+920+17
        lda SCREEN+920+19
        sta SCREEN+920+18
        lda SCREEN+920+20
        sta SCREEN+920+19
        lda SCREEN+920+21
        sta SCREEN+920+20
        lda SCREEN+920+22
        sta SCREEN+920+21
        lda SCREEN+920+23
        sta SCREEN+920+22
        lda SCREEN+920+24
        sta SCREEN+920+23
        lda SCREEN+920+25
        sta SCREEN+920+24
        lda SCREEN+920+26
        sta SCREEN+920+25
        lda SCREEN+920+27
        sta SCREEN+920+26
        lda SCREEN+920+28
        sta SCREEN+920+27
        lda SCREEN+920+29
        sta SCREEN+920+28
        lda SCREEN+920+30
        sta SCREEN+920+29
        lda SCREEN+920+31
        sta SCREEN+920+30
        lda SCREEN+920+32
        sta SCREEN+920+31
        lda SCREEN+920+33
        sta SCREEN+920+32
        lda SCREEN+920+34
        sta SCREEN+920+33
        lda SCREEN+920+35
        sta SCREEN+920+34
        lda SCREEN+920+36
        sta SCREEN+920+35
        lda SCREEN+920+37
        sta SCREEN+920+36
        lda SCREEN+920+38
        sta SCREEN+920+37
        lda SCREEN+920+39
        sta SCREEN+920+38
        lda SCREEN+960+1        ; row 24
        sta SCREEN+960
        lda SCREEN+960+2
        sta SCREEN+960+1
        lda SCREEN+960+3
        sta SCREEN+960+2
        lda SCREEN+960+4
        sta SCREEN+960+3
        lda SCREEN+960+5
        sta SCREEN+960+4
        lda SCREEN+960+6
        sta SCREEN+960+5
        lda SCREEN+960+7
        sta SCREEN+960+6
        lda SCREEN+960+8
        sta SCREEN+960+7
        lda SCREEN+960+9
        sta SCREEN+960+8
        lda SCREEN+960+10
        sta SCREEN+960+9
        lda SCREEN+960+11
        sta SCREEN+960+10
        lda SCREEN+960+12
        sta SCREEN+960+11
        lda SCREEN+960+13
        sta SCREEN+960+12
        lda SCREEN+960+14
        sta SCREEN+960+13
        lda SCREEN+960+15
        sta SCREEN+960+14
        lda SCREEN+960+16
        sta SCREEN+960+15
        lda SCREEN+960+17
        sta SCREEN+960+16
        lda SCREEN+960+18
        sta SCREEN+960+17
        lda SCREEN+960+19
        sta SCREEN+960+18
        lda SCREEN+960+20
        sta SCREEN+960+19
        lda SCREEN+960+21
        sta SCREEN+960+20
        lda SCREEN+960+22
        sta SCREEN+960+21
        lda SCREEN+960+23
        sta SCREEN+960+22
        lda SCREEN+960+24
        sta SCREEN+960+23
        lda SCREEN+960+25
        sta SCREEN+960+24
        lda SCREEN+960+26
        sta SCREEN+960+25
        lda SCREEN+960+27
        sta SCREEN+960+26
        lda SCREEN+960+28
        sta SCREEN+960+27
        lda SCREEN+960+29
        sta SCREEN+960+28
        lda SCREEN+960+30
        sta SCREEN+960+29
        lda SCREEN+960+31
        sta SCREEN+960+30
        lda SCREEN+960+32
        sta SCREEN+960+31
        lda SCREEN+960+33
        sta SCREEN+960+32
        lda SCREEN+960+34
        sta SCREEN+960+33
        lda SCREEN+960+35
        sta SCREEN+960+34
        lda SCREEN+960+36
        sta SCREEN+960+35
        lda SCREEN+960+37
        sta SCREEN+960+36
        lda SCREEN+960+38
        sta SCREEN+960+37
        lda SCREEN+960+39
        sta SCREEN+960+38
copied  lda mapidx              ; the map's next column...
        ldx #39                 ; ...into the screen's column 39
        jsr column
        inc mapidx
        lda mapidx
        and #63                 ; round the map
        sta mapidx
        jmp out
fine    lda scroll              ; no copy: XSCROLL only
        ora #$c0
        sta CTRL2
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- one column of the map into column X of the screen
column  tay                     ; the map's column...
        lda maplo,y             ; ...where its 25 codes are
        sta $fb
        lda maphi,y
        sta $fc
        ldy #0
        lda ($fb),y             ; row 0, from the top
        sta SCREEN,x
        iny
        lda ($fb),y
        sta SCREEN+40,x
        iny
        lda ($fb),y
        sta SCREEN+80,x
        iny
        lda ($fb),y
        sta SCREEN+120,x
        iny
        lda ($fb),y
        sta SCREEN+160,x
        iny
        lda ($fb),y
        sta SCREEN+200,x
        iny
        lda ($fb),y
        sta SCREEN+240,x
        iny
        lda ($fb),y
        sta SCREEN+280,x
        iny
        lda ($fb),y
        sta SCREEN+320,x
        iny
        lda ($fb),y
        sta SCREEN+360,x
        iny
        lda ($fb),y
        sta SCREEN+400,x
        iny
        lda ($fb),y
        sta SCREEN+440,x
        iny
        lda ($fb),y
        sta SCREEN+480,x
        iny
        lda ($fb),y
        sta SCREEN+520,x
        iny
        lda ($fb),y
        sta SCREEN+560,x
        iny
        lda ($fb),y
        sta SCREEN+600,x
        iny
        lda ($fb),y
        sta SCREEN+640,x
        iny
        lda ($fb),y
        sta SCREEN+680,x
        iny
        lda ($fb),y
        sta SCREEN+720,x
        iny
        lda ($fb),y
        sta SCREEN+760,x
        iny
        lda ($fb),y
        sta SCREEN+800,x
        iny
        lda ($fb),y
        sta SCREEN+840,x
        iny
        lda ($fb),y
        sta SCREEN+880,x
        iny
        lda ($fb),y
        sta SCREEN+920,x
        iny
        lda ($fb),y
        sta SCREEN+960,x
        rts

; ---- one column of the map into column X of the screen, with its colours
colinit tay                     ; the map's column...
        lda maplo,y             ; ...where its 25 codes are
        sta $fb
        lda maphi,y
        sta $fc
        lda maplo,y             ; ...and its colours
        clc
        adc #<1600
        sta $fd
        lda maphi,y
        adc #>1600
        sta $fe
        ldy #0
        lda ($fb),y             ; row 0, from the top
        sta SCREEN,x
        lda ($fd),y
        sta COLRAM,x
        iny
        lda ($fb),y
        sta SCREEN+40,x
        lda ($fd),y
        sta COLRAM+40,x
        iny
        lda ($fb),y
        sta SCREEN+80,x
        lda ($fd),y
        sta COLRAM+80,x
        iny
        lda ($fb),y
        sta SCREEN+120,x
        lda ($fd),y
        sta COLRAM+120,x
        iny
        lda ($fb),y
        sta SCREEN+160,x
        lda ($fd),y
        sta COLRAM+160,x
        iny
        lda ($fb),y
        sta SCREEN+200,x
        lda ($fd),y
        sta COLRAM+200,x
        iny
        lda ($fb),y
        sta SCREEN+240,x
        lda ($fd),y
        sta COLRAM+240,x
        iny
        lda ($fb),y
        sta SCREEN+280,x
        lda ($fd),y
        sta COLRAM+280,x
        iny
        lda ($fb),y
        sta SCREEN+320,x
        lda ($fd),y
        sta COLRAM+320,x
        iny
        lda ($fb),y
        sta SCREEN+360,x
        lda ($fd),y
        sta COLRAM+360,x
        iny
        lda ($fb),y
        sta SCREEN+400,x
        lda ($fd),y
        sta COLRAM+400,x
        iny
        lda ($fb),y
        sta SCREEN+440,x
        lda ($fd),y
        sta COLRAM+440,x
        iny
        lda ($fb),y
        sta SCREEN+480,x
        lda ($fd),y
        sta COLRAM+480,x
        iny
        lda ($fb),y
        sta SCREEN+520,x
        lda ($fd),y
        sta COLRAM+520,x
        iny
        lda ($fb),y
        sta SCREEN+560,x
        lda ($fd),y
        sta COLRAM+560,x
        iny
        lda ($fb),y
        sta SCREEN+600,x
        lda ($fd),y
        sta COLRAM+600,x
        iny
        lda ($fb),y
        sta SCREEN+640,x
        lda ($fd),y
        sta COLRAM+640,x
        iny
        lda ($fb),y
        sta SCREEN+680,x
        lda ($fd),y
        sta COLRAM+680,x
        iny
        lda ($fb),y
        sta SCREEN+720,x
        lda ($fd),y
        sta COLRAM+720,x
        iny
        lda ($fb),y
        sta SCREEN+760,x
        lda ($fd),y
        sta COLRAM+760,x
        iny
        lda ($fb),y
        sta SCREEN+800,x
        lda ($fd),y
        sta COLRAM+800,x
        iny
        lda ($fb),y
        sta SCREEN+840,x
        lda ($fd),y
        sta COLRAM+840,x
        iny
        lda ($fb),y
        sta SCREEN+880,x
        lda ($fd),y
        sta COLRAM+880,x
        iny
        lda ($fb),y
        sta SCREEN+920,x
        lda ($fd),y
        sta COLRAM+920,x
        iny
        lda ($fb),y
        sta SCREEN+960,x
        lda ($fd),y
        sta COLRAM+960,x
        rts

; ---- the map: 64 columns of 25 codes, from the top; at $4000, past
; the ghost byte at $3FFF that the program sets to 0
!if * > $3fff { !error "the code reaches the ghost byte" }
        * = $4000
maplo   !byte <(map), <(map+25), <(map+50), <(map+75), <(map+100)
        !byte <(map+125), <(map+150), <(map+175), <(map+200), <(map+225)
        !byte <(map+250), <(map+275), <(map+300), <(map+325), <(map+350)
        !byte <(map+375), <(map+400), <(map+425), <(map+450), <(map+475)
        !byte <(map+500), <(map+525), <(map+550), <(map+575), <(map+600)
        !byte <(map+625), <(map+650), <(map+675), <(map+700), <(map+725)
        !byte <(map+750), <(map+775), <(map+800), <(map+825), <(map+850)
        !byte <(map+875), <(map+900), <(map+925), <(map+950), <(map+975)
        !byte <(map+1000), <(map+1025), <(map+1050), <(map+1075), <(map+1100)
        !byte <(map+1125), <(map+1150), <(map+1175), <(map+1200), <(map+1225)
        !byte <(map+1250), <(map+1275), <(map+1300), <(map+1325), <(map+1350)
        !byte <(map+1375), <(map+1400), <(map+1425), <(map+1450), <(map+1475)
        !byte <(map+1500), <(map+1525), <(map+1550), <(map+1575)
maphi   !byte >(map), >(map+25), >(map+50), >(map+75), >(map+100)
        !byte >(map+125), >(map+150), >(map+175), >(map+200), >(map+225)
        !byte >(map+250), >(map+275), >(map+300), >(map+325), >(map+350)
        !byte >(map+375), >(map+400), >(map+425), >(map+450), >(map+475)
        !byte >(map+500), >(map+525), >(map+550), >(map+575), >(map+600)
        !byte >(map+625), >(map+650), >(map+675), >(map+700), >(map+725)
        !byte >(map+750), >(map+775), >(map+800), >(map+825), >(map+850)
        !byte >(map+875), >(map+900), >(map+925), >(map+950), >(map+975)
        !byte >(map+1000), >(map+1025), >(map+1050), >(map+1075), >(map+1100)
        !byte >(map+1125), >(map+1150), >(map+1175), >(map+1200), >(map+1225)
        !byte >(map+1250), >(map+1275), >(map+1300), >(map+1325), >(map+1350)
        !byte >(map+1375), >(map+1400), >(map+1425), >(map+1450), >(map+1475)
        !byte >(map+1500), >(map+1525), >(map+1550), >(map+1575)
map     !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $a0, $66, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $62, $a0, $20, $20, $20, $20, $a0, $66, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $a0, $66, $a0, $66
        !byte $20, $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $62
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $62
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $62
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $62, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $62, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $62, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $62
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $62
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $62
        !byte $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66, $a0, $66
; ---- the colours, column after column, right after the codes
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $0b
        !byte $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $0b
        !byte $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $0b
        !byte $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $00, $00, $00, $00, $0b, $0b, $0b
        !byte $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $0b, $0b, $0b
        !byte $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $0b, $0b, $0b, $0b
        !byte $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $00, $00, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $0b, $0b, $0b, $0b, $0b, $0b
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $0c, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $0c, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $0c
        !byte $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c, $0c
