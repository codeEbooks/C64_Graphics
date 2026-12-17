; stars.asm -- chapter 28: three layers of stars moving left: two of
; characters, a pixel every other frame and a pixel a frame, whose glyphs move
; the star, and one of sprites, three pixels a frame
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
GLYPHS  = $3400                 ; the stars' glyphs, codes $80-$9f
frames  = $02                   ; one more each frame
ptr     = $fb                   ; a pointer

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
        sta frames
        ldx #0                  ; the screen empty; a colour for each row
-       lda #32
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        ldx #39
-       lda #12
        sta COLRAM,x
        lda #1
        sta COLRAM+40,x
        lda #12
        sta COLRAM+80,x
        lda #1
        sta COLRAM+120,x
        lda #12
        sta COLRAM+160,x
        lda #1
        sta COLRAM+200,x
        lda #12
        sta COLRAM+240,x
        lda #1
        sta COLRAM+280,x
        lda #12
        sta COLRAM+320,x
        lda #1
        sta COLRAM+360,x
        lda #12
        sta COLRAM+400,x
        lda #1
        sta COLRAM+440,x
        lda #12
        sta COLRAM+480,x
        lda #1
        sta COLRAM+520,x
        lda #12
        sta COLRAM+560,x
        lda #1
        sta COLRAM+600,x
        lda #12
        sta COLRAM+640,x
        lda #1
        sta COLRAM+680,x
        lda #12
        sta COLRAM+720,x
        lda #1
        sta COLRAM+760,x
        lda #12
        sta COLRAM+800,x
        lda #1
        sta COLRAM+840,x
        lda #12
        sta COLRAM+880,x
        lda #1
        sta COLRAM+920,x
        lda #12
        sta COLRAM+960,x
        dex
        bmi +
        jmp -                   ; too far for a branch
+       ldx #31                 ; each star's code in its cell
-       lda rowlo,x
        sta ptr
        lda rowhi,x
        sta ptr+1
        ldy column,x
        txa
        ora #$80
        sta (ptr),y
        dex
        bpl -
        lda #240                ; the near stars: eight sprites
        ldx #7
-       sta SCREEN+$3f8,x
        dex
        bpl -
        ldx #7
        lda #7
-       sta SP0COL,x
        dex
        bpl -
        ldx #14                 ; their Y
        ldy #7
-       lda spy,y
        sta SP0Y,x
        dex
        dex
        dey
        bpl -
        jsr flyby               ; their X
        lda #$ff
        sta SPENA
        lda #$1b                ; screen on, 25 rows
        sta CTRL1
        lda #$c8                ; hires, 40 columns, XSCROLL 0
        sta CTRL2
        lda #$1c                ; SCREEN, our set at $3000
        sta MEMPTR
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

; ---- line 251: once a frame, the stars a pixel left: the far ones
; every other frame, the near ones every frame, the sprites three pixels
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
        lda frames
        and #1
        bne +
        ldx #15                 ; the far stars, 0-15
        jsr layer
+       ldx #31                 ; the near stars, 16-31
        jsr layer
        jsr flyby
        jsr moveby
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- stars x down to x - 15 a pixel left: the glyph's byte shifted; when
; the pixel falls off the left edge, the star moves a cell left and starts
; again from the cell's right edge
layer   txa
        sec
        sbc #16
        sta last
next    ldy line,x              ; the byte of the star's glyph
        lda GLYPHS,y
        asl                     ; its pixel one to the left
        bcc same                ; still in the cell
        lda rowlo,x             ; out of it: the star a cell left
        sta ptr
        lda rowhi,x
        sta ptr+1
        ldy column,x
        lda #32
        sta (ptr),y             ; a space where it was
        dey
        bpl +
        ldy #39                 ; round from column 0 to 39
+       tya
        sta column,x
        txa
        ora #$80
        sta (ptr),y             ; the star there
        ldy line,x
        lda #1                  ; its pixel at the cell's right edge
same    sta GLYPHS,y
        dex
        cpx last
        bne next
        rts
last    !byte 0

; ---- the sprites three pixels left, round 0-503
moveby  ldx #7
-       lda spxlo,x
        sec
        sbc #3
        sta spxlo,x
        lda spxhi,x
        sbc #0
        bpl +
        lda spxlo,x             ; below 0: + 504
        clc
        adc #<504
        sta spxlo,x
        lda #>504
+       sta spxhi,x
        dex
        bpl -
        rts

; ---- the sprites' X into the VIC-II: eight low bytes and the ninth bits
flyby   ldx #7                  ; sprite 7 first: its bit ends in bit 7
-       txa
        asl
        tay
        lda spxlo,x
        sta SP0X,y
        lda spxhi,x
        lsr
        rol msb
        dex
        bpl -
        lda msb
        sta MSIGX
        rts
msb     !byte 0
rowlo   !byte <SCREEN+0, <SCREEN+400, <SCREEN+160, <SCREEN+800, <SCREEN+160
        !byte <SCREEN+800, <SCREEN+880, <SCREEN+400, <SCREEN+0, <SCREEN+880
        !byte <SCREEN+720, <SCREEN+80, <SCREEN+400, <SCREEN+640, <SCREEN+720
        !byte <SCREEN+720, <SCREEN+440, <SCREEN+280, <SCREEN+200, <SCREEN+360
        !byte <SCREEN+760, <SCREEN+920, <SCREEN+680, <SCREEN+760, <SCREEN+840
        !byte <SCREEN+40, <SCREEN+40, <SCREEN+920, <SCREEN+920, <SCREEN+120
        !byte <SCREEN+680, <SCREEN+200
rowhi   !byte >SCREEN+0, >SCREEN+400, >SCREEN+160, >SCREEN+800, >SCREEN+160
        !byte >SCREEN+800, >SCREEN+880, >SCREEN+400, >SCREEN+0, >SCREEN+880
        !byte >SCREEN+720, >SCREEN+80, >SCREEN+400, >SCREEN+640, >SCREEN+720
        !byte >SCREEN+720, >SCREEN+440, >SCREEN+280, >SCREEN+200, >SCREEN+360
        !byte >SCREEN+760, >SCREEN+920, >SCREEN+680, >SCREEN+760, >SCREEN+840
        !byte >SCREEN+40, >SCREEN+40, >SCREEN+920, >SCREEN+920, >SCREEN+120
        !byte >SCREEN+680, >SCREEN+200
column  !byte 30, 21, 28, 0, 21, 15, 34, 33, 9, 6, 28, 14, 17, 1, 25, 14
        !byte 21, 23, 3, 27, 4, 26, 33, 28, 16, 25, 20, 1, 5, 35, 17, 17
line    !byte 1, 14, 21, 25, 39, 43, 49, 60 ; 8 x star + glyph row
        !byte 65, 76, 81, 91, 103, 105, 117, 126
        !byte 129, 138, 148, 157, 167, 175, 176, 184
        !byte 193, 203, 211, 222, 226, 233, 240, 251
spxlo   !byte <43, <84, <148, <209, <268, <356, <400, <472
spxhi   !byte >43, >84, >148, >209, >268, >356, >400, >472
spy     !byte 126, 192, 92, 155, 223, 105, 179, 69

!if * > $2fff { !error "the code reaches the character set" }
; ---- the character set at $3000: a space at $20 and the stars' glyphs, one
; pixel each
        * = $3000
        !fill $400, 0
        !byte $00, $40, $00, $00, $00, $00, $00, $00 ; star 0
        !byte $00, $00, $00, $00, $00, $00, $01, $00 ; star 1
        !byte $00, $00, $00, $00, $00, $01, $00, $00 ; star 2
        !byte $00, $10, $00, $00, $00, $00, $00, $00 ; star 3
        !byte $00, $00, $00, $00, $00, $00, $00, $40 ; star 4
        !byte $00, $00, $00, $04, $00, $00, $00, $00 ; star 5
        !byte $00, $40, $00, $00, $00, $00, $00, $00 ; star 6
        !byte $00, $00, $00, $00, $10, $00, $00, $00 ; star 7
        !byte $00, $02, $00, $00, $00, $00, $00, $00 ; star 8
        !byte $00, $00, $00, $00, $01, $00, $00, $00 ; star 9
        !byte $00, $80, $00, $00, $00, $00, $00, $00 ; star 10
        !byte $00, $00, $00, $01, $00, $00, $00, $00 ; star 11
        !byte $00, $00, $00, $00, $00, $00, $00, $01 ; star 12
        !byte $00, $08, $00, $00, $00, $00, $00, $00 ; star 13
        !byte $00, $00, $00, $00, $00, $10, $00, $00 ; star 14
        !byte $00, $00, $00, $00, $00, $00, $01, $00 ; star 15
        !byte $00, $08, $00, $00, $00, $00, $00, $00 ; star 16
        !byte $00, $00, $02, $00, $00, $00, $00, $00 ; star 17
        !byte $00, $00, $00, $00, $20, $00, $00, $00 ; star 18
        !byte $00, $00, $00, $00, $00, $10, $00, $00 ; star 19
        !byte $00, $00, $00, $00, $00, $00, $00, $04 ; star 20
        !byte $00, $00, $00, $00, $00, $00, $00, $08 ; star 21
        !byte $04, $00, $00, $00, $00, $00, $00, $00 ; star 22
        !byte $20, $00, $00, $00, $00, $00, $00, $00 ; star 23
        !byte $00, $20, $00, $00, $00, $00, $00, $00 ; star 24
        !byte $00, $00, $00, $04, $00, $00, $00, $00 ; star 25
        !byte $00, $00, $00, $02, $00, $00, $00, $00 ; star 26
        !byte $00, $00, $00, $00, $00, $00, $01, $00 ; star 27
        !byte $00, $00, $08, $00, $00, $00, $00, $00 ; star 28
        !byte $00, $01, $00, $00, $00, $00, $00, $00 ; star 29
        !byte $02, $00, $00, $00, $00, $00, $00, $00 ; star 30
        !byte $00, $00, $00, $08, $00, $00, $00, $00 ; star 31
        * = $3c00
        !binary "star.bin"      ; block 240, made by tools/sprites.py
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte
