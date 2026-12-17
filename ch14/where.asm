; where.asm -- chapter 14: bank 3, and five sprites from five places of it: free
; RAM at $c400; under the I/O chips at $d000, written with the I/O switched out;
; under the KERNAL ROM at $e000, written straight through it; the last block of
; memory, $ffc0, where the processor's vectors are; and the screen's own last
; block, $c3c0, whose last eight bytes are the pointers.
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
VSCREEN = $c000                 ; the screen the VIC-II reads, in bank 3
VFONT   = $c800                 ; the glyphs: the ROM's set 1, copied
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        ldx #63                 ; the balloon, 64 bytes, to three places
cp1     lda SHAPES,x
        sta $c400,x             ; free RAM
        sta $e000,x             ; under the KERNAL ROM: a write goes to the RAM
        sta $ffc0,x             ; the last block, the vectors' RAM included
        dex
        bpl cp1
        lda #$34                ; all RAM: no I/O, no ROM; the interrupts are off
        sta $01
        ldx #63
cp2     lda SHAPES,x
        sta $d000,x             ; the RAM under the VIC-II's own registers
        dex
        bpl cp2
        lda #$33                ; the character ROM where the I/O was...
        sta $01
        ldy #8                  ; ...and its set 1, 2 KB, copied for the screen
        ldx #0
cp3     lda $d000,x
cp3d    sta VFONT,x
        inx
        bne cp3
        inc cp3+2               ; the next page, of both
        inc cp3d+2
        dey
        bne cp3
        lda #$37                ; the I/O back
        sta $01
        ldx #0                  ; the screen: spaces...
cls3    lda #$20
        sta VSCREEN,x
        sta VSCREEN+$100,x
        sta VSCREEN+$200,x
        sta VSCREEN+$2e8,x
        lda #1                  ; ...in white
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne cls3
        ldx #3
lab0    lda addr0,x             ; $c400 under sprite 0
        sta VSCREEN+482,x
        dex
        bpl lab0
        ldx #3
lab1    lda addr1,x             ; $d000 under sprite 1
        sta VSCREEN+489,x
        dex
        bpl lab1
        ldx #3
lab2    lda addr2,x             ; $e000 under sprite 2
        sta VSCREEN+496,x
        dex
        bpl lab2
        ldx #3
lab3    lda addr3,x             ; $ffc0 under sprite 3
        sta VSCREEN+503,x
        dex
        bpl lab3
        ldx #3
lab4    lda addr4,x             ; $c3c0 under sprite 4
        sta VSCREEN+510,x
        dex
        bpl lab4
        ldx #4                  ; five sprites: pointer, colour
wp      lda blocks,x
        sta VSCREEN+$3f8,x      ; the pointers follow the screen
        lda colours,x
        sta SP0COL,x
        dex
        bpl wp
        ldx #9
wxy     lda places,x
        sta SP0X,x
        dex
        bpl wxy
        lda #%00010000          ; the ninth bits of X
        sta MSIGX
        lda #0                  ; black
        sta BACKGROUND
        lda #12
        sta BORDER
        lda CIA2PRA
        and #%11111100
        ora #%00000000          ; bank 3: $c000-$ffff
        sta CIA2PRA
        lda #$02                ; the screen at $c000, the glyphs at $c800
        sta MEMPTR
        lda #%00011111          ; five sprites on
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

addr0   !scr "c400"
addr1   !scr "d000"
addr2   !scr "e000"
addr3   !scr "ffc0"
addr4   !scr "c3c0"
blocks  !byte 16, 64, 128, 255, 15 ; blocks of bank 3: $c000 + 64 x block
colours !byte 1, 7, 3, 13, 10
places  !byte <40, 110, <96, 110, <152, 110, <208, 110, <264, 110

; ---- the shapes, made by tools/sprites.py from shapes.txt and wheels.txt
        * = SHAPES
        !binary "shapes.bin"
        * = WHEELS
        !binary "wheels.bin"
