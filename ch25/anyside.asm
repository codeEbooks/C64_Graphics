; anyside.asm -- chapter 25: the side border open on lines 51-246 on any of
; four chips: detect.inc, then the chip's own kernel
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
        jsr detect              ; A: the chip, 0-4
        cmp #4                  ; one of the four?
        bcc +
        lda #2                  ; no: a red border, and nothing more
        sta BORDER
hold    jmp hold
+       asl                     ; two bytes an address
        tax
        lda kernels,x           ; the chip's kernel...
        sta $fb
        lda kernels+1,x
        sta $fc
        jmp ($00fb)             ; ...and never back
kernels !word gopal, gor8, gor56, godrean ; 6569, 6567R8, 6567R56A, 6572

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

; ---- the 6567R8: 65 cycles a line, 263 lines
!align 255, 0
gor8    jsr syncr8              ; line 40, cycle 19
        lda #$0b                ; DEN off before line 48: no bad lines
        sta CTRL1
        lda #$1b                ; DEN on...
        ldx #128                ; 641 cycles
d6      dex
        bne d6
        jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        sta CTRL1               ; ...in line 50: line 51 opens the window
        ldy #196                ; 196 lines
        ldx #15                 ; 76 cycles
d7      dex
        bne d7
        jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
loopr8  dec CTRL2               ; 38 columns in cycle 56...
        inc CTRL2               ; ...and 40 again
        !fill 24, $ea           ; 48 cycles: 65 a turn, one line
        dey
        bne loopr8
!if >loopr8 != >* { !error "the loop crosses a page" }
        jmp gor8                ; sync waits from line 248
; ---------------------------------------------------------------------------
; syncr8: the stable wait (chapter 22), counted for NTSC: 65 cycles a line,
; 263 lines a frame. Returns in line TOPLINE of the next frame, at the same
; cycle every time. Interrupts off, no sprites, no bad lines from line
; SYNCLINE to the end of the frame, nor from line 0 to TOPLINE.
!align 255, 0
syncr8  lda #SYNCLINE
-       cmp RASTER              ; wait for the line: up to 6 cycles late
        bne -
        ldx #SYNCLINE + 1       ; the line the next look should see
        ldy #11                 ; the next look comes 64 cycles after this one
d8      dey
        bne d8
finer8  cpx RASTER              ; one cycle earlier in each line, until
        bne foundr8             ; it looks just after the line changes
        inx
        ldy #10                 ; 64 cycles a turn
d9      dey
        bne d9
        nop
        jmp finer8
foundr8 txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #47
        tay
waitr8  ldx #11                 ; 65 cycles a turn: one line
d10     dex
        bne d10
        nop
        nop
        dey
        bne waitr8
        rts

; ---- the 6567R56A: 64 cycles a line, 262 lines
!align 255, 0
gor56   jsr syncr56             ; line 40, cycle 19
        lda #$0b                ; DEN off before line 48: no bad lines
        sta CTRL1
        lda #$1b                ; DEN on...
        ldx #126                ; 631 cycles
d11     dex
        bne d11
        jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        sta CTRL1               ; ...in line 50: line 51 opens the window
        ldy #196                ; 196 lines
        ldx #14                 ; 75 cycles
d12     dex
        bne d12
        nop
        nop
        jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
loopr56 dec CTRL2               ; 38 columns in cycle 56...
        inc CTRL2               ; ...and 40 again
        jmp * + 3               ; 47 cycles: 64 a turn, one line
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        dey
        bne loopr56
!if >loopr56 != >* { !error "the loop crosses a page" }
        jmp gor56               ; sync waits from line 248
; ---------------------------------------------------------------------------
; syncr56: the stable wait (chapter 22), counted for NTSC: 64 cycles a line,
; 262 lines a frame. Returns in line TOPLINE of the next frame, at the same
; cycle every time. Interrupts off, no sprites, no bad lines from line
; SYNCLINE to the end of the frame, nor from line 0 to TOPLINE.
!align 255, 0
syncr56 lda #SYNCLINE
-       cmp RASTER              ; wait for the line: up to 6 cycles late
        bne -
        ldx #SYNCLINE + 1       ; the line the next look should see
        ldy #10                 ; the next look comes 63 cycles after this one
d13     dey
        bne d13
        nop
        nop
finer56 cpx RASTER              ; one cycle earlier in each line, until
        bne foundr56            ; it looks just after the line changes
        inx
        ldy #9                  ; 63 cycles a turn
d14     dey
        bne d14
        nop
        nop
        nop
        jmp finer56
foundr56 txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #46
        tay
waitr56 ldx #11                 ; 64 cycles a turn: one line
d15     dex
        bne d15
        jmp * + 3               ; 3 cycles: to the next instruction
        dey
        bne waitr56
        rts

; ---- the 6572: 65 cycles a line, 312 lines
!align 255, 0
godrean jsr syncdrean           ; line 40, cycle 19
        lda #$0b                ; DEN off before line 48: no bad lines
        sta CTRL1
        lda #$1b                ; DEN on...
        ldx #128                ; 641 cycles
d16     dex
        bne d16
        jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        sta CTRL1               ; ...in line 50: line 51 opens the window
        ldy #196                ; 196 lines
        ldx #15                 ; 76 cycles
d17     dex
        bne d17
        jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
loopdrean dec CTRL2             ; 38 columns in cycle 56...
        inc CTRL2               ; ...and 40 again
        !fill 24, $ea           ; 48 cycles: 65 a turn, one line
        dey
        bne loopdrean
!if >loopdrean != >* { !error "the loop crosses a page" }
        jmp godrean             ; sync waits from line 248
; ---------------------------------------------------------------------------
; syncdrean: the stable wait (chapter 22), counted for PAL-N: 65 cycles a line,
; 312 lines a frame. Returns in line TOPLINE of the next frame, at the same
; cycle every time. Interrupts off, no sprites, no bad lines from line
; SYNCLINE to the end of the frame, nor from line 0 to TOPLINE.
!align 255, 0
syncdrean lda #SYNCLINE
-       cmp RASTER              ; wait for the line: up to 6 cycles late
        bne -
        ldx #SYNCLINE + 1       ; the line the next look should see
        ldy #11                 ; the next look comes 64 cycles after this one
d18     dey
        bne d18
finedrean cpx RASTER              ; one cycle earlier in each line, until
        bne founddrean          ; it looks just after the line changes
        inx
        ldy #10                 ; 64 cycles a turn
d19     dey
        bne d19
        nop
        jmp finedrean
founddrean txa                     ; X: the line we are in. Lines to wait:
        eor #$ff                ; (lines in a frame - X) + TOPLINE
        sec
        adc #96
        tay
waitdrean ldx #11                 ; 65 cycles a turn: one line
d20     dex
        bne d20
        nop
        nop
        dey
        bne waitdrean
        rts
SYNCLINE = 248
TOPLINE = 40

!source "detect.inc"            ; the routine to keep: code
