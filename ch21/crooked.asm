; crooked.asm -- chapter 21: a delay calibrated on free lines, with the screen on.
; From line 0, 34 bands of colour, each 8 lines of 63 cycles long:
; a store to the border and the background, then a delay that makes 504
; cycles in all, as if every line gave the processor all its 63
!cpu 6510
!source "vic.inc"
!source "stub.inc"
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        jsr page                ; spaces: the window shows the background
        lda #12
        sta BORDER
        sta BACKGROUND
        lda #$1b                ; the screen on
        sta CTRL1
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
frame   bit CTRL1               ; wait for the lower half of the frame...
        bpl frame
-       bit CTRL1               ; ...then for line 0
        bmi -
go      ldx #0
        jmp band
        !align $ff, 0, $ea      ; the loop in one page: no branch crosses one
band    lda colours,x           ; 4 cycles: the band's colour
        sta BORDER              ; 4
        sta BACKGROUND          ; 4
        ldy #96                 ; 2
-       dey                     ; 5 x 96 - 1 = 479
        bne -
        nop                     ; 2
        nop                     ; 2
        inx                     ; 2
        cpx #34                 ; 2
        bne band                ; 3: 504 cycles, 8 lines of 63
        lda #12                 ; the rest of the frame grey
        sta BORDER
        sta BACKGROUND
        jmp frame
!if >band != >* { !error "the loop leaves its page" }
colours !byte 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1
        !byte 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1
        !byte 0, 1

; ---- page: black on white, a grey border, a space in every cell
page    lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$15                ; the screen at $0400, set 1 of the ROM
        sta MEMPTR
        lda #1                  ; 1 white paper
        sta BACKGROUND
        lda #12                 ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20                ; a space in every cell...
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and 0 black ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        rts
