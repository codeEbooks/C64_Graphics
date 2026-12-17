; ruler.asm -- day 0: where the 320 x 200 window falls in a photograph.
; Border 0 black, background 1 white, screen cleared: the white rectangle is
; the window, and meas_day0.py finds its corners.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0
        sta BORDER
        lda #1
        sta BACKGROUND
        lda #$20                ; screen code 32: a space
        ldx #0
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        jmp *
