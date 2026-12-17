; petscii.asm -- chapter 8: what the KERNAL's CHROUT draws for each of
; the 256 PETSCII codes. Code n goes to row n / 16, column n % 16 of a
; grid: PLOT puts the cursor there, the quote flag is set (so that a
; control code is drawn, not obeyed), CHROUT prints it, and the screen
; code it left in the cell is kept at $c000 + n. Then `scr` converts
; every code, to $c100 + n, and the program prints how many differ.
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
        lda #<title
        sta $fb
        lda #>title
        sta $fc
        ldx #0
        ldy #0
        jsr print
        ldx #2                  ; the header: 0 to f over the columns
        ldy #5
        jsr at
        ldx #0
        ldy #0
-       lda hexdig,x
        sta ($fd),y
        iny
        iny
        inx
        cpx #16
        bne -
        lda #0                  ; the rows: the high four bits of the code
        sta $06
grow    lda $06
        clc
        adc #3
        tax
        ldy #1
        jsr at
        lda $06
        asl
        asl
        asl
        asl
        sta $07                 ; the first code of the row
        ldy #0
        jsr hex8                ; its label, in hexadecimal
        ldy #0
-       lda $07                 ; the code...
        sta code
        tya
        asl
        clc
        adc #5
        sta col
        tay
        ldx $06
        txa
        clc
        adc #3
        tax
        stx row
        clc                     ; ...the cursor to its cell...
        jsr $fff0
        lda #1                  ; ...quote mode...
        sta $d4
        lda code
        jsr CHROUT              ; ...and the KERNAL prints it
        ldx row                 ; what is in the cell now
        ldy col
        jsr at
        ldy #0
        lda ($fd),y
        ldx code
        sta $c000,x
        inc $07
        lda $07
        and #$0f
        tay
        bne -
        inc $06
        lda $06
        cmp #16
        beq +
        jmp grow
+       ldx #0                  ; every code through scr
-       txa
        jsr scr
        sta $c100,x
        inx
        bne -
        ldy #0                  ; and the codes where the two differ
-       lda $c000,x
        cmp $c100,x
        beq +
        iny
+       inx
        bne -
        sty differ
        lda #<t_differ
        sta $fb
        lda #>t_differ
        sta $fc
        ldx #20
        ldy #0
        jsr print
        lda differ              ; the count, after the text
        ldy #36
        jsr hex8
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

; ---- scr: a PETSCII code in A -> its screen code in A, as the KERNAL's
; ---- CHROUT draws it in quote mode
scr     cmp #$20
        bcc rev                 ; $00-$1f, control codes: reversed $00-$1f + $80
        cmp #$60
        bcc low6                ; $20-$5f: the low six bits
        cmp #$80
        bcc not5                ; $60-$7f: without bit 5, $40-$5f
        cmp #$a0
        bcc ctrl2               ; $80-$9f, control codes: reversed $40-$5f
        cmp #$c0
        bcc flip                ; $a0-$bf: $60-$7f
        cmp #$ff
        bcc low7                ; $c0-$fe: without bit 7, $40-$7e
        lda #$5e                ; $ff: the same shape as $de
        rts
rev     ora #$80
        rts
low6    and #$3f
        rts
not5    and #$df
        rts
ctrl2   ora #$40                ; $80-$9f -> $c0-$df
        rts
flip    eor #$c0                ; $a0-$bf -> $60-$7f
        rts
low7    and #$7f
        rts

code    !byte 0
row     !byte 0
col     !byte 0
differ  !byte 0
title   !scr "chrout in quote mode, petscii $00-$ff"
        !byte 0
t_differ !scr "codes where chrout and scr differ: $"
        !byte 0
