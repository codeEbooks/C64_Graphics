; coarse.asm -- chapter 26: a town moving left, one pixel a frame; every
; eighth frame the screen a character left, 975 bytes copied row by row with a
; loop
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
        ldx #0                  ; row 0
-       lda SCREEN+1,x
        sta SCREEN,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 1
-       lda SCREEN+40+1,x
        sta SCREEN+40,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 2
-       lda SCREEN+80+1,x
        sta SCREEN+80,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 3
-       lda SCREEN+120+1,x
        sta SCREEN+120,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 4
-       lda SCREEN+160+1,x
        sta SCREEN+160,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 5
-       lda SCREEN+200+1,x
        sta SCREEN+200,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 6
-       lda SCREEN+240+1,x
        sta SCREEN+240,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 7
-       lda SCREEN+280+1,x
        sta SCREEN+280,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 8
-       lda SCREEN+320+1,x
        sta SCREEN+320,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 9
-       lda SCREEN+360+1,x
        sta SCREEN+360,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 10
-       lda SCREEN+400+1,x
        sta SCREEN+400,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 11
-       lda SCREEN+440+1,x
        sta SCREEN+440,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 12
-       lda SCREEN+480+1,x
        sta SCREEN+480,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 13
-       lda SCREEN+520+1,x
        sta SCREEN+520,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 14
-       lda SCREEN+560+1,x
        sta SCREEN+560,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 15
-       lda SCREEN+600+1,x
        sta SCREEN+600,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 16
-       lda SCREEN+640+1,x
        sta SCREEN+640,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 17
-       lda SCREEN+680+1,x
        sta SCREEN+680,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 18
-       lda SCREEN+720+1,x
        sta SCREEN+720,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 19
-       lda SCREEN+760+1,x
        sta SCREEN+760,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 20
-       lda SCREEN+800+1,x
        sta SCREEN+800,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 21
-       lda SCREEN+840+1,x
        sta SCREEN+840,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 22
-       lda SCREEN+880+1,x
        sta SCREEN+880,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 23
-       lda SCREEN+920+1,x
        sta SCREEN+920,x
        inx
        cpx #39
        bne -
        ldx #0                  ; row 24
-       lda SCREEN+960+1,x
        sta SCREEN+960,x
        inx
        cpx #39
        bne -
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
