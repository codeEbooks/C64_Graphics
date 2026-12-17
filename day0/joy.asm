; joy.asm -- day 0: a control held from power-on. The border is 5 green
; while joystick 2's fire button is up and 2 red while it is down; the five
; bits of the port are shown as screen codes on row 0 (0 = pressed).
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #$7f
        sta CIA1ICR
loop    lda CIA1PRA
        ldx #5                  ; 5 green: fire up
        and #%00010000
        bne +
        ldx #2                  ; 2 red: fire down
+       stx BORDER
        lda CIA1PRA
        ldy #4
-       lsr
        pha
        lda #$30                ; screen code '0'
        adc #0                  ; + the bit, from the carry
        sta SCREEN,y
        pla
        dey
        bpl -
        jmp loop
