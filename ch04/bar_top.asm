; bar_top.asm -- chapter 4: the bar in the top border, with the ninth bit.
; Wait for line 18, change the border and the background to white,
; wait for line 30, change them back; and again, for ever.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts
bar_on  lda RASTER              ; the line, low eight bits
        cmp #18
        bne bar_on              ; not yet: read it again
        bit CTRL1               ; bit 7: the ninth bit of the line
        bmi bar_on              ; 1: this is line 18 + 256
        lda #1                  ; the bar: white
        sta BORDER
        sta BACKGROUND
bar_off lda RASTER              ; the line, low eight bits
        cmp #30
        bne bar_off             ; not yet: read it again
        bit CTRL1               ; bit 7: the ninth bit of the line
        bmi bar_off             ; 1: this is line 30 + 256
        lda #14                 ; the colours of power-on
        sta BORDER
        lda #6
        sta BACKGROUND
        jmp bar_on
