; cost.asm -- chapter 15: eight solid sprites at Y 100, in six ways: off, hires,
; multicolour, wide, tall, wide and tall. For each, after two frames, a loop of
; 17 cycles counts how many times it runs between line 241 and line 240 of the
; next frame (chapter 14): what the sprites take, the count loses.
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
        ldx #7                  ; eight solid sprites, still off
setp    lda #195                ; the pointer: which block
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
        lda mcs,x               ; multicolour...
        sta SPMC
        lda wides,x             ; ...wide...
        sta SPEXPX
        lda talls,x             ; ...tall...
        sta SPEXPY
        lda enable,x            ; ...on, or off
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
        cpx #6
        bne phase
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- count: passes of a 17-cycle loop from the start of line 241 to the
; ---- start of line 240 of the next frame, in cnt/cnt+1 (chapter 14)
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

enable  !byte $00, $ff, $ff, $ff, $ff, $ff ; $d015, phase by phase
mcs     !byte $00, $00, $ff, $00, $00, $00 ; $d01c, phase by phase
wides   !byte $00, $00, $00, $ff, $00, $ff ; $d01d, phase by phase
talls   !byte $00, $00, $00, $00, $ff, $ff ; $d017, phase by phase
counts  !fill 12, 0             ; the counts, two bytes each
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

; ---- the shapes, made by tools/sprites.py from shapes.txt and made.txt
        * = SHAPES
        !binary "shapes.bin"
        * = MADE
        !binary "made.bin"
