; cross.asm -- chapter 20: 4 multicolour sprites across a cut on line 146, the
; last of row 11. The handler stores $D021, $D025 and $D026 there, as
; panel.asm's does, and puts them back on line 20. The sprites, expanded: three
; stripes, $D025, their own colour and $D026.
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
        jsr page                ; a clear screen, the ROM's set
        lda #0
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #15                 ; light grey letters
        jsr paint
        lda #<t1
        sta $fb
        lda #>t1
        sta $fc
        ldx #1
        ldy #1
        jsr print
        lda #<t2
        sta $fb
        lda #>t2
        sta $fc
        ldx #2
        ldy #1
        jsr print
        lda #<t3
        sta $fb
        lda #>t3
        sta $fc
        ldx #3
        ldy #1
        jsr print
        lda #<t4
        sta $fb
        lda #>t4
        sta $fc
        ldx #21
        ldy #1
        jsr print
        lda #<t5
        sta $fb
        lda #>t5
        sta $fc
        ldx #22
        ldy #1
        jsr print
        lda #129                ; sprite 0: X 32, Y 125
        sta POINTERS+0
        lda #32
        sta SP0X+0
        lda #125
        sta SP0Y+0
        lda #12
        sta SP0COL+0
        lda #129                ; sprite 1: X 96, Y 125
        sta POINTERS+1
        lda #96
        sta SP0X+2
        lda #125
        sta SP0Y+2
        lda #12
        sta SP0COL+1
        lda #129                ; sprite 2: X 160, Y 125
        sta POINTERS+2
        lda #160
        sta SP0X+4
        lda #125
        sta SP0Y+4
        lda #12
        sta SP0COL+2
        lda #129                ; sprite 3: X 224, Y 125
        sta POINTERS+3
        lda #224
        sta SP0X+6
        lda #125
        sta SP0Y+6
        lda #12
        sta SP0COL+3
        lda #%00001111          ; multicolour and expanded, all four
        sta SPMC
        sta SPEXPX
        sta SPEXPY
        sta SPENA
        lda #0
        sta MSIGX
        lda #15
        sta SPMC0
        lda #1
        sta SPMC1
        lda #0
        sta phase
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
        lda #146                ; line 146: the low eight bits...
        sta RASTER
        lda CTRL1
        and #$7f                ; ...and the ninth, bit 7 of $D011
        sta CTRL1
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting: a 1 written clears it
        cli                     ; the processor listens
hold    jmp hold                ; and does nothing else

; ---- the handler: line 146, the colours below; line 20, above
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
        ldx phase               ; 0: line 146, 1: line 20
        lda first,x             ; the new BACKGROUND...
        ldy second,x            ; ...and SPMC0
        sta BACKGROUND          ; the stores
        sty SPMC0
        lda third,x
        sta SPMC1
        txa                     ; the other line, for next time
        eor #1
        sta phase
        tax
        lda lines,x
        sta RASTER
out     pla
        tay
        pla
        tax
        pla
back    rti                     ; the flags and the address: back to work
nmi     rti                     ; RESTORE: back at once
lines   !byte 146, 20           ; the handler's two lines
first   !byte $0b, $00          ; BACKGROUND from each line
second  !byte $00, $0f          ; SPMC0 from each line
third   !byte $0f, $01          ; SPMC1 from each line
t1      !scr "cross.prg: four multicolour sprites"
        !byte 0
t2      !scr "across a cut on line 146: $d021,"
        !byte 0
t3      !scr "$d025 and $d026 change there."
        !byte 0
t4      !scr "below the cut: background 11,"
        !byte 0
t5      !scr "the sprites' shared colours 0, 15."
        !byte 0

; ---- paint: every cell of Color RAM in the colour in A
paint   ldx #0
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x       ; $2e8 + 255 = 999
        inx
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

; ---- the sprites, made by tools/sprites.py from shapes.txt
        * = SHAPES
        !binary "shapes.bin"
