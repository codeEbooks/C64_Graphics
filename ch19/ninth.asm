; ninth.asm -- chapter 19: two interrupts a frame: line 0, where the border
; turns grey, and line 280, where it turns white. Line 280 needs the ninth bit
; of the compare line, bit 7 of $D011; the handler sets it with the low eight
; bits for the next line.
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
        lda #0                  ; line 0: the low eight bits...
        sta RASTER
        lda CTRL1
        and #$7f                ; ...and the ninth, bit 7 of $D011
        sta CTRL1
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting: a 1 written clears it
        cli                     ; the processor listens
hold    inc count               ; work: instructions of 5, 2, 3 cycles
        bne hold                ; (so the interrupts land on every cycle)
        inc count+1
        jmp hold

; ---- the handler: the colour, then the other line, all nine bits
irq     pha                     ; the handler saves what it uses: A and X
        txa
        pha
        lda #1                  ; acknowledged
        sta IRR
        ldx phase
        lda edges,x
        sta BORDER
        txa
        eor #1                  ; the other line
        sta phase
        tax
        lda lows,x              ; its low eight bits...
        sta RASTER
        lda CTRL1               ; ...and its ninth: bit 7 of $D011, the other
        and #$7f                ; bits as they are (on reading, bit 7 is the
        ora highs,x             ; beam's own ninth bit)
        sta CTRL1
out     pla
        tax
        pla
back    rti                     ; the flags and the address: back to work
nmi     rti                     ; RESTORE: back at once
lows    !byte 0, 24             ; lines 0 and 280
highs   !byte 0, 128            ; the ninth bit, as bit 7
edges   !byte 12, 1             ; the border from each
t1      !scr "ninth.prg: lines 0 and 280"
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
