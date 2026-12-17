; panel.asm -- chapter 20: chapter 9's hall in chapter 10's multicolour tiles in
; rows 0-19, and a panel of hires text in rows 20-24, with its own background,
; the ROM's set and colours 8-15. The handler on line 210 stores $D016, $D018
; and $D021 in the border; on line 251, chapter 19's frame skeleton, it puts the
; play area's back, counts the frame, prints it and moves the ball.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $2000
POINTERS = SCREEN + $3f8        ; the sprite pointers
; ---- zero page: the chapter's own, from $30
phase   = $30                   ; which of the handler's lines comes next
barline = $31                   ; short, long: the next bar's line
count   = $32                   ; long: the main program's counter
frames  = $33                   ; panel: frames since the start, 16 bits
xpos    = $35                   ; panel: the sprite's X, 16 bits
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        jsr page                ; a clear screen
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
        lda #12                 ; a grey border
        sta BORDER
draw    lda #<play              ; 200 tiles, row after row
        sta $0a
        lda #>play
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
        cmp #10
        bne trow
        ldx #39                 ; the panel: a line across row 20...
-       lda #$40                ; the ROM's horizontal bar
        sta SCREEN+800,x
        lda #15
        sta COLRAM+800,x
        dex
        bpl -
        ldx #80                 ; ...light grey letters below it
-       sta COLRAM+839,x
        sta COLRAM+919,x
        dex
        bne -
        lda #<t1
        sta $fb
        lda #>t1
        sta $fc
        ldx #21
        ldy #1
        jsr print
        lda #<t2
        sta $fb
        lda #>t2
        sta $fc
        ldx #22
        ldy #1
        jsr print
        lda #<t3
        sta $fb
        lda #>t3
        sta $fc
        ldx #24
        ldy #1
        jsr print
        ldx #5                  ; the count in white
        lda #1
-       sta COLRAM+967,x
        dex
        bne -
        lda #128                ; the ball: block 128, X 24, Y 157
        sta POINTERS
        lda #24
        sta xpos
        sta SP0X
        lda #0
        sta xpos+1
        sta MSIGX
        sta frames
        sta frames+1
        sta phase
        lda #157
        sta SP0Y
        lda #1
        sta SP0COL
        lda #1
        sta SPENA
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<nmi               ; and through $FFFA for RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
        lda #210                ; line 210: the low eight bits...
        sta RASTER
        lda CTRL1
        and #$7f                ; ...and the ninth, bit 7 of $D011
        sta CTRL1
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting: a 1 written clears it
        cli                     ; the processor listens
hold    jmp hold                ; and does nothing else

; ---- the handler: line 210, the panel from line 211; line 251, the
; ---- play area again, and the frame's work
irq     pha                     ; the handler saves what it uses: A, X and Y
        txa
        pha
        tya
        pha
        lda #1                  ; acknowledged
        sta IRR
        ldx #3                  ; the wait: 16 cycles, into the border
-       dex
        bne -
        ldx phase               ; 0: line 210, 1: line 251
        lda first,x             ; the new CTRL2...
        ldy second,x            ; ...and MEMPTR
        sta CTRL2               ; the stores
        sty MEMPTR
        lda third,x
        sta BACKGROUND
        txa                     ; the other line, for next time
        eor #1
        sta phase
        tax
        lda lines,x
        sta RASTER
        txa                     ; after line 251: the frame's work
        bne out
        jsr frame
out     pla
        tay
        pla
        tax
        pla
back    rti                     ; the flags and the address: back to work
nmi     rti                     ; RESTORE: back at once
lines   !byte 210, 251          ; the handler's two lines
first   !byte $08, $18          ; CTRL2 from each line
second  !byte $15, $1c          ; MEMPTR from each line
third   !byte $0b, $00          ; BACKGROUND from each line

; ---- frame: the work of a frame, from line 251
frame   inc frames              ; one frame more
        bne +
        inc frames+1
+       lda frames
        sta $02
        lda frames+1
        sta $03
        ldx #24
        ldy #8
        jsr at
        jsr dec16               ; printed in the panel
        inc xpos                ; the ball one pixel right
        bne +
        inc xpos+1
+       lda xpos+1
        beq +                   ; below 256: no wrap
        lda xpos
        cmp #<344
        bcc +
        lda #24                 ; past 343: back to 24
        sta xpos
        lda #0
        sta xpos+1
+       lda xpos
        sta SP0X
        lda MSIGX               ; the ninth bit of X
        and #$fe
        ora xpos+1
        sta MSIGX
        rts
t1      !scr "panel.prg: hires text, colours 8-15,"
        !byte 0
t2      !scr "its own background, the rom's set."
        !byte 0
t3      !scr "frames"
        !byte 0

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
play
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
mctiles !binary "mctiles.bin"   ; 19 multicolour glyphs, made by tools/glyphs.py

; ---- the sprites, made by tools/sprites.py from shapes.txt
        * = SHAPES
        !binary "shapes.bin"
