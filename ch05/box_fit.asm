; box_fit.asm -- chapter 5: a frame round 38 x 24 cells, the screen scrolled by 7 and 7.
; The frame is drawn round rows 0-23 and columns 0-37 with the line
; characters of the upper-case set; RSEL 0, CSEL 0, YSCROLL 7, XSCROLL 7.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #14                 ; light blue border, blue paper: the colours of power-on
        sta BORDER
        lda #6
        sta BACKGROUND
        ldx #0
-       lda #$20                ; spaces everywhere, light blue ink
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #1                  ; white ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        ldx #35                 ; the top and bottom edges
-       lda #$40
        sta SCREEN+1,x
        sta SCREEN+921,x
        dex
        bpl -
        lda #<(SCREEN+40)       ; the left and right edges
        sta $fb
        lda #>(SCREEN+40)
        sta $fc
        ldx #22
-       ldy #0
        lda #$5d
        sta ($fb),y
        ldy #37
        sta ($fb),y
        clc
        lda $fb
        adc #40
        sta $fb
        bcc +
        inc $fc
+       dex
        bne -
        lda #$70                ; the four corners
        sta SCREEN
        lda #$6e
        sta SCREEN+37
        lda #$6d
        sta SCREEN+920
        lda #$7d
        sta SCREEN+957
        lda #$17                ; RSEL 0, YSCROLL 7
        sta CTRL1
        lda #$c7                ; CSEL 0, XSCROLL 7
        sta CTRL2
        jmp *
