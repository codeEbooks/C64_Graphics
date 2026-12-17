; broken.asm -- chapter 8, Where it breaks: a line typed with !pet, so
; in PETSCII, written to the screen three ways, in set 2: as it is, with
; AND #$3F (the quick repair), and through scr.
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
        lda #$17                ; set 2: lower and upper case
        sta MEMPTR
        lda #<t_head
        sta $fb
        lda #>t_head
        sta $fc
        ldx #0
        ldy #0
        jsr print
        lda #<t_raw
        sta $fb
        lda #>t_raw
        sta $fc
        ldx #3
        ldy #0
        jsr print
        lda #<t_and
        sta $fb
        lda #>t_and
        sta $fc
        ldx #7
        ldy #0
        jsr print
        lda #<t_scr
        sta $fb
        lda #>t_scr
        sta $fc
        ldx #11
        ldy #0
        jsr print
        ldx #4
        ldy #0
        jsr at
        ldy #0
-       lda pet,y               ; a PETSCII code...
        beq raw_end
        sta ($fd),y             ; ...on the screen
        iny
        bne -
raw_end nop
        ldx #8
        ldy #0
        jsr at
        ldy #0
-       lda pet,y               ; a PETSCII code...
        beq and_end
        and #$3f                ; ...repaired...
        sta ($fd),y             ; ...on the screen
        iny
        bne -
and_end nop
        ldx #12
        ldy #0
        jsr at
        ldy #0
-       lda pet,y               ; a PETSCII code...
        beq scr_end
        jsr scr                 ; ...repaired...
        sta ($fd),y             ; ...on the screen
        iny
        bne -
scr_end nop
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

t_head  !scr "Where it breaks: text typed with !pet"
        !byte 0
t_raw   !scr "1. As it is:"
        !byte 0
t_and   !scr "2. With AND #$3F:"
        !byte 0
t_scr   !scr "3. Through scr:"
        !byte 0
pet     !pet "Screen Codes Are Not PETSCII."
        !byte 0
