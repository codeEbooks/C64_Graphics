; loop.asm -- chapter 27: budget.asm with the copies made by loops, a row a
; loop: fewer bytes, more cycles
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
SCREEN_B = $3800                ; the second screen; the first is SCREEN
frames  = $02                   ; one more each frame
scroll  = $03                   ; XSCROLL, 7 down to 0
front   = $04                   ; 0: SCREEN is shown, 1: SCREEN_B
mapcol  = $05                   ; the map's next column of cells, 0-127
camlo   = $06                   ; the camera: the world's X at the
camhi   = $07                   ; window's left edge, 0-1023
half    = $08                   ; 0: a tile's left cells, 16: its right
tmp     = $09
msb     = $0a                   ; the balloons' ninth bits
column  = $0b                   ; the screen's column being drawn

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
        lda #0
        sta SPENA               ; no sprites yet
        sta frames              ; no frames yet
        sta front               ; SCREEN in front
        sta camlo               ; the camera at the world's left edge
        sta camhi
        sta mapcol              ; the map from its column 0
        sta column
        lda #BORDER_COLOUR      ; a light grey border...
        sta BORDER
        lda #0                  ; ...round a black sky
        sta BACKGROUND
draw    jsr fetch               ; the map's next column into the buffers...
        ldx column
        jsr putcol              ; ...and into column x of SCREEN
        inc column
        lda column
        cmp #40                 ; 40 columns: the map's 0-39
        bne draw
        ldx #39                 ; row 24: earth, on both screens
-       lda #$42
        sta SCREEN+960,x
        sta SCREEN_B+960,x
        lda #9
        sta COLRAM+960,x
        dex
        bpl -
        lda #240                ; the balloons' block, for both screens
        ldx #2
-       sta SCREEN+$3f8,x
        sta SCREEN_B+$3f8,x
        dex
        bpl -
        ldx #2                  ; their Y and their colours
-       lda tints,x
        sta SP0COL,x
        txa
        asl
        tay
        lda #93
        sta SP0Y,y
        dex
        bpl -
        lda #7                  ; XSCROLL 7
        sta scroll
        jsr xscroll
        jsr sprites             ; the balloons' X for the camera
        lda #%00000111          ; the three balloons on
        sta SPENA
        lda #$1c                ; SCREEN, and our set at $3000
        sta MEMPTR
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251                ; the frame's line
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
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        inc camlo               ; the camera one pixel right
        bne +
        inc camhi
+       dec scroll              ; the map one pixel left
        bpl step                ; 0-7: a step of the calendar
        lda #7                  ; past 0: XSCROLL 7...
        sta scroll
        jsr xscroll
swap    jsr flip                ; ...and the other screen, in one store
        jsr sprites
        lda #0                  ; the bar starts
        sta BORDER
        jsr colbot              ; the Color RAM's bottom half
        lda #BORDER_COLOUR      ; the bar ends
        sta BORDER
        jmp out
step    jsr xscroll
        jsr sprites
        lda scroll
        cmp #6
        beq copy1               ; 6: the copy's top half
        cmp #5
        beq copy2               ; 5: its bottom half
        cmp #4
        beq new                 ; 4: the new column
        cmp #0
        beq last                ; 0: the last frame of this screen
        jmp out                 ; 3, 2, 1: nothing
copy1   lda front               ; SCREEN in front?
        bne +
        lda #11                 ; the bar starts
        sta BORDER
        jsr atob1               ; rows 0-11 of SCREEN to SCREEN_B
        lda #BORDER_COLOUR      ; the bar ends
        sta BORDER
        jmp out
+       lda #11                 ; the bar starts
        sta BORDER
        jsr btoa1               ; rows 0-11 of SCREEN_B to SCREEN
        lda #BORDER_COLOUR      ; the bar ends
        sta BORDER
        jmp out
copy2   lda front
        bne +
        lda #11                 ; the bar starts
        sta BORDER
        jsr atob2               ; rows 12-23
        lda #BORDER_COLOUR      ; the bar ends
        sta BORDER
        jmp out
+       lda #11                 ; the bar starts
        sta BORDER
        jsr btoa2               ; rows 12-23
        lda #BORDER_COLOUR      ; the bar ends
        sta BORDER
        jmp out
new     lda #12                 ; the bar starts
        sta BORDER
        jsr newcol              ; the map's next column, into column 39 behind
        lda #BORDER_COLOUR      ; the bar ends
        sta BORDER
        jmp out
last    lda #<irqtop            ; line 140 of the next frame: the Color RAM's
        sta $fffe               ; top half
        lda #>irqtop
        sta $ffff
        lda #140
        sta RASTER
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- line 140, in the last frame of a screen: rows 0-11 have been read
irqtop  pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        lda #0                  ; the bar starts
        sta BORDER
        jsr coltop              ; the Color RAM's top half, behind the beam
        lda #BORDER_COLOUR      ; the bar ends
        sta BORDER
        lda #<irq               ; line 251 again
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
outtop  pla
        tay
        pla
        tax
        pla
        rti

; ---- XSCROLL for the next frame, in 38 columns
xscroll lda scroll
        ora #$c0
        sta CTRL2
        rts

; ---- the other screen in front: one store to $D018
flip    lda front
        eor #1
        sta front
        tax
        lda memptrs,x
        sta MEMPTR
        rts
memptrs !byte $1c, $ec          ; SCREEN or SCREEN_B, our set at $3000

; ---- the balloons: X = world's X - camera + 31, round the world's 1,024
; pixels; from X 344 on, behind the right border or round from the left of
; the window, a balloon waits at X $1F8
sprites lda #0
        sta msb
        ldx #2                  ; balloon 2, 1, 0
-       txa
        asl
        tay                     ; Y: its X register, 2x
        lda worldlo,x           ; its X in the world, + 31...
        sec
        sbc camlo               ; ...- the camera
        sta tmp
        lda worldhi,x
        sbc camhi
        and #3                  ; round the world: 0-1023
        beq near                ; 0-255
        cmp #1
        bne park                ; 512 or more
        lda tmp
        cmp #88
        bcs park                ; 344 or more
        lda bits,x              ; 256-343: the ninth bit
        ora msb
        sta msb
near    lda tmp
        sta SP0X,y
        jmp next
park    lda #$f8                ; X $1F8: never seen
        sta SP0X,y
        lda bits,x
        ora msb
        sta msb
next    dex
        bpl -
        lda msb
        sta MSIGX
        rts
bits    !byte 1, 2, 4
worldlo !byte <251, <491, <571  ; the world's X + 31
worldhi !byte >251, >491, >571
tints   !byte 10, 7, 13         ; the balloons' colours

; ---- the map's column of cells `mapcol` (0-127): its 24 codes into
; codes and, by its tiles, their colours into colours
fetch   lda mapcol
        lsr                     ; its tile column: mapcol / 2
        tay
        lda maplo,y             ; the column's 12 tiles...
        sta $fb
        lda maphi,y
        sta $fc
        lda mapcol
        and #1                  ; ...their left or right cells
        asl
        asl
        asl
        asl
        sta half                ; 0 or 16
        ldy #0
        lda ($fb),y             ; tile row 0: the tile...
        ora half
        tax                     ; ...and its cells' column
        lda tiletop,x           ; the top cell's code...
        sta codes
        lda tilebot,x           ; ...the bottom cell's
        sta codes+1
        lda tilecol,x           ; their colours
        sta colours
        lda tilecol+32,x
        sta colours+1
        iny
        lda ($fb),y             ; tile row 1
        ora half
        tax
        lda tiletop,x
        sta codes+2
        lda tilebot,x
        sta codes+3
        lda tilecol,x
        sta colours+2
        lda tilecol+32,x
        sta colours+3
        iny
        lda ($fb),y             ; tile row 2
        ora half
        tax
        lda tiletop,x
        sta codes+4
        lda tilebot,x
        sta codes+5
        lda tilecol,x
        sta colours+4
        lda tilecol+32,x
        sta colours+5
        iny
        lda ($fb),y             ; tile row 3
        ora half
        tax
        lda tiletop,x
        sta codes+6
        lda tilebot,x
        sta codes+7
        lda tilecol,x
        sta colours+6
        lda tilecol+32,x
        sta colours+7
        iny
        lda ($fb),y             ; tile row 4
        ora half
        tax
        lda tiletop,x
        sta codes+8
        lda tilebot,x
        sta codes+9
        lda tilecol,x
        sta colours+8
        lda tilecol+32,x
        sta colours+9
        iny
        lda ($fb),y             ; tile row 5
        ora half
        tax
        lda tiletop,x
        sta codes+10
        lda tilebot,x
        sta codes+11
        lda tilecol,x
        sta colours+10
        lda tilecol+32,x
        sta colours+11
        iny
        lda ($fb),y             ; tile row 6
        ora half
        tax
        lda tiletop,x
        sta codes+12
        lda tilebot,x
        sta codes+13
        lda tilecol,x
        sta colours+12
        lda tilecol+32,x
        sta colours+13
        iny
        lda ($fb),y             ; tile row 7
        ora half
        tax
        lda tiletop,x
        sta codes+14
        lda tilebot,x
        sta codes+15
        lda tilecol,x
        sta colours+14
        lda tilecol+32,x
        sta colours+15
        iny
        lda ($fb),y             ; tile row 8
        ora half
        tax
        lda tiletop,x
        sta codes+16
        lda tilebot,x
        sta codes+17
        lda tilecol,x
        sta colours+16
        lda tilecol+32,x
        sta colours+17
        iny
        lda ($fb),y             ; tile row 9
        ora half
        tax
        lda tiletop,x
        sta codes+18
        lda tilebot,x
        sta codes+19
        lda tilecol,x
        sta colours+18
        lda tilecol+32,x
        sta colours+19
        iny
        lda ($fb),y             ; tile row 10
        ora half
        tax
        lda tiletop,x
        sta codes+20
        lda tilebot,x
        sta codes+21
        lda tilecol,x
        sta colours+20
        lda tilecol+32,x
        sta colours+21
        iny
        lda ($fb),y             ; tile row 11
        ora half
        tax
        lda tiletop,x
        sta codes+22
        lda tilebot,x
        sta codes+23
        lda tilecol,x
        sta colours+22
        lda tilecol+32,x
        sta colours+23
        inc mapcol              ; the next column
        lda mapcol
        and #127                ; round the map
        sta mapcol
        rts

; ---- codes and colours into column x of SCREEN and of the Color RAM
putcol  lda codes
        sta SCREEN,x
        lda colours
        sta COLRAM,x
        lda codes+1
        sta SCREEN+40,x
        lda colours+1
        sta COLRAM+40,x
        lda codes+2
        sta SCREEN+80,x
        lda colours+2
        sta COLRAM+80,x
        lda codes+3
        sta SCREEN+120,x
        lda colours+3
        sta COLRAM+120,x
        lda codes+4
        sta SCREEN+160,x
        lda colours+4
        sta COLRAM+160,x
        lda codes+5
        sta SCREEN+200,x
        lda colours+5
        sta COLRAM+200,x
        lda codes+6
        sta SCREEN+240,x
        lda colours+6
        sta COLRAM+240,x
        lda codes+7
        sta SCREEN+280,x
        lda colours+7
        sta COLRAM+280,x
        lda codes+8
        sta SCREEN+320,x
        lda colours+8
        sta COLRAM+320,x
        lda codes+9
        sta SCREEN+360,x
        lda colours+9
        sta COLRAM+360,x
        lda codes+10
        sta SCREEN+400,x
        lda colours+10
        sta COLRAM+400,x
        lda codes+11
        sta SCREEN+440,x
        lda colours+11
        sta COLRAM+440,x
        lda codes+12
        sta SCREEN+480,x
        lda colours+12
        sta COLRAM+480,x
        lda codes+13
        sta SCREEN+520,x
        lda colours+13
        sta COLRAM+520,x
        lda codes+14
        sta SCREEN+560,x
        lda colours+14
        sta COLRAM+560,x
        lda codes+15
        sta SCREEN+600,x
        lda colours+15
        sta COLRAM+600,x
        lda codes+16
        sta SCREEN+640,x
        lda colours+16
        sta COLRAM+640,x
        lda codes+17
        sta SCREEN+680,x
        lda colours+17
        sta COLRAM+680,x
        lda codes+18
        sta SCREEN+720,x
        lda colours+18
        sta COLRAM+720,x
        lda codes+19
        sta SCREEN+760,x
        lda colours+19
        sta COLRAM+760,x
        lda codes+20
        sta SCREEN+800,x
        lda colours+20
        sta COLRAM+800,x
        lda codes+21
        sta SCREEN+840,x
        lda colours+21
        sta COLRAM+840,x
        lda codes+22
        sta SCREEN+880,x
        lda colours+22
        sta COLRAM+880,x
        lda codes+23
        sta SCREEN+920,x
        lda colours+23
        sta COLRAM+920,x
        rts

; ---- the new column: the map's next one into column 39 of the screen
; behind
newcol  jsr fetch
        lda front
        bne +
        jmp tob                 ; SCREEN in front: into SCREEN_B
+       jmp toa
tob     lda codes
        sta SCREEN_B+39
        lda codes+1
        sta SCREEN_B+40+39
        lda codes+2
        sta SCREEN_B+80+39
        lda codes+3
        sta SCREEN_B+120+39
        lda codes+4
        sta SCREEN_B+160+39
        lda codes+5
        sta SCREEN_B+200+39
        lda codes+6
        sta SCREEN_B+240+39
        lda codes+7
        sta SCREEN_B+280+39
        lda codes+8
        sta SCREEN_B+320+39
        lda codes+9
        sta SCREEN_B+360+39
        lda codes+10
        sta SCREEN_B+400+39
        lda codes+11
        sta SCREEN_B+440+39
        lda codes+12
        sta SCREEN_B+480+39
        lda codes+13
        sta SCREEN_B+520+39
        lda codes+14
        sta SCREEN_B+560+39
        lda codes+15
        sta SCREEN_B+600+39
        lda codes+16
        sta SCREEN_B+640+39
        lda codes+17
        sta SCREEN_B+680+39
        lda codes+18
        sta SCREEN_B+720+39
        lda codes+19
        sta SCREEN_B+760+39
        lda codes+20
        sta SCREEN_B+800+39
        lda codes+21
        sta SCREEN_B+840+39
        lda codes+22
        sta SCREEN_B+880+39
        lda codes+23
        sta SCREEN_B+920+39
tobx    rts
toa     lda codes
        sta SCREEN+39
        lda codes+1
        sta SCREEN+40+39
        lda codes+2
        sta SCREEN+80+39
        lda codes+3
        sta SCREEN+120+39
        lda codes+4
        sta SCREEN+160+39
        lda codes+5
        sta SCREEN+200+39
        lda codes+6
        sta SCREEN+240+39
        lda codes+7
        sta SCREEN+280+39
        lda codes+8
        sta SCREEN+320+39
        lda codes+9
        sta SCREEN+360+39
        lda codes+10
        sta SCREEN+400+39
        lda codes+11
        sta SCREEN+440+39
        lda codes+12
        sta SCREEN+480+39
        lda codes+13
        sta SCREEN+520+39
        lda codes+14
        sta SCREEN+560+39
        lda codes+15
        sta SCREEN+600+39
        lda codes+16
        sta SCREEN+640+39
        lda codes+17
        sta SCREEN+680+39
        lda codes+18
        sta SCREEN+720+39
        lda codes+19
        sta SCREEN+760+39
        lda codes+20
        sta SCREEN+800+39
        lda codes+21
        sta SCREEN+840+39
        lda codes+22
        sta SCREEN+880+39
        lda codes+23
        sta SCREEN+920+39
toax    rts
codes   !fill 24, 0             ; the new column's codes...
colours !fill 24, 0             ; ...and its colours

; ---- the copies, a loop a row
; at $4000, past the ghost byte and what the VIC-II sees
!if * > $2fff { !error "the code reaches the character set" }

; ---- the character set at $3000: codes $00-$3F empty (a space is $20),
; $40-$57 the tiles, made by tools/glyphs.py; the rest empty
        * = $3000
        !fill $200, 0
        !binary "tiles.bin"     ; 24 glyphs
        !fill $3800 - *, 0
        !fill $400, 32          ; SCREEN_B: spaces, until the first copy
        * = $3c00
        !binary "balloon.bin"   ; block 240, made by tools/sprites.py
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte: idle lines show the sky
        * = $4000

; ---- rows 0-11 of the screen in front, a cell left, into the screen behind
atob1   ldx #0                  ; row 0
-       lda SCREEN+1,x
        sta SCREEN_B,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 1
-       lda SCREEN+40+1,x
        sta SCREEN_B+40,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 2
-       lda SCREEN+80+1,x
        sta SCREEN_B+80,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 3
-       lda SCREEN+120+1,x
        sta SCREEN_B+120,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 4
-       lda SCREEN+160+1,x
        sta SCREEN_B+160,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 5
-       lda SCREEN+200+1,x
        sta SCREEN_B+200,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 6
-       lda SCREEN+240+1,x
        sta SCREEN_B+240,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 7
-       lda SCREEN+280+1,x
        sta SCREEN_B+280,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 8
-       lda SCREEN+320+1,x
        sta SCREEN_B+320,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 9
-       lda SCREEN+360+1,x
        sta SCREEN_B+360,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 10
-       lda SCREEN+400+1,x
        sta SCREEN_B+400,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 11
-       lda SCREEN+440+1,x
        sta SCREEN_B+440,x
        inx
        cpx #39
        bne -
atob1x  rts

; ---- rows 12-23 of the screen in front, a cell left, into the screen behind
atob2   ldx #0                  ; row 12
-       lda SCREEN+480+1,x
        sta SCREEN_B+480,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 13
-       lda SCREEN+520+1,x
        sta SCREEN_B+520,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 14
-       lda SCREEN+560+1,x
        sta SCREEN_B+560,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 15
-       lda SCREEN+600+1,x
        sta SCREEN_B+600,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 16
-       lda SCREEN+640+1,x
        sta SCREEN_B+640,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 17
-       lda SCREEN+680+1,x
        sta SCREEN_B+680,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 18
-       lda SCREEN+720+1,x
        sta SCREEN_B+720,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 19
-       lda SCREEN+760+1,x
        sta SCREEN_B+760,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 20
-       lda SCREEN+800+1,x
        sta SCREEN_B+800,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 21
-       lda SCREEN+840+1,x
        sta SCREEN_B+840,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 22
-       lda SCREEN+880+1,x
        sta SCREEN_B+880,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 23
-       lda SCREEN+920+1,x
        sta SCREEN_B+920,x
        inx
        cpx #39
        bne -
atob2x  rts

; ---- rows 0-11 of the screen in front, a cell left, into the screen behind
btoa1   ldx #0                  ; row 0
-       lda SCREEN_B+1,x
        sta SCREEN,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 1
-       lda SCREEN_B+40+1,x
        sta SCREEN+40,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 2
-       lda SCREEN_B+80+1,x
        sta SCREEN+80,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 3
-       lda SCREEN_B+120+1,x
        sta SCREEN+120,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 4
-       lda SCREEN_B+160+1,x
        sta SCREEN+160,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 5
-       lda SCREEN_B+200+1,x
        sta SCREEN+200,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 6
-       lda SCREEN_B+240+1,x
        sta SCREEN+240,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 7
-       lda SCREEN_B+280+1,x
        sta SCREEN+280,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 8
-       lda SCREEN_B+320+1,x
        sta SCREEN+320,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 9
-       lda SCREEN_B+360+1,x
        sta SCREEN+360,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 10
-       lda SCREEN_B+400+1,x
        sta SCREEN+400,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 11
-       lda SCREEN_B+440+1,x
        sta SCREEN+440,x
        inx
        cpx #39
        bne -
btoa1x  rts

; ---- rows 12-23 of the screen in front, a cell left, into the screen behind
btoa2   ldx #0                  ; row 12
-       lda SCREEN_B+480+1,x
        sta SCREEN+480,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 13
-       lda SCREEN_B+520+1,x
        sta SCREEN+520,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 14
-       lda SCREEN_B+560+1,x
        sta SCREEN+560,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 15
-       lda SCREEN_B+600+1,x
        sta SCREEN+600,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 16
-       lda SCREEN_B+640+1,x
        sta SCREEN+640,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 17
-       lda SCREEN_B+680+1,x
        sta SCREEN+680,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 18
-       lda SCREEN_B+720+1,x
        sta SCREEN+720,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 19
-       lda SCREEN_B+760+1,x
        sta SCREEN+760,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 20
-       lda SCREEN_B+800+1,x
        sta SCREEN+800,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 21
-       lda SCREEN_B+840+1,x
        sta SCREEN+840,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 22
-       lda SCREEN_B+880+1,x
        sta SCREEN+880,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 23
-       lda SCREEN_B+920+1,x
        sta SCREEN+920,x
        inx
        cpx #39
        bne -
btoa2x  rts

; ---- rows 0-11 of the Color RAM a cell left, and the new column's colours
coltop  ldx #0                  ; row 0
-       lda COLRAM+1,x
        sta COLRAM,x
        inx
        cpx #39
        bne -
        lda colours             ; and the new column's colour
        sta COLRAM+39
        ldx #0                  ; row 1
-       lda COLRAM+40+1,x
        sta COLRAM+40,x
        inx
        cpx #39
        bne -
        lda colours+1           ; and the new column's colour
        sta COLRAM+40+39
        ldx #0                  ; row 2
-       lda COLRAM+80+1,x
        sta COLRAM+80,x
        inx
        cpx #39
        bne -
        lda colours+2           ; and the new column's colour
        sta COLRAM+80+39
        ldx #0                  ; row 3
-       lda COLRAM+120+1,x
        sta COLRAM+120,x
        inx
        cpx #39
        bne -
        lda colours+3           ; and the new column's colour
        sta COLRAM+120+39
        ldx #0                  ; row 4
-       lda COLRAM+160+1,x
        sta COLRAM+160,x
        inx
        cpx #39
        bne -
        lda colours+4           ; and the new column's colour
        sta COLRAM+160+39
        ldx #0                  ; row 5
-       lda COLRAM+200+1,x
        sta COLRAM+200,x
        inx
        cpx #39
        bne -
        lda colours+5           ; and the new column's colour
        sta COLRAM+200+39
        ldx #0                  ; row 6
-       lda COLRAM+240+1,x
        sta COLRAM+240,x
        inx
        cpx #39
        bne -
        lda colours+6           ; and the new column's colour
        sta COLRAM+240+39
        ldx #0                  ; row 7
-       lda COLRAM+280+1,x
        sta COLRAM+280,x
        inx
        cpx #39
        bne -
        lda colours+7           ; and the new column's colour
        sta COLRAM+280+39
        ldx #0                  ; row 8
-       lda COLRAM+320+1,x
        sta COLRAM+320,x
        inx
        cpx #39
        bne -
        lda colours+8           ; and the new column's colour
        sta COLRAM+320+39
        ldx #0                  ; row 9
-       lda COLRAM+360+1,x
        sta COLRAM+360,x
        inx
        cpx #39
        bne -
        lda colours+9           ; and the new column's colour
        sta COLRAM+360+39
        ldx #0                  ; row 10
-       lda COLRAM+400+1,x
        sta COLRAM+400,x
        inx
        cpx #39
        bne -
        lda colours+10          ; and the new column's colour
        sta COLRAM+400+39
        ldx #0                  ; row 11
-       lda COLRAM+440+1,x
        sta COLRAM+440,x
        inx
        cpx #39
        bne -
        lda colours+11          ; and the new column's colour
        sta COLRAM+440+39
coltopx rts

; ---- rows 12-23 of the Color RAM a cell left, and the new column's colours
colbot  ldx #0                  ; row 12
-       lda COLRAM+480+1,x
        sta COLRAM+480,x
        inx
        cpx #39
        bne -
        lda colours+12          ; and the new column's colour
        sta COLRAM+480+39
        ldx #0                  ; row 13
-       lda COLRAM+520+1,x
        sta COLRAM+520,x
        inx
        cpx #39
        bne -
        lda colours+13          ; and the new column's colour
        sta COLRAM+520+39
        ldx #0                  ; row 14
-       lda COLRAM+560+1,x
        sta COLRAM+560,x
        inx
        cpx #39
        bne -
        lda colours+14          ; and the new column's colour
        sta COLRAM+560+39
        ldx #0                  ; row 15
-       lda COLRAM+600+1,x
        sta COLRAM+600,x
        inx
        cpx #39
        bne -
        lda colours+15          ; and the new column's colour
        sta COLRAM+600+39
        ldx #0                  ; row 16
-       lda COLRAM+640+1,x
        sta COLRAM+640,x
        inx
        cpx #39
        bne -
        lda colours+16          ; and the new column's colour
        sta COLRAM+640+39
        ldx #0                  ; row 17
-       lda COLRAM+680+1,x
        sta COLRAM+680,x
        inx
        cpx #39
        bne -
        lda colours+17          ; and the new column's colour
        sta COLRAM+680+39
        ldx #0                  ; row 18
-       lda COLRAM+720+1,x
        sta COLRAM+720,x
        inx
        cpx #39
        bne -
        lda colours+18          ; and the new column's colour
        sta COLRAM+720+39
        ldx #0                  ; row 19
-       lda COLRAM+760+1,x
        sta COLRAM+760,x
        inx
        cpx #39
        bne -
        lda colours+19          ; and the new column's colour
        sta COLRAM+760+39
        ldx #0                  ; row 20
-       lda COLRAM+800+1,x
        sta COLRAM+800,x
        inx
        cpx #39
        bne -
        lda colours+20          ; and the new column's colour
        sta COLRAM+800+39
        ldx #0                  ; row 21
-       lda COLRAM+840+1,x
        sta COLRAM+840,x
        inx
        cpx #39
        bne -
        lda colours+21          ; and the new column's colour
        sta COLRAM+840+39
        ldx #0                  ; row 22
-       lda COLRAM+880+1,x
        sta COLRAM+880,x
        inx
        cpx #39
        bne -
        lda colours+22          ; and the new column's colour
        sta COLRAM+880+39
        ldx #0                  ; row 23
-       lda COLRAM+920+1,x
        sta COLRAM+920,x
        inx
        cpx #39
        bne -
        lda colours+23          ; and the new column's colour
        sta COLRAM+920+39
colbotx rts

; ---- the tiles: for tile t, entry t its left cells, entry 16 + t its right
; ones; 0 sky, 1 stars, 2 wall, 3 ground, 4 earth, 5 water, 6 deep,
; 7 fall, 8 belt, 9 fire, 10 ladder, 11 girder, 12 gem
; the top cells' codes, tiles 0-15
tiletop !byte $20, $51, $40, $41, $42, $43, $44, $45 ; left cells
        !byte $46, $48, $4a, $4c, $4d, $00, $00, $00
        !byte $20, $20, $40, $41, $42, $43, $44, $45 ; right cells
        !byte $46, $48, $4b, $4c, $4e, $00, $00, $00
; the bottom cells' codes
tilebot !byte $20, $20, $40, $42, $42, $44, $44, $45 ; left cells
        !byte $47, $49, $4a, $20, $4f, $00, $00, $00
        !byte $20, $52, $40, $42, $42, $44, $44, $45 ; right cells
        !byte $47, $49, $4b, $20, $50, $00, $00, $00
; the top cells' colours
tilecol !byte 1, 1, 2, 5, 9, 14, 6, 3 ; left cells
        !byte 15, 7, 8, 10, 13, 0, 0, 0
        !byte 1, 1, 2, 5, 9, 14, 6, 3 ; right cells
        !byte 15, 7, 8, 10, 13, 0, 0, 0
; the bottom cells' colours
        !byte 1, 1, 2, 9, 9, 6, 6, 3 ; left cells
        !byte 12, 2, 8, 1, 13, 0, 0, 0
        !byte 1, 15, 2, 9, 9, 6, 6, 3 ; right cells
        !byte 12, 2, 8, 1, 13, 0, 0, 0

; ---- the map: 64 columns of 12 tiles, column after column, from the top
maplo   !byte <(map), <(map+12), <(map+24), <(map+36), <(map+48)
        !byte <(map+60), <(map+72), <(map+84), <(map+96), <(map+108)
        !byte <(map+120), <(map+132), <(map+144), <(map+156), <(map+168)
        !byte <(map+180), <(map+192), <(map+204), <(map+216), <(map+228)
        !byte <(map+240), <(map+252), <(map+264), <(map+276), <(map+288)
        !byte <(map+300), <(map+312), <(map+324), <(map+336), <(map+348)
        !byte <(map+360), <(map+372), <(map+384), <(map+396), <(map+408)
        !byte <(map+420), <(map+432), <(map+444), <(map+456), <(map+468)
        !byte <(map+480), <(map+492), <(map+504), <(map+516), <(map+528)
        !byte <(map+540), <(map+552), <(map+564), <(map+576), <(map+588)
        !byte <(map+600), <(map+612), <(map+624), <(map+636), <(map+648)
        !byte <(map+660), <(map+672), <(map+684), <(map+696), <(map+708)
        !byte <(map+720), <(map+732), <(map+744), <(map+756)
maphi   !byte >(map), >(map+12), >(map+24), >(map+36), >(map+48)
        !byte >(map+60), >(map+72), >(map+84), >(map+96), >(map+108)
        !byte >(map+120), >(map+132), >(map+144), >(map+156), >(map+168)
        !byte >(map+180), >(map+192), >(map+204), >(map+216), >(map+228)
        !byte >(map+240), >(map+252), >(map+264), >(map+276), >(map+288)
        !byte >(map+300), >(map+312), >(map+324), >(map+336), >(map+348)
        !byte >(map+360), >(map+372), >(map+384), >(map+396), >(map+408)
        !byte >(map+420), >(map+432), >(map+444), >(map+456), >(map+468)
        !byte >(map+480), >(map+492), >(map+504), >(map+516), >(map+528)
        !byte >(map+540), >(map+552), >(map+564), >(map+576), >(map+588)
        !byte >(map+600), >(map+612), >(map+624), >(map+636), >(map+648)
        !byte >(map+660), >(map+672), >(map+684), >(map+696), >(map+708)
        !byte >(map+720), >(map+732), >(map+744), >(map+756)
map     !byte 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4 ; column 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 2, 2, 2, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 1, 0, 0, 0, 11, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 12, 11, 10, 10, 10, 10, 10, 3, 4
        !byte 0, 0, 0, 0, 11, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4 ; column 8
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 5, 6
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 6
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 6
        !byte 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 2, 2, 2, 2, 2, 2, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4 ; column 16
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 8, 0, 3, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 0, 8, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 8, 0, 3, 4
        !byte 1, 0, 0, 11, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 12, 11, 0, 0, 0, 11, 0, 0, 3, 4
        !byte 0, 0, 0, 11, 0, 0, 12, 11, 0, 0, 3, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 11, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4 ; column 24
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 9, 4
        !byte 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 9, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 2, 2, 2, 2, 2, 2, 3, 4
        !byte 0, 1, 0, 0, 0, 11, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 11, 10, 10, 10, 10, 3, 4
        !byte 0, 0, 0, 0, 12, 11, 0, 0, 0, 0, 3, 4 ; column 32
        !byte 0, 0, 0, 0, 0, 11, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 2, 2, 2, 2, 2, 2, 3, 4
        !byte 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 9, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 9, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 8, 0, 0, 3, 4
        !byte 0, 0, 0, 11, 0, 0, 0, 8, 0, 0, 3, 4 ; column 40
        !byte 0, 0, 12, 11, 0, 0, 0, 8, 0, 0, 3, 4
        !byte 1, 0, 0, 11, 0, 0, 0, 8, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 3, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4 ; column 48
        !byte 0, 0, 0, 0, 11, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 12, 11, 10, 10, 10, 10, 10, 3, 4
        !byte 0, 0, 0, 0, 11, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 3, 4
        !byte 1, 0, 0, 0, 0, 2, 2, 2, 2, 2, 3, 4 ; column 56
        !byte 0, 0, 0, 0, 7, 7, 7, 7, 7, 7, 5, 6
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 6
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 6
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
        !byte 1, 0, 0, 0, 0, 0, 0, 0, 2, 2, 3, 4
        !byte 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 3, 4
