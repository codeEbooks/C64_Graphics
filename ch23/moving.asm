; moving.asm -- chapter 23: three bars that move on a sine.
; The loop of bars.asm shows the table `buf`, and empties it behind itself:
; the 48 cycles it had to spare are enough. In the lines after it, the
; program draws the three bars of the next frame into the empty table, each
; where the sine says, and steps the sine on.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

SYNCLINE = 248
TOPLINE  = 40

H        = 160                  ; lines of the effect: 41 to 200
SPEED    = 2                    ; steps of the sine in a frame
phase    = $fb                  ; zero page: the step of the sine

!macro draw .bar, .length, .offset {
        lda phase               ; this bar's step: the frame's, plus an offset
        clc
        adc #.offset
        tay
        lda sine,y              ; the line where the bar begins
        tax
        ldy #0
-       lda .bar,y              ; copy the bar into the table: a bar drawn
        sta buf,x               ; later covers one drawn before
        inx
        iny
        cpy #.length
        bne -
}

start   sei
        lda #$0b                ; screen off: no window, no bad lines
        sta CTRL1
        lda #0                  ; an empty table to begin with
        ldx #H
-       sta buf - 1,x
        dex
        bne -
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle 19
        ldx #0                  ; 2
        ldy #7                  ; the first write: line 41, cycle 4
d15     dey
        bne d15
        jmp * + 3               ; 3 cycles: to the next instruction
line    lda buf,x               ; 4
        sta BORDER              ; 4: cycle 4
        lda #0                  ; 2
        sta buf,x               ; 5: the line is shown: empty it
        ldy #8                  ; 41 cycles: the line is 63
d16     dey
        bne d16
        inx                     ; 2
        cpx #H                  ; 2
        bne line                ; 3
loop_end
        +draw bar0, bar0_end - bar0, 0       ; blues
        +draw bar1, bar1_end - bar1, 85      ; warm
        +draw bar2, bar2_end - bar2, 170     ; greens
        lda phase               ; the next frame: the sine steps on
        clc
        adc #SPEED
        sta phase
drawn   jmp frame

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
d17     dey
        bne d17
        jmp * + 3               ; 3 cycles: to the next instruction
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d18     dey
        bne d18
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
wait    ldx #11                 ; 63 cycles a turn: one line
d19     dex
        bne d19
        nop
        dey
        bne wait
        rts

!align 255, 0                   ; a table must not cross a page
buf
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
buf_end
!align 255, 0                   ; a table must not cross a page
sine
        !byte 69, 71, 72, 74, 76, 77, 79, 81, 82, 84, 86, 87, 89, 91, 92, 94
        !byte 95, 97, 99, 100, 102, 103, 104, 106, 107, 109, 110, 111, 113, 114, 115, 117
        !byte 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 131, 132
        !byte 133, 133, 134, 135, 135, 136, 136, 136, 137, 137, 137, 137, 138, 138, 138, 138
        !byte 138, 138, 138, 138, 138, 137, 137, 137, 137, 136, 136, 136, 135, 135, 134, 133
        !byte 133, 132, 131, 131, 130, 129, 128, 127, 126, 125, 124, 123, 122, 121, 120, 119
        !byte 118, 117, 115, 114, 113, 111, 110, 109, 107, 106, 104, 103, 102, 100, 99, 97
        !byte 95, 94, 92, 91, 89, 87, 86, 84, 82, 81, 79, 77, 76, 74, 72, 71
        !byte 69, 67, 66, 64, 62, 61, 59, 57, 56, 54, 52, 51, 49, 47, 46, 44
        !byte 43, 41, 39, 38, 36, 35, 34, 32, 31, 29, 28, 27, 25, 24, 23, 21
        !byte 20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10, 9, 8, 7, 7, 6
        !byte 5, 5, 4, 3, 3, 2, 2, 2, 1, 1, 1, 1, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 3, 3, 4, 5
        !byte 5, 6, 7, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19
        !byte 20, 21, 23, 24, 25, 27, 28, 29, 31, 32, 34, 35, 36, 38, 39, 41
        !byte 43, 44, 46, 47, 49, 51, 52, 54, 56, 57, 59, 61, 62, 64, 66, 67
!align 255, 0                   ; a table must not cross a page
bar0
        !byte 6, 6, 14, 14, 3, 3, 1, 1, 3, 3, 14, 14, 6, 6
bar0_end
!align 255, 0                   ; a table must not cross a page
bar1
        !byte 9, 9, 2, 2, 8, 8, 10, 10, 7, 7, 1, 1, 7, 7, 10, 10
        !byte 8, 8, 2, 2, 9, 9
bar1_end
!align 255, 0                   ; a table must not cross a page
bar2
        !byte 11, 11, 5, 5, 13, 13, 1, 1, 13, 13, 5, 5, 11, 11
bar2_end

!if >frame != >loop_end {
        !error "the loop crosses a page: a branch would take a cycle more" }
