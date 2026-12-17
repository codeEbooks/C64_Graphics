; kernal_ecm.asm -- chapter 10: ECM on the screen BASIC left. Five lines
; printed by the KERNAL's CHROUT in its own colours, then one bit set, as
; POKE 53265,PEEK(53265) OR 64 would set it. The interrupts stay on.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   ldx #0                  ; the lines, through CHROUT
print   lda lines,x
        beq printed
        jsr CHROUT
        inx
        bne print
printed lda CTRL1               ; ECM: bit 6 of $D011
        ora #%01000000
        sta CTRL1
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...and the VIC-II's registers
-       jmp -                   ; the picture stays on the screen
lines   !pet $93, "the kernal's own screen: colour 14", 13
        !pet 5, "this line is white: colour 1", 13, $9a
        !pet $12, "reversed: codes 128 and up", $92, 13
        !pet "shifted: GRAPHICS", 13
        !pet $12, "reversed and shifted: GRAPHICS", $92, 0
