; called.asm -- chapter 19: the bar of wait.asm, lines 100-109, made by the
; raster interrupt: the handler is reached through the KERNAL's vector at $0314,
; and sets the border and the line for next time. The main program does units of
; work all the time; after 40 frames it prints how many.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; block 192: the sprite
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
SID     = $d400                 ; voice 1: frequency $d400-$d401, control $d404
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
ink     = $0b                   ; cls: the colour of every cell
count   = $10                   ; units of work, 16 bits
left    = $12                   ; frames left to count
phase   = $13                   ; which of the handler's lines comes next
k       = $14                   ; chain: the next entry of the table
tick    = $15                   ; skeleton: frames left of this note
note    = $16                   ; skeleton: the next note
xpos    = $17                   ; skeleton: the sprite's X, 16 bits
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #0
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #15
        sta ink
        jsr cls
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$15                ; $0400, ROM set 1
        sta MEMPTR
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
        ldx #3
        ldy #1
        jsr print
        lda #0
        sta count
        sta count+1
        sta phase
        lda #40
        sta left
        lda #<irq               ; the KERNAL jumps through $0314
        sta $0314
        lda #>irq
        sta $0315
        lda #100                ; line 100: the low eight bits...
        sta RASTER
        lda CTRL1
        and #$7f                ; ...and the ninth, bit 7 of $D011
        sta CTRL1
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting: a 1 written clears it
        cli                     ; the processor listens
work    inc count               ; a unit of work: count it
        bne +
        inc count+1
+       lda left                ; until the handler has counted the frames
        bne work
        lda count
        sta $02
        lda count+1
        sta $03
        ldx #3
        ldy #30
        jsr at
        jsr dec16
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- the handler: the KERNAL has saved A, X and Y
irq     lda #1                  ; acknowledged: bit 0 of $D019
        sta IRR
        ldx phase               ; 0: the first line, 1: the second
        lda colours,x
        sta BORDER
        lda lines,x             ; the other line, for next time
        sta RASTER
        txa
        eor #1
        sta phase
        bne out                 ; phase 1: the first line, no more...
        lda left
        beq out
        dec left                ; ...after the second, a frame less to count
out     jmp $ea81               ; the KERNAL: Y, X and A back, and RTI
lines   !byte 110, 100          ; the line after each
colours !byte 1, 12
t1      !scr "called.prg: the bar by interrupt"
        !byte 0
t2      !scr "units of work in 40 frames:"
        !byte 0

; ---- cls: a space in every cell, in the colour in ink (chapter 14)
cls     ldx #0
cls1    lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x       ; $2e8 + 255 = 999: never $3f8
        lda ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne cls1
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
