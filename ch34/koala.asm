; koala.asm -- chapter 34: the planet as a multicolour bitmap, converted by
; chapter 13's mcconv.py: no kernel
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 11              ; dark grey
COLOURS = $3c00                 ; the FLI file: the Color RAM's copy...
SCREEN0 = $4000                 ; ...the eight screens, $400 apart...
BITMAP  = $6000                 ; ...the bitmap...
BACK    = $7f40                 ; ...and the background
frames  = $02                   ; one more each frame
        * = $0810
start   jmp setup               ; the program is at $1000

* = $1000
setup   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #$2b                ; the screen off while it is set up
        sta CTRL1
        lda #BORDER_COLOUR
        sta BORDER
        lda BACK                ; the picture's background
        sta BACKGROUND
        lda #0                  ; no sprites
        sta SPENA
        sta $7fff               ; what the chip shows where it shows no row
        ldx #0                  ; Color RAM, from its copy
-       lda COLOURS,x
        sta COLRAM,x
        lda COLOURS+$100,x
        sta COLRAM+$100,x
        lda COLOURS+$200,x
        sta COLRAM+$200,x
        lda COLOURS+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda CIA2PRA             ; the VIC-II's bank...
        and #%11111100
        ora #%00000010          ; ...1: $4000-$7FFF
        sta CIA2PRA
        lda #$08                ; screen 0 at $4000, the bitmap at $6000
        sta MEMPTR
        lda #$18                ; multicolour, 40 columns, XSCROLL 0
        sta CTRL2
        lda #0
        sta frames
        lda #$3b                ; the bitmap on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #<birq              ; the first interrupt
        sta $fffe
        lda #>birq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens

; ---- the main program: nothing; the picture stands still
main    jmp main

; ---- the frame's interrupt, line 251
birq    pha
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$7FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #<birq              ; the next interrupt
        sta $fffe
        lda #>birq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        pla
bout    rti
nmi     rti                     ; RESTORE: back at once

; ---- the picture: the book's FLI file, 17219 bytes, in place
* = $3c00
        !binary "koala.fli",,2  ; without its load address
