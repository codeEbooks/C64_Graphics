; print.asm -- chapter 8: a line of 40 characters and six numbers,
; printed by the book's routines (print, dec16, hex8) and then by the
; ROMs': BASIC's STROUT, which sends a string to CHROUT, and LINPRT,
; which prints a number the way PRINT does. Every call is measured:
; the monitor stops at NAME, the call, and at NAME_end, after it.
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
        jsr page
        lda #0                  ; CHROUT's colour: black
        sta $0286
        lda #<t_ours
        sta $fb
        lda #>t_ours
        sta $fc
        ldx #2
        ldy #0
        jsr print
        lda #<t_line
        sta $fb
        lda #>t_line
        sta $fc
        ldx #3
        ldy #0
line    jsr print
line_end nop
        ldx #5
        ldy #0
        jsr at
        lda #<0
        sta $02
        lda #>0
        sta $03
dec_0   jsr dec16
dec_0_end nop
        ldx #6
        ldy #0
        jsr at
        lda #<7
        sta $02
        lda #>7
        sta $03
dec_1   jsr dec16
dec_1_end nop
        ldx #7
        ldy #0
        jsr at
        lda #<42
        sta $02
        lda #>42
        sta $03
dec_2   jsr dec16
dec_2_end nop
        ldx #8
        ldy #0
        jsr at
        lda #<2026
        sta $02
        lda #>2026
        sta $03
dec_3   jsr dec16
dec_3_end nop
        ldx #9
        ldy #0
        jsr at
        lda #<12345
        sta $02
        lda #>12345
        sta $03
dec_4   jsr dec16
dec_4_end nop
        ldx #10
        ldy #0
        jsr at
        lda #<65535
        sta $02
        lda #>65535
        sta $03
dec_5   jsr dec16
dec_5_end nop
        ldx #11
        ldy #1
        jsr at
        ldy #0
        lda #$24                ; a dollar sign, then $d018
        sta ($fd),y
        iny
hex     lda #$d0
        jsr hex8
        lda #$18
        jsr hex8
hex_end nop
        lda #<t_kernal
        sta $fb
        lda #>t_kernal
        sta $fc
        ldx #13
        ldy #0
        jsr print
        clc
        ldx #14
        ldy #0
        jsr $fff0
        lda #<p_line
        ldy #>p_line
k_line  jsr $ab1e
k_line_end nop
        clc
        ldx #16
        ldy #0
        jsr $fff0
        lda #>0
        ldx #<0
k_dec_0 jsr $bdcd
k_dec_0_end nop
        clc
        ldx #17
        ldy #0
        jsr $fff0
        lda #>7
        ldx #<7
k_dec_1 jsr $bdcd
k_dec_1_end nop
        clc
        ldx #18
        ldy #0
        jsr $fff0
        lda #>42
        ldx #<42
k_dec_2 jsr $bdcd
k_dec_2_end nop
        clc
        ldx #19
        ldy #0
        jsr $fff0
        lda #>2026
        ldx #<2026
k_dec_3 jsr $bdcd
k_dec_3_end nop
        clc
        ldx #20
        ldy #0
        jsr $fff0
        lda #>12345
        ldx #<12345
k_dec_4 jsr $bdcd
k_dec_4_end nop
        clc
        ldx #21
        ldy #0
        jsr $fff0
        lda #>65535
        ldx #<65535
k_dec_5 jsr $bdcd
k_dec_5_end nop
        sei                     ; CHROUT turned the interrupts on
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...and saves Color RAM here
-       jmp -                   ; the picture stays on the screen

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

t_ours  !scr "the book's routines: print, dec16, hex8"
        !byte 0
t_kernal !scr "the roms': strout and linprt"
        !byte 0
t_line  !scr "a line of text, in thirty-eight cells."
        !byte 0
p_line  !pet "a line of text, in thirty-eight cells."
        !byte 0
