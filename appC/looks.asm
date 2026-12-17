; looks.asm -- appendix C: every value of $D018, in text and in bitmap mode,
; in each of the four banks, over RAM that never repeats itself
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
lfsr    = $fb                   ; the shift register, two bytes
ptr     = $fd                   ; where the fill is, two bytes

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #<$ace1             ; the register's first state
        sta lfsr
        lda #>$ace1
        sta lfsr+1
        lda #$34                ; all RAM: the bytes under the I/O too
        sta $01
        lda #0
        sta ptr
        tay
        lda #$04
        sta ptr+1
page    lda ptr+1
        cmp #>stub_end          ; the program's pages, from the stub...
        bcc byte
        cmp #(>last) + 1        ; ...to its last byte: left alone
        bcc next
byte    asl lfsr                ; the next state: shift left...
        rol lfsr+1
        bcc +
        lda lfsr                ; ...and, if a 1 fell out, the taps
        eor #$2d
        sta lfsr
+       lda lfsr
        sta (ptr),y
        iny
        bne byte
next    inc ptr+1
        bne page                ; to $FFFF
        lda #$37                ; the I/O back
        sta $01
        lda #1                  ; white ink in every cell
-       sta COLRAM,y
        sta COLRAM+$100,y
        sta COLRAM+$200,y
        sta COLRAM+$300,y
        iny
        bne -
        lda #BORDER_COLOUR
        sta BORDER
        lda #0                  ; a black background
        sta BACKGROUND
        ldy #0                  ; Y: the bank
bank    lda CIA2PRA             ; the other six bits as they are
        and #%11111100
        ora bits,y
        sta CIA2PRA
        ldx #0                  ; X: the value
value   txa                     ; 0-127 text, 128-255 bitmap:
        and #$80
        lsr
        lsr
        ora #$1b                ; $1B or $3B
        sta CTRL1
        txa
        asl                     ; $D018: X times 2, bit 7 of X dropped
        sta MEMPTR
-       bit CTRL1               ; line 256 or below...
        bpl -
-       bit CTRL1               ; ...then line 0: a frame begins...
        bmi -
-       bit CTRL1
        bpl -
-       bit CTRL1               ; ...and is drawn whole with the value
        bmi -
pass    nop                     ; capC.py takes the picture here
        inx
        bne value
        iny
        cpy #4
        bne bank
done    nop
idle    jmp idle
bits    !byte 3, 2, 1, 0        ; $DD00 for banks 0-3: inverted
last                            ; the program's last byte is the one before
