; cost.asm -- chapter 21: what an instruction costs. Each one runs between
; two readings of CIA 1's timer A, with the screen off and no sprites, so
; that nothing but the instruction comes between them; then the cycles
; are printed, the 8 of the two readings' own instructions taken away
!cpu 6510
!source "vic.inc"
!source "stub.inc"
TA_LO   = $dc04            ; CIA 1 timer A, low byte
TA_HI   = $dc05
TA_CTRL = $dc0e
t0      = $4000            ; the first reading of each instruction
t1      = $4040            ; the second

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #$0b                ; the screen off: no bad lines in the next frame
        sta CTRL1
        lda #$ff                ; timer A: from $ffff, again and again
        sta TA_LO
        sta TA_HI
        lda #%00010001          ; load the latch, start, continuous, count cycles
        sta TA_CTRL
        lda #<$c0ff             ; ($fb): the address for LDA ($fb),Y
        sta $fb
        lda #>$c0ff
        sta $fc
-       bit CTRL1               ; wait for the lower half of the frame...
        bpl -
-       bit CTRL1               ; ...then for line 0...
        bmi -
-       lda RASTER              ; ...and for line 64, after line $30
        cmp #64
        bcc -

; ---- 0: nothing
        lda TA_LO               ; the first reading...
        sta t0+0
        lda TA_LO               ; ...and the second
        sta t1+0

; ---- 1: nop
        lda TA_LO               ; the first reading...
        sta t0+1
        nop
        lda TA_LO               ; ...and the second
        sta t1+1

; ---- 2: lda #$00
        lda TA_LO               ; the first reading...
        sta t0+2
        lda #$00
        lda TA_LO               ; ...and the second
        sta t1+2

; ---- 3: lda $02
        lda TA_LO               ; the first reading...
        sta t0+3
        lda $02
        lda TA_LO               ; ...and the second
        sta t1+3

; ---- 4: lda $c000
        lda TA_LO               ; the first reading...
        sta t0+4
        lda $c000
        lda TA_LO               ; ...and the second
        sta t1+4

; ---- 5: lda $c000,x   x = 1
        ldx #1
        lda TA_LO               ; the first reading...
        sta t0+5
        lda $c000,x
        lda TA_LO               ; ...and the second
        sta t1+5

; ---- 6: lda $c0ff,x   x = 1
        ldx #1
        lda TA_LO               ; the first reading...
        sta t0+6
        lda $c0ff,x
        lda TA_LO               ; ...and the second
        sta t1+6

; ---- 7: sta $c000,x   x = 1
        ldx #1
        lda TA_LO               ; the first reading...
        sta t0+7
        sta $c000,x
        lda TA_LO               ; ...and the second
        sta t1+7

; ---- 8: lda ($fb),y   y = 0
        ldy #0
        lda TA_LO               ; the first reading...
        sta t0+8
        lda ($fb),y
        lda TA_LO               ; ...and the second
        sta t1+8

; ---- 9: lda ($fb),y   y = 1
        ldy #1
        lda TA_LO               ; the first reading...
        sta t0+9
        lda ($fb),y
        lda TA_LO               ; ...and the second
        sta t1+9

; ---- 10: inc $c000
        lda TA_LO               ; the first reading...
        sta t0+10
        inc $c000
        lda TA_LO               ; ...and the second
        sta t1+10

; ---- 11: inc $c000,x   x = 1
        ldx #1
        lda TA_LO               ; the first reading...
        sta t0+11
        inc $c000,x
        lda TA_LO               ; ...and the second
        sta t1+11

; ---- 12: bcc, not taken
        sec
        lda TA_LO               ; the first reading...
        sta t0+12
        bcc *+2
        lda TA_LO               ; ...and the second
        sta t1+12

; ---- 13: bcs, taken
        sec
        lda TA_LO               ; the first reading...
        sta t0+13
        bcs *+2
        lda TA_LO               ; ...and the second
        sta t1+13

; ---- 14: bcs, taken to a new page
        sec
        !align $ff, $f6, $ea    ; LDA, STA: the BCS lands on $xxfc
        lda TA_LO               ; the first reading...
        sta t0+14
cross   bcs far                 ; taken: from $xxfe to the next page
        !fill 4, $ea
far     lda TA_LO
!if >(cross + 2) = >far { !error "the branch crosses no page" }
        sta t1+14

; ---- 15: jmp
        lda TA_LO               ; the first reading...
        sta t0+15
        jmp *+3
        lda TA_LO               ; ...and the second
        sta t1+15

; ---- 16: jsr and rts
        lda TA_LO               ; the first reading...
        sta t0+16
        jsr sub
        lda TA_LO               ; ...and the second
        sta t1+16

; ---- 17: pha and pla
        lda TA_LO               ; the first reading...
        sta t0+17
        pha
        pla
        lda TA_LO               ; ...and the second
        sta t1+17

; ---- 18: sta $d020
        lda TA_LO               ; the first reading...
        sta t0+18
        sta $d020
        lda TA_LO               ; ...and the second
        sta t1+18

; ---- the report
        jsr page                ; black on white, the screen on
        lda #<t_title
        sta $fb
        lda #>t_title
        sta $fc
        ldx #0
        ldy #1
        jsr print
        lda #<t_head
        sta $fb
        lda #>t_head
        sta $fc
        ldx #2
        ldy #1
        jsr print
        lda #<t_cyc
        sta $fb
        lda #>t_cyc
        sta $fc
        ldx #2
        ldy #28
        jsr print
        lda #<t_0
        sta $fb
        lda #>t_0
        sta $fc
        ldx #4
        ldy #1
        jsr print
        ldx #4
        ldy #30
        jsr at
        lda t0+0
        sec
        sbc t1+0                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_1
        sta $fb
        lda #>t_1
        sta $fc
        ldx #5
        ldy #1
        jsr print
        ldx #5
        ldy #30
        jsr at
        lda t0+1
        sec
        sbc t1+1                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_2
        sta $fb
        lda #>t_2
        sta $fc
        ldx #6
        ldy #1
        jsr print
        ldx #6
        ldy #30
        jsr at
        lda t0+2
        sec
        sbc t1+2                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_3
        sta $fb
        lda #>t_3
        sta $fc
        ldx #7
        ldy #1
        jsr print
        ldx #7
        ldy #30
        jsr at
        lda t0+3
        sec
        sbc t1+3                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_4
        sta $fb
        lda #>t_4
        sta $fc
        ldx #8
        ldy #1
        jsr print
        ldx #8
        ldy #30
        jsr at
        lda t0+4
        sec
        sbc t1+4                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_5
        sta $fb
        lda #>t_5
        sta $fc
        ldx #9
        ldy #1
        jsr print
        ldx #9
        ldy #30
        jsr at
        lda t0+5
        sec
        sbc t1+5                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_6
        sta $fb
        lda #>t_6
        sta $fc
        ldx #10
        ldy #1
        jsr print
        ldx #10
        ldy #30
        jsr at
        lda t0+6
        sec
        sbc t1+6                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_7
        sta $fb
        lda #>t_7
        sta $fc
        ldx #11
        ldy #1
        jsr print
        ldx #11
        ldy #30
        jsr at
        lda t0+7
        sec
        sbc t1+7                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_8
        sta $fb
        lda #>t_8
        sta $fc
        ldx #12
        ldy #1
        jsr print
        ldx #12
        ldy #30
        jsr at
        lda t0+8
        sec
        sbc t1+8                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_9
        sta $fb
        lda #>t_9
        sta $fc
        ldx #13
        ldy #1
        jsr print
        ldx #13
        ldy #30
        jsr at
        lda t0+9
        sec
        sbc t1+9                ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_10
        sta $fb
        lda #>t_10
        sta $fc
        ldx #14
        ldy #1
        jsr print
        ldx #14
        ldy #30
        jsr at
        lda t0+10
        sec
        sbc t1+10               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_11
        sta $fb
        lda #>t_11
        sta $fc
        ldx #15
        ldy #1
        jsr print
        ldx #15
        ldy #30
        jsr at
        lda t0+11
        sec
        sbc t1+11               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_12
        sta $fb
        lda #>t_12
        sta $fc
        ldx #16
        ldy #1
        jsr print
        ldx #16
        ldy #30
        jsr at
        lda t0+12
        sec
        sbc t1+12               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_13
        sta $fb
        lda #>t_13
        sta $fc
        ldx #17
        ldy #1
        jsr print
        ldx #17
        ldy #30
        jsr at
        lda t0+13
        sec
        sbc t1+13               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_14
        sta $fb
        lda #>t_14
        sta $fc
        ldx #18
        ldy #1
        jsr print
        ldx #18
        ldy #30
        jsr at
        lda t0+14
        sec
        sbc t1+14               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_15
        sta $fb
        lda #>t_15
        sta $fc
        ldx #19
        ldy #1
        jsr print
        ldx #19
        ldy #30
        jsr at
        lda t0+15
        sec
        sbc t1+15               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_16
        sta $fb
        lda #>t_16
        sta $fc
        ldx #20
        ldy #1
        jsr print
        ldx #20
        ldy #30
        jsr at
        lda t0+16
        sec
        sbc t1+16               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_17
        sta $fb
        lda #>t_17
        sta $fc
        ldx #21
        ldy #1
        jsr print
        ldx #21
        ldy #30
        jsr at
        lda t0+17
        sec
        sbc t1+17               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
        lda #<t_18
        sta $fb
        lda #>t_18
        sta $fc
        ldx #22
        ldy #1
        jsr print
        ldx #22
        ldy #30
        jsr at
        lda t0+18
        sec
        sbc t1+18               ; the cycles between...
        sec
        sbc #8                  ; ...less the readings' own 8
        sta $02
        lda #0
        sta $03
        jsr dec16
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen
sub     rts                     ; for JSR and RTS
t_title !scr "cost.prg: cycles, by cia 1's timer a"
        !byte 0
t_head  !scr "instruction"
        !byte 0
t_cyc   !scr "cycles"
        !byte 0
t_0     !scr "nothing"
        !byte 0
t_1     !scr "nop"
        !byte 0
t_2     !scr "lda #$00"
        !byte 0
t_3     !scr "lda $02"
        !byte 0
t_4     !scr "lda $c000"
        !byte 0
t_5     !scr "lda $c000,x   x = 1"
        !byte 0
t_6     !scr "lda $c0ff,x   x = 1"
        !byte 0
t_7     !scr "sta $c000,x   x = 1"
        !byte 0
t_8     !scr "lda ($fb),y   y = 0"
        !byte 0
t_9     !scr "lda ($fb),y   y = 1"
        !byte 0
t_10    !scr "inc $c000"
        !byte 0
t_11    !scr "inc $c000,x   x = 1"
        !byte 0
t_12    !scr "bcc, not taken"
        !byte 0
t_13    !scr "bcs, taken"
        !byte 0
t_14    !scr "bcs, taken to a new page"
        !byte 0
t_15    !scr "jmp"
        !byte 0
t_16    !scr "jsr and rts"
        !byte 0
t_17    !scr "pha and pla"
        !byte 0
t_18    !scr "sta $d020"
        !byte 0

; ---- the rows: the address of each row's first cell, in the screen and in
; ---- Color RAM. The low bytes are the same: $0400 and $D800 both end in $00
rowlo   !for r, 0, 24 { !byte <(SCREEN + 40 * r) }
rowhi   !for r, 0, 24 { !byte >(SCREEN + 40 * r) }
colhi   !for r, 0, 24 { !byte >(COLRAM + 40 * r) }

; ---- at: the cell at row X, column Y -> ($fd/$fe)
at      tya
        clc
        adc rowlo,x             ; the row's first cell, plus the column
        sta $fd
        lda rowhi,x
        adc #0                  ; the carry, into the high byte
        sta $fe
        rts

; ---- print: screen codes from ($fb/$fc), up to a 0, at row X, column Y
print   jsr at
        ldy #0
-       lda ($fb),y
        beq +                   ; the 0 at the end
        sta ($fd),y
        iny
        bne -
+       rts

; ---- dec16: the number in $02/$03 as five digits, from the cell ($fd/$fe);
; ---- zeros in front become spaces
dec16   ldy #0                  ; the cell
        ldx #0                  ; the power of ten: 10000, 1000, 100, 10
        stx $04                 ; 0 until a digit other than 0 is printed
power   lda #$30                ; the digit, as a screen code: "0"
        sta $05
-       lda $02                 ; does the power fit?
        cmp plo,x
        lda $03
        sbc phi,x
        bcc +                   ; no: the digit is done
        sta $03                 ; yes: subtract it...
        lda $02
        sbc plo,x
        sta $02
        inc $05                 ; ...and count it
        bne -
+       lda $05
        ora $04                 ; "0" with nothing in front of it...
        cmp #$30
        bne +
        lda #$20                ; ...becomes a space
        sta ($fd),y
        bne next
+       lda $05
        sta ($fd),y
        sta $04
next    iny
        inx
        cpx #4
        bne power
        lda $02                 ; the units, always
        ora #$30
        sta ($fd),y
        rts
plo     !byte <10000, <1000, <100, <10
phi     !byte >10000, >1000, >100, >10

; ---- hex8: A as two hexadecimal digits, at ($fd/$fe) + Y; Y moves on two
hex8    pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        iny
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        sta ($fd),y
        iny
        rts
hexdig  !scr "0123456789abcdef"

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
