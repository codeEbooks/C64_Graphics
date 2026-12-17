; box_small.asm -- chapter 5: the same frame, the window at 38 x 24.
; The frame is drawn round rows 0-24 and columns 0-39 with the line
; characters of the upper-case set; RSEL 0, CSEL 0, YSCROLL 3, XSCROLL 0.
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
        ldx #37                 ; the top and bottom edges
-       lda #$40
        sta SCREEN+1,x
        sta SCREEN+961,x
        dex
        bpl -
        lda #<(SCREEN+40)       ; the left and right edges
        sta $fb
        lda #>(SCREEN+40)
        sta $fc
        ldx #23
-       ldy #0
        lda #$5d
        sta ($fb),y
        ldy #39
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
        sta SCREEN+39
        lda #$6d
        sta SCREEN+960
        lda #$7d
        sta SCREEN+999
        lda #$13                ; RSEL 0, YSCROLL 3
        sta CTRL1
        lda #$c0                ; CSEL 0, XSCROLL 0
        sta CTRL2
        jmp *
