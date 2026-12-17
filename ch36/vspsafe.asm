; vspsafe.asm -- chapter 36: vsp.asm's late bad line every frame, from a
; program whose pages keep their fragile bytes equal: run with VICE's VSP
; crash on
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 14
PAPER   = 6
frames  = $02                   ; one more each frame
flag    = $03                   ; 1: the frame's interrupt has run
za      = $04                   ; the handlers keep A here...
zx      = $05                   ; ...X here...
zy      = $06                   ; ...and Y here
kk      = $08                   ; crunch.asm: the rows to take away this frame
tmp     = $0a                   ; scratch
pos     = $0c                   ; vsp.asm: the pixels moved, 0-319 (two bytes)
spr     = $10                   ; stretch.asm: the sprite
mask    = $11                   ; ...its bit clear
cnt     = $12                   ; ...rows to go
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
; the test pages: $8000-$8FFF hold the low byte of their address,
; $9000-$9FFF the same with $EA at every xx7 and xxF
        ldx #0
-       txa
        sta $8000,x
        sta $8100,x
        sta $8200,x
        sta $8300,x
        sta $8400,x
        sta $8500,x
        sta $8600,x
        sta $8700,x
        sta $8800,x
        sta $8900,x
        sta $8a00,x
        sta $8b00,x
        sta $8c00,x
        sta $8d00,x
        sta $8e00,x
        sta $8f00,x
        and #7
        cmp #7
        txa
        bcc +
        lda #$ea
+
        sta $9000,x
        sta $9100,x
        sta $9200,x
        sta $9300,x
        sta $9400,x
        sta $9500,x
        sta $9600,x
        sta $9700,x
        sta $9800,x
        sta $9900,x
        sta $9a00,x
        sta $9b00,x
        sta $9c00,x
        sta $9d00,x
        sta $9e00,x
        sta $9f00,x
        inx
        bne -
        ldx #$07                ; zero page and stack: $EA at every xx7 and xxF
        lda #$ea
-       sta $00,x
        sta $0100,x
        txa
        clc
        adc #8
        tax
        lda #$ea
        bcc -
        ldx #$07                ; page $FF: the handler's high byte at each
        lda #>virq
-       sta $ff00,x
        txa
        clc
        adc #8
        tax
        lda #>virq
        bcc -
        lda #$ea                ; the 24 bytes after the screen as well
        sta SCREEN+$3ef
        sta SCREEN+$3f7
        sta SCREEN+$3ff
        ldx #$fe                ; the stack from $01FE down: three bytes at most,
        txs                     ; never $01F7
        lda #<virq              ; the handler, line 54
        sta $fffe
        lda #>virq
        sta $ffff
        lda #$1f                ; the screen on: 25 rows, YSCROLL 7
        sta CTRL1
        lda #<virq              ; the first interrupt
        sta $fffe
        lda #>virq
        sta $ffff
        lda #54
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
        jmp main                ; the handler's page from here

; ---- the handler, line 54, and the main program: from $4800
* = $4800
virq    sta za                  ; A, X and Y kept in zero page: no stack
        stx zx
        sty zy
        nop                     ; $4806
        nop                     ; $4807: a firebreak
        lda #$18                ; line 54: YSCROLL 0
        sta CTRL1
        ldy #$1f                ; YSCROLL 7, for line 55
        nop                     ; $480f: a firebreak
        ldx #12                 ; a wait into line 55
bwait   dex
        bne bwait
        nop                     ; $4815
        nop                     ; $4816
        nop                     ; $4817: a firebreak
bstore  sty CTRL1               ; the bad line, late in line 55
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...and saves it all
        nop                     ; $481f: a firebreak
        lda frames              ; the count on the screen, in hundreds...
        ldx #26                 ; ...tens and units: codes 27-36 are 0-9
        sec
bhund   inx
        nop                     ; $4826
        nop                     ; $4827: a firebreak
        sbc #100
        bcs bhund
        adc #100
        nop                     ; $482e
        nop                     ; $482f: a firebreak
        stx SCREEN+888
        ldx #26
        sec
btens   inx
        nop                     ; $4837: a firebreak
        sbc #10
        bcs btens
        adc #10
        nop                     ; $483e
        nop                     ; $483f: a firebreak
        stx SCREEN+889
        clc
        adc #27
        nop                     ; $4846
        nop                     ; $4847: a firebreak
        sta SCREEN+890
        lda #1                  ; acknowledged
        nop                     ; $484d
        nop                     ; $484e
        nop                     ; $484f: a firebreak
        sta IRR
        ldy zy
        ldx zx
        nop                     ; $4857: a firebreak
        lda za
bout    rti
main    jmp main                ; nothing else to do
        !align 255, 0, $ea      ; the rest of the page: NOPs
nmi     rti                     ; RESTORE: back at once

; ---- the tables
; screen: the screen, 1,000 bytes
screen  !byte 22, 19, 16, 0, 0, 0, 0, 234, 3, 18, 1, 19, 8, 43, 0, 234, 23, 8, 1
        !byte 20, 0, 0, 0, 234, 22, 9, 3, 5, 0, 0, 0, 234, 4, 15, 5, 19, 37, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 5
        !byte 22, 5, 18, 25, 0, 0, 234, 16, 1, 7, 5, 0, 0, 0, 234, 8, 1, 19, 0, 30
        !byte 29, 0, 234, 2, 25, 20, 5, 19, 0, 0, 234, 1, 20, 0, 24, 24, 34, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 1
        !byte 14, 4, 0, 24, 24, 6, 234, 20, 8, 1, 20, 0, 0, 0, 234, 3, 1, 14, 0, 0
        !byte 0, 0, 234, 20, 1, 11, 5, 0, 0, 0, 234, 5, 1, 3, 8, 0, 0, 0, 234, 0
        !byte 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 15, 20, 8
        !byte 5, 18, 42, 19, 234, 2, 9, 20, 19, 37, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0
        !byte 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 1, 0, 16, 1, 7, 5
        !byte 0, 234, 23, 8, 15, 19, 5, 0, 0, 234, 30, 29, 0, 1, 18, 5, 0, 234, 1
        !byte 12, 12, 0, 20, 8, 5, 234, 19, 1, 13, 5, 0, 0, 0, 234, 0, 0, 0, 0, 0
        !byte 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0
        !byte 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 8, 1, 19, 0, 0, 0, 0
        !byte 234, 14, 15, 20, 8, 9, 14, 7, 234, 20, 15, 0, 12, 15, 19, 5, 234, 0
        !byte 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 20, 8, 9, 19, 0, 0, 0, 234
        !byte 19, 3, 18, 5, 5, 14, 0, 234, 11, 5, 5, 16, 19, 0, 0, 234, 6, 9, 22
        !byte 5, 0, 0, 0, 234, 2, 12, 1, 14, 11, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 3, 15, 12, 21, 13, 14, 19
        !byte 234, 6, 15, 18, 0, 0, 0, 0, 234, 20, 8, 5, 13, 37, 0, 0, 234, 0, 0
        !byte 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0
        !byte 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0
        !byte 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0
        !byte 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0
        !byte 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0
        !byte 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0
        !byte 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 6, 18, 1
        !byte 13, 5, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234
        !byte 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0
        !byte 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0
        !byte 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234
        !byte 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0, 0, 234, 0, 0, 0, 0, 0, 0
        !byte 0, 234, 0, 0, 0, 0, 0, 0, 0, 234
; colours: Color RAM, 1,000 bytes
colours !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 7, 1, 1, 1, 7, 7, 7, 7
        !byte 1, 1, 1, 1, 7, 7, 7, 7, 7, 7, 1, 1, 7, 7, 7, 7, 7, 1, 1, 1, 7, 7, 7
        !byte 7, 7, 7, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3
        !byte 3, 3, 3, 3, 3, 3, 1, 3, 3, 3, 3, 1, 1, 1, 1, 3, 3, 3, 1, 1, 1, 1, 1
        !byte 3, 3, 3, 3, 1, 1, 1, 1, 3, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 13, 13, 13, 13, 13, 13, 13, 1, 13, 13
        !byte 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 15, 15, 15, 15, 15, 15, 1, 1, 15, 15, 15, 15, 15, 1, 1, 1, 15
        !byte 15, 15, 15, 15, 15, 1, 1, 15, 15, 15, 15, 15, 15, 15, 1, 15, 15, 15
        !byte 15, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7, 1, 1, 1, 1, 7, 7, 7, 7, 7
        !byte 7, 1, 1, 7, 7, 7, 7, 7, 1, 1, 1, 7, 7, 7, 7, 1, 1, 1, 1, 7, 7, 7, 7
        !byte 7, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3
        !byte 3, 3, 3, 3, 3, 1, 3, 3, 3, 1, 1, 1, 1, 1, 3, 3, 3, 3, 3, 1, 1, 1, 1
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
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 7, 7, 7
        !byte 7, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1

* = $3800
        !binary "vspsafecs.bin" ; the characters
