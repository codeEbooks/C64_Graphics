; full.asm -- chapter 23: border and background together: bars across the whole screen.
; The screen is on, and every eighth line is a bad line: the chip takes 43
; cycles of it (12 to 54), and the processor has 20. So the loop is written
; as the screen is: a row of eight lines, one bad and seven normal.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

SYNCLINE = 248
TOPLINE  = 40

LINES    = 192                  ; rows 0 to 23: lines 51 to 242

!macro bad_line {               ; 20 cycles for the processor, 43 for the chip
        lda colours,x           ; 4
        sta BORDER              ; 4: cycle 4
        sta BACKGROUND          ; 4: cycle 8
        inx                     ; 2
        nop                     ; stopped from cycle 12 to 54
        nop
        nop
}

!macro normal_line {            ; 63 cycles
        lda colours,x           ; 4
        sta BORDER              ; 4: cycle 4
        sta BACKGROUND          ; 4: cycle 8
        inx                     ; 2
        ldy #9                  ; 49: the line is 63
-       dey
        bne -
        jmp * + 3               ; 3 cycles: to the next instruction
}

!macro last_line {              ; 63 cycles, with the test of the row's end
        lda colours,x           ; 4
        sta BORDER              ; 4: cycle 4
        sta BACKGROUND          ; 4: cycle 8
        inx                     ; 2
        ldy #7                  ; 42: the line is 63
-       dey
        bne -
        nop
        nop
        nop
        cpx #LINES              ; 2: then beq and jmp, 5
}

start   sei
        ldx #0                  ; the screen: 1,000 characters, in black
-       lda text,x
        sta SCREEN,x
        lda text + 250,x
        sta SCREEN + 250,x
        lda text + 500,x
        sta SCREEN + 500,x
        lda text + 750,x
        sta SCREEN + 750,x
        lda #0
        sta COLRAM,x
        sta COLRAM + 250,x
        sta COLRAM + 500,x
        sta COLRAM + 750,x
        inx
        cpx #250
        bne -
        lda #$1b                ; screen on, 25 rows, YSCROLL 3: the bad lines
        sta CTRL1               ; are 51, 59, 67 ... 243
        lda #$c8
        sta CTRL2
        lda #0
        sta BORDER
        sta BACKGROUND
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle 19
        ldx #0                  ; 2
        ldy #133                ; the first write: line 51, cycle 4, a bad line
d29     dey
        bne d29
        jmp * + 3               ; 3 cycles: to the next instruction
row     +bad_line               ; the first line of a row of characters
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +normal_line
        +last_line
        beq done                ; 2
        jmp row                 ; 3
done    lda #0                  ; the border black again, from
        sta BORDER              ; cycle 63 of line 242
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
d30     dey
        bne d30
        jmp * + 3               ; 3 cycles: to the next instruction
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d31     dey
        bne d31
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
wait    ldx #11                 ; 63 cycles a turn: one line
d32     dex
        bne d32
        nop
        dey
        bne wait
        rts

!align 255, 0                   ; a table must not cross a page
colours
        !byte 4, 4, 4, 14, 14, 14, 3, 3, 3, 1, 1, 1, 3, 3, 3, 14
        !byte 14, 14, 4, 4, 4, 8, 8, 8, 10, 10, 10, 7, 7, 7, 1, 1
        !byte 1, 7, 7, 7, 10, 10, 10, 8, 8, 8, 12, 12, 12, 5, 5, 5
        !byte 13, 13, 13, 1, 1, 1, 13, 13, 13, 5, 5, 5, 12, 12, 12, 12
        !byte 12, 12, 15, 15, 15, 1, 1, 1, 15, 15, 15, 12, 12, 12, 4, 4
        !byte 4, 14, 14, 14, 3, 3, 3, 1, 1, 1, 3, 3, 3, 14, 14, 14
        !byte 4, 4, 4, 8, 8, 8, 10, 10, 10, 7, 7, 7, 1, 1, 1, 7
        !byte 7, 7, 10, 10, 10, 8, 8, 8, 12, 12, 12, 5, 5, 5, 13, 13
        !byte 13, 1, 1, 1, 13, 13, 13, 5, 5, 5, 12, 12, 12, 12, 12, 12
        !byte 15, 15, 15, 1, 1, 1, 15, 15, 15, 12, 12, 12, 4, 4, 4, 14
        !byte 14, 14, 3, 3, 3, 1, 1, 1, 3, 3, 3, 14, 14, 14, 4, 4
        !byte 4, 8, 8, 8, 10, 10, 10, 7, 7, 7, 1, 1, 1, 7, 7, 7
colours_end
text
        !scr "row  0  lines  51- 58  bad line  51     "
        !scr "row  1  lines  59- 66  bad line  59     "
        !scr "row  2  lines  67- 74  bad line  67     "
        !scr "row  3  lines  75- 82  bad line  75     "
        !scr "row  4  lines  83- 90  bad line  83     "
        !scr "row  5  lines  91- 98  bad line  91     "
        !scr "row  6  lines  99-106  bad line  99     "
        !scr "row  7  lines 107-114  bad line 107     "
        !scr "row  8  lines 115-122  bad line 115     "
        !scr "row  9  lines 123-130  bad line 123     "
        !scr "row 10  lines 131-138  bad line 131     "
        !scr "row 11  lines 139-146  bad line 139     "
        !scr "row 12  lines 147-154  bad line 147     "
        !scr "row 13  lines 155-162  bad line 155     "
        !scr "row 14  lines 163-170  bad line 163     "
        !scr "row 15  lines 171-178  bad line 171     "
        !scr "row 16  lines 179-186  bad line 179     "
        !scr "row 17  lines 187-194  bad line 187     "
        !scr "row 18  lines 195-202  bad line 195     "
        !scr "row 19  lines 203-210  bad line 203     "
        !scr "row 20  lines 211-218  bad line 211     "
        !scr "row 21  lines 219-226  bad line 219     "
        !scr "row 22  lines 227-234  bad line 227     "
        !scr "row 23  lines 235-242  bad line 235     "
        !scr "row 24  lines 243-250  bad line 243     "

!if >frame != >loop_end {
        !error "the loop crosses a page: a branch would take a cycle more" }
