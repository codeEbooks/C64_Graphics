; screens.asm -- chapter 6: the sixteen screens of bank 0. Every kilobyte
; it can write gets a label, "screen at $hhhh " over and over: $0400 and
; $1000-$3c00 (under $1000-$1fff, the RAM that the VIC-II does not see in
; bank 0). $0000, $0800 (this program) and $0c00 keep what they hold.
; Then $D018 takes the sixteen screens in turn, one every eight frames,
; with the characters of the ROM at $1000. From `go` on, nothing in the
; RAM changes: the loop uses the registers alone.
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
        lda #12                 ; the border
        sta BORDER
        lda #1                  ; the background
        sta BACKGROUND
        ldx #0
        lda #0                  ; the ink: every place of Color RAM
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$300,x
        inx
        bne -
        ldx #0                  ; the label of every kilobyte in the list
kb      lda kbs,x
        beq go                  ; 0 ends the list
        stx $04
        jsr fillkb
        ldx $04
        inx
        bne kb
go      ldx #0                  ; the step: screen X, at X kilobytes
step    txa
        asl
        asl
        asl
        asl
        ora #$05                ; the characters: $1000, the ROM
        sta MEMPTR
        ldy #8                  ; 8 frames
wait    bit CTRL1               ; wait for the lower half of a frame...
        bpl wait
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        dey
        bne wait
        inx
        cpx #16
        bne step
        ldx #0                  ; and round again
        beq step

; ---- fillkb: the kilobyte at A x 256, the label written 64 times
fillkb  sta $fc
        lsr                     ; the address, in hexadecimal, into the label
        lsr
        lsr
        lsr
        tax
        lda hexdig,x
        sta label+11
        lda $fc
        and #$0f
        tax
        lda hexdig,x
        sta label+12
        lda #0
        sta $fb
        lda #4                  ; four pages
        sta $02
--      ldy #0
-       tya
        and #$0f                ; the label is 16 characters long
        tax
        lda label,x
        sta ($fb),y
        iny
        bne -
        inc $fc
        dec $02
        bne --
        rts

label   !scr "screen at $hh00 "
hexdig  !scr "0123456789abcdef"
kbs     !byte $04, $10, $14, $18, $1c, $20, $24, $28, $2c, $30, $34, $38, $3c, 0
