; sidesta.asm -- chapter 24: sides.asm's loop counted as if no sprite were
; there
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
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
        jsr stable_init         ; timer A started, in step with the lines
        lda #$ff                ; the sprites on
        sta SPENA
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #49                 ; the interrupt's line, below 256
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing

!align 255, 0, $ea
; ---- the handler
irq     +stable za, zx          ; the handler's first instructions: cycle 42
        lda #$00                ; A: 38 columns
        ldx #$08                ; X: 40 columns
; line 50
        lda #$1b                ; DEN on: line 51 opens the window
        !fill 21, $ea           ; 21 NOPs: 42 cycles
        sta CTRL1
        lda #$00                ; A: 38 columns again
        ldy #200                ; 200 lines
; line 51 on: the loop
        jmp * + 3               ; 3 cycles
        !fill 39, $ea           ; 39 NOPs: 78 cycles
loop    sta CTRL2               ; 38 columns: cycle 56 on a free line
        stx CTRL2               ; 40 again
        !fill 25, $ea           ; 63 cycles a turn, if no sprite takes any
        dey
        bne loop
!if >loop != >* { !error "the loop crosses a page" }
        lda #$0b                ; DEN off until line 50: no bad lines, ever
        sta CTRL1
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
back    rti
nmi     rti                     ; RESTORE: back at once

+stable_code
places  !byte 60, 20, 200, 240, 24, 40, 4, 120
        !byte 84, 120, 247, 160, 248, 160, 94, 10   ; X (low eight bits) and Y of each
