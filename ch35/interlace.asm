; interlace.asm -- chapter 35: two Koala pictures, in bank 0 and bank 2, shown
; in turn: the frame's interrupt flips $DD00. Seven bands, one for each pair
; of colours of equal luminance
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
        ldx #0                  ; the screen and Color RAM, from the file at $2000
-       lda $3f40,x
        sta $0400,x
        lda $4328,x
        sta COLRAM+$000,x
        lda $4040,x
        sta $0500,x
        lda $4428,x
        sta COLRAM+$100,x
        lda $4140,x
        sta $0600,x
        lda $4528,x
        sta COLRAM+$200,x
        lda $4228,x
        sta $06e8,x
        lda $4610,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda $4710               ; the background
        sta BACKGROUND
        ldx #0                  ; the screen, from the file at $a000
-       lda $bf40,x
        sta $8400,x
        lda $c040,x
        sta $8500,x
        lda $c140,x
        sta $8600,x
        lda $c228,x
        sta $86e8,x
        inx
        bne -
        lda CIA2PRA             ; the VIC-II's bank...
        and #%11111100
        ora #%00000011          ; ...0: $0000-$3fff
        sta CIA2PRA
        sta vbank               ; kept, for the monitor
        lda #$18                ; the screen and the bitmap
        sta MEMPTR
        lda #$18                ; multicolour, 40 columns, XSCROLL 0
        sta CTRL2
        lda #0                  ; no sprites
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

; ---- the frame's interrupt, line 251
frame   sta za
        stx zx
        lda vbank               ; the other picture: bank 0 <-> bank 2
        eor #%00000010
        sta CIA2PRA
        sta vbank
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

; ---- interlace_a.koa, a Koala file, in bank 0: the bitmap in place
* = $2000
        !binary "interlace_a.koa",,2 ; without its load address

; ---- interlace_b.koa, a Koala file, in bank 2: the bitmap in place
* = $a000
        !binary "interlace_b.koa",,2 ; without its load address
