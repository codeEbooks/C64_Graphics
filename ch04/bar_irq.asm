; bar_irq.asm -- chapter 4: the bar of bar.asm, with the interrupts left on.
; Wait for line 150, change the border and the background to white,
; wait for line 170, change them back; and again, for ever.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   nop                     ; the interrupts stay on
bar_on  lda RASTER              ; the line, low eight bits
        cmp #150
        bne bar_on              ; not yet: read it again
        lda #1                  ; the bar: white
        sta BORDER
        sta BACKGROUND
bar_off lda RASTER              ; the line, low eight bits
        cmp #170
        bne bar_off             ; not yet: read it again
        lda #14                 ; the colours of power-on
        sta BORDER
        lda #6
        sta BACKGROUND
        jmp bar_on
