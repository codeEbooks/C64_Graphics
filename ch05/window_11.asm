; window_11.asm -- chapter 5: the window with RSEL = 1, CSEL = 1.
; 25 rows, 40 columns. Every cell holds a reverse space,
; white and black like a chessboard, so the border's edges show which
; cells it covers. YSCROLL 3 and XSCROLL 0, as after power-on.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #12                 ; the border grey
        sta BORDER
        lda #0                  ; the paper black
        sta BACKGROUND
        ldx #0
-       lda #$a0                ; a reverse space in every cell
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #<COLRAM            ; the ink: white and black like a chessboard
        sta $fb
        lda #>COLRAM
        sta $fc
        ldx #0                  ; X: the row
crow    txa
        and #1
        ldy #0
ccell   eor #1                  ; the other colour
        sta ($fb),y
        iny
        cpy #40
        bne ccell
        clc
        lda $fb
        adc #40
        sta $fb
        bcc +
        inc $fc
+       inx
        cpx #25
        bne crow
        lda #$1b                ; DEN 1, RSEL 1, YSCROLL 3
        sta CTRL1
        lda #$c8                ; CSEL 1, XSCROLL 0
        sta CTRL2
        jmp *
