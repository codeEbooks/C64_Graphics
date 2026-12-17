; cells.asm -- chapter 8: the address of every row's first cell, three
; ways: from the table rowlo/rowhi, by multiplying the row by 40, and in
; Color RAM from the table colhi. The 25 rows are worked out by the table
; (`table` to `table_end`) and by multiplying (`times` to `times_end`)
; and kept; then row r of the screen shows r and its three addresses.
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
table   ldx #0                  ; 25 rows by the table
-       lda rowlo,x
        sta tlo,x
        lda rowhi,x
        sta thi,x
        inx
        cpx #25
        bne -
table_end ldx #0                ; 25 rows by multiplying
times   jsr times40
        lda $fd
        sta mlo,x
        lda $fe
        sta mhi,x
        inx
        cpx #25
        bne times
times_end lda #0                ; row r: r, then the three addresses
        sta $06
row     lda $06
        sta $02
        lda #0
        sta $03
        ldx $06
        ldy #0
        jsr at
        jsr dec16
        ldx $06
        ldy #8
        jsr at
        ldy #0
        ldx $06
        lda thi,x
        jsr hex8
        ldx $06
        lda tlo,x
        jsr hex8
        ldy #7
        ldx $06
        lda mhi,x
        jsr hex8
        ldx $06
        lda mlo,x
        jsr hex8
        ldy #14
        ldx $06
        lda colhi,x
        jsr hex8
        ldx $06
        lda rowlo,x
        jsr hex8
        inc $06
        lda $06
        cmp #25
        bne row
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...and saves Color RAM here
-       jmp -                   ; the picture stays on the screen

; ---- times40: the first cell of row X, as SCREEN + 40 * X -> ($fd/$fe)
times40 lda #0
        sta $fe
        txa                     ; the row, 0-24
        asl
        asl
        asl                     ; x 8: at most 192, still one byte
        sta $fd
        asl                     ; x 16: from row 16 on, two bytes
        rol $fe
        asl                     ; x 32
        rol $fe
        adc $fd                 ; x 32 + x 8 = x 40 (the carry is 0)
        sta $fd
        lda $fe
        adc #>SCREEN            ; plus the screen (its low byte is 0)
        sta $fe
        rts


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

tlo     !fill 25, 0
thi     !fill 25, 0
mlo     !fill 25, 0
mhi     !fill 25, 0
