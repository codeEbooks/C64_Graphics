; tables.asm -- appendix B: detect.inc names the chip, and the program copies
; its entry of every table of timing.inc to RESULT, where capB.py reads it
!cpu 6510
!source "vic.inc"
!source "stub.inc"
RESULT  = $c000                 ; free RAM

start   sei                     ; detect wants the interrupts off
        lda #0                  ; and no sprites
        sta SPENA
        jsr detect              ; A: the chip, 0-3
        sta RESULT
        tax
        lda tmlinelo,x
        sta RESULT + 1
        lda tmlinehi,x
        sta RESULT + 2
        lda tmlastlo,x
        sta RESULT + 3
        lda tmlasthi,x
        sta RESULT + 4
        lda tmcycles,x
        sta RESULT + 5
        lda tmofflo,x
        sta RESULT + 6
        lda tmoffhi,x
        sta RESULT + 7
        lda tmonlo,x
        sta RESULT + 8
        lda tmonhi,x
        sta RESULT + 9
        lda tmeightlo,x
        sta RESULT + 10
        lda tmeighthi,x
        sta RESULT + 11
        lda tmoutlo,x
        sta RESULT + 12
        lda tmouthi,x
        sta RESULT + 13
        lda tmfbad,x
        sta RESULT + 14
        lda tmf8,x
        sta RESULT + 15
        lda tmfboth,x
        sta RESULT + 16
        txa                     ; eight bytes a chip
        asl
        asl
        asl
        tax
        ldy #0
copy    lda tmsprite,x
        sta RESULT + 17,y
        inx
        iny
        cpy #8
        bne copy
done    nop                     ; capB.py reads RESULT here
idle    jmp idle
!source "detect.inc"
!source "timing.inc"
