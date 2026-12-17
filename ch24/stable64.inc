; stable64.inc -- chapter 22: the stable raster, the timer method, kept for the
; chapters after it. Counted for the 6567R56A:
; 64 cycles a line, 262 lines a frame.
;
;   !source "stable64.inc"    near the top: it holds only symbols and macros
;   jsr stable_init     once, with the interrupts off, no sprites and no bad
;                       line in lines SYNCLINE to the end of the frame and 0 to
;                       TOPLINE (sync's rules): starts CIA 1's timer A, one line
;                       long, in step with the lines. Never stop it again.
;   +stable za, zx      the first thing a raster handler does. It keeps A in za
;                       and X in zx (two zero-page bytes), and the instruction
;                       after it starts in cycle STABLE_CYCLE of the handler's
;                       line, every time, as long as the handler began no more
;                       than STABLE_SLIDE + 1 cycles after the earliest
;   +stable_code        once, anywhere after start: stable_init and sync
;   STABLE_SLIDE        8 unless set before the !source: one cycle more of
;                       lateness for every byte more, and one cycle later
TA_LO   = $dc04                 ; CIA 1, timer A
TA_HI   = $dc05
TA_CTRL = $dc0e
CYC     = 64                    ; cycles in a line
TOPLINE = 40                    ; sync returns in this line...
SYNCLINE = 248                  ; ...after waiting from this one
!ifndef STABLE_SLIDE { STABLE_SLIDE = 8 }
STABLE_CYCLE = 34 + STABLE_SLIDE   ; from 1, as chapter 21 counts

!macro stable .za, .zx {
        sta .za                 ; 3: A kept...
        stx .zx                 ; 3: ...and X
        lda #CYC-1              ; the timer's count for the earliest handler...
        sec
        sbc TA_LO               ; ...less the count now: the cycles late
        sta .slide+1            ; the branch's offset
.slide  bpl .slide+2            ; 3 cycles, into the slide...
        !fill STABLE_SLIDE, $a9 ; LDA #$A9...
        !byte $a5, $ea          ; LDA $EA, or NOP
.fixed                          ; the same cycle, every time
        !if >.slide != >.fixed { !error "the slide crosses a page" }
}

!macro stable_code {
stable_init
        jsr sync                ; line TOPLINE, cycle 19: the same every time
        lda #CYC-1              ; timer A counts CYC - 1 ... 0: one line
        sta TA_LO
        lda #0
        sta TA_HI
        lda #%00010001          ; load the latch, start, continuous, count cycles
        ldx #9                  ; 48 cycles: the count in step with the line
sd1     dex
        bne sd1
        nop
        sta TA_CTRL             ; the timer starts: never stopped again
        rts

; ---------------------------------------------------------------------------
; sync: the stable wait (chapter 22), counted for NTSC: 64 cycles a line,
; 262 lines a frame. Returns in line TOPLINE of the next frame, at the same
; cycle every time. Interrupts off, no sprites, no bad lines from line
; SYNCLINE to the end of the frame, nor from line 0 to TOPLINE.
!align 255, 0
sync    lda #SYNCLINE
-       cmp RASTER              ; wait for the line: up to 6 cycles late
        bne -
        ldx #SYNCLINE + 1       ; the line the next look should see
        ldy #10                 ; the next look comes 63 cycles after this one
sd2     dey
        bne sd2
        nop
        nop
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #9                  ; 63 cycles a turn
sd3     dey
        bne sd3
        nop
        nop
        nop
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #46
        tay
wait    ldx #11                 ; 64 cycles a turn: one line
sd4     dex
        bne sd4
        jmp * + 3               ; 3 cycles: to the next instruction
        dey
        bne wait
        rts
}
