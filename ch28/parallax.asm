; parallax.asm -- chapter 28: three bands moving left at three speeds, a pixel
; every four frames, every two and every frame: each band its own XSCROLL, set
; by a raster split, and its own copy
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
MAPS    = $4000                 ; the bands' maps: 25 rows of 64 cells
frames  = $02                   ; one more each frame
x0      = $03                   ; XSCROLL of each band
x1      = $04
x2      = $05
col0    = $06                   ; each band's map column at the
col1    = $07                   ; screen's column 0
col2    = $08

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
        lda #BORDER_COLOUR      ; a light grey border...
        sta BORDER
        lda #0                  ; ...round black
        sta BACKGROUND
        lda #0
        sta SPENA               ; no sprites
        sta frames
        sta col0                ; the maps from their column 0
        sta col1
        sta col2
        lda #0                  ; XSCROLL at the start: no two bands step together
        sta x0
        lda #0
        sta x1
        lda #0
        sta x2
        ldx #39                 ; 25 rows: the maps' columns 0-39, the colours
-       lda MAPS,x
        sta SCREEN,x
        lda #12
        sta COLRAM,x
        lda MAPS+64,x
        sta SCREEN+40,x
        lda #12
        sta COLRAM+40,x
        lda MAPS+128,x
        sta SCREEN+80,x
        lda #12
        sta COLRAM+80,x
        lda MAPS+192,x
        sta SCREEN+120,x
        lda #12
        sta COLRAM+120,x
        lda MAPS+256,x
        sta SCREEN+160,x
        lda #12
        sta COLRAM+160,x
        lda MAPS+320,x
        sta SCREEN+200,x
        lda #12
        sta COLRAM+200,x
        lda MAPS+384,x
        sta SCREEN+240,x
        lda #12
        sta COLRAM+240,x
        lda MAPS+448,x
        sta SCREEN+280,x
        lda #12
        sta COLRAM+280,x
        lda MAPS+512,x
        sta SCREEN+320,x
        lda #5
        sta COLRAM+320,x
        lda MAPS+576,x
        sta SCREEN+360,x
        lda #5
        sta COLRAM+360,x
        lda MAPS+640,x
        sta SCREEN+400,x
        lda #5
        sta COLRAM+400,x
        lda MAPS+704,x
        sta SCREEN+440,x
        lda #5
        sta COLRAM+440,x
        lda MAPS+768,x
        sta SCREEN+480,x
        lda #5
        sta COLRAM+480,x
        lda MAPS+832,x
        sta SCREEN+520,x
        lda #5
        sta COLRAM+520,x
        lda MAPS+896,x
        sta SCREEN+560,x
        lda #5
        sta COLRAM+560,x
        lda MAPS+960,x
        sta SCREEN+600,x
        lda #2
        sta COLRAM+600,x
        lda MAPS+1024,x
        sta SCREEN+640,x
        lda #2
        sta COLRAM+640,x
        lda MAPS+1088,x
        sta SCREEN+680,x
        lda #2
        sta COLRAM+680,x
        lda MAPS+1152,x
        sta SCREEN+720,x
        lda #2
        sta COLRAM+720,x
        lda MAPS+1216,x
        sta SCREEN+760,x
        lda #2
        sta COLRAM+760,x
        lda MAPS+1280,x
        sta SCREEN+800,x
        lda #5
        sta COLRAM+800,x
        lda MAPS+1344,x
        sta SCREEN+840,x
        lda #9
        sta COLRAM+840,x
        lda MAPS+1408,x
        sta SCREEN+880,x
        lda #9
        sta COLRAM+880,x
        lda MAPS+1472,x
        sta SCREEN+920,x
        lda #9
        sta COLRAM+920,x
        lda MAPS+1536,x
        sta SCREEN+960,x
        lda #9
        sta COLRAM+960,x
        dex
        bmi +
        jmp -                   ; too far for a branch
+       lda #$1b                ; screen on, 25 rows, YSCROLL 3: rows from line 51
        sta CTRL1
        lda #$1c                ; SCREEN, our set at $3000
        sta MEMPTR
        lda x0
        ora #$c0                ; hires, 38 columns
        sta CTRL2
        lda #<irq               ; the frame's interrupt
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing
nmi     rti

; ---- line 251: once a frame, each band moved, the top band's XSCROLL
; set, and a band's copy when it makes its coarse step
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
        lda frames              ; band 0: a pixel every four frames
        and #3
        bne band1
        dec x0                  ; the band one pixel left
        bpl band1
        lda #7
        sta x0
        inc col0                ; its coarse step: a cell left, a new column
        jsr copy0
band1   lda frames              ; band 1: a pixel every two frames
        and #1
        bne band2
        dec x1                  ; the band one pixel left
        bpl band2
        lda #7
        sta x1
        inc col1                ; its coarse step: a cell left, a new column
        jsr copy1
band2   nop                     ; band 2: a pixel a frame
        dec x2                  ; the band one pixel left
        bpl moved
        lda #7
        sta x2
        inc col2                ; its coarse step: a cell left, a new column
        jsr copy2
moved   lda x0                  ; the top band's XSCROLL, for the next frame
        ora #$c0
        sta CTRL2
        lda #<split1            ; line 113: the second band
        sta $fffe
        lda #>split1
        sta $ffff
        lda #113
        sta RASTER
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- line 113: band 1's XSCROLL, in the right border of line 114, the line
; before its first bad line, 115
split1  pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        lda x1
        ora #$c0
        tax
        lda #114
-       cmp RASTER              ; line 114...
        bne -
        ldy #10                 ; ...its right border
-       dey
        bne -
set1    stx CTRL2
        lda #<split2            ; line 169: the third band
        sta $fffe
        lda #>split2
        sta $ffff
        lda #169
        sta RASTER
        pla
        tay
        pla
        tax
        pla
        rti

; ---- line 169: band 2's XSCROLL, in the right border of line 170, the line
; before its first bad line, 171
split2  pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        lda x2
        ora #$c0
        tax
        lda #170
-       cmp RASTER              ; line 170...
        bne -
        ldy #10                 ; ...its right border
-       dey
        bne -
set2    stx CTRL2
        lda #<irq               ; the frame's interrupt again
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        pla
        tay
        pla
        tax
        pla
        rti

; ---- band 0, rows 0-7: a cell left, in place, from the left, the beam
; past them; then the map's next column into column 39
copy0   ldx #0
-       lda SCREEN+1,x          ; row 0
        sta SCREEN,x
        lda SCREEN+41,x
        sta SCREEN+40,x
        lda SCREEN+81,x
        sta SCREEN+80,x
        lda SCREEN+121,x
        sta SCREEN+120,x
        lda SCREEN+161,x
        sta SCREEN+160,x
        lda SCREEN+201,x
        sta SCREEN+200,x
        lda SCREEN+241,x
        sta SCREEN+240,x
        lda SCREEN+281,x
        sta SCREEN+280,x
        inx
        cpx #39
        bne -
        lda col0                ; the map's column at screen column 39
        clc
        adc #39
        and #63
        tay
        lda MAPS,y
        sta SCREEN+39
        lda MAPS+64,y
        sta SCREEN+79
        lda MAPS+128,y
        sta SCREEN+119
        lda MAPS+192,y
        sta SCREEN+159
        lda MAPS+256,y
        sta SCREEN+199
        lda MAPS+320,y
        sta SCREEN+239
        lda MAPS+384,y
        sta SCREEN+279
        lda MAPS+448,y
        sta SCREEN+319
copy0x  rts

; ---- band 1, rows 8-14: a cell left, in place, from the left, the beam
; past them; then the map's next column into column 39
copy1   ldx #0
-       lda SCREEN+321,x        ; row 8
        sta SCREEN+320,x
        lda SCREEN+361,x
        sta SCREEN+360,x
        lda SCREEN+401,x
        sta SCREEN+400,x
        lda SCREEN+441,x
        sta SCREEN+440,x
        lda SCREEN+481,x
        sta SCREEN+480,x
        lda SCREEN+521,x
        sta SCREEN+520,x
        lda SCREEN+561,x
        sta SCREEN+560,x
        inx
        cpx #39
        bne -
        lda col1                ; the map's column at screen column 39
        clc
        adc #39
        and #63
        tay
        lda MAPS+512,y
        sta SCREEN+359
        lda MAPS+576,y
        sta SCREEN+399
        lda MAPS+640,y
        sta SCREEN+439
        lda MAPS+704,y
        sta SCREEN+479
        lda MAPS+768,y
        sta SCREEN+519
        lda MAPS+832,y
        sta SCREEN+559
        lda MAPS+896,y
        sta SCREEN+599
copy1x  rts

; ---- band 2, rows 15-24: a cell left, in place, from the left, the beam
; past them; then the map's next column into column 39
copy2   ldx #0
-       lda SCREEN+601,x        ; row 15
        sta SCREEN+600,x
        lda SCREEN+641,x
        sta SCREEN+640,x
        lda SCREEN+681,x
        sta SCREEN+680,x
        lda SCREEN+721,x
        sta SCREEN+720,x
        lda SCREEN+761,x
        sta SCREEN+760,x
        lda SCREEN+801,x
        sta SCREEN+800,x
        lda SCREEN+841,x
        sta SCREEN+840,x
        lda SCREEN+881,x
        sta SCREEN+880,x
        lda SCREEN+921,x
        sta SCREEN+920,x
        lda SCREEN+961,x
        sta SCREEN+960,x
        inx
        cpx #39
        bne -
        lda col2                ; the map's column at screen column 39
        clc
        adc #39
        and #63
        tay
        lda MAPS+960,y
        sta SCREEN+639
        lda MAPS+1024,y
        sta SCREEN+679
        lda MAPS+1088,y
        sta SCREEN+719
        lda MAPS+1152,y
        sta SCREEN+759
        lda MAPS+1216,y
        sta SCREEN+799
        lda MAPS+1280,y
        sta SCREEN+839
        lda MAPS+1344,y
        sta SCREEN+879
        lda MAPS+1408,y
        sta SCREEN+919
        lda MAPS+1472,y
        sta SCREEN+959
        lda MAPS+1536,y
        sta SCREEN+999
copy2x  rts

!if * > $2fff { !error "the code reaches the character set" }
; ---- the character set at $3000: a space at $20, chapter 9's tiles at
; $40-$57, the bands' glyphs at $60-$67
        * = $3000
        !fill $200, 0
        !binary "tiles.bin"     ; 24 glyphs
        !fill $3300 - *, 0
        !binary "bands.bin"     ; 8 glyphs
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte

; ---- the bands' maps: 25 rows of 64 cells, made by gen28.py
        * = $4000
        !binary "skyline.bin"   ; 1,600 bytes
