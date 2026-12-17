; sidepal.asm -- chapter 25: the side border open on lines 51-246, with a loop
; counted for the 6569: one line, 63 cycles, a turn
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
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #0                  ; the ghost byte: the open border shows white
        sta $3fff
        jmp gopal               ; the 6569's kernel, whatever the chip

; ---- the 6569: 63 cycles a line, 312 lines
!align 255, 0
gopal   jsr syncpal             ; line 40, cycle 19
        lda #$0b                ; DEN off before line 48: no bad lines
        sta CTRL1
        lda #$1b                ; DEN on...
        ldx #124                ; 621 cycles
d1      dex
        bne d1
        jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        sta CTRL1               ; ...in line 50: line 51 opens the window
        ldy #196                ; 196 lines
        ldx #14                 ; 73 cycles
d2      dex
        bne d2
        nop
        !fill 4, $ea            ; 4 NOPs: 8 cycles
looppal dec CTRL2               ; 38 columns in cycle 56...
        inc CTRL2               ; ...and 40 again
        !fill 23, $ea           ; 46 cycles: 63 a turn, one line
        dey
        bne looppal
!if >looppal != >* { !error "the loop crosses a page" }
        jmp gopal               ; sync waits from line 248
; ---------------------------------------------------------------------------
; syncpal: the stable wait (chapter 22), counted for PAL: 63 cycles a line,
; 312 lines a frame. Returns in line TOPLINE of the next frame, at the same
; cycle every time. Interrupts off, no sprites, no bad lines from line
; SYNCLINE to the end of the frame, nor from line 0 to TOPLINE.
!align 255, 0
syncpal lda #SYNCLINE
-       cmp RASTER              ; wait for the line: up to 6 cycles late
        bne -
        ldx #SYNCLINE + 1       ; the line the next look should see
        ldy #10                 ; the next look comes 62 cycles after this one
d3      dey
        bne d3
        jmp * + 3               ; 3 cycles: to the next instruction
finepal cpx RASTER              ; one cycle earlier in each line, until
        bne foundpal            ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d4      dey
        bne d4
        jmp finepal
foundpal txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
waitpal ldx #11                 ; 63 cycles a turn: one line
d5      dex
        bne d5
        nop
        dey
        bne waitpal
        rts
SYNCLINE = 248
TOPLINE = 40
