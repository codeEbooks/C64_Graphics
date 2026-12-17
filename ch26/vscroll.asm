; vscroll.asm -- chapter 26: lines of text moving up, one pixel a frame:
; YSCROLL, 24 rows, and a copy of 960 bytes every eighth frame; a grey bar in
; the border from line 100, which the bad lines move
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
frames  = $02                   ; one more each frame
scroll  = $03                   ; XSCROLL or YSCROLL, 0-7
BAR     = 11                    ; dark grey
lineidx = $04                   ; the next row of text to come in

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
        ldx #0                  ; rows 0-24: lines 0-24
-       txa
        jsr newrow              ; line x into row 24...
        cpx #24
        beq +
        jsr up                  ; ...and up a row, but the last
        inx
        jmp -
+       lda #25                 ; the next line: 25
        sta lineidx
        lda #7                  ; YSCROLL 7
        sta scroll
        lda #$17                ; screen on, 24 rows, YSCROLL 7
        sta CTRL1
        lda #$c8                ; 40 columns
        sta CTRL2
        lda #<irqbar            ; the processor jumps through $FFFE
        sta $fffe
        lda #>irqbar
        sta $ffff
        lda #100                ; the interrupt's line
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        lda #BAR                ; A and X wait for the bar's two handlers
        ldx #BORDER_COLOUR
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing
nmi     rti

; ---- line 100: the bar's first store, before anything else
irqbar  sta BORDER              ; A is BAR: the main program keeps it
        pha
        lda #<irqend            ; next: line 108
        sta $fffe
        lda #>irqend
        sta $ffff
        lda #108
        sta RASTER
        lda #1                  ; the interrupt answered
        sta IRR
        pla
        rti

; ---- line 108: the bar ends
irqend  stx BORDER              ; X is the border's colour
        pha
        lda #<irq               ; next: line 251
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; the interrupt answered
        sta IRR
        pla
        rti

; ---- line 251, below the window: YSCROLL, and every eighth frame the copy
irq     pha
        txa
        pha
        tya
        pha
        lda #<irqbar            ; next: line 100
        sta $fffe
        lda #>irqbar
        sta $ffff
        lda #100
        sta RASTER
        lda #1                  ; the interrupt answered
        sta IRR
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$07FF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        dec scroll              ; one line further up
        bmi +                   ; past 0: the coarse step
        jmp fine
+       lda #7                  ; YSCROLL 7...
        sta scroll
        ora #$10                ; ...screen on, 24 rows
        sta CTRL1               ; ...for the next frame
copy    jsr up                  ; the screen a row up
        lda lineidx             ; the next line into row 24
        jsr newrow
copied  inc lineidx
        lda lineidx
        and #63
        sta lineidx
        jmp out
fine    lda scroll              ; no copy: YSCROLL only
        ora #$10
        sta CTRL1
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- rows 1-24 to rows 0-23, written out
up      lda SCREEN+40           ; row 1 to row 0
        sta SCREEN
        lda SCREEN+40+1
        sta SCREEN+1
        lda SCREEN+40+2
        sta SCREEN+2
        lda SCREEN+40+3
        sta SCREEN+3
        lda SCREEN+40+4
        sta SCREEN+4
        lda SCREEN+40+5
        sta SCREEN+5
        lda SCREEN+40+6
        sta SCREEN+6
        lda SCREEN+40+7
        sta SCREEN+7
        lda SCREEN+40+8
        sta SCREEN+8
        lda SCREEN+40+9
        sta SCREEN+9
        lda SCREEN+40+10
        sta SCREEN+10
        lda SCREEN+40+11
        sta SCREEN+11
        lda SCREEN+40+12
        sta SCREEN+12
        lda SCREEN+40+13
        sta SCREEN+13
        lda SCREEN+40+14
        sta SCREEN+14
        lda SCREEN+40+15
        sta SCREEN+15
        lda SCREEN+40+16
        sta SCREEN+16
        lda SCREEN+40+17
        sta SCREEN+17
        lda SCREEN+40+18
        sta SCREEN+18
        lda SCREEN+40+19
        sta SCREEN+19
        lda SCREEN+40+20
        sta SCREEN+20
        lda SCREEN+40+21
        sta SCREEN+21
        lda SCREEN+40+22
        sta SCREEN+22
        lda SCREEN+40+23
        sta SCREEN+23
        lda SCREEN+40+24
        sta SCREEN+24
        lda SCREEN+40+25
        sta SCREEN+25
        lda SCREEN+40+26
        sta SCREEN+26
        lda SCREEN+40+27
        sta SCREEN+27
        lda SCREEN+40+28
        sta SCREEN+28
        lda SCREEN+40+29
        sta SCREEN+29
        lda SCREEN+40+30
        sta SCREEN+30
        lda SCREEN+40+31
        sta SCREEN+31
        lda SCREEN+40+32
        sta SCREEN+32
        lda SCREEN+40+33
        sta SCREEN+33
        lda SCREEN+40+34
        sta SCREEN+34
        lda SCREEN+40+35
        sta SCREEN+35
        lda SCREEN+40+36
        sta SCREEN+36
        lda SCREEN+40+37
        sta SCREEN+37
        lda SCREEN+40+38
        sta SCREEN+38
        lda SCREEN+40+39
        sta SCREEN+39
        lda SCREEN+80           ; row 2 to row 1
        sta SCREEN+40
        lda SCREEN+80+1
        sta SCREEN+40+1
        lda SCREEN+80+2
        sta SCREEN+40+2
        lda SCREEN+80+3
        sta SCREEN+40+3
        lda SCREEN+80+4
        sta SCREEN+40+4
        lda SCREEN+80+5
        sta SCREEN+40+5
        lda SCREEN+80+6
        sta SCREEN+40+6
        lda SCREEN+80+7
        sta SCREEN+40+7
        lda SCREEN+80+8
        sta SCREEN+40+8
        lda SCREEN+80+9
        sta SCREEN+40+9
        lda SCREEN+80+10
        sta SCREEN+40+10
        lda SCREEN+80+11
        sta SCREEN+40+11
        lda SCREEN+80+12
        sta SCREEN+40+12
        lda SCREEN+80+13
        sta SCREEN+40+13
        lda SCREEN+80+14
        sta SCREEN+40+14
        lda SCREEN+80+15
        sta SCREEN+40+15
        lda SCREEN+80+16
        sta SCREEN+40+16
        lda SCREEN+80+17
        sta SCREEN+40+17
        lda SCREEN+80+18
        sta SCREEN+40+18
        lda SCREEN+80+19
        sta SCREEN+40+19
        lda SCREEN+80+20
        sta SCREEN+40+20
        lda SCREEN+80+21
        sta SCREEN+40+21
        lda SCREEN+80+22
        sta SCREEN+40+22
        lda SCREEN+80+23
        sta SCREEN+40+23
        lda SCREEN+80+24
        sta SCREEN+40+24
        lda SCREEN+80+25
        sta SCREEN+40+25
        lda SCREEN+80+26
        sta SCREEN+40+26
        lda SCREEN+80+27
        sta SCREEN+40+27
        lda SCREEN+80+28
        sta SCREEN+40+28
        lda SCREEN+80+29
        sta SCREEN+40+29
        lda SCREEN+80+30
        sta SCREEN+40+30
        lda SCREEN+80+31
        sta SCREEN+40+31
        lda SCREEN+80+32
        sta SCREEN+40+32
        lda SCREEN+80+33
        sta SCREEN+40+33
        lda SCREEN+80+34
        sta SCREEN+40+34
        lda SCREEN+80+35
        sta SCREEN+40+35
        lda SCREEN+80+36
        sta SCREEN+40+36
        lda SCREEN+80+37
        sta SCREEN+40+37
        lda SCREEN+80+38
        sta SCREEN+40+38
        lda SCREEN+80+39
        sta SCREEN+40+39
        lda SCREEN+120          ; row 3 to row 2
        sta SCREEN+80
        lda SCREEN+120+1
        sta SCREEN+80+1
        lda SCREEN+120+2
        sta SCREEN+80+2
        lda SCREEN+120+3
        sta SCREEN+80+3
        lda SCREEN+120+4
        sta SCREEN+80+4
        lda SCREEN+120+5
        sta SCREEN+80+5
        lda SCREEN+120+6
        sta SCREEN+80+6
        lda SCREEN+120+7
        sta SCREEN+80+7
        lda SCREEN+120+8
        sta SCREEN+80+8
        lda SCREEN+120+9
        sta SCREEN+80+9
        lda SCREEN+120+10
        sta SCREEN+80+10
        lda SCREEN+120+11
        sta SCREEN+80+11
        lda SCREEN+120+12
        sta SCREEN+80+12
        lda SCREEN+120+13
        sta SCREEN+80+13
        lda SCREEN+120+14
        sta SCREEN+80+14
        lda SCREEN+120+15
        sta SCREEN+80+15
        lda SCREEN+120+16
        sta SCREEN+80+16
        lda SCREEN+120+17
        sta SCREEN+80+17
        lda SCREEN+120+18
        sta SCREEN+80+18
        lda SCREEN+120+19
        sta SCREEN+80+19
        lda SCREEN+120+20
        sta SCREEN+80+20
        lda SCREEN+120+21
        sta SCREEN+80+21
        lda SCREEN+120+22
        sta SCREEN+80+22
        lda SCREEN+120+23
        sta SCREEN+80+23
        lda SCREEN+120+24
        sta SCREEN+80+24
        lda SCREEN+120+25
        sta SCREEN+80+25
        lda SCREEN+120+26
        sta SCREEN+80+26
        lda SCREEN+120+27
        sta SCREEN+80+27
        lda SCREEN+120+28
        sta SCREEN+80+28
        lda SCREEN+120+29
        sta SCREEN+80+29
        lda SCREEN+120+30
        sta SCREEN+80+30
        lda SCREEN+120+31
        sta SCREEN+80+31
        lda SCREEN+120+32
        sta SCREEN+80+32
        lda SCREEN+120+33
        sta SCREEN+80+33
        lda SCREEN+120+34
        sta SCREEN+80+34
        lda SCREEN+120+35
        sta SCREEN+80+35
        lda SCREEN+120+36
        sta SCREEN+80+36
        lda SCREEN+120+37
        sta SCREEN+80+37
        lda SCREEN+120+38
        sta SCREEN+80+38
        lda SCREEN+120+39
        sta SCREEN+80+39
        lda SCREEN+160          ; row 4 to row 3
        sta SCREEN+120
        lda SCREEN+160+1
        sta SCREEN+120+1
        lda SCREEN+160+2
        sta SCREEN+120+2
        lda SCREEN+160+3
        sta SCREEN+120+3
        lda SCREEN+160+4
        sta SCREEN+120+4
        lda SCREEN+160+5
        sta SCREEN+120+5
        lda SCREEN+160+6
        sta SCREEN+120+6
        lda SCREEN+160+7
        sta SCREEN+120+7
        lda SCREEN+160+8
        sta SCREEN+120+8
        lda SCREEN+160+9
        sta SCREEN+120+9
        lda SCREEN+160+10
        sta SCREEN+120+10
        lda SCREEN+160+11
        sta SCREEN+120+11
        lda SCREEN+160+12
        sta SCREEN+120+12
        lda SCREEN+160+13
        sta SCREEN+120+13
        lda SCREEN+160+14
        sta SCREEN+120+14
        lda SCREEN+160+15
        sta SCREEN+120+15
        lda SCREEN+160+16
        sta SCREEN+120+16
        lda SCREEN+160+17
        sta SCREEN+120+17
        lda SCREEN+160+18
        sta SCREEN+120+18
        lda SCREEN+160+19
        sta SCREEN+120+19
        lda SCREEN+160+20
        sta SCREEN+120+20
        lda SCREEN+160+21
        sta SCREEN+120+21
        lda SCREEN+160+22
        sta SCREEN+120+22
        lda SCREEN+160+23
        sta SCREEN+120+23
        lda SCREEN+160+24
        sta SCREEN+120+24
        lda SCREEN+160+25
        sta SCREEN+120+25
        lda SCREEN+160+26
        sta SCREEN+120+26
        lda SCREEN+160+27
        sta SCREEN+120+27
        lda SCREEN+160+28
        sta SCREEN+120+28
        lda SCREEN+160+29
        sta SCREEN+120+29
        lda SCREEN+160+30
        sta SCREEN+120+30
        lda SCREEN+160+31
        sta SCREEN+120+31
        lda SCREEN+160+32
        sta SCREEN+120+32
        lda SCREEN+160+33
        sta SCREEN+120+33
        lda SCREEN+160+34
        sta SCREEN+120+34
        lda SCREEN+160+35
        sta SCREEN+120+35
        lda SCREEN+160+36
        sta SCREEN+120+36
        lda SCREEN+160+37
        sta SCREEN+120+37
        lda SCREEN+160+38
        sta SCREEN+120+38
        lda SCREEN+160+39
        sta SCREEN+120+39
        lda SCREEN+200          ; row 5 to row 4
        sta SCREEN+160
        lda SCREEN+200+1
        sta SCREEN+160+1
        lda SCREEN+200+2
        sta SCREEN+160+2
        lda SCREEN+200+3
        sta SCREEN+160+3
        lda SCREEN+200+4
        sta SCREEN+160+4
        lda SCREEN+200+5
        sta SCREEN+160+5
        lda SCREEN+200+6
        sta SCREEN+160+6
        lda SCREEN+200+7
        sta SCREEN+160+7
        lda SCREEN+200+8
        sta SCREEN+160+8
        lda SCREEN+200+9
        sta SCREEN+160+9
        lda SCREEN+200+10
        sta SCREEN+160+10
        lda SCREEN+200+11
        sta SCREEN+160+11
        lda SCREEN+200+12
        sta SCREEN+160+12
        lda SCREEN+200+13
        sta SCREEN+160+13
        lda SCREEN+200+14
        sta SCREEN+160+14
        lda SCREEN+200+15
        sta SCREEN+160+15
        lda SCREEN+200+16
        sta SCREEN+160+16
        lda SCREEN+200+17
        sta SCREEN+160+17
        lda SCREEN+200+18
        sta SCREEN+160+18
        lda SCREEN+200+19
        sta SCREEN+160+19
        lda SCREEN+200+20
        sta SCREEN+160+20
        lda SCREEN+200+21
        sta SCREEN+160+21
        lda SCREEN+200+22
        sta SCREEN+160+22
        lda SCREEN+200+23
        sta SCREEN+160+23
        lda SCREEN+200+24
        sta SCREEN+160+24
        lda SCREEN+200+25
        sta SCREEN+160+25
        lda SCREEN+200+26
        sta SCREEN+160+26
        lda SCREEN+200+27
        sta SCREEN+160+27
        lda SCREEN+200+28
        sta SCREEN+160+28
        lda SCREEN+200+29
        sta SCREEN+160+29
        lda SCREEN+200+30
        sta SCREEN+160+30
        lda SCREEN+200+31
        sta SCREEN+160+31
        lda SCREEN+200+32
        sta SCREEN+160+32
        lda SCREEN+200+33
        sta SCREEN+160+33
        lda SCREEN+200+34
        sta SCREEN+160+34
        lda SCREEN+200+35
        sta SCREEN+160+35
        lda SCREEN+200+36
        sta SCREEN+160+36
        lda SCREEN+200+37
        sta SCREEN+160+37
        lda SCREEN+200+38
        sta SCREEN+160+38
        lda SCREEN+200+39
        sta SCREEN+160+39
        lda SCREEN+240          ; row 6 to row 5
        sta SCREEN+200
        lda SCREEN+240+1
        sta SCREEN+200+1
        lda SCREEN+240+2
        sta SCREEN+200+2
        lda SCREEN+240+3
        sta SCREEN+200+3
        lda SCREEN+240+4
        sta SCREEN+200+4
        lda SCREEN+240+5
        sta SCREEN+200+5
        lda SCREEN+240+6
        sta SCREEN+200+6
        lda SCREEN+240+7
        sta SCREEN+200+7
        lda SCREEN+240+8
        sta SCREEN+200+8
        lda SCREEN+240+9
        sta SCREEN+200+9
        lda SCREEN+240+10
        sta SCREEN+200+10
        lda SCREEN+240+11
        sta SCREEN+200+11
        lda SCREEN+240+12
        sta SCREEN+200+12
        lda SCREEN+240+13
        sta SCREEN+200+13
        lda SCREEN+240+14
        sta SCREEN+200+14
        lda SCREEN+240+15
        sta SCREEN+200+15
        lda SCREEN+240+16
        sta SCREEN+200+16
        lda SCREEN+240+17
        sta SCREEN+200+17
        lda SCREEN+240+18
        sta SCREEN+200+18
        lda SCREEN+240+19
        sta SCREEN+200+19
        lda SCREEN+240+20
        sta SCREEN+200+20
        lda SCREEN+240+21
        sta SCREEN+200+21
        lda SCREEN+240+22
        sta SCREEN+200+22
        lda SCREEN+240+23
        sta SCREEN+200+23
        lda SCREEN+240+24
        sta SCREEN+200+24
        lda SCREEN+240+25
        sta SCREEN+200+25
        lda SCREEN+240+26
        sta SCREEN+200+26
        lda SCREEN+240+27
        sta SCREEN+200+27
        lda SCREEN+240+28
        sta SCREEN+200+28
        lda SCREEN+240+29
        sta SCREEN+200+29
        lda SCREEN+240+30
        sta SCREEN+200+30
        lda SCREEN+240+31
        sta SCREEN+200+31
        lda SCREEN+240+32
        sta SCREEN+200+32
        lda SCREEN+240+33
        sta SCREEN+200+33
        lda SCREEN+240+34
        sta SCREEN+200+34
        lda SCREEN+240+35
        sta SCREEN+200+35
        lda SCREEN+240+36
        sta SCREEN+200+36
        lda SCREEN+240+37
        sta SCREEN+200+37
        lda SCREEN+240+38
        sta SCREEN+200+38
        lda SCREEN+240+39
        sta SCREEN+200+39
        lda SCREEN+280          ; row 7 to row 6
        sta SCREEN+240
        lda SCREEN+280+1
        sta SCREEN+240+1
        lda SCREEN+280+2
        sta SCREEN+240+2
        lda SCREEN+280+3
        sta SCREEN+240+3
        lda SCREEN+280+4
        sta SCREEN+240+4
        lda SCREEN+280+5
        sta SCREEN+240+5
        lda SCREEN+280+6
        sta SCREEN+240+6
        lda SCREEN+280+7
        sta SCREEN+240+7
        lda SCREEN+280+8
        sta SCREEN+240+8
        lda SCREEN+280+9
        sta SCREEN+240+9
        lda SCREEN+280+10
        sta SCREEN+240+10
        lda SCREEN+280+11
        sta SCREEN+240+11
        lda SCREEN+280+12
        sta SCREEN+240+12
        lda SCREEN+280+13
        sta SCREEN+240+13
        lda SCREEN+280+14
        sta SCREEN+240+14
        lda SCREEN+280+15
        sta SCREEN+240+15
        lda SCREEN+280+16
        sta SCREEN+240+16
        lda SCREEN+280+17
        sta SCREEN+240+17
        lda SCREEN+280+18
        sta SCREEN+240+18
        lda SCREEN+280+19
        sta SCREEN+240+19
        lda SCREEN+280+20
        sta SCREEN+240+20
        lda SCREEN+280+21
        sta SCREEN+240+21
        lda SCREEN+280+22
        sta SCREEN+240+22
        lda SCREEN+280+23
        sta SCREEN+240+23
        lda SCREEN+280+24
        sta SCREEN+240+24
        lda SCREEN+280+25
        sta SCREEN+240+25
        lda SCREEN+280+26
        sta SCREEN+240+26
        lda SCREEN+280+27
        sta SCREEN+240+27
        lda SCREEN+280+28
        sta SCREEN+240+28
        lda SCREEN+280+29
        sta SCREEN+240+29
        lda SCREEN+280+30
        sta SCREEN+240+30
        lda SCREEN+280+31
        sta SCREEN+240+31
        lda SCREEN+280+32
        sta SCREEN+240+32
        lda SCREEN+280+33
        sta SCREEN+240+33
        lda SCREEN+280+34
        sta SCREEN+240+34
        lda SCREEN+280+35
        sta SCREEN+240+35
        lda SCREEN+280+36
        sta SCREEN+240+36
        lda SCREEN+280+37
        sta SCREEN+240+37
        lda SCREEN+280+38
        sta SCREEN+240+38
        lda SCREEN+280+39
        sta SCREEN+240+39
        lda SCREEN+320          ; row 8 to row 7
        sta SCREEN+280
        lda SCREEN+320+1
        sta SCREEN+280+1
        lda SCREEN+320+2
        sta SCREEN+280+2
        lda SCREEN+320+3
        sta SCREEN+280+3
        lda SCREEN+320+4
        sta SCREEN+280+4
        lda SCREEN+320+5
        sta SCREEN+280+5
        lda SCREEN+320+6
        sta SCREEN+280+6
        lda SCREEN+320+7
        sta SCREEN+280+7
        lda SCREEN+320+8
        sta SCREEN+280+8
        lda SCREEN+320+9
        sta SCREEN+280+9
        lda SCREEN+320+10
        sta SCREEN+280+10
        lda SCREEN+320+11
        sta SCREEN+280+11
        lda SCREEN+320+12
        sta SCREEN+280+12
        lda SCREEN+320+13
        sta SCREEN+280+13
        lda SCREEN+320+14
        sta SCREEN+280+14
        lda SCREEN+320+15
        sta SCREEN+280+15
        lda SCREEN+320+16
        sta SCREEN+280+16
        lda SCREEN+320+17
        sta SCREEN+280+17
        lda SCREEN+320+18
        sta SCREEN+280+18
        lda SCREEN+320+19
        sta SCREEN+280+19
        lda SCREEN+320+20
        sta SCREEN+280+20
        lda SCREEN+320+21
        sta SCREEN+280+21
        lda SCREEN+320+22
        sta SCREEN+280+22
        lda SCREEN+320+23
        sta SCREEN+280+23
        lda SCREEN+320+24
        sta SCREEN+280+24
        lda SCREEN+320+25
        sta SCREEN+280+25
        lda SCREEN+320+26
        sta SCREEN+280+26
        lda SCREEN+320+27
        sta SCREEN+280+27
        lda SCREEN+320+28
        sta SCREEN+280+28
        lda SCREEN+320+29
        sta SCREEN+280+29
        lda SCREEN+320+30
        sta SCREEN+280+30
        lda SCREEN+320+31
        sta SCREEN+280+31
        lda SCREEN+320+32
        sta SCREEN+280+32
        lda SCREEN+320+33
        sta SCREEN+280+33
        lda SCREEN+320+34
        sta SCREEN+280+34
        lda SCREEN+320+35
        sta SCREEN+280+35
        lda SCREEN+320+36
        sta SCREEN+280+36
        lda SCREEN+320+37
        sta SCREEN+280+37
        lda SCREEN+320+38
        sta SCREEN+280+38
        lda SCREEN+320+39
        sta SCREEN+280+39
        lda SCREEN+360          ; row 9 to row 8
        sta SCREEN+320
        lda SCREEN+360+1
        sta SCREEN+320+1
        lda SCREEN+360+2
        sta SCREEN+320+2
        lda SCREEN+360+3
        sta SCREEN+320+3
        lda SCREEN+360+4
        sta SCREEN+320+4
        lda SCREEN+360+5
        sta SCREEN+320+5
        lda SCREEN+360+6
        sta SCREEN+320+6
        lda SCREEN+360+7
        sta SCREEN+320+7
        lda SCREEN+360+8
        sta SCREEN+320+8
        lda SCREEN+360+9
        sta SCREEN+320+9
        lda SCREEN+360+10
        sta SCREEN+320+10
        lda SCREEN+360+11
        sta SCREEN+320+11
        lda SCREEN+360+12
        sta SCREEN+320+12
        lda SCREEN+360+13
        sta SCREEN+320+13
        lda SCREEN+360+14
        sta SCREEN+320+14
        lda SCREEN+360+15
        sta SCREEN+320+15
        lda SCREEN+360+16
        sta SCREEN+320+16
        lda SCREEN+360+17
        sta SCREEN+320+17
        lda SCREEN+360+18
        sta SCREEN+320+18
        lda SCREEN+360+19
        sta SCREEN+320+19
        lda SCREEN+360+20
        sta SCREEN+320+20
        lda SCREEN+360+21
        sta SCREEN+320+21
        lda SCREEN+360+22
        sta SCREEN+320+22
        lda SCREEN+360+23
        sta SCREEN+320+23
        lda SCREEN+360+24
        sta SCREEN+320+24
        lda SCREEN+360+25
        sta SCREEN+320+25
        lda SCREEN+360+26
        sta SCREEN+320+26
        lda SCREEN+360+27
        sta SCREEN+320+27
        lda SCREEN+360+28
        sta SCREEN+320+28
        lda SCREEN+360+29
        sta SCREEN+320+29
        lda SCREEN+360+30
        sta SCREEN+320+30
        lda SCREEN+360+31
        sta SCREEN+320+31
        lda SCREEN+360+32
        sta SCREEN+320+32
        lda SCREEN+360+33
        sta SCREEN+320+33
        lda SCREEN+360+34
        sta SCREEN+320+34
        lda SCREEN+360+35
        sta SCREEN+320+35
        lda SCREEN+360+36
        sta SCREEN+320+36
        lda SCREEN+360+37
        sta SCREEN+320+37
        lda SCREEN+360+38
        sta SCREEN+320+38
        lda SCREEN+360+39
        sta SCREEN+320+39
        lda SCREEN+400          ; row 10 to row 9
        sta SCREEN+360
        lda SCREEN+400+1
        sta SCREEN+360+1
        lda SCREEN+400+2
        sta SCREEN+360+2
        lda SCREEN+400+3
        sta SCREEN+360+3
        lda SCREEN+400+4
        sta SCREEN+360+4
        lda SCREEN+400+5
        sta SCREEN+360+5
        lda SCREEN+400+6
        sta SCREEN+360+6
        lda SCREEN+400+7
        sta SCREEN+360+7
        lda SCREEN+400+8
        sta SCREEN+360+8
        lda SCREEN+400+9
        sta SCREEN+360+9
        lda SCREEN+400+10
        sta SCREEN+360+10
        lda SCREEN+400+11
        sta SCREEN+360+11
        lda SCREEN+400+12
        sta SCREEN+360+12
        lda SCREEN+400+13
        sta SCREEN+360+13
        lda SCREEN+400+14
        sta SCREEN+360+14
        lda SCREEN+400+15
        sta SCREEN+360+15
        lda SCREEN+400+16
        sta SCREEN+360+16
        lda SCREEN+400+17
        sta SCREEN+360+17
        lda SCREEN+400+18
        sta SCREEN+360+18
        lda SCREEN+400+19
        sta SCREEN+360+19
        lda SCREEN+400+20
        sta SCREEN+360+20
        lda SCREEN+400+21
        sta SCREEN+360+21
        lda SCREEN+400+22
        sta SCREEN+360+22
        lda SCREEN+400+23
        sta SCREEN+360+23
        lda SCREEN+400+24
        sta SCREEN+360+24
        lda SCREEN+400+25
        sta SCREEN+360+25
        lda SCREEN+400+26
        sta SCREEN+360+26
        lda SCREEN+400+27
        sta SCREEN+360+27
        lda SCREEN+400+28
        sta SCREEN+360+28
        lda SCREEN+400+29
        sta SCREEN+360+29
        lda SCREEN+400+30
        sta SCREEN+360+30
        lda SCREEN+400+31
        sta SCREEN+360+31
        lda SCREEN+400+32
        sta SCREEN+360+32
        lda SCREEN+400+33
        sta SCREEN+360+33
        lda SCREEN+400+34
        sta SCREEN+360+34
        lda SCREEN+400+35
        sta SCREEN+360+35
        lda SCREEN+400+36
        sta SCREEN+360+36
        lda SCREEN+400+37
        sta SCREEN+360+37
        lda SCREEN+400+38
        sta SCREEN+360+38
        lda SCREEN+400+39
        sta SCREEN+360+39
        lda SCREEN+440          ; row 11 to row 10
        sta SCREEN+400
        lda SCREEN+440+1
        sta SCREEN+400+1
        lda SCREEN+440+2
        sta SCREEN+400+2
        lda SCREEN+440+3
        sta SCREEN+400+3
        lda SCREEN+440+4
        sta SCREEN+400+4
        lda SCREEN+440+5
        sta SCREEN+400+5
        lda SCREEN+440+6
        sta SCREEN+400+6
        lda SCREEN+440+7
        sta SCREEN+400+7
        lda SCREEN+440+8
        sta SCREEN+400+8
        lda SCREEN+440+9
        sta SCREEN+400+9
        lda SCREEN+440+10
        sta SCREEN+400+10
        lda SCREEN+440+11
        sta SCREEN+400+11
        lda SCREEN+440+12
        sta SCREEN+400+12
        lda SCREEN+440+13
        sta SCREEN+400+13
        lda SCREEN+440+14
        sta SCREEN+400+14
        lda SCREEN+440+15
        sta SCREEN+400+15
        lda SCREEN+440+16
        sta SCREEN+400+16
        lda SCREEN+440+17
        sta SCREEN+400+17
        lda SCREEN+440+18
        sta SCREEN+400+18
        lda SCREEN+440+19
        sta SCREEN+400+19
        lda SCREEN+440+20
        sta SCREEN+400+20
        lda SCREEN+440+21
        sta SCREEN+400+21
        lda SCREEN+440+22
        sta SCREEN+400+22
        lda SCREEN+440+23
        sta SCREEN+400+23
        lda SCREEN+440+24
        sta SCREEN+400+24
        lda SCREEN+440+25
        sta SCREEN+400+25
        lda SCREEN+440+26
        sta SCREEN+400+26
        lda SCREEN+440+27
        sta SCREEN+400+27
        lda SCREEN+440+28
        sta SCREEN+400+28
        lda SCREEN+440+29
        sta SCREEN+400+29
        lda SCREEN+440+30
        sta SCREEN+400+30
        lda SCREEN+440+31
        sta SCREEN+400+31
        lda SCREEN+440+32
        sta SCREEN+400+32
        lda SCREEN+440+33
        sta SCREEN+400+33
        lda SCREEN+440+34
        sta SCREEN+400+34
        lda SCREEN+440+35
        sta SCREEN+400+35
        lda SCREEN+440+36
        sta SCREEN+400+36
        lda SCREEN+440+37
        sta SCREEN+400+37
        lda SCREEN+440+38
        sta SCREEN+400+38
        lda SCREEN+440+39
        sta SCREEN+400+39
        lda SCREEN+480          ; row 12 to row 11
        sta SCREEN+440
        lda SCREEN+480+1
        sta SCREEN+440+1
        lda SCREEN+480+2
        sta SCREEN+440+2
        lda SCREEN+480+3
        sta SCREEN+440+3
        lda SCREEN+480+4
        sta SCREEN+440+4
        lda SCREEN+480+5
        sta SCREEN+440+5
        lda SCREEN+480+6
        sta SCREEN+440+6
        lda SCREEN+480+7
        sta SCREEN+440+7
        lda SCREEN+480+8
        sta SCREEN+440+8
        lda SCREEN+480+9
        sta SCREEN+440+9
        lda SCREEN+480+10
        sta SCREEN+440+10
        lda SCREEN+480+11
        sta SCREEN+440+11
        lda SCREEN+480+12
        sta SCREEN+440+12
        lda SCREEN+480+13
        sta SCREEN+440+13
        lda SCREEN+480+14
        sta SCREEN+440+14
        lda SCREEN+480+15
        sta SCREEN+440+15
        lda SCREEN+480+16
        sta SCREEN+440+16
        lda SCREEN+480+17
        sta SCREEN+440+17
        lda SCREEN+480+18
        sta SCREEN+440+18
        lda SCREEN+480+19
        sta SCREEN+440+19
        lda SCREEN+480+20
        sta SCREEN+440+20
        lda SCREEN+480+21
        sta SCREEN+440+21
        lda SCREEN+480+22
        sta SCREEN+440+22
        lda SCREEN+480+23
        sta SCREEN+440+23
        lda SCREEN+480+24
        sta SCREEN+440+24
        lda SCREEN+480+25
        sta SCREEN+440+25
        lda SCREEN+480+26
        sta SCREEN+440+26
        lda SCREEN+480+27
        sta SCREEN+440+27
        lda SCREEN+480+28
        sta SCREEN+440+28
        lda SCREEN+480+29
        sta SCREEN+440+29
        lda SCREEN+480+30
        sta SCREEN+440+30
        lda SCREEN+480+31
        sta SCREEN+440+31
        lda SCREEN+480+32
        sta SCREEN+440+32
        lda SCREEN+480+33
        sta SCREEN+440+33
        lda SCREEN+480+34
        sta SCREEN+440+34
        lda SCREEN+480+35
        sta SCREEN+440+35
        lda SCREEN+480+36
        sta SCREEN+440+36
        lda SCREEN+480+37
        sta SCREEN+440+37
        lda SCREEN+480+38
        sta SCREEN+440+38
        lda SCREEN+480+39
        sta SCREEN+440+39
        lda SCREEN+520          ; row 13 to row 12
        sta SCREEN+480
        lda SCREEN+520+1
        sta SCREEN+480+1
        lda SCREEN+520+2
        sta SCREEN+480+2
        lda SCREEN+520+3
        sta SCREEN+480+3
        lda SCREEN+520+4
        sta SCREEN+480+4
        lda SCREEN+520+5
        sta SCREEN+480+5
        lda SCREEN+520+6
        sta SCREEN+480+6
        lda SCREEN+520+7
        sta SCREEN+480+7
        lda SCREEN+520+8
        sta SCREEN+480+8
        lda SCREEN+520+9
        sta SCREEN+480+9
        lda SCREEN+520+10
        sta SCREEN+480+10
        lda SCREEN+520+11
        sta SCREEN+480+11
        lda SCREEN+520+12
        sta SCREEN+480+12
        lda SCREEN+520+13
        sta SCREEN+480+13
        lda SCREEN+520+14
        sta SCREEN+480+14
        lda SCREEN+520+15
        sta SCREEN+480+15
        lda SCREEN+520+16
        sta SCREEN+480+16
        lda SCREEN+520+17
        sta SCREEN+480+17
        lda SCREEN+520+18
        sta SCREEN+480+18
        lda SCREEN+520+19
        sta SCREEN+480+19
        lda SCREEN+520+20
        sta SCREEN+480+20
        lda SCREEN+520+21
        sta SCREEN+480+21
        lda SCREEN+520+22
        sta SCREEN+480+22
        lda SCREEN+520+23
        sta SCREEN+480+23
        lda SCREEN+520+24
        sta SCREEN+480+24
        lda SCREEN+520+25
        sta SCREEN+480+25
        lda SCREEN+520+26
        sta SCREEN+480+26
        lda SCREEN+520+27
        sta SCREEN+480+27
        lda SCREEN+520+28
        sta SCREEN+480+28
        lda SCREEN+520+29
        sta SCREEN+480+29
        lda SCREEN+520+30
        sta SCREEN+480+30
        lda SCREEN+520+31
        sta SCREEN+480+31
        lda SCREEN+520+32
        sta SCREEN+480+32
        lda SCREEN+520+33
        sta SCREEN+480+33
        lda SCREEN+520+34
        sta SCREEN+480+34
        lda SCREEN+520+35
        sta SCREEN+480+35
        lda SCREEN+520+36
        sta SCREEN+480+36
        lda SCREEN+520+37
        sta SCREEN+480+37
        lda SCREEN+520+38
        sta SCREEN+480+38
        lda SCREEN+520+39
        sta SCREEN+480+39
        lda SCREEN+560          ; row 14 to row 13
        sta SCREEN+520
        lda SCREEN+560+1
        sta SCREEN+520+1
        lda SCREEN+560+2
        sta SCREEN+520+2
        lda SCREEN+560+3
        sta SCREEN+520+3
        lda SCREEN+560+4
        sta SCREEN+520+4
        lda SCREEN+560+5
        sta SCREEN+520+5
        lda SCREEN+560+6
        sta SCREEN+520+6
        lda SCREEN+560+7
        sta SCREEN+520+7
        lda SCREEN+560+8
        sta SCREEN+520+8
        lda SCREEN+560+9
        sta SCREEN+520+9
        lda SCREEN+560+10
        sta SCREEN+520+10
        lda SCREEN+560+11
        sta SCREEN+520+11
        lda SCREEN+560+12
        sta SCREEN+520+12
        lda SCREEN+560+13
        sta SCREEN+520+13
        lda SCREEN+560+14
        sta SCREEN+520+14
        lda SCREEN+560+15
        sta SCREEN+520+15
        lda SCREEN+560+16
        sta SCREEN+520+16
        lda SCREEN+560+17
        sta SCREEN+520+17
        lda SCREEN+560+18
        sta SCREEN+520+18
        lda SCREEN+560+19
        sta SCREEN+520+19
        lda SCREEN+560+20
        sta SCREEN+520+20
        lda SCREEN+560+21
        sta SCREEN+520+21
        lda SCREEN+560+22
        sta SCREEN+520+22
        lda SCREEN+560+23
        sta SCREEN+520+23
        lda SCREEN+560+24
        sta SCREEN+520+24
        lda SCREEN+560+25
        sta SCREEN+520+25
        lda SCREEN+560+26
        sta SCREEN+520+26
        lda SCREEN+560+27
        sta SCREEN+520+27
        lda SCREEN+560+28
        sta SCREEN+520+28
        lda SCREEN+560+29
        sta SCREEN+520+29
        lda SCREEN+560+30
        sta SCREEN+520+30
        lda SCREEN+560+31
        sta SCREEN+520+31
        lda SCREEN+560+32
        sta SCREEN+520+32
        lda SCREEN+560+33
        sta SCREEN+520+33
        lda SCREEN+560+34
        sta SCREEN+520+34
        lda SCREEN+560+35
        sta SCREEN+520+35
        lda SCREEN+560+36
        sta SCREEN+520+36
        lda SCREEN+560+37
        sta SCREEN+520+37
        lda SCREEN+560+38
        sta SCREEN+520+38
        lda SCREEN+560+39
        sta SCREEN+520+39
        lda SCREEN+600          ; row 15 to row 14
        sta SCREEN+560
        lda SCREEN+600+1
        sta SCREEN+560+1
        lda SCREEN+600+2
        sta SCREEN+560+2
        lda SCREEN+600+3
        sta SCREEN+560+3
        lda SCREEN+600+4
        sta SCREEN+560+4
        lda SCREEN+600+5
        sta SCREEN+560+5
        lda SCREEN+600+6
        sta SCREEN+560+6
        lda SCREEN+600+7
        sta SCREEN+560+7
        lda SCREEN+600+8
        sta SCREEN+560+8
        lda SCREEN+600+9
        sta SCREEN+560+9
        lda SCREEN+600+10
        sta SCREEN+560+10
        lda SCREEN+600+11
        sta SCREEN+560+11
        lda SCREEN+600+12
        sta SCREEN+560+12
        lda SCREEN+600+13
        sta SCREEN+560+13
        lda SCREEN+600+14
        sta SCREEN+560+14
        lda SCREEN+600+15
        sta SCREEN+560+15
        lda SCREEN+600+16
        sta SCREEN+560+16
        lda SCREEN+600+17
        sta SCREEN+560+17
        lda SCREEN+600+18
        sta SCREEN+560+18
        lda SCREEN+600+19
        sta SCREEN+560+19
        lda SCREEN+600+20
        sta SCREEN+560+20
        lda SCREEN+600+21
        sta SCREEN+560+21
        lda SCREEN+600+22
        sta SCREEN+560+22
        lda SCREEN+600+23
        sta SCREEN+560+23
        lda SCREEN+600+24
        sta SCREEN+560+24
        lda SCREEN+600+25
        sta SCREEN+560+25
        lda SCREEN+600+26
        sta SCREEN+560+26
        lda SCREEN+600+27
        sta SCREEN+560+27
        lda SCREEN+600+28
        sta SCREEN+560+28
        lda SCREEN+600+29
        sta SCREEN+560+29
        lda SCREEN+600+30
        sta SCREEN+560+30
        lda SCREEN+600+31
        sta SCREEN+560+31
        lda SCREEN+600+32
        sta SCREEN+560+32
        lda SCREEN+600+33
        sta SCREEN+560+33
        lda SCREEN+600+34
        sta SCREEN+560+34
        lda SCREEN+600+35
        sta SCREEN+560+35
        lda SCREEN+600+36
        sta SCREEN+560+36
        lda SCREEN+600+37
        sta SCREEN+560+37
        lda SCREEN+600+38
        sta SCREEN+560+38
        lda SCREEN+600+39
        sta SCREEN+560+39
        lda SCREEN+640          ; row 16 to row 15
        sta SCREEN+600
        lda SCREEN+640+1
        sta SCREEN+600+1
        lda SCREEN+640+2
        sta SCREEN+600+2
        lda SCREEN+640+3
        sta SCREEN+600+3
        lda SCREEN+640+4
        sta SCREEN+600+4
        lda SCREEN+640+5
        sta SCREEN+600+5
        lda SCREEN+640+6
        sta SCREEN+600+6
        lda SCREEN+640+7
        sta SCREEN+600+7
        lda SCREEN+640+8
        sta SCREEN+600+8
        lda SCREEN+640+9
        sta SCREEN+600+9
        lda SCREEN+640+10
        sta SCREEN+600+10
        lda SCREEN+640+11
        sta SCREEN+600+11
        lda SCREEN+640+12
        sta SCREEN+600+12
        lda SCREEN+640+13
        sta SCREEN+600+13
        lda SCREEN+640+14
        sta SCREEN+600+14
        lda SCREEN+640+15
        sta SCREEN+600+15
        lda SCREEN+640+16
        sta SCREEN+600+16
        lda SCREEN+640+17
        sta SCREEN+600+17
        lda SCREEN+640+18
        sta SCREEN+600+18
        lda SCREEN+640+19
        sta SCREEN+600+19
        lda SCREEN+640+20
        sta SCREEN+600+20
        lda SCREEN+640+21
        sta SCREEN+600+21
        lda SCREEN+640+22
        sta SCREEN+600+22
        lda SCREEN+640+23
        sta SCREEN+600+23
        lda SCREEN+640+24
        sta SCREEN+600+24
        lda SCREEN+640+25
        sta SCREEN+600+25
        lda SCREEN+640+26
        sta SCREEN+600+26
        lda SCREEN+640+27
        sta SCREEN+600+27
        lda SCREEN+640+28
        sta SCREEN+600+28
        lda SCREEN+640+29
        sta SCREEN+600+29
        lda SCREEN+640+30
        sta SCREEN+600+30
        lda SCREEN+640+31
        sta SCREEN+600+31
        lda SCREEN+640+32
        sta SCREEN+600+32
        lda SCREEN+640+33
        sta SCREEN+600+33
        lda SCREEN+640+34
        sta SCREEN+600+34
        lda SCREEN+640+35
        sta SCREEN+600+35
        lda SCREEN+640+36
        sta SCREEN+600+36
        lda SCREEN+640+37
        sta SCREEN+600+37
        lda SCREEN+640+38
        sta SCREEN+600+38
        lda SCREEN+640+39
        sta SCREEN+600+39
        lda SCREEN+680          ; row 17 to row 16
        sta SCREEN+640
        lda SCREEN+680+1
        sta SCREEN+640+1
        lda SCREEN+680+2
        sta SCREEN+640+2
        lda SCREEN+680+3
        sta SCREEN+640+3
        lda SCREEN+680+4
        sta SCREEN+640+4
        lda SCREEN+680+5
        sta SCREEN+640+5
        lda SCREEN+680+6
        sta SCREEN+640+6
        lda SCREEN+680+7
        sta SCREEN+640+7
        lda SCREEN+680+8
        sta SCREEN+640+8
        lda SCREEN+680+9
        sta SCREEN+640+9
        lda SCREEN+680+10
        sta SCREEN+640+10
        lda SCREEN+680+11
        sta SCREEN+640+11
        lda SCREEN+680+12
        sta SCREEN+640+12
        lda SCREEN+680+13
        sta SCREEN+640+13
        lda SCREEN+680+14
        sta SCREEN+640+14
        lda SCREEN+680+15
        sta SCREEN+640+15
        lda SCREEN+680+16
        sta SCREEN+640+16
        lda SCREEN+680+17
        sta SCREEN+640+17
        lda SCREEN+680+18
        sta SCREEN+640+18
        lda SCREEN+680+19
        sta SCREEN+640+19
        lda SCREEN+680+20
        sta SCREEN+640+20
        lda SCREEN+680+21
        sta SCREEN+640+21
        lda SCREEN+680+22
        sta SCREEN+640+22
        lda SCREEN+680+23
        sta SCREEN+640+23
        lda SCREEN+680+24
        sta SCREEN+640+24
        lda SCREEN+680+25
        sta SCREEN+640+25
        lda SCREEN+680+26
        sta SCREEN+640+26
        lda SCREEN+680+27
        sta SCREEN+640+27
        lda SCREEN+680+28
        sta SCREEN+640+28
        lda SCREEN+680+29
        sta SCREEN+640+29
        lda SCREEN+680+30
        sta SCREEN+640+30
        lda SCREEN+680+31
        sta SCREEN+640+31
        lda SCREEN+680+32
        sta SCREEN+640+32
        lda SCREEN+680+33
        sta SCREEN+640+33
        lda SCREEN+680+34
        sta SCREEN+640+34
        lda SCREEN+680+35
        sta SCREEN+640+35
        lda SCREEN+680+36
        sta SCREEN+640+36
        lda SCREEN+680+37
        sta SCREEN+640+37
        lda SCREEN+680+38
        sta SCREEN+640+38
        lda SCREEN+680+39
        sta SCREEN+640+39
        lda SCREEN+720          ; row 18 to row 17
        sta SCREEN+680
        lda SCREEN+720+1
        sta SCREEN+680+1
        lda SCREEN+720+2
        sta SCREEN+680+2
        lda SCREEN+720+3
        sta SCREEN+680+3
        lda SCREEN+720+4
        sta SCREEN+680+4
        lda SCREEN+720+5
        sta SCREEN+680+5
        lda SCREEN+720+6
        sta SCREEN+680+6
        lda SCREEN+720+7
        sta SCREEN+680+7
        lda SCREEN+720+8
        sta SCREEN+680+8
        lda SCREEN+720+9
        sta SCREEN+680+9
        lda SCREEN+720+10
        sta SCREEN+680+10
        lda SCREEN+720+11
        sta SCREEN+680+11
        lda SCREEN+720+12
        sta SCREEN+680+12
        lda SCREEN+720+13
        sta SCREEN+680+13
        lda SCREEN+720+14
        sta SCREEN+680+14
        lda SCREEN+720+15
        sta SCREEN+680+15
        lda SCREEN+720+16
        sta SCREEN+680+16
        lda SCREEN+720+17
        sta SCREEN+680+17
        lda SCREEN+720+18
        sta SCREEN+680+18
        lda SCREEN+720+19
        sta SCREEN+680+19
        lda SCREEN+720+20
        sta SCREEN+680+20
        lda SCREEN+720+21
        sta SCREEN+680+21
        lda SCREEN+720+22
        sta SCREEN+680+22
        lda SCREEN+720+23
        sta SCREEN+680+23
        lda SCREEN+720+24
        sta SCREEN+680+24
        lda SCREEN+720+25
        sta SCREEN+680+25
        lda SCREEN+720+26
        sta SCREEN+680+26
        lda SCREEN+720+27
        sta SCREEN+680+27
        lda SCREEN+720+28
        sta SCREEN+680+28
        lda SCREEN+720+29
        sta SCREEN+680+29
        lda SCREEN+720+30
        sta SCREEN+680+30
        lda SCREEN+720+31
        sta SCREEN+680+31
        lda SCREEN+720+32
        sta SCREEN+680+32
        lda SCREEN+720+33
        sta SCREEN+680+33
        lda SCREEN+720+34
        sta SCREEN+680+34
        lda SCREEN+720+35
        sta SCREEN+680+35
        lda SCREEN+720+36
        sta SCREEN+680+36
        lda SCREEN+720+37
        sta SCREEN+680+37
        lda SCREEN+720+38
        sta SCREEN+680+38
        lda SCREEN+720+39
        sta SCREEN+680+39
        lda SCREEN+760          ; row 19 to row 18
        sta SCREEN+720
        lda SCREEN+760+1
        sta SCREEN+720+1
        lda SCREEN+760+2
        sta SCREEN+720+2
        lda SCREEN+760+3
        sta SCREEN+720+3
        lda SCREEN+760+4
        sta SCREEN+720+4
        lda SCREEN+760+5
        sta SCREEN+720+5
        lda SCREEN+760+6
        sta SCREEN+720+6
        lda SCREEN+760+7
        sta SCREEN+720+7
        lda SCREEN+760+8
        sta SCREEN+720+8
        lda SCREEN+760+9
        sta SCREEN+720+9
        lda SCREEN+760+10
        sta SCREEN+720+10
        lda SCREEN+760+11
        sta SCREEN+720+11
        lda SCREEN+760+12
        sta SCREEN+720+12
        lda SCREEN+760+13
        sta SCREEN+720+13
        lda SCREEN+760+14
        sta SCREEN+720+14
        lda SCREEN+760+15
        sta SCREEN+720+15
        lda SCREEN+760+16
        sta SCREEN+720+16
        lda SCREEN+760+17
        sta SCREEN+720+17
        lda SCREEN+760+18
        sta SCREEN+720+18
        lda SCREEN+760+19
        sta SCREEN+720+19
        lda SCREEN+760+20
        sta SCREEN+720+20
        lda SCREEN+760+21
        sta SCREEN+720+21
        lda SCREEN+760+22
        sta SCREEN+720+22
        lda SCREEN+760+23
        sta SCREEN+720+23
        lda SCREEN+760+24
        sta SCREEN+720+24
        lda SCREEN+760+25
        sta SCREEN+720+25
        lda SCREEN+760+26
        sta SCREEN+720+26
        lda SCREEN+760+27
        sta SCREEN+720+27
        lda SCREEN+760+28
        sta SCREEN+720+28
        lda SCREEN+760+29
        sta SCREEN+720+29
        lda SCREEN+760+30
        sta SCREEN+720+30
        lda SCREEN+760+31
        sta SCREEN+720+31
        lda SCREEN+760+32
        sta SCREEN+720+32
        lda SCREEN+760+33
        sta SCREEN+720+33
        lda SCREEN+760+34
        sta SCREEN+720+34
        lda SCREEN+760+35
        sta SCREEN+720+35
        lda SCREEN+760+36
        sta SCREEN+720+36
        lda SCREEN+760+37
        sta SCREEN+720+37
        lda SCREEN+760+38
        sta SCREEN+720+38
        lda SCREEN+760+39
        sta SCREEN+720+39
        lda SCREEN+800          ; row 20 to row 19
        sta SCREEN+760
        lda SCREEN+800+1
        sta SCREEN+760+1
        lda SCREEN+800+2
        sta SCREEN+760+2
        lda SCREEN+800+3
        sta SCREEN+760+3
        lda SCREEN+800+4
        sta SCREEN+760+4
        lda SCREEN+800+5
        sta SCREEN+760+5
        lda SCREEN+800+6
        sta SCREEN+760+6
        lda SCREEN+800+7
        sta SCREEN+760+7
        lda SCREEN+800+8
        sta SCREEN+760+8
        lda SCREEN+800+9
        sta SCREEN+760+9
        lda SCREEN+800+10
        sta SCREEN+760+10
        lda SCREEN+800+11
        sta SCREEN+760+11
        lda SCREEN+800+12
        sta SCREEN+760+12
        lda SCREEN+800+13
        sta SCREEN+760+13
        lda SCREEN+800+14
        sta SCREEN+760+14
        lda SCREEN+800+15
        sta SCREEN+760+15
        lda SCREEN+800+16
        sta SCREEN+760+16
        lda SCREEN+800+17
        sta SCREEN+760+17
        lda SCREEN+800+18
        sta SCREEN+760+18
        lda SCREEN+800+19
        sta SCREEN+760+19
        lda SCREEN+800+20
        sta SCREEN+760+20
        lda SCREEN+800+21
        sta SCREEN+760+21
        lda SCREEN+800+22
        sta SCREEN+760+22
        lda SCREEN+800+23
        sta SCREEN+760+23
        lda SCREEN+800+24
        sta SCREEN+760+24
        lda SCREEN+800+25
        sta SCREEN+760+25
        lda SCREEN+800+26
        sta SCREEN+760+26
        lda SCREEN+800+27
        sta SCREEN+760+27
        lda SCREEN+800+28
        sta SCREEN+760+28
        lda SCREEN+800+29
        sta SCREEN+760+29
        lda SCREEN+800+30
        sta SCREEN+760+30
        lda SCREEN+800+31
        sta SCREEN+760+31
        lda SCREEN+800+32
        sta SCREEN+760+32
        lda SCREEN+800+33
        sta SCREEN+760+33
        lda SCREEN+800+34
        sta SCREEN+760+34
        lda SCREEN+800+35
        sta SCREEN+760+35
        lda SCREEN+800+36
        sta SCREEN+760+36
        lda SCREEN+800+37
        sta SCREEN+760+37
        lda SCREEN+800+38
        sta SCREEN+760+38
        lda SCREEN+800+39
        sta SCREEN+760+39
        lda SCREEN+840          ; row 21 to row 20
        sta SCREEN+800
        lda SCREEN+840+1
        sta SCREEN+800+1
        lda SCREEN+840+2
        sta SCREEN+800+2
        lda SCREEN+840+3
        sta SCREEN+800+3
        lda SCREEN+840+4
        sta SCREEN+800+4
        lda SCREEN+840+5
        sta SCREEN+800+5
        lda SCREEN+840+6
        sta SCREEN+800+6
        lda SCREEN+840+7
        sta SCREEN+800+7
        lda SCREEN+840+8
        sta SCREEN+800+8
        lda SCREEN+840+9
        sta SCREEN+800+9
        lda SCREEN+840+10
        sta SCREEN+800+10
        lda SCREEN+840+11
        sta SCREEN+800+11
        lda SCREEN+840+12
        sta SCREEN+800+12
        lda SCREEN+840+13
        sta SCREEN+800+13
        lda SCREEN+840+14
        sta SCREEN+800+14
        lda SCREEN+840+15
        sta SCREEN+800+15
        lda SCREEN+840+16
        sta SCREEN+800+16
        lda SCREEN+840+17
        sta SCREEN+800+17
        lda SCREEN+840+18
        sta SCREEN+800+18
        lda SCREEN+840+19
        sta SCREEN+800+19
        lda SCREEN+840+20
        sta SCREEN+800+20
        lda SCREEN+840+21
        sta SCREEN+800+21
        lda SCREEN+840+22
        sta SCREEN+800+22
        lda SCREEN+840+23
        sta SCREEN+800+23
        lda SCREEN+840+24
        sta SCREEN+800+24
        lda SCREEN+840+25
        sta SCREEN+800+25
        lda SCREEN+840+26
        sta SCREEN+800+26
        lda SCREEN+840+27
        sta SCREEN+800+27
        lda SCREEN+840+28
        sta SCREEN+800+28
        lda SCREEN+840+29
        sta SCREEN+800+29
        lda SCREEN+840+30
        sta SCREEN+800+30
        lda SCREEN+840+31
        sta SCREEN+800+31
        lda SCREEN+840+32
        sta SCREEN+800+32
        lda SCREEN+840+33
        sta SCREEN+800+33
        lda SCREEN+840+34
        sta SCREEN+800+34
        lda SCREEN+840+35
        sta SCREEN+800+35
        lda SCREEN+840+36
        sta SCREEN+800+36
        lda SCREEN+840+37
        sta SCREEN+800+37
        lda SCREEN+840+38
        sta SCREEN+800+38
        lda SCREEN+840+39
        sta SCREEN+800+39
        lda SCREEN+880          ; row 22 to row 21
        sta SCREEN+840
        lda SCREEN+880+1
        sta SCREEN+840+1
        lda SCREEN+880+2
        sta SCREEN+840+2
        lda SCREEN+880+3
        sta SCREEN+840+3
        lda SCREEN+880+4
        sta SCREEN+840+4
        lda SCREEN+880+5
        sta SCREEN+840+5
        lda SCREEN+880+6
        sta SCREEN+840+6
        lda SCREEN+880+7
        sta SCREEN+840+7
        lda SCREEN+880+8
        sta SCREEN+840+8
        lda SCREEN+880+9
        sta SCREEN+840+9
        lda SCREEN+880+10
        sta SCREEN+840+10
        lda SCREEN+880+11
        sta SCREEN+840+11
        lda SCREEN+880+12
        sta SCREEN+840+12
        lda SCREEN+880+13
        sta SCREEN+840+13
        lda SCREEN+880+14
        sta SCREEN+840+14
        lda SCREEN+880+15
        sta SCREEN+840+15
        lda SCREEN+880+16
        sta SCREEN+840+16
        lda SCREEN+880+17
        sta SCREEN+840+17
        lda SCREEN+880+18
        sta SCREEN+840+18
        lda SCREEN+880+19
        sta SCREEN+840+19
        lda SCREEN+880+20
        sta SCREEN+840+20
        lda SCREEN+880+21
        sta SCREEN+840+21
        lda SCREEN+880+22
        sta SCREEN+840+22
        lda SCREEN+880+23
        sta SCREEN+840+23
        lda SCREEN+880+24
        sta SCREEN+840+24
        lda SCREEN+880+25
        sta SCREEN+840+25
        lda SCREEN+880+26
        sta SCREEN+840+26
        lda SCREEN+880+27
        sta SCREEN+840+27
        lda SCREEN+880+28
        sta SCREEN+840+28
        lda SCREEN+880+29
        sta SCREEN+840+29
        lda SCREEN+880+30
        sta SCREEN+840+30
        lda SCREEN+880+31
        sta SCREEN+840+31
        lda SCREEN+880+32
        sta SCREEN+840+32
        lda SCREEN+880+33
        sta SCREEN+840+33
        lda SCREEN+880+34
        sta SCREEN+840+34
        lda SCREEN+880+35
        sta SCREEN+840+35
        lda SCREEN+880+36
        sta SCREEN+840+36
        lda SCREEN+880+37
        sta SCREEN+840+37
        lda SCREEN+880+38
        sta SCREEN+840+38
        lda SCREEN+880+39
        sta SCREEN+840+39
        lda SCREEN+920          ; row 23 to row 22
        sta SCREEN+880
        lda SCREEN+920+1
        sta SCREEN+880+1
        lda SCREEN+920+2
        sta SCREEN+880+2
        lda SCREEN+920+3
        sta SCREEN+880+3
        lda SCREEN+920+4
        sta SCREEN+880+4
        lda SCREEN+920+5
        sta SCREEN+880+5
        lda SCREEN+920+6
        sta SCREEN+880+6
        lda SCREEN+920+7
        sta SCREEN+880+7
        lda SCREEN+920+8
        sta SCREEN+880+8
        lda SCREEN+920+9
        sta SCREEN+880+9
        lda SCREEN+920+10
        sta SCREEN+880+10
        lda SCREEN+920+11
        sta SCREEN+880+11
        lda SCREEN+920+12
        sta SCREEN+880+12
        lda SCREEN+920+13
        sta SCREEN+880+13
        lda SCREEN+920+14
        sta SCREEN+880+14
        lda SCREEN+920+15
        sta SCREEN+880+15
        lda SCREEN+920+16
        sta SCREEN+880+16
        lda SCREEN+920+17
        sta SCREEN+880+17
        lda SCREEN+920+18
        sta SCREEN+880+18
        lda SCREEN+920+19
        sta SCREEN+880+19
        lda SCREEN+920+20
        sta SCREEN+880+20
        lda SCREEN+920+21
        sta SCREEN+880+21
        lda SCREEN+920+22
        sta SCREEN+880+22
        lda SCREEN+920+23
        sta SCREEN+880+23
        lda SCREEN+920+24
        sta SCREEN+880+24
        lda SCREEN+920+25
        sta SCREEN+880+25
        lda SCREEN+920+26
        sta SCREEN+880+26
        lda SCREEN+920+27
        sta SCREEN+880+27
        lda SCREEN+920+28
        sta SCREEN+880+28
        lda SCREEN+920+29
        sta SCREEN+880+29
        lda SCREEN+920+30
        sta SCREEN+880+30
        lda SCREEN+920+31
        sta SCREEN+880+31
        lda SCREEN+920+32
        sta SCREEN+880+32
        lda SCREEN+920+33
        sta SCREEN+880+33
        lda SCREEN+920+34
        sta SCREEN+880+34
        lda SCREEN+920+35
        sta SCREEN+880+35
        lda SCREEN+920+36
        sta SCREEN+880+36
        lda SCREEN+920+37
        sta SCREEN+880+37
        lda SCREEN+920+38
        sta SCREEN+880+38
        lda SCREEN+920+39
        sta SCREEN+880+39
        lda SCREEN+960          ; row 24 to row 23
        sta SCREEN+920
        lda SCREEN+960+1
        sta SCREEN+920+1
        lda SCREEN+960+2
        sta SCREEN+920+2
        lda SCREEN+960+3
        sta SCREEN+920+3
        lda SCREEN+960+4
        sta SCREEN+920+4
        lda SCREEN+960+5
        sta SCREEN+920+5
        lda SCREEN+960+6
        sta SCREEN+920+6
        lda SCREEN+960+7
        sta SCREEN+920+7
        lda SCREEN+960+8
        sta SCREEN+920+8
        lda SCREEN+960+9
        sta SCREEN+920+9
        lda SCREEN+960+10
        sta SCREEN+920+10
        lda SCREEN+960+11
        sta SCREEN+920+11
        lda SCREEN+960+12
        sta SCREEN+920+12
        lda SCREEN+960+13
        sta SCREEN+920+13
        lda SCREEN+960+14
        sta SCREEN+920+14
        lda SCREEN+960+15
        sta SCREEN+920+15
        lda SCREEN+960+16
        sta SCREEN+920+16
        lda SCREEN+960+17
        sta SCREEN+920+17
        lda SCREEN+960+18
        sta SCREEN+920+18
        lda SCREEN+960+19
        sta SCREEN+920+19
        lda SCREEN+960+20
        sta SCREEN+920+20
        lda SCREEN+960+21
        sta SCREEN+920+21
        lda SCREEN+960+22
        sta SCREEN+920+22
        lda SCREEN+960+23
        sta SCREEN+920+23
        lda SCREEN+960+24
        sta SCREEN+920+24
        lda SCREEN+960+25
        sta SCREEN+920+25
        lda SCREEN+960+26
        sta SCREEN+920+26
        lda SCREEN+960+27
        sta SCREEN+920+27
        lda SCREEN+960+28
        sta SCREEN+920+28
        lda SCREEN+960+29
        sta SCREEN+920+29
        lda SCREEN+960+30
        sta SCREEN+920+30
        lda SCREEN+960+31
        sta SCREEN+920+31
        lda SCREEN+960+32
        sta SCREEN+920+32
        lda SCREEN+960+33
        sta SCREEN+920+33
        lda SCREEN+960+34
        sta SCREEN+920+34
        lda SCREEN+960+35
        sta SCREEN+920+35
        lda SCREEN+960+36
        sta SCREEN+920+36
        lda SCREEN+960+37
        sta SCREEN+920+37
        lda SCREEN+960+38
        sta SCREEN+920+38
        lda SCREEN+960+39
        sta SCREEN+920+39
        rts

; ---- text line A into row 24
newrow  tay                     ; the line...
        lda imglo,y             ; ...where its 40 codes are
        sta $fb
        lda imghi,y
        sta $fc
        ldy #39
-       lda ($fb),y
        sta SCREEN+960,y
        dey
        bpl -
        rts

imglo   !byte <(images), <(images+40), <(images+80), <(images+120)
        !byte <(images+160), <(images+200), <(images+240), <(images+280)
        !byte <(images+320), <(images+360), <(images+400), <(images+440)
        !byte <(images+480), <(images+520), <(images+560), <(images+600)
        !byte <(images+640), <(images+680), <(images+720), <(images+760)
        !byte <(images+800), <(images+840), <(images+880), <(images+920)
        !byte <(images+960), <(images+1000), <(images+1040), <(images+1080)
        !byte <(images+1120), <(images+1160), <(images+1200), <(images+1240)
        !byte <(images+1280), <(images+1320), <(images+1360), <(images+1400)
        !byte <(images+1440), <(images+1480), <(images+1520), <(images+1560)
        !byte <(images+1600), <(images+1640), <(images+1680), <(images+1720)
        !byte <(images+1760), <(images+1800), <(images+1840), <(images+1880)
        !byte <(images+1920), <(images+1960), <(images+2000), <(images+2040)
        !byte <(images+2080), <(images+2120), <(images+2160), <(images+2200)
        !byte <(images+2240), <(images+2280), <(images+2320), <(images+2360)
        !byte <(images+2400), <(images+2440), <(images+2480), <(images+2520)
imghi   !byte >(images), >(images+40), >(images+80), >(images+120)
        !byte >(images+160), >(images+200), >(images+240), >(images+280)
        !byte >(images+320), >(images+360), >(images+400), >(images+440)
        !byte >(images+480), >(images+520), >(images+560), >(images+600)
        !byte >(images+640), >(images+680), >(images+720), >(images+760)
        !byte >(images+800), >(images+840), >(images+880), >(images+920)
        !byte >(images+960), >(images+1000), >(images+1040), >(images+1080)
        !byte >(images+1120), >(images+1160), >(images+1200), >(images+1240)
        !byte >(images+1280), >(images+1320), >(images+1360), >(images+1400)
        !byte >(images+1440), >(images+1480), >(images+1520), >(images+1560)
        !byte >(images+1600), >(images+1640), >(images+1680), >(images+1720)
        !byte >(images+1760), >(images+1800), >(images+1840), >(images+1880)
        !byte >(images+1920), >(images+1960), >(images+2000), >(images+2040)
        !byte >(images+2080), >(images+2120), >(images+2160), >(images+2200)
        !byte >(images+2240), >(images+2280), >(images+2320), >(images+2360)
        !byte >(images+2400), >(images+2440), >(images+2480), >(images+2520)
images  !byte $20, $0c, $09, $0e, $05, $20, $30, $30, $20, $20, $20, $20, $a0, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $31, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $32, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $33, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $34, $20, $20, $20, $20, $20, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $35, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $36, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $37, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $38, $20, $20, $20, $20, $20, $20
        !byte $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $30, $39, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $30, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $31, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $32, $20, $20, $20, $20, $20, $20
        !byte $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $33, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $34, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $35, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $36, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $37, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $38, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $31, $39, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $30, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $31, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $32, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $33, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $34, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $35, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $36, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $37, $20, $20, $20, $20, $a0, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $38, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $32, $39, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $30, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $31, $20, $20, $20, $20, $20, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $32, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $33, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $34, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $35, $20, $20, $20, $20, $20, $20
        !byte $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $36, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $37, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $38, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $33, $39, $20, $20, $20, $20, $20, $20
        !byte $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $30, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $31, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $32, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $33, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $34, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $35, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $36, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $37, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $38, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $34, $39, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $30, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $31, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $32, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $33, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $34, $20, $20, $20, $20, $a0, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $35, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $36, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $37, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $38, $20, $20, $20, $20, $20, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $35, $39, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $36, $30, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $a0
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $36, $31, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $36, $32, $20, $20, $20, $20, $20, $20
        !byte $a0, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
        !byte $20, $0c, $09, $0e, $05, $20, $36, $33, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $a0, $20, $20, $20, $20, $20, $20
        !byte $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20, $20
