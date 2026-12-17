; lines.asm -- day 0: which raster line is which row of a photograph.
; With the interrupts off, the loop waits for every new raster line and
; writes its number, AND 15, into the border colour. The border of row r of
; the photograph then carries (line of row r) AND 15, read from its right
; edge, after the write has landed.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #$7f                ; the CIA's timer interrupts off
        sta CIA1ICR
next    lda RASTER
-       cmp RASTER              ; wait until the line changes
        beq -
        lda RASTER
        and #15
        sta BORDER
        jmp next
