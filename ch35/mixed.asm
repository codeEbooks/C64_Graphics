; mixed.asm -- chapter 35: one picture in three modes: the planet in
; multicolour bitmap in rows 0-15, a caption in hires bitmap in rows 16-18,
; text from the character ROM in rows 19-24; two interrupts change the mode in
; the border
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 11              ; dark grey
frames  = $02                   ; one more each frame
vbank   = $03                   ; what $DD00 was last given
za      = $04                   ; a handler keeps A here...
zx      = $05                   ; ...X here...
zy      = $06                   ; ...and Y here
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
        lda #$3b                ; rows 0-15: the bitmap...
        sta CTRL1
        lda #$18                ; ...in multicolour...
        sta CTRL2
        lda #$18                ; ...from $2000, colours from $0400
        sta MEMPTR
        lda $4710               ; ...on the planet's background
        sta BACKGROUND
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$BFFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #<hires             ; the next interrupt
        sta $fffe
        lda #>hires
        sta $ffff
        lda #178
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
fout    rti

; ---- line 178, the last before row 16: the mode, in the right border
hires
        sta za                  ; 3 cycles: A kept...
        stx zx                  ; 3: ...X...
        sty zy                  ; 3: ...and Y
        lda #$08                ; no multicolour from row 16
        jmp * + 3               ; 3 cycles
        !fill 15, $ea           ; 15 NOPs: 30 cycles
        sta CTRL2               ; cycle 57
        lda #<text
        sta $fffe
        lda #>text
        sta $ffff
        lda #202
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldy zy
        ldx zx
        lda za
hiresout rti

; ---- line 202, the last before row 19: the mode, in the right border
text
        sta za                  ; 3 cycles: A kept...
        stx zx                  ; 3: ...X...
        sty zy                  ; 3: ...and Y
        lda #$1b                ; text from row 19...
        ldx #$14                ; ...its letters from the ROM...
        ldy #$00                ; ...on black
        jmp * + 3               ; 3 cycles
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        sta CTRL1               ; cycle 57
        stx MEMPTR              ; cycle 61
        sty BACKGROUND          ; line 203, cycle 2
        lda #<frame
        sta $fffe
        lda #>frame
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldy zy
        ldx zx
        lda za
textout rti
nmi     rti                     ; RESTORE: back at once

; ---- mixed.koa, a Koala file, in bank 0: the bitmap in place
* = $2000
        !binary "mixed.koa",,2  ; without its load address
