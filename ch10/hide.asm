; hide.asm -- chapter 10: rows 10-14 hidden in every frame. ECM and BMM
; go on in line 130, the empty last line of row 9, and off in line 170,
; the last of row 14: between them the window is black, but the VIC-II
; fetches as before, and a sprite crosses the band. The monitor stops after
; each of the two stores, at blank and show.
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
        jsr page
        lda #0                  ; black paper
        sta BACKGROUND
        lda #11                 ; a dark grey border
        sta BORDER
        ldx #0                  ; 1 in all of Color RAM
        lda #1
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #<rows              ; the 25 rows of text, 1,000 codes
        sta $fb
        lda #>rows
        sta $fc
        lda #<SCREEN
        sta $fd
        lda #>SCREEN
        sta $fe
        ldx #4                  ; four pages: 1,024 bytes
        ldy #0
-       lda ($fb),y
        sta ($fd),y
        iny
        bne -
        inc $fc
        inc $fe
        dex
        bne -
        ldx #62                 ; the disc, to $0340
-       lda disc,x
        sta $0340,x
        dex
        bpl -
        lda #13                 ; sprite 0: X 200, Y 120, colour 7, in front
        sta $07f8
        lda #200
        sta SP0X+0
        lda #120
        sta SP0Y+0
        lda #7
        sta SP0COL+0
        lda #%00000000          ; behind the foreground
        sta SPPRIO
        lda #%00000001
        sta SPENA
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...and the VIC-II's registers
frame   lda #130                ; line 130: the end of row 9
-       cmp RASTER
        bne -
        lda #$7b                ; ECM and BMM: black from here
        sta CTRL1
blank   lda #170                ; line 170: the end of row 14
-       cmp RASTER
        bne -
        lda #$1b                ; the text mode again
        sta CTRL1
show    jmp frame

; ---- page: black on white, a grey border, a space in every cell
page    lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$15                ; the screen at $0400, set 1 of the ROM
        sta MEMPTR
        lda #1                  ; 1 white paper
        sta BACKGROUND
        lda #12                 ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20                ; a space in every cell...
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and 0 black ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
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

rows
        !scr "row 00: shown                           "
        !scr "row 01: shown                           "
        !scr "row 02: shown                           "
        !scr "row 03: shown                           "
        !scr "row 04: shown                           "
        !scr "row 05: shown                           "
        !scr "row 06: shown                           "
        !scr "row 07: shown                           "
        !scr "row 08: shown                           "
        !scr "row 09: shown                           "
        !scr "row 10: hidden but still fetched        "
        !scr "row 11: hidden but still fetched        "
        !scr "row 12: hidden but still fetched        "
        !scr "row 13: hidden but still fetched        "
        !scr "row 14: hidden but still fetched        "
        !scr "row 15: shown                           "
        !scr "row 16: shown                           "
        !scr "row 17: shown                           "
        !scr "row 18: shown                           "
        !scr "row 19: shown                           "
        !scr "row 20: shown                           "
        !scr "row 21: shown                           "
        !scr "row 22: shown                           "
        !scr "row 23: shown                           "
        !scr "row 24: shown                           "
        !fill 24, $20           ; to 1,024: the rest of the fourth page
; a disc, 21 pixels across
disc    !byte $00, $7e, $00, $01, $ff, $80, $07, $ff, $e0, $0f, $ff, $f0
        !byte $1f, $ff, $f8, $1f, $ff, $f8, $3f, $ff, $fc, $3f, $ff, $fc
        !byte $3f, $ff, $fc, $3f, $ff, $fc, $7f, $ff, $fe, $3f, $ff, $fc
        !byte $3f, $ff, $fc, $3f, $ff, $fc, $3f, $ff, $fc, $1f, $ff, $f8
        !byte $1f, $ff, $f8, $0f, $ff, $f0, $07, $ff, $e0, $01, $ff, $80
        !byte $00, $7e, $00
