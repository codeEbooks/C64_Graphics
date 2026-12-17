; order.asm -- chapter 15: eight discs, each on top of the next: sprite 0 at the
; top left and in front, sprite 7 at the bottom right and behind. The chip's
; order is fixed: the lower number in front. Each disc's number is printed at
; its top right.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
SHAPES  = $3000                 ; blocks 192-193: the fish, the figure
MADE    = $3080                 ; blocks 194-201: outline, solid, disc, planet
POINTERS = SCREEN + $3f8        ; $07f8: the screen kilobyte's last eight bytes
; ---- zero page ($02-$05 and $fb-$fe: print and dec16, chapter 8)
row     = $06                   ; mcview: the sprite's row, 0-20...
off     = $07                   ; ...its byte, 0-62
nbyte   = $08                   ; ...the bytes left in the row
bits    = $09                   ; ...the byte being drawn
k       = $0a                   ; ...the byte being printed
ink     = $0b                   ; cls: the colour of every cell
npair   = $0c                   ; mcview: the pairs left in the byte
wait    = $0e                   ; frames still to wait
ph      = $0f                   ; cost: the phase
cnt     = $10                   ; cost: passes of the loop, $10/$11
cp      = $14                   ; mcview: the Color RAM cell, $14/$15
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
        lda #1
        sta ink
        jsr cls
        lda #$30                ; 0, at row 1, column 10
        sta SCREEN+50
        lda #$31                ; 1, at row 2, column 12
        sta SCREEN+92
        lda #$32                ; 2, at row 3, column 13
        sta SCREEN+133
        lda #$33                ; 3, at row 5, column 15
        sta SCREEN+215
        lda #$34                ; 4, at row 6, column 16
        sta SCREEN+256
        lda #$35                ; 5, at row 7, column 18
        sta SCREEN+298
        lda #$36                ; 6, at row 8, column 19
        sta SCREEN+339
        lda #$37                ; 7, at row 10, column 21
        sta SCREEN+421
        lda #196                ; sprite 0: block 196
        sta POINTERS+0
        lda #1
        sta SP0COL+0
        lda #<80                ; X 80
        sta SP0X+0
        lda #60                 ; Y 60
        sta SP0Y+0
        lda #196                ; sprite 1: block 196
        sta POINTERS+1
        lda #7
        sta SP0COL+1
        lda #<92                ; X 92
        sta SP0X+2
        lda #70                 ; Y 70
        sta SP0Y+2
        lda #196                ; sprite 2: block 196
        sta POINTERS+2
        lda #3
        sta SP0COL+2
        lda #<104               ; X 104
        sta SP0X+4
        lda #80                 ; Y 80
        sta SP0Y+4
        lda #196                ; sprite 3: block 196
        sta POINTERS+3
        lda #5
        sta SP0COL+3
        lda #<116               ; X 116
        sta SP0X+6
        lda #90                 ; Y 90
        sta SP0Y+6
        lda #196                ; sprite 4: block 196
        sta POINTERS+4
        lda #14
        sta SP0COL+4
        lda #<128               ; X 128
        sta SP0X+8
        lda #100                ; Y 100
        sta SP0Y+8
        lda #196                ; sprite 5: block 196
        sta POINTERS+5
        lda #4
        sta SP0COL+5
        lda #<140               ; X 140
        sta SP0X+10
        lda #110                ; Y 110
        sta SP0Y+10
        lda #196                ; sprite 6: block 196
        sta POINTERS+6
        lda #2
        sta SP0COL+6
        lda #<152               ; X 152
        sta SP0X+12
        lda #120                ; Y 120
        sta SP0Y+12
        lda #196                ; sprite 7: block 196
        sta POINTERS+7
        lda #9
        sta SP0COL+7
        lda #<164               ; X 164
        sta SP0X+14
        lda #130                ; Y 130
        sta SP0Y+14
        lda #%00000000          ; the ninth bits of X
        sta MSIGX
        lda #%11111111
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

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

; ---- the shapes, made by tools/sprites.py from shapes.txt and made.txt
        * = SHAPES
        !binary "shapes.bin"
        * = MADE
        !binary "made.bin"
