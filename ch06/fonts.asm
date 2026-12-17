; fonts.asm -- chapter 6: the eight character sets of bank 0, and its two
; bitmaps. The screen at $0400 holds the codes 0-255 over and over. Four
; fonts are made from the upper-case half of the character ROM, which the
; processor reads at $D000 with $01 = $33: bold at $2000, upside down at
; $2800, mirrored at $3000, italic at $3800. Then $D018 takes the eight
; sets in turn, and the two bitmaps, one every eight frames. From `go`
; on, nothing in the RAM changes.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #12                 ; the border
        sta BORDER
        lda #1                  ; the background
        sta BACKGROUND
        ldx #0
        lda #0                  ; the ink: every place of Color RAM
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$300,x
        inx
        bne -
        ldx #0                  ; the screen: cell n holds the code n, modulo 256
-       txa
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$300,x
        inx
        bne -
        lda #<(53248)
        sta $fb
        lda #>(53248)
        sta $fc
        lda #<(8192)
        sta $10
        lda #>(8192)
        sta $11
        lda #<(10240)
        sta $12
        lda #>(10240)
        sta $13
        lda #<(12288)
        sta $14
        lda #>(12288)
        sta $15
        lda #<(14336)
        sta $16
        lda #>(14336)
        sta $17
        lda #8                  ; 2,048 bytes: eight pages
        sta $04
        lda #$33                ; the character ROM at $D000, for the processor
        sta $01
        ldy #0
cbyte   lda ($fb),y             ; a byte of the ROM: one row of a character
        sta $02
        lsr                     ; bold: the row, and the row one pixel right
        ora $02
        sta ($10),y
        lda $02                 ; mirrored: the eight bits in the other order
        sta $03
        ldx #8
-       asl $03
        ror
        dex
        bne -
        sta ($14),y
        lda $02                 ; italic: rows 0-3 one pixel right
        sta $03
        tya
        and #4
        bne +                   ; rows 4-7 as they are
        lsr $03
+       lda $03
        sta ($16),y
        sty $03                 ; upside down: the row goes to row 7 - row
        tya
        eor #7
        tay
        lda $02
        sta ($12),y
        ldy $03
        iny
        bne cbyte
        inc $fc                 ; the next page of each
        inc $11
        inc $13
        inc $15
        inc $17
        dec $04
        bne cbyte
        lda #$37                ; the I/O back at $D000
        sta $01
go      ldx #0                  ; the step
step    lda ctrl1,x             ; text or bitmap...
        sta CTRL1
        lda memptr,x            ; ...and where
        sta MEMPTR
        ldy #8                  ; 8 frames
wait    bit CTRL1               ; wait for the lower half of a frame...
        bpl wait
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        dey
        bne wait
        inx
        cpx #10
        bne step
        ldx #0                  ; and round again
        beq step
ctrl1   !byte $1b, $1b, $1b, $1b, $1b, $1b, $1b, $1b, $3b, $3b
memptr  !byte $10, $12, $14, $16, $18, $1a, $1c, $1e, $10, $18
