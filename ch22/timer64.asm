; timer64.asm -- chapter 22: timer.asm for the 6567R56A
; Counted for the 6567R56A: 64 cycles a line, 262 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
; ---- zero page: the chapter's own, from $30
za      = $30                   ; the handler keeps A here...
zx      = $31                   ; ...and X
next    = $32                   ; the line of the next event
count   = $33                   ; the main program's counter
ptr     = $fb                   ; the main program reads through it: $c000
TA_LO   = $dc04                 ; CIA 1, timer A
TA_HI   = $dc05
TA_CTRL = $dc0e
CYC     = 64                    ; cycles in a line
STEP    = 8                     ; an event every STEP lines
FIRST   = 56                    ; the first event's line...
LAST    = 240                   ; ...and the last
TOPLINE = 40                    ; sync returns in this line...
SYNCLINE = 248                  ; ...after waiting from this one
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites, for now
        sta SPENA
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white background
        sta BACKGROUND
        lda #$20                ; an empty screen: spaces
        ldx #0
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #$1b                ; screen on, YSCROLL 3: bad lines 51 ... 243
        sta CTRL1
        lda #$15                ; the screen at $0400, the ROM's set
        sta MEMPTR
        lda #<$c000             ; the main program's pointer
        sta ptr
        lda #>$c000
        sta ptr+1
        ldy #0                  ; and its Y: 0 for good
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<nmi               ; and through $FFFA for RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        jsr sync                ; line TOPLINE, cycle 19: the same every time
        lda #CYC-1              ; timer A counts CYC - 1 ... 0: one line
        sta TA_LO
        lda #0
        sta TA_HI
        lda #%00010001          ; load the latch, start, continuous, count cycles
        ldx #9                  ; 48 cycles: the count in step with the line
d1      dex
        bne d1
        nop
        sta TA_CTRL             ; the timer starts: never stopped again
        lda #FIRST              ; the first event: the low eight bits...
        sta next
        sta RASTER
        lda CTRL1
        and #$7f                ; ...and the ninth, bit 7 of $D011
        sta CTRL1
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting: a 1 written clears it
        cli                     ; the processor listens
hold    inc count               ; the main program: 5 cycles...
        ldx count               ; 3
        inc $c000,x             ; 7
        lda (ptr),y             ; 5
        jmp hold                ; 3: 23 cycles a turn

!align 255, 0, $ea               ; the handlers in one page
; ---- the handler
irq     sta za                  ; 3: the handler keeps A...
        stx zx                  ; 3: ...and X
        lda #CYC-1              ; the timer's count for the earliest handler...
        sec
        sbc TA_LO               ; ...less the count now: the cycles late, 0-9
        sta slide+1             ; the branch's offset
slide   bpl slide+2             ; 3 cycles, into the slide...
        !byte $a9, $a9, $a9, $a9, $a9, $a9, $a9, $a9 ; LDA #$A9...
        !byte $a5, $ea          ; LDA $EA, or NOP: 11 to 2 cycles
fixed                           ; the same cycle, every time
        ldx #10                 ; to cycle 40 of the next line
d2      dex
        bne d2
        nop
        nop
        nop
        ldx #0                  ; black...
dash    stx BACKGROUND          ; ...from here...
        lda #1
        sta BACKGROUND          ; ...to here: 6 cycles, 48 pixels
        lda #1                  ; acknowledged
        sta IRR
        lda next                ; the next event, STEP lines on
        clc
        adc #STEP
        cmp #LAST+1             ; past the last...
        bcc +
        lda #FIRST              ; ...back to the first
+       sta next
        sta RASTER
        ldx zx
out     lda za
back    rti
nmi     rti                     ; RESTORE: back at once
!if >slide != >fixed { !error "the slide crosses a page" }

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
d3      dey
        bne d3
        nop
        nop
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #9                  ; 63 cycles a turn
d4      dey
        bne d4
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
d5      dex
        bne d5
        jmp * + 3               ; 3 cycles: to the next instruction
        dey
        bne wait
        rts
