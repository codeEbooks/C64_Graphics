; topbottom.asm -- chapter 24: 24 rows in line 249, 25 in line 252: the top
; and bottom border open
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
za      = $30                   ; the handler keeps A here...
zx      = $31                   ; ...and X
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites, for now
        sta SPENA
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white background
        sta BACKGROUND
        lda #$20                ; an empty screen: spaces
        ldx #0
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #$15                ; the screen at $0400, the ROM's set
        sta MEMPTR
        lda #$00                ; the ghost byte: what the idle chip shows
        sta $3fff
        ldx #15                 ; the eight sprites' places, from the table
-       lda places,x
        sta SP0X,x
        dex
        bpl -
        lda #%11110100          ; the ninth bits of X
        sta MSIGX
        ldx #7                  ; all of them from block 13, $0340...
-       lda #13
        sta SCREEN+$3f8,x
        lda #12                 ; ...in grey
        sta SP0COL,x
        dex
        bpl -
        lda #$ff                ; and block 13 solid
        ldx #62
-       sta $0340,x
        dex
        bpl -
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #$ff                ; the sprites on
        sta SPENA
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #249                ; the interrupt's line, below 256
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing

; ---- the handlers: two interrupts a frame
irq     sta za                  ; 3: A kept
        lda #$13                ; 24 rows: the bottom compare moves to 247...
        sta CTRL1               ; ...and line 249 is past it
        lda #<irq2              ; the next interrupt: irq2...
        sta $fffe
        lda #252                ; ...in line 252
        sta RASTER
        jmp out
irq2    sta za                  ; 3: A kept
        lda #$1b                ; 25 rows again, past line 251
        sta CTRL1
        lda #<irq               ; and back to irq...
        sta $fffe
        lda #249                ; ...in line 249
        sta RASTER
out     lda #1                  ; acknowledged
        sta IRR
        lda za
back    rti
!if >irq != >irq2 { !error "irq and irq2 must share $FFFF" }
nmi     rti                     ; RESTORE: back at once
places  !byte 60, 20, 200, 240, 24, 40, 4, 120
        !byte 84, 120, 247, 160, 248, 160, 94, 10   ; X (low eight bits) and Y of each
