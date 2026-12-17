; parked.asm -- chapter 14: eight sprites at 6 heights, and switched off: for
; each, a loop of 17 cycles counts how many times it runs between line 241 and
; line 240 of the next frame. What the sprites take from the processor, the
; count loses.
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
        ldx #7                  ; eight solid sprites, still off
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
        lda #%00000000          ; the ninth bits of X
        sta MSIGX
        lda #%00000000          ; on
        sta SPENA
        ldx #0                  ; phase 0
phase   stx ph
        lda heights,x           ; every sprite at this height...
        ldy #14
pset    sta SP0Y,y
        dey
        dey
        bpl pset
        lda enable,x            ; ...and on, or off
        sta SPENA
        jsr frame               ; two whole frames like this...
        jsr frame
        jsr count               ; ...then one counted
        lda ph
        asl
        tax
        lda cnt
        sta counts,x
        lda cnt+1
        sta counts+1,x
        ldx ph
        inx
        cpx #7
        bne phase
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- count: passes of a 17-cycle loop from the start of line 241 to the
; ---- start of line 240 of the next frame, in cnt/cnt+1
count   lda #0
        sta cnt
        sta cnt+1
        lda #240
cw1     cmp RASTER              ; wait for line 240...
        bne cw1
cw2     cmp RASTER              ; ...and for its end
        beq cw2
cloop   inc cnt                 ; 5 cycles
        bne cnext               ; 3 (2, and 5 more once in 256 passes)
        inc cnt+1
cnext   lda RASTER              ; 4
        cmp #240                ; 2
        bne cloop               ; 3: 17 cycles a pass
        rts

heights !byte 0, 100, 56, 55, 50, 0, 250 ; Y of all eight, phase by phase
enable  !byte $00, $ff, $ff, $ff, $ff, $ff, $ff ; $d015: phase 0 has them off
counts  !fill 14, 0             ; the counts, two bytes each
places  !byte <24, 100, <56, 100, <88, 100, <120, 100
        !byte <152, 100, <184, 100, <216, 100, <248, 100
colours !byte 1, 1, 1, 1, 1, 1, 1, 1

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
