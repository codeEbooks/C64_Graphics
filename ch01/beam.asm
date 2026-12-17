; beam.asm -- chapter 1: one moving dot, every 9 cycles a new colour.
; The screen is switched off, so the whole frame is border, and the loop
; adds one to the border colour every 9 cycles.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts: nothing else runs
        lda #$0b                ; the screen off: bit 4 of CTRL1 is 0
        sta CTRL1
loop    inc BORDER              ; 6 cycles
        jmp loop                ; 3 cycles
