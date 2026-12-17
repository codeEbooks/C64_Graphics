; sixteen.asm -- chapter 14: eight sprites, sixteen objects. In the lower border
; every frame the eight become balloons at Y 70; once the chip has drawn them,
; from line 92, they become the wheel's frames at Y 150, lower down. No
; interrupts: the program waits for the lines itself.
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
        lda #0
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #1
        sta ink
        jsr cls
        ldx #7                  ; the eight sprites: their X stays
setp    lda #192                ; the pointer: which block
        sta POINTERS,x
        lda cola,x              ; the colour: $d027 + n
        sta SP0COL,x
        dex
        bpl setp
        ldx #15                 ; X and Y: $d000 + 2n and $d001 + 2n
setxy   lda places,x
        sta SP0X,x
        dex
        bpl setxy
        lda #%11000000          ; the ninth bits of X
        sta MSIGX
        lda #%11111111          ; on
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
loop    jsr frame               ; line 252, the lower border
rowa    ldx #7                  ; the top row: balloons at Y 70
ra1     lda #192
        sta POINTERS,x
        lda cola,x
        sta SP0COL,x
        dex
        bpl ra1
        lda #70
        ldx #14
ra2     sta SP0Y,x
        dex
        dex
        bpl ra2
        lda #92                 ; the top row's last line is 91: wait for line 92
w2      cmp RASTER
        bne w2
rowb    ldx #7                  ; the same eight, the bottom row: wheels at Y 150
rb1     txa
        ora #200
        sta POINTERS,x
        lda colb,x
        sta SP0COL,x
        dex
        bpl rb1
        lda #150
        ldx #14
rb2     sta SP0Y,x
        dex
        dex
        bpl rb2
rowb_end jmp loop

places  !byte <32, 70, <72, 70, <112, 70, <152, 70
        !byte <192, 70, <232, 70, <272, 70, <312, 70
cola    !byte 1, 7, 3, 5, 15, 13, 10, 12
colb    !byte 7, 1, 13, 3, 10, 15, 5, 14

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

; ---- frame: waits for line 251, the lower border, and for its end (chapter 13)
frame   lda #251
frw1    cmp RASTER
        bne frw1
frw2    cmp RASTER
        beq frw2
        rts

; ---- the shapes, made by tools/sprites.py from shapes.txt and wheels.txt
        * = SHAPES
        !binary "shapes.bin"
        * = WHEELS
        !binary "wheels.bin"
