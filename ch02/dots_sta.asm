; dots_sta.asm -- chapter 2: black and white, both with STA.
; The screen is switched off, so the whole frame is border. The loop takes
; 15 cycles.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts: nothing else runs
        lda #$0b                ; the screen off: bit 4 of CTRL1 is 0
        sta CTRL1
loop    lda #0                  ; 2 cycles
        sta BORDER              ; 4 cycles
        lda #1                  ; 2 cycles
        sta BORDER              ; 4 cycles
        jmp loop                ; 3 cycles
