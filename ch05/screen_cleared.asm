; screen_cleared.asm -- chapter 5: the screen on from line 30, off from line 100, every frame.
; The cells are the chessboard of window_11.asm.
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
        lda #$c8
        sta CTRL2
frame   lda #30                 ; line 30: DEN on
-       cmp RASTER
        bne -
        lda #$1b
        sta CTRL1
        lda #100                ; line 100: DEN off
-       cmp RASTER
        bne -
        lda #$0b
        sta CTRL1
        jmp frame
