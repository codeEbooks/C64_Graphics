; steal.asm -- chapter 2: where the VIC-II stops the processor. The screen
; is on (25 bad lines) and shows nothing but spaces; eight sprites with no
; pixels have their DMA in lines 252-272, in the lower border. The loop
; turns the border and the background black (X), then white (Y), and takes
; 21 cycles: three to a line of 63, so the stripes stand in columns, and
; they move sideways after every line where the processor had to wait.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts: nothing else runs
        lda #0                  ; 0 black, both
        sta BORDER
        sta BACKGROUND
        ldx #0                  ; 1,000 cells: four strips of 256, the last
-       lda #$20                ; one overlapping the third
        sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        lda #1
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -

        lda #0                  ; the sprites' 63 bytes: all 0, no pixel
        ldx #62
-       sta $0340,x
        dex
        bpl -
        ldx #7
-       lda #13                 ; every sprite's pointer: block 13, $0340
        sta SCREEN + $3f8,x
        dex
        bpl -
        ldx #14
-       lda #252                ; Y 252: below the window
        sta SP0Y,x
        lda #0
        sta SP0X,x
        dex
        dex
        bpl -
        lda #%11111111          ; all eight sprites on
        sta SPENA
        ldx #0                  ; 0 black
        ldy #1                  ; 1 white
loop    stx BORDER              ; 4 cycles
        stx BACKGROUND          ; 4 cycles
        nop                     ; 2 cycles
        sty BORDER              ; 4 cycles
        sty BACKGROUND          ; 4 cycles
        jmp loop                ; 3 cycles
