; mode_sprites.asm -- chapter 2: the picture of scene02.py in the hires bitmap, and eight sprites.
; The data was made by scene02.py from the same 320 x 200 picture for all
; five modes. Only the registers below differ from one mode to the next.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        lda #$3b                ; bitmap mode, screen on, 25 rows
        sta CTRL1
        lda #$c8                ; 40 columns
        sta CTRL2
        lda #$18                ; colours at $0400, bitmap at $2000
        sta MEMPTR
        ldx #0                  ; screen_data to SCREEN: 1,000 bytes
-       lda screen_data,x
        sta SCREEN,x
        lda screen_data + $100,x
        sta SCREEN + $100,x
        lda screen_data + $200,x
        sta SCREEN + $200,x
        lda screen_data + $2e8,x
        sta SCREEN + $2e8,x
        inx
        bne -
        ldx #7                  ; the pointers: hires shape, multicolour shape
-       lda pointers,x
        sta SCREEN + $3f8,x
        lda colours,x
        sta SP0COL,x
        dex
        bpl -
        ldx #15                 ; X and Y of the eight
-       lda places,x
        sta SP0X,x
        dex
        bpl -
        lda #$00                ; 0 black: pair %01, the string
        sta SPMC0
        lda #$01                ; 1 white: pair %11, the light
        sta SPMC1
        lda #$f0                ; sprites 4-7 in multicolour
        sta SPMC
        lda #$80                ; sprite 7 twice as wide
        sta SPEXPX
        lda #$80                ; and twice as tall
        sta SPEXPY
        lda #$ff                ; all eight on
        sta SPENA
        jmp done
pointers
        !byte $fd, $fd, $fd, $fd, $fe, $fe, $fe, $fe
colours
        !byte $01, $07, $03, $05, $0a, $0d, $0e, $0f
places                          ; X, Y: the window starts at X 24, Y 50
        !byte $a0, $3e, $bc, $4c, $d8, $3a, $f4, $4a
        !byte $9c, $62, $b8, $6e, $d4, $5e, $ee, $6a
done    jmp done

screen_data !binary "mode_bitmap_screen.bin"

* = $2000                       ; where MEMPTR says the bitmap is
        !binary "mode_bitmap_bitmap.bin"
* = $3f40                       ; the sprites' shapes, blocks 253 and 254
        !binary "balloons.bin"
