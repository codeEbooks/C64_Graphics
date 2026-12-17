; mode_ecm.asm -- chapter 2: the picture of scene02.py in extended background colour: four backgrounds, an ink for each cell, 64 characters.
; The data was made by scene02.py from the same 320 x 200 picture for all
; five modes. Only the registers below differ from one mode to the next.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        lda #$5b                ; extended background, screen on, 25 rows
        sta CTRL1
        lda #$c8                ; 40 columns
        sta CTRL2
        lda #$18                ; screen at $0400, characters at $2000
        sta MEMPTR
        lda #$06                ; background 0: screen codes 0-63
        sta BACKGROUND
        lda #$05                ; background 1: screen codes 64-127
        sta BG1
        lda #$04                ; background 2: screen codes 128-191
        sta BG2
        lda #$03                ; background 3: screen codes 192-255
        sta BG3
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
        ldx #0                  ; colour_data to COLRAM: 1,000 bytes
-       lda colour_data,x
        sta COLRAM,x
        lda colour_data + $100,x
        sta COLRAM + $100,x
        lda colour_data + $200,x
        sta COLRAM + $200,x
        lda colour_data + $2e8,x
        sta COLRAM + $2e8,x
        inx
        bne -
done    jmp done

screen_data !binary "mode_ecm_screen.bin"
colour_data !binary "mode_ecm_colour.bin"

* = $2000                       ; where MEMPTR says the characters are
        !binary "mode_ecm_chars.bin"
