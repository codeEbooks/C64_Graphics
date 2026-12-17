; dycp.asm -- chapter 33: 40 letters, each at its own height, written into
; five rows of characters again each frame
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 11
PAPER   = 0
frames  = $02                   ; one more each frame
flag    = $03                   ; 1: the frame's interrupt has run
za      = $08                   ; the stable handler keeps A here...
zx      = $09                   ; ...and X here
tmp     = $0a                   ; scratch
phase   = $0b                   ; the wave's step this frame
src     = $10                   ; a letter's eight bytes (two bytes)
dst     = $12                   ; where they go (two bytes)
        * = $0810
start   jmp setup               ; the program is at $4000

* = $4000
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
        lda #$0b                ; the screen off while it is filled
        sta CTRL1
        lda #BORDER_COLOUR
        sta BORDER
        lda #PAPER
        sta BACKGROUND
        lda #0                  ; no sprites
        sta SPENA
        ldx #0                  ; the screen and Color RAM, from their copies
-       lda screen,x
        sta SCREEN,x
        lda screen+$100,x
        sta SCREEN+$100,x
        lda screen+$200,x
        sta SCREEN+$200,x
        lda screen+$2e8,x
        sta SCREEN+$2e8,x
        lda colours,x
        sta COLRAM,x
        lda colours+$100,x
        sta COLRAM+$100,x
        lda colours+$200,x
        sta COLRAM+$200,x
        lda colours+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #$1e                ; the screen at $0400, the letters at $3800
        sta MEMPTR
        lda #$08                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #0
        sta frames
        sta flag
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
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

; ---- the main program: a frame's work, after line 251
main    lda flag                ; the frame's interrupt has run?
        beq main
        lda #0
        sta flag
        jsr dycp
        jmp main

; dycp: for each column, its letter out of its old height and into the
; new one
dycp    lda frames
        asl                     ; 2 steps a frame
        sta phase
        ldx #39                 ; the columns, right to left
.col    lda stlo,x              ; the column's 40 bytes
        sta dst
        lda sthi,x
        sta dst+1
        ldy oldy,x              ; out of the old height...
        lda #0
        sta (dst),y
        iny
        sta (dst),y
        iny
        sta (dst),y
        iny
        sta (dst),y
        iny
        sta (dst),y
        iny
        sta (dst),y
        iny
        sta (dst),y
        iny
        sta (dst),y
        txa                     ; the new height: the wave's step
        asl
        asl                     ; 4 steps a column
        clc
        adc phase
        and #63
        tay
        lda wave,y
        sta oldy,x              ; kept for the next frame
        clc
        adc dst
        sta dst
        bcc +
        inc dst+1
+       lda glo,x               ; the letter's eight bytes
        sta src
        lda ghi,x
        sta src+1
        ldy #0
        lda (src),y
        sta (dst),y
        iny
        lda (src),y
        sta (dst),y
        iny
        lda (src),y
        sta (dst),y
        iny
        lda (src),y
        sta (dst),y
        iny
        lda (src),y
        sta (dst),y
        iny
        lda (src),y
        sta (dst),y
        iny
        lda (src),y
        sta (dst),y
        iny
        lda (src),y
        sta (dst),y
        dex
        bmi +
        jmp .col
+
dycped  rts

; ---- the frame's interrupt, line 251
birq    pha
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #1                  ; the main program may go
        sta flag
        lda #1                  ; acknowledged
        sta IRR
        pla
        rti
nmi     rti                     ; RESTORE: back at once

; ---- the tables
; wave: the letters' heights, 0-32
wave    !byte 16, 18, 19, 21, 22, 24, 25, 26, 27, 28, 29, 30, 31, 31, 32, 32, 32
        !byte 32, 32, 31, 31, 30, 29, 28, 27, 26, 25, 24, 22, 21, 19, 18, 16, 14
        !byte 13, 11, 10, 8, 7, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0, 0, 0, 1, 1, 2, 3, 4
        !byte 5, 6, 7, 8, 10, 11, 13, 14
oldy    !fill 40, 0             ; each column's height now
; stlo: each column's first byte
stlo    !byte 192, 232, 16, 56, 96, 136, 176, 216, 0, 40, 80, 120, 160, 200, 240
        !byte 24, 64, 104, 144, 184, 224, 8, 48, 88, 128, 168, 208, 248, 32, 72
        !byte 112, 152, 192, 232, 16, 56, 96, 136, 176, 216
sthi    !byte 57, 57, 58, 58, 58, 58, 58, 58, 59, 59, 59, 59, 59, 59, 59, 60, 60
        !byte 60, 60, 60, 60, 61, 61, 61, 61, 61, 61, 61, 62, 62, 62, 62, 62, 62
        !byte 63, 63, 63, 63, 63, 63
; glo: each column's letter
glo     !byte 0, 0, 40, 176, 40, 144, 200, 0, 96, 40, 160, 160, 40, 144, 0, 8, 160
        !byte 0, 72, 160, 152, 0, 120, 184, 112, 0, 64, 40, 72, 56, 64, 160, 88, 0
        !byte 32, 200, 24, 128, 0, 0
ghi     !byte 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112
        !byte 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112
        !byte 112, 112, 112, 112, 113, 112, 112, 112, 112, 112, 112, 112
; screen: the screen, 1,000 bytes
screen  !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4
        !byte 25, 3, 16, 43, 0, 4, 9, 6, 6, 5, 18, 5, 14, 20, 0, 25, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 8, 1, 18, 1, 3
        !byte 20, 5, 18, 0, 16, 15, 19, 9, 20, 9, 15, 14, 19, 37, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 6, 15, 18, 20, 25, 0, 3, 15, 12, 21, 13, 14, 19, 0, 15, 6, 0, 6
        !byte 9, 22, 5, 0, 3, 8, 1, 18, 1, 3, 20, 5, 18, 19, 38, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 5, 1, 3, 8, 0, 12, 5, 20, 20, 5, 18, 0, 23, 18, 9, 20
        !byte 20, 5, 14, 0, 9, 14, 20, 15, 0, 9, 20, 19, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 15, 23, 14, 0, 3, 15, 12, 21, 13, 14, 38, 0, 1, 20, 0, 9, 20
        !byte 19, 0, 15, 23, 14, 0, 8, 5, 9, 7, 8, 20, 37, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 56, 61, 66, 71, 76, 81, 86, 91, 96, 101, 106
        !byte 111, 116, 121, 126, 131, 136, 141, 146, 151, 156, 161, 166, 171, 176
        !byte 181, 186, 191, 196, 201, 206, 211, 216, 221, 226, 231, 236, 241, 246
        !byte 251, 57, 62, 67, 72, 77, 82, 87, 92, 97, 102, 107, 112, 117, 122
        !byte 127, 132, 137, 142, 147, 152, 157, 162, 167, 172, 177, 182, 187, 192
        !byte 197, 202, 207, 212, 217, 222, 227, 232, 237, 242, 247, 252, 58, 63
        !byte 68, 73, 78, 83, 88, 93, 98, 103, 108, 113, 118, 123, 128, 133, 138
        !byte 143, 148, 153, 158, 163, 168, 173, 178, 183, 188, 193, 198, 203, 208
        !byte 213, 218, 223, 228, 233, 238, 243, 248, 253, 59, 64, 69, 74, 79, 84
        !byte 89, 94, 99, 104, 109, 114, 119, 124, 129, 134, 139, 144, 149, 154
        !byte 159, 164, 169, 174, 179, 184, 189, 194, 199, 204, 209, 214, 219, 224
        !byte 229, 234, 239, 244, 249, 254, 60, 65, 70, 75, 80, 85, 90, 95, 100
        !byte 105, 110, 115, 120, 125, 130, 135, 140, 145, 150, 155, 160, 165, 170
        !byte 175, 180, 185, 190, 195, 200, 205, 210, 215, 220, 225, 230, 235, 240
        !byte 245, 250, 255, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 9, 7, 8, 20, 0, 2, 25
        !byte 20, 5, 19, 0, 15, 21, 20, 38, 0, 5, 9, 7, 8, 20, 0, 2, 25, 20, 5, 19
        !byte 0, 9, 14, 38, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 15, 18
        !byte 20, 25, 0, 20, 9, 13, 5, 19, 0, 1, 0, 6, 18, 1, 13, 5, 37, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 3, 8, 1, 16, 20, 5, 18, 0, 30, 30, 43, 0, 4, 25
        !byte 3, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0
; colours: Color RAM, 1,000 bytes
colours !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3
        !byte 3, 13, 13, 5, 5, 1, 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3
        !byte 13, 13, 5, 5, 1, 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13
        !byte 13, 5, 5, 1, 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13
        !byte 5, 5, 1, 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13, 5
        !byte 5, 1, 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13, 5, 5
        !byte 1, 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13, 5, 5, 1
        !byte 1, 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13, 5, 5, 1, 1
        !byte 7, 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13, 5, 5, 1, 1, 7
        !byte 7, 8, 8, 10, 10, 2, 2, 4, 4, 14, 14, 3, 3, 13, 13, 5, 5, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 15, 15, 15, 15, 15, 15, 15
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1

* = $7000
glyphs  !binary "letters.bin"   ; the 44 letters, eight bytes each

* = $3800
        !binary "dycpcs.bin"    ; the characters
