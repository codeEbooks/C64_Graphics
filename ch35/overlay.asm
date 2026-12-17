; overlay.asm -- chapter 35: the planet of chapter 34 in bank 1, as chapter
; 13's viewer shows it, and one row of eight hires sprites over it: MORE
; COLOURS, each letter drawn by its outline
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 11              ; dark grey
frames  = $02                   ; one more each frame
vbank   = $03                   ; what $DD00 was last given
za      = $04                   ; a handler keeps A here...
zx      = $05                   ; ...X here...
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
        ldx #0                  ; the screen and Color RAM, from the file at $6000
-       lda $7f40,x
        sta $4000,x
        lda $8328,x
        sta COLRAM+$000,x
        lda $8040,x
        sta $4100,x
        lda $8428,x
        sta COLRAM+$100,x
        lda $8140,x
        sta $4200,x
        lda $8528,x
        sta COLRAM+$200,x
        lda $8228,x
        sta $42e8,x
        lda $8610,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda $8710               ; the background
        sta BACKGROUND
        lda CIA2PRA             ; the VIC-II's bank...
        and #%11111100
        ora #%00000010          ; ...1: $4000-$7fff
        sta CIA2PRA
        sta vbank               ; kept, for the monitor
        lda #$08                ; the screen and the bitmap
        sta MEMPTR
        lda #$18                ; multicolour, 40 columns, XSCROLL 0
        sta CTRL2
        ldx #7                  ; screen 0's eight pointers: row 0's shapes
-       txa
        clc
        adc #$40
        sta $43f8,x
        dex
        bpl -
        ldx #14                 ; the eight X, from the table
-       lda xs,x
        sta SP0X,x
        dex
        dex
        bpl -
        lda #%10000000          ; the ninth bits of X
        sta MSIGX
        lda #1                  ; every sprite white
        ldx #7
-       sta SP0COL,x
        dex
        bpl -
        lda #0                  ; hires, not expanded, in front
        sta SPMC
        sta SPEXPX
        sta SPEXPY
        sta SPPRIO
        lda #130                ; the eight sprites' Y: 130
        sta SP0Y+0
        sta SP0Y+2
        sta SP0Y+4
        sta SP0Y+6
        sta SP0Y+8
        sta SP0Y+10
        sta SP0Y+12
        sta SP0Y+14
        lda #$ff                ; all eight on
        sta SPENA
        lda #0
        sta frames
        lda #$3b                ; the bitmap on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #<frame             ; the first interrupt
        sta $fffe
        lda #>frame
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens

; ---- the main program: nothing; the picture stands still
main    jmp main

; the eight X, low eight bits, each with a byte for its Y
xs      !byte $60, 0, $78, 0, $90, 0, $a8, 0, $c0, 0, $d8, 0, $f0, 0, $08, 0

; ---- the frame's interrupt, line 251
frame   sta za
        stx zx
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$BFFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #<frame             ; the next interrupt
        sta $fffe
        lda #>frame
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
fout    rti
nmi     rti                     ; RESTORE: back at once

; ---- planet.koa, a Koala file, in bank 1: the bitmap in place
* = $6000
        !binary "planet.koa",,2 ; without its load address

; ---- the logo's 8 shapes, 64 bytes each
* = $5000
        !binary "overlay_shapes.bin"
