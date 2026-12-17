; window.asm -- chapter 14: eight solid sprites placed half out of the window,
; at its four corners and in the middle of its four sides: the border is drawn
; in front of them.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; block 192: the balloon, then the solid block
WHEELS  = $3200                 ; blocks 200-207: the wheel's eight frames
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; viewer: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
n       = $0c                   ; the sprite being printed
rest    = $0d                   ; dec3: what is left of the number
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; parked: the phase
cnt     = $10                   ; parked: passes of the loop, $10/$11
xlo     = $12                   ; move: X, nine bits, $12/$13
xhi     = $13
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #1
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #1
        sta ink
        jsr cls
        ldx #7                  ; eight solid sprites, eight colours
setp    lda #193                ; the pointer: which block
        sta POINTERS,x
        lda colours,x           ; the colour: $d027 + n
        sta SP0COL,x
        dex
        bpl setp
        ldx #15                 ; X and Y: $d000 + 2n and $d001 + 2n
setxy   lda places,x
        sta SP0X,x
        dex
        bpl setxy
        lda #%10010100          ; the ninth bits of X
        sta MSIGX
        lda #%11111111          ; on
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

places  !byte <12, 40, <172, 40, <332, 40, <12, 140
        !byte <332, 140, <12, 240, <172, 240, <332, 240
colours !byte 0, 2, 6, 5, 9, 11, 4, 8

; ---- cls: a space in every cell, in the colour in ink. 1,000 cells: the
; ---- pointers, the screen's last eight bytes, are left alone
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

; ---- the shapes, made by tools/sprites.py from shapes.txt and wheels.txt
        * = SHAPES
        !binary "shapes.bin"
        * = WHEELS
        !binary "wheels.bin"
