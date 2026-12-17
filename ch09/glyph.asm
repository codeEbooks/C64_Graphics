; glyph.asm -- chapter 9: three glyphs of the ROM's set 1, read with the
; character ROM switched in at $D000, then drawn large: a cell a bit, a
; block for a 1 and a dot for a 0, with the byte of each row in
; hexadecimal. Under each, the character itself, at its own size.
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
        lda $01                 ; the ROM in: $01 without CHAREN
        pha
        and #%11111011
        sta $01
        ldx #7                  ; eight bytes of each glyph
-       lda $d008,x             ; code $01: $d008-$d00f
        sta buf+0,x
        lda $d408,x             ; code $81: $d408-$d40f
        sta buf+8,x
        lda $d298,x             ; code $53: $d298-$d29f
        sta buf+16,x
        dex
        bpl -
        pla                     ; the I/O back
        sta $01
        lda #<t_title
        sta $fb
        lda #>t_title
        sta $fc
        ldx #0
        ldy #0
        jsr print
        lda #<t_name0
        sta $fb
        lda #>t_name0
        sta $fc
        ldx #2
        ldy #1
        jsr print
        lda #<t_addr0
        sta $fb
        lda #>t_addr0
        sta $fc
        ldx #3
        ldy #1
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
grow0   lda $08
        clc
        adc #5
        tax
        ldy #1
        jsr at
        ldx $08
        lda buf+0,x
        ldy #0
        jsr bits
        ldx $08
        lda buf+0,x
        ldy #9
        jsr hex8
        inc $08
        lda $08
        cmp #8
        bne grow0
        lda #$01                ; the character, at its own size
        sta SCREEN + 601
        lda #<t_size0
        sta $fb
        lda #>t_size0
        sta $fc
        ldx #15
        ldy #3
        jsr print
        lda #<t_name1
        sta $fb
        lda #>t_name1
        sta $fc
        ldx #2
        ldy #14
        jsr print
        lda #<t_addr1
        sta $fb
        lda #>t_addr1
        sta $fc
        ldx #3
        ldy #14
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
grow1   lda $08
        clc
        adc #5
        tax
        ldy #14
        jsr at
        ldx $08
        lda buf+8,x
        ldy #0
        jsr bits
        ldx $08
        lda buf+8,x
        ldy #9
        jsr hex8
        inc $08
        lda $08
        cmp #8
        bne grow1
        lda #$81                ; the character, at its own size
        sta SCREEN + 614
        lda #<t_size1
        sta $fb
        lda #>t_size1
        sta $fc
        ldx #15
        ldy #16
        jsr print
        lda #<t_name2
        sta $fb
        lda #>t_name2
        sta $fc
        ldx #2
        ldy #27
        jsr print
        lda #<t_addr2
        sta $fb
        lda #>t_addr2
        sta $fc
        ldx #3
        ldy #27
        jsr print
        lda #0
        sta $08                 ; the row of the glyph, 0-7
grow2   lda $08
        clc
        adc #5
        tax
        ldy #27
        jsr at
        ldx $08
        lda buf+16,x
        ldy #0
        jsr bits
        ldx $08
        lda buf+16,x
        ldy #9
        jsr hex8
        inc $08
        lda $08
        cmp #8
        bne grow2
        lda #$53                ; the character, at its own size
        sta SCREEN + 627
        lda #<t_size2
        sta $fb
        lda #>t_size2
        sta $fc
        ldx #15
        ldy #29
        jsr print
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...and saves Color RAM here
-       jmp -                   ; the picture stays on the screen

; ---- bits: the byte in A as eight cells from ($fd/$fe) + Y, bit 7 first: a
; ---- block for a 1, a dot for a 0
bits    ldx #8
-       asl                     ; the next bit, into the carry
        pha
        lda #$2e                ; a dot...
        bcc +
        lda #$a0                ; ...or a block: the reversed space
+       sta ($fd),y
        pla
        iny
        dex
        bne -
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

t_title !scr "eight bytes a glyph: three from the rom"
        !byte 0
t_name0 !scr "the letter a"
        !byte 0
t_addr0 !scr "$d008-d00f"
        !byte 0
t_size0 !scr "true size"
        !byte 0
t_name1 !scr "a, reversed"
        !byte 0
t_addr1 !scr "$d408-d40f"
        !byte 0
t_size1 !scr "true size"
        !byte 0
t_name2 !scr "a heart"
        !byte 0
t_addr2 !scr "$d298-d29f"
        !byte 0
t_size2 !scr "true size"
        !byte 0
buf     !fill 24, 0
