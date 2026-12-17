; pic.asm -- chapter 7: a picture, to see what grey does to it. An evening
; sea: a sky in three blues, the sun, a headland, a boat, a beach. The 8,000
; bytes of the bitmap and the 1,000 colour bytes were drawn by gen07.py.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        lda #$3b                ; bitmap mode, screen on, 25 rows (chapter 11)
        sta CTRL1
        lda #$08                ; 40 columns, no multicolour
        sta CTRL2
        lda #$18                ; colours at $0400, bitmap at $2000 (chapter 6)
        sta MEMPTR

        ldx #0                  ; the colour bytes, to the screen
-       lda colours,x
        sta SCREEN,x
        lda colours + $100,x
        sta SCREEN + $100,x
        lda colours + $200,x
        sta SCREEN + $200,x
        lda colours + $2e8,x
        sta SCREEN + $2e8,x
        inx
        bne -
        jmp *

colours !binary "pic_screen.bin"

* = $2000                       ; the bitmap, where $d018 says it is
        !binary "pic_bitmap.bin"
