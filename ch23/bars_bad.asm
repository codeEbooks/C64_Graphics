; bars_bad.asm -- chapter 23: a bar added to the table, and the count of lines left as a number.
; The screen is off, so the whole frame is border and no line is a bad line.
; Every frame: wait for line TOPLINE with sync, then one line per turn of the
; loop, 63 cycles, writing the border colour from the table `colours`.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

SYNCLINE = 248
TOPLINE  = 40

start   sei
        lda #$0b                ; screen off: no window, no bad lines
        sta CTRL1
!align 255, 0, $ea              ; the loop must not cross a page
frame   jsr sync                ; line TOPLINE, cycle 19
        ldx #0                  ; 2
        ldy #7                  ; the first write: line 41, cycle 4
d10     dey
        bne d10
        jmp * + 3               ; 3 cycles: to the next instruction
line    lda colours,x           ; 4
        sta BORDER              ; 4: written in cycle 4, off the screen
        ldy #9                  ; 48 cycles: the line is 63
d11     dey
        bne d11
        nop
        inx                     ; 2
        cpx #126                ; 2: the lines of the table
        bne line                ; 3
        jmp frame
loop_end

; ---------------------------------------------------------------------------
; sync: the stable wait (chapter 22), counted for PAL: 63 cycles a line,
; 312 lines a frame. Returns in line TOPLINE of the next frame, at the same
; cycle every time. Interrupts off, no sprites, no bad lines from line
; SYNCLINE to the end of the frame, nor from line 0 to TOPLINE.
!align 255, 0
sync    lda #SYNCLINE
-       cmp RASTER              ; wait for the line: up to 6 cycles late
        bne -
        ldx #SYNCLINE + 1       ; the line the next look should see
        ldy #10                 ; the next look comes 62 cycles after this one
d12     dey
        bne d12
        jmp * + 3               ; 3 cycles: to the next instruction
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d13     dey
        bne d13
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
wait    ldx #11                 ; 63 cycles a turn: one line
d14     dex
        bne d14
        nop
        dey
        bne wait
        rts

!align 255, 0                   ; a table must not cross a page
colours
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 6, 6, 14, 14, 3, 3, 1, 1
        !byte 3, 3, 14, 14, 6, 6, 0, 0, 0, 0, 0, 0, 0, 0, 9, 9
        !byte 2, 2, 8, 8, 10, 10, 7, 7, 1, 1, 7, 7, 10, 10, 8, 8
        !byte 2, 2, 9, 9, 0, 0, 0, 0, 0, 0, 0, 0, 11, 11, 5, 5
        !byte 13, 13, 1, 1, 13, 13, 5, 5, 11, 11, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 11, 11, 12, 12, 15, 15, 1, 1, 15, 15, 12, 12, 11, 11
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 6, 6, 14, 14, 3, 3, 1, 1
        !byte 3, 3, 14, 14, 6, 6, 9, 9, 2, 2, 8, 8, 10, 10, 7, 7
        !byte 1, 1, 7, 7, 10, 10, 8, 8, 2, 2, 9, 9, 0, 0, 0, 0
        !byte 0, 0, 0, 0
colours_end

!if >frame != >loop_end {
        !error "the loop crosses a page: a branch would take a cycle more" }
