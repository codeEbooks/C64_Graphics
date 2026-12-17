; rows.asm -- chapter 35: the planet and four rows of the eight sprites, one
; logo of 192 by 84 pixels: in the last line of each row an interrupt swaps
; the screen, and with it the eight pointers, then moves the eight sprites
; down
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
        ldx #0                  ; the screen, from the file at $6000
-       lda $7f40,x
        sta $4400,x
        lda $8040,x
        sta $4500,x
        lda $8140,x
        sta $4600,x
        lda $8228,x
        sta $46e8,x
        inx
        bne -
        ldx #0                  ; the screen, from the file at $6000
-       lda $7f40,x
        sta $4800,x
        lda $8040,x
        sta $4900,x
        lda $8140,x
        sta $4a00,x
        lda $8228,x
        sta $4ae8,x
        inx
        bne -
        ldx #0                  ; the screen, from the file at $6000
-       lda $7f40,x
        sta $4c00,x
        lda $8040,x
        sta $4d00,x
        lda $8140,x
        sta $4e00,x
        lda $8228,x
        sta $4ee8,x
        inx
        bne -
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
        ldx #7                  ; screen 1's eight pointers: row 1's shapes
-       txa
        clc
        adc #$48
        sta $47f8,x
        dex
        bpl -
        ldx #7                  ; screen 2's eight pointers: row 2's shapes
-       txa
        clc
        adc #$50
        sta $4bf8,x
        dex
        bpl -
        ldx #7                  ; screen 3's eight pointers: row 3's shapes
-       txa
        clc
        adc #$58
        sta $4ff8,x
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
        lda #104                ; the eight sprites' Y: 104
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
        lda #$08                ; screen 0: row 0's pointers
        sta MEMPTR
        lda #104                ; row 0's Y: 104
        sta SP0Y+0
        sta SP0Y+2
        sta SP0Y+4
        sta SP0Y+6
        sta SP0Y+8
        sta SP0Y+10
        sta SP0Y+12
        sta SP0Y+14
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$BFFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #<move0             ; the next interrupt
        sta $fffe
        lda #>move0
        sta $ffff
        lda #106
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
fout    rti

; ---- row 0 has started (line 105): its Y can go
move0   sta za
        lda #125                ; row 1's Y: 125
        sta SP0Y+0
        sta SP0Y+2
        sta SP0Y+4
        sta SP0Y+6
        sta SP0Y+8
        sta SP0Y+10
        sta SP0Y+12
        sta SP0Y+14
        lda #<swap1
        sta $fffe
        lda #>swap1
        sta $ffff
        lda #125
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        lda za
m0out   rti

; ---- line 125: row 0's last
swap1   sta za
        lda #$18                ; screen 1: row 1's eight pointers
        sta MEMPTR              ; the swap
-       lda RASTER              ; wait for line 126: row 1 has started
        cmp #126                ; (or a later one: a bad line with eight
        bcc -                   ; sprites leaves no time to read it)
        lda #146                ; row 2's Y: 146
        sta SP0Y+0
        sta SP0Y+2
        sta SP0Y+4
        sta SP0Y+6
        sta SP0Y+8
        sta SP0Y+10
        sta SP0Y+12
        sta SP0Y+14
        lda #<swap2
        sta $fffe
        lda #>swap2
        sta $ffff
        lda #146
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        lda za
s1out   rti

; ---- line 146: row 1's last
swap2   sta za
        lda #$28                ; screen 2: row 2's eight pointers
        sta MEMPTR              ; the swap
-       lda RASTER              ; wait for line 147: row 2 has started
        cmp #147                ; (or a later one: a bad line with eight
        bcc -                   ; sprites leaves no time to read it)
        lda #167                ; row 3's Y: 167
        sta SP0Y+0
        sta SP0Y+2
        sta SP0Y+4
        sta SP0Y+6
        sta SP0Y+8
        sta SP0Y+10
        sta SP0Y+12
        sta SP0Y+14
        lda #<swap3
        sta $fffe
        lda #>swap3
        sta $ffff
        lda #167
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        lda za
s2out   rti

; ---- line 167: row 2's last
swap3   sta za
        lda #$38                ; screen 3: row 3's eight pointers
        sta MEMPTR              ; the swap
        lda #<frame
        sta $fffe
        lda #>frame
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        lda za
s3out   rti
nmi     rti                     ; RESTORE: back at once

; ---- planet.koa, a Koala file, in bank 1: the bitmap in place
* = $6000
        !binary "planet.koa",,2 ; without its load address

; ---- the logo's 32 shapes, 64 bytes each
* = $5000
        !binary "rows_shapes.bin"
