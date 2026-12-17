; tsprites.asm -- chapter 22: timer.asm with eight sprites over lines 101-121,
; and a longer slide
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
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
CYC     = 63                    ; cycles in a line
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
        ldx #14                 ; eight sprites, one on top of the other
-       lda #100
        sta SP0Y,x
        lda #24
        sta SP0X,x
        dex
        dex
        bpl -
        ldx #7                  ; all of them from block 13, $0340...
-       lda #13
        sta SCREEN+$3f8,x
        lda #12                 ; ...in grey
        sta SP0COL,x
        dex
        bpl -
        lda #$ff                ; and block 13 solid
        ldx #62
-       sta $0340,x
        dex
        bpl -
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
        ldx #8                  ; 47 cycles: the count in step with the line
d1      dex
        bne d1
        nop
        nop
        nop
        sta TA_CTRL             ; the timer starts: never stopped again
        lda #$ff                ; the sprites on: after sync, which wants none
        sta SPENA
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
        sbc TA_LO               ; ...less the count now: the cycles late, 0-17
        sta slide+1             ; the branch's offset
slide   bpl slide+2             ; 3 cycles, into the slide...
        !byte $a9, $a9, $a9, $a9, $a9, $a9, $a9, $a9 ; LDA #$A9...
        !byte $a9, $a9, $a9, $a9, $a9, $a9, $a9, $a9
        !byte $a5, $ea          ; LDA $EA, or NOP: 19 to 2 cycles
fixed                           ; the same cycle, every time
        ldx #9                  ; to cycle 40 of the next line
d2      dex
        bne d2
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
d3      dey
        bne d3
        jmp * + 3               ; 3 cycles: to the next instruction
fine    cpx RASTER              ; one cycle earlier in each line, until
        bne found               ; it looks just after the line changes
        inx
        ldy #10                 ; 62 cycles a turn
d4      dey
        bne d4
        jmp fine
found   txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
wait    ldx #11                 ; 63 cycles a turn: one line
d5      dex
        bne d5
        nop
        dey
        bne wait
        rts
