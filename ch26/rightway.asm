; rightway.asm -- chapter 26: the town moving right, the copy made from the
; right, and the map's new column brought into cell 0 row by row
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
        jsr column              ; ...into screen column x
        inx
        cpx #40
        bne -
        lda #63                 ; the map's next column: 63, on the left
        sta mapidx
        lda #0                  ; XSCROLL 0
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
        inc scroll              ; one pixel further right
        lda scroll
        cmp #8
        bcs +                   ; past 7: the coarse step
        jmp fine
+       lda #0                  ; XSCROLL 0...
        sta scroll
        ora #$c0
        sta CTRL2               ; ...for the next frame
copy                            ; the screen a character right
        lda mapidx              ; the map's next column, on the left...
        tay
        lda maplo,y
        sta $fb
        lda maphi,y
        sta $fc
        ldy #0                  ; ...its row 0 first
        ldx #38                 ; row 0: cell x to cell x + 1, from the right
-       lda SCREEN,x
        sta SCREEN+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN
        iny
        ldx #38                 ; row 1: cell x to cell x + 1, from the right
-       lda SCREEN+40,x
        sta SCREEN+40+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+40
        iny
        ldx #38                 ; row 2: cell x to cell x + 1, from the right
-       lda SCREEN+80,x
        sta SCREEN+80+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+80
        iny
        ldx #38                 ; row 3: cell x to cell x + 1, from the right
-       lda SCREEN+120,x
        sta SCREEN+120+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+120
        iny
        ldx #38                 ; row 4: cell x to cell x + 1, from the right
-       lda SCREEN+160,x
        sta SCREEN+160+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+160
        iny
        ldx #38                 ; row 5: cell x to cell x + 1, from the right
-       lda SCREEN+200,x
        sta SCREEN+200+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+200
        iny
        ldx #38                 ; row 6: cell x to cell x + 1, from the right
-       lda SCREEN+240,x
        sta SCREEN+240+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+240
        iny
        ldx #38                 ; row 7: cell x to cell x + 1, from the right
-       lda SCREEN+280,x
        sta SCREEN+280+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+280
        iny
        ldx #38                 ; row 8: cell x to cell x + 1, from the right
-       lda SCREEN+320,x
        sta SCREEN+320+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+320
        iny
        ldx #38                 ; row 9: cell x to cell x + 1, from the right
-       lda SCREEN+360,x
        sta SCREEN+360+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+360
        iny
        ldx #38                 ; row 10: cell x to cell x + 1, from the right
-       lda SCREEN+400,x
        sta SCREEN+400+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+400
        iny
        ldx #38                 ; row 11: cell x to cell x + 1, from the right
-       lda SCREEN+440,x
        sta SCREEN+440+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+440
        iny
        ldx #38                 ; row 12: cell x to cell x + 1, from the right
-       lda SCREEN+480,x
        sta SCREEN+480+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+480
        iny
        ldx #38                 ; row 13: cell x to cell x + 1, from the right
-       lda SCREEN+520,x
        sta SCREEN+520+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+520
        iny
        ldx #38                 ; row 14: cell x to cell x + 1, from the right
-       lda SCREEN+560,x
        sta SCREEN+560+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+560
        iny
        ldx #38                 ; row 15: cell x to cell x + 1, from the right
-       lda SCREEN+600,x
        sta SCREEN+600+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+600
        iny
        ldx #38                 ; row 16: cell x to cell x + 1, from the right
-       lda SCREEN+640,x
        sta SCREEN+640+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+640
        iny
        ldx #38                 ; row 17: cell x to cell x + 1, from the right
-       lda SCREEN+680,x
        sta SCREEN+680+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+680
        iny
        ldx #38                 ; row 18: cell x to cell x + 1, from the right
-       lda SCREEN+720,x
        sta SCREEN+720+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+720
        iny
        ldx #38                 ; row 19: cell x to cell x + 1, from the right
-       lda SCREEN+760,x
        sta SCREEN+760+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+760
        iny
        ldx #38                 ; row 20: cell x to cell x + 1, from the right
-       lda SCREEN+800,x
        sta SCREEN+800+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+800
        iny
        ldx #38                 ; row 21: cell x to cell x + 1, from the right
-       lda SCREEN+840,x
        sta SCREEN+840+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+840
        iny
        ldx #38                 ; row 22: cell x to cell x + 1, from the right
-       lda SCREEN+880,x
        sta SCREEN+880+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+880
        iny
        ldx #38                 ; row 23: cell x to cell x + 1, from the right
-       lda SCREEN+920,x
        sta SCREEN+920+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+920
        iny
        ldx #38                 ; row 24: cell x to cell x + 1, from the right
-       lda SCREEN+960,x
        sta SCREEN+960+1,x
        dex
        bpl -
        lda ($fb),y             ; the new cell 0
        sta SCREEN+960
copied  dec mapidx              ; the map's column before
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
