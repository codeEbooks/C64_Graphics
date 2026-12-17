; mcroom.asm -- chapter 10: chapter 9's room in multicolour: the same
; tiles, the same map and the same routine, glyphs drawn again in
; mctiles.txt, the colours 8 + each glyph's own. The status line in
; colour 1: a hires cell. The monitor stops at draw and draw_end.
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
        lda #<$3000             ; the ROM's set 1, to our set
        sta $fd
        lda #>$3000
        sta $fe
        jsr copyrom
        lda #<mctiles           ; our multicolour glyphs over the PETSCII graphics
        sta $fb
        lda #>mctiles
        sta $fc
        lda #<$3200             ; code $40 of the set
        sta $fd
        lda #>$3200
        sta $fe
        lda #152                ; 152 bytes
        sta $02
        jsr put
        lda #$1c                ; the set at $3000
        sta MEMPTR
        lda #0                  ; the background: pairs 00
        sta BACKGROUND
        lda #9                  ; pairs 01
        sta BG1
        lda #12                 ; pairs 10
        sta BG2
        lda CTRL2
        ora #%00010000          ; MCM: multicolour
        sta CTRL2
        lda #11                 ; a dark grey border
        sta BORDER
draw    lda #<map               ; 240 tiles, row after row
        sta $0a
        lda #>map
        sta $0b
        lda #0
        sta $08                 ; the tile row
trow    lda #0
        sta $09                 ; the tile column
tcol    ldy #0
        lda ($0a),y             ; the next tile of the map
        ldx $08
        ldy $09
        jsr tile
        inc $0a
        bne +
        inc $0b
+       inc $09
        lda $09
        cmp #20
        bne tcol
        inc $08
        lda $08
        cmp #12
        bne trow
draw_end nop
        ldx #39                 ; the status line: colour 1
        lda #1
-       sta COLRAM + 960,x
        dex
        bpl -
        lda #<status
        sta $fb
        lda #>status
        sta $fc
        ldx #24
        ldy #4
        jsr print
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...and the VIC-II's registers
-       jmp -                   ; the picture stays on the screen

; ---- copyrom: the ROM's set 1, 2 KB from $D000, to the RAM at ($fd/$fe).
; ---- No interrupt may come while the ROM is in: the I/O chips are out
copyrom php                     ; the interrupt flag, as it is...
        sei                     ; ...then off
        lda $01
        pha
        and #%11111011          ; CHAREN to 0: the character ROM at $D000
        sta $01
        lda #<$d000
        sta $fb
        lda #>$d000
        sta $fc
        ldx #8                  ; 8 pages: 256 glyphs of 8 bytes
        ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        bne -
        inc $fc                 ; the next page, in both
        inc $fe
        dex
        bne -
        pla                     ; $01 as it was: the I/O back
        sta $01
        plp                     ; and the interrupt flag
        rts

; ---- put: $02 bytes (1-256; 0 is 256) from ($fb/$fc) to ($fd/$fe): our glyphs
; ---- over the copy
put     ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        cpy $02
        bne -
        rts

; ---- tile: tile A at tile row X, tile column Y: four codes and four colours,
; ---- from the eight tables of the tiles
tile    sta $07                 ; the tile
        tya
        asl                     ; its first cell: column 2 x Y...
        tay
        txa
        asl                     ; ...row 2 x X
        tax
        jsr at                  ; ($fd/$fe): the top left cell
        lda $fd
        sta $fb
        lda $fe
        clc
        adc #>(COLRAM - SCREEN) ; ($fb/$fc): the same cell in Color RAM
        sta $fc
        ldx $07
        ldy #0
        lda t_tl,x              ; top left
        sta ($fd),y
        lda c_tl,x
        sta ($fb),y
        iny
        lda t_tr,x              ; top right
        sta ($fd),y
        lda c_tr,x
        sta ($fb),y
        ldy #40
        lda t_bl,x              ; bottom left: forty cells further on
        sta ($fd),y
        lda c_bl,x
        sta ($fb),y
        iny
        lda t_br,x              ; bottom right
        sta ($fd),y
        lda c_br,x
        sta ($fb),y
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

; the codes of the tiles: chapter 9's
t_tl    !byte $20, $51, $40, $41, $42, $43, $44, $45, $46, $48, $4a, $4c, $4d
t_tr    !byte $20, $20, $40, $41, $42, $43, $44, $45, $46, $48, $4b, $4c, $4e
t_bl    !byte $20, $20, $40, $42, $42, $44, $44, $45, $47, $49, $4a, $20, $4f
t_br    !byte $20, $52, $40, $42, $42, $44, $44, $45, $47, $49, $4b, $20, $50
; their colours: 8 + the glyph's own
c_tl    !byte 8, $0f, $0a, $0d, $0a, $0e, $0e, $0b, 9, $0f, $0f, $0a, $0d
c_tr    !byte 8, 8, $0a, $0d, $0a, $0e, $0e, $0b, 9, $0f, $0f, $0a, $0d
c_bl    !byte 8, 8, $0a, $0a, $0a, $0e, $0e, $0b, 9, $0a, $0f, 8, $0d
c_br    !byte 8, 9, $0a, $0a, $0a, $0e, $0e, $0b, 9, $0a, $0f, 8, $0d
map
        !byte 2, 2, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 2, 2
        !byte 2, 2, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 2, 2
        !byte 2, 2, $0c, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 7, 0, 0, 2, 2
        !byte 2, 2, $0b, $0b, $0b, $0b, 0, 0, 0, 0, $0b, $0b, $0b, $0b, 7, 7, 0, 0, 2, 2
        !byte 2, 2, $0a, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 7, $0c, 0, 2, 2
        !byte 2, 2, $0a, 0, 0, 0, 0, 0, 8, 8, 8, 8, 0, 0, 7, 7, $0b, $0b, 2, 2
        !byte 2, 2, $0a, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 7, 0, 0, 2, 2
        !byte 2, 2, $0a, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 7, 0, 0, 2, 2
        !byte 2, 2, $0a, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 7, 0, 0, 2, 2
        !byte 2, 2, $0a, 0, 9, 9, 9, 9, 0, 0, $0b, $0b, $0b, $0b, 7, 7, 0, 0, 2, 2
        !byte 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 5, 5, 5, 5, 5, 5, 2, 2
        !byte 2, 2, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 6, 6, 6, 6, 6, 6, 2, 2
status  !scr "score 004250   lives 3   room 01"
        !byte 0
mctiles !binary "mctiles.bin"   ; 19 multicolour glyphs, made by tools/glyphs.py
