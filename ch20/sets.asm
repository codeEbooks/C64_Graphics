; sets.asm -- chapter 20: two screens and two character sets: screen 1 at $0400
; with a bold set at $3000, made from the ROM's, in rows 0-11; screen 2 at $2c00
; with the ROM's own set in rows 12-24. One store to $D018, in the right border
; of line 146, changes both; on line 20 it changes them back.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
; ---- zero page: the chapter's own, from $30
phase   = $30                   ; which of the handler's lines comes next
barline = $31                   ; short, long: the next bar's line
count   = $32                   ; long: the main program's counter
frames  = $33                   ; panel: frames since the start, 16 bits
xpos    = $35                   ; panel: the sprite's X, 16 bits
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        jsr bolden              ; the bold set at $3000
        jsr screens             ; screen 1 at $0400, screen 2 at $2c00
        lda #1                  ; Color RAM, one for both: rows 0-11 white
        jsr paint
        ldx #130
        lda #15                 ; rows 12-24 light grey
-       sta COLRAM+479,x
        sta COLRAM+609,x
        sta COLRAM+739,x
        sta COLRAM+869,x
        dex
        bne -
        lda #0
        sta BACKGROUND
        lda #12
        sta BORDER
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$1c                ; screen 1, the bold set
        sta MEMPTR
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
        lda #146                ; line 146: the low eight bits...
        sta RASTER
        lda CTRL1
        and #$7f                ; ...and the ninth, bit 7 of $D011
        sta CTRL1
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting: a 1 written clears it
        cli                     ; the processor listens
hold    jmp hold                ; and does nothing else

; ---- the handler: line 146, screen 2 and the ROM's set; line 20, back
irq     pha                     ; the handler saves what it uses: A, X and Y
        txa
        pha
        tya
        pha
        lda #1                  ; acknowledged
        sta IRR
        ldx #4                  ; the wait: 21 cycles, into the border
-       dex
        bne -
        ldx phase               ; 0: line 146, 1: line 20
        lda first,x             ; the new MEMPTR...
        sta MEMPTR              ; the stores
        txa                     ; the other line, for next time
        eor #1
        sta phase
        tax
        lda lines,x
        sta RASTER
out     pla
        tay
        pla
        tax
        pla
back    rti                     ; the flags and the address: back to work
nmi     rti                     ; RESTORE: back at once
lines   !byte 146, 20           ; the handler's two lines
first   !byte $b5, $1c          ; MEMPTR from each line

; ---- the two screens: every row says which it is
scr1
        !scr " screen 1, row 0                        "
        !scr " the top: screen 1 at $0400,            "
        !scr " a bold set at $3000, made from         "
        !scr " the rom's own at the start.            "
        !scr " screen 1, row 4                        "
        !scr " $d018 = $1c in rows 0-11.              "
        !scr " screen 1, row 6                        "
        !scr " screen 1, row 7                        "
        !scr " screen 1, row 8                        "
        !scr " screen 1, row 9                        "
        !scr " screen 1, row 10                       "
        !scr " screen 1, row 11                       "
        !scr " screen 1, row 12                       "
        !scr " screen 1, row 13                       "
        !scr " screen 1, row 14                       "
        !scr " screen 1, row 15                       "
        !scr " screen 1, row 16                       "
        !scr " screen 1, row 17                       "
        !scr " screen 1, row 18                       "
        !scr " screen 1, row 19                       "
        !scr " screen 1, row 20                       "
        !scr " screen 1, row 21                       "
        !scr " screen 1, row 22                       "
        !scr " screen 1, row 23                       "
        !scr " screen 1, row 24                       "
scr2
        !scr " screen 2, row 0                        "
        !scr " screen 2, row 1                        "
        !scr " screen 2, row 2                        "
        !scr " screen 2, row 3                        "
        !scr " screen 2, row 4                        "
        !scr " screen 2, row 5                        "
        !scr " screen 2, row 6                        "
        !scr " screen 2, row 7                        "
        !scr " screen 2, row 8                        "
        !scr " screen 2, row 9                        "
        !scr " screen 2, row 10                       "
        !scr " screen 2, row 11                       "
        !scr " screen 2, row 12                       "
        !scr " screen 2, row 13                       "
        !scr " the bottom: screen 2 at $2c00,         "
        !scr " the rom's own set, at $1000.           "
        !scr " screen 2, row 16                       "
        !scr " $d018 = $b5 from row 12:               "
        !scr " one store, in the border of            "
        !scr " line 146, changes both.                "
        !scr " screen 2, row 20                       "
        !scr " screen 2, row 21                       "
        !scr " screen 2, row 22                       "
        !scr " screen 2, row 23                       "
        !scr " screen 2, row 24                       "

; ---- paint: every cell of Color RAM in the colour in A
paint   ldx #0
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x       ; $2e8 + 255 = 999
        inx
        bne -
        rts

; ---- bolden: the ROM's set 1, 2 KB, to $3000, every row ORed with itself
; ---- moved one pixel right: each stroke two pixels wide. The ROM is in
; ---- only while the interrupts are off
bolden  lda #$33                ; the character ROM at $D000, the I/O out
        sta $01
        ldx #0
-       !for p, 0, 7 {
        lda $d000 + p * $100,x
        lsr                     ; the row moved one pixel right...
        ora $d000 + p * $100,x  ; ...over itself
        sta $3000 + p * $100,x
        }
        inx
        bne -
        lda #$37                ; the I/O back
        sta $01
        rts

; ---- screens: the two screens, 1,000 bytes each, from scr1 and scr2
screens ldx #250
-       !for p, 0, 3 {
        lda scr1 - 1 + p * 250,x
        sta SCREEN - 1 + p * 250,x
        lda scr2 - 1 + p * 250,x
        sta $2c00 - 1 + p * 250,x
        }
        dex
        bne -
        rts
