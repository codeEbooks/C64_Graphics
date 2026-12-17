; greydot.asm -- chapter 25: black and white lines, written in a different
; cycle in each band: where an 8565's grey dots fall
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white window
        sta BACKGROUND
        ldx #0                  ; the screen: spaces in black
-       lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #$15                ; the screen at $0400, the ROM's capitals
        sta MEMPTR
        lda #$0b                ; screen off: no bad lines
        sta CTRL1
        lda #6                  ; blue above and below the bands
        sta BORDER
frame   jsr sync                ; line 40, cycle 19
        ldx #0                  ; X: black
        ldy #1                  ; Y: white
        lda #6                  ; A: blue
; band 0: the colour written in cycle 4
        !fill 744, $ea          ; 744 NOPs: 1488 cycles
        stx BORDER              ; line 64, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 65, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 66, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 67, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 68, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 69, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 70, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 71, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 72, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 73, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 74, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 75, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 76, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 77, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 78, cycle 4
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 79, cycle 4
; band 1: the colour written in cycle 12
        jmp * + 3               ; 3 cycles
        !fill 32, $ea           ; 32 NOPs: 64 cycles
        stx BORDER              ; line 80, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 81, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 82, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 83, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 84, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 85, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 86, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 87, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 88, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 89, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 90, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 91, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 92, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 93, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 94, cycle 12
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 95, cycle 12
; band 2: the colour written in cycle 13
        !fill 30, $ea           ; 30 NOPs: 60 cycles
        stx BORDER              ; line 96, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 97, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 98, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 99, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 100, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 101, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 102, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 103, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 104, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 105, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 106, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 107, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 108, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 109, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 110, cycle 13
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 111, cycle 13
; band 3: the colour written in cycle 14
        !fill 30, $ea           ; 30 NOPs: 60 cycles
        stx BORDER              ; line 112, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 113, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 114, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 115, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 116, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 117, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 118, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 119, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 120, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 121, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 122, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 123, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 124, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 125, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 126, cycle 14
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 127, cycle 14
; band 4: the colour written in cycle 15
        !fill 30, $ea           ; 30 NOPs: 60 cycles
        stx BORDER              ; line 128, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 129, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 130, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 131, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 132, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 133, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 134, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 135, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 136, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 137, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 138, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 139, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 140, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 141, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 142, cycle 15
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 143, cycle 15
; band 5: the colour written in cycle 30
        !fill 37, $ea           ; 37 NOPs: 74 cycles
        stx BORDER              ; line 144, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 145, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 146, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 147, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 148, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 149, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 150, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 151, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 152, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 153, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 154, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 155, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 156, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 157, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 158, cycle 30
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 159, cycle 30
; band 6: the colour written in cycle 60
        jmp * + 3               ; 3 cycles
        !fill 43, $ea           ; 43 NOPs: 86 cycles
        stx BORDER              ; line 160, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 161, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 162, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 163, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 164, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 165, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 166, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 167, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 168, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 169, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 170, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 171, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 172, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 173, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 174, cycle 60
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 175, cycle 60
; band 7: the colour written in cycle 61
        !fill 30, $ea           ; 30 NOPs: 60 cycles
        stx BORDER              ; line 176, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 177, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 178, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 179, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 180, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 181, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 182, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 183, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 184, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 185, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 186, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 187, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 188, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 189, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 190, cycle 61
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 191, cycle 61
; band 8: the colour written in cycle 62
        !fill 30, $ea           ; 30 NOPs: 60 cycles
        stx BORDER              ; line 192, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 193, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 194, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 195, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 196, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 197, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 198, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 199, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 200, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 201, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 202, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 203, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 204, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 205, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        stx BORDER              ; line 206, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 28, $ea           ; 28 NOPs: 56 cycles
        sty BORDER              ; line 207, cycle 62
        jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
        sta BORDER              ; blue again, in cycle 10
        jmp frame               ; sync waits from line 248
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
d1      dey
        bne d1
        jmp * + 3               ; 3 cycles: to the next instruction
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d2      dey
        bne d2
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
wait    ldx #11                 ; 63 cycles a turn: one line
d3      dex
        bne d3
        nop
        dey
        bne wait
        rts
SYNCLINE = 248
TOPLINE = 40
