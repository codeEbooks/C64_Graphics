; inline.asm -- chapter 23: colour changes within a line.
; Three colours in A, X and Y, and twelve stores to the border, four cycles
; apart: stripes 32 pixels wide, as many as the screen shows. Band A is a
; loop of 63 cycles: the stripes stand still. Band B is the same loop with
; one cycle more: every line starts one cycle, eight pixels, later.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

SYNCLINE = 248
TOPLINE  = 40

count    = $fb                  ; zero page: lines left in the band

start   sei
        lda #$0b                ; screen off: no window, no bad lines
        sta CTRL1
!align 255, 0, $ea
frame   jsr sync                ; line TOPLINE, cycle 19
        lda #40                 ; 2
        sta count               ; 3
        ldy #247                ; band A: line 60, cycle 13
d33     dey
        bne d33
        nop
        nop
        lda #6                  ; 2: three colours
        ldx #10                 ; 2
        ldy #7                  ; 2
band_a  sta BORDER              ; 4: the first write, cycle 13
        stx BORDER              ; 4
        sty BORDER              ; 4
        sta BORDER              ; 4
        stx BORDER              ; 4
        sty BORDER              ; 4
        sta BORDER              ; 4
        stx BORDER              ; 4
        sty BORDER              ; 4
        sta BORDER              ; 4
        stx BORDER              ; 4
        sty BORDER              ; 4
        dec count               ; 5: cycles 58-62
        beq a_done              ; 2, or 3 when it jumps
        jmp * + 3               ; 63 cycles a turn
        nop
        jmp band_a              ; 3
a_done  lda #0                  ; 2
        sta BORDER              ; 4: black from cycle 8, off the screen
        lda #40                 ; 2
        sta count               ; 3
        ldy #249                ; band B: line 120, cycle 13
d34     dey
        bne d34
        nop
        nop
        lda #6                  ; 2: the colours again: the delay
        ldx #10                 ; 2  has used Y
        ldy #7                  ; 2
band_b  sta BORDER              ; 4: the first write, cycle 13
        stx BORDER              ; 4
        sty BORDER              ; 4
        sta BORDER              ; 4
        stx BORDER              ; 4
        sty BORDER              ; 4
        sta BORDER              ; 4
        stx BORDER              ; 4
        sty BORDER              ; 4
        sta BORDER              ; 4
        stx BORDER              ; 4
        sty BORDER              ; 4
        dec count               ; 5
        beq b_done              ; 2, or 3
        nop                     ; 64 cycles a turn: one too many
        nop
        nop
        jmp band_b              ; 3
b_done  lda #0
        sta BORDER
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
d35     dey
        bne d35
        jmp * + 3               ; 3 cycles: to the next instruction
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d36     dey
        bne d36
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
wait    ldx #11                 ; 63 cycles a turn: one line
d37     dex
        bne d37
        nop
        dey
        bne wait
        rts

!if >frame != >loop_end {
        !error "the loop crosses a page: a branch would take a cycle more" }
