; sky.asm -- chapter 23: a sky and a sea for a game screen.
; Multicolour characters. The background colour changes on every line: a sky
; that grows lighter to the hills, a sea that grows darker to the bottom.
; BG1 and BG2, the colours every cell shares, are written on the last line of
; each row for the row below: green and grey for the hills, white and cyan
; for the sea. They change only under the beach, whose last line uses neither.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

SYNCLINE = 248
TOPLINE  = 40

LINES    = 192                  ; rows 0 to 23: lines 51 to 242

!macro bad_line {               ; 20 cycles for the processor, 43 for the chip
        lda colours,x           ; 4
        sta BACKGROUND          ; 4: cycle 4
        inx                     ; 2
        nop                     ; stopped from cycle 12 to 54
        nop
        nop
        nop
        nop
}

!macro normal_line {            ; 63 cycles
        lda colours,x           ; 4
        sta BACKGROUND          ; 4: cycle 4
        inx                     ; 2
        ldy #10                 ; 53: the line is 63
-       dey
        bne -
        nop
}

!macro last_line {              ; 63 cycles: the shared colours for the next row
        lda colours,x           ; 4
        sta BACKGROUND          ; 4: cycle 4
        lda shared1,x           ; 4
        sta BG1                 ; 4: cycle 12
        lda shared2,x           ; 4
        sta BG2                 ; 4: cycle 20, on the screen: this line
        inx                     ; 2   must not use BG2 where it changes
        ldy #5                  ; 32: the line is 63
-       dey
        bne -
        nop
        nop
        nop
        cpx #LINES              ; 2: then bne, 3
}

start   sei
        ldx #0                  ; the screen and its colours, from the files
-       lda screen,x
        sta SCREEN,x
        lda screen + 250,x
        sta SCREEN + 250,x
        lda screen + 500,x
        sta SCREEN + 500,x
        lda screen + 750,x
        sta SCREEN + 750,x
        lda colour,x
        sta COLRAM,x
        lda colour + 250,x
        sta COLRAM + 250,x
        lda colour + 500,x
        sta COLRAM + 500,x
        lda colour + 750,x
        sta COLRAM + 750,x
        inx
        cpx #250
        bne -
        lda #$18                ; screen at $0400, characters at $2000
        sta MEMPTR
        lda #$1b                ; screen on, 25 rows, YSCROLL 3: the bad lines
        sta CTRL1               ; are 51, 59, 67 ... 243
        lda #$d8
        sta CTRL2
        lda #0
        sta BORDER
        sta BACKGROUND
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle 19
        ldx #0                  ; 2
        ldy #133                ; the first write: line 51, cycle 4, a bad line
d38     dey
        bne d38
        jmp * + 3               ; 3 cycles: to the next instruction
row     +bad_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +last_line
        bne row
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
d39     dey
        bne d39
        jmp * + 3               ; 3 cycles: to the next instruction
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d40     dey
        bne d40
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
wait    ldx #11                 ; 63 cycles a turn: one line
d41     dex
        bne d41
        nop
        dey
        bne wait
        rts

!align 255, 0                   ; a table must not cross a page
colours
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 4, 6, 4, 6, 4, 4
        !byte 4, 4, 4, 4, 4, 4, 4, 4, 14, 4, 14, 4, 14, 14, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 3, 14, 3, 14, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 7, 3, 7, 3, 7, 7
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 1, 7, 1, 7
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 14, 3, 14, 3, 14, 14
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 4, 14
        !byte 4, 14, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4
        !byte 4, 4, 4, 4, 6, 4, 6, 4, 6, 6, 6, 6, 6, 6, 6, 6
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6
colours_end
!align 255, 0                   ; a table must not cross a page
shared1
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
shared1_end
!align 255, 0                   ; a table must not cross a page
shared2
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
shared2_end
screen  !binary "sky_screen.bin"
colour  !binary "sky_colour.bin"
* = $2000
        !binary "sky_chars.bin"

!if >frame != >loop_end {
        !error "the loop crosses a page: a branch would take a cycle more" }
