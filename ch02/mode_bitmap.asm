; mode_bitmap.asm -- chapter 2: the picture of scene02.py in hires bitmap: two colours in every 8 x 8 cell.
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
done    jmp done

screen_data !binary "mode_bitmap_screen.bin"

* = $2000                       ; where MEMPTR says the bitmap is
        !binary "mode_bitmap_bitmap.bin"
