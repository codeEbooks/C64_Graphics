; map_bitmap.asm -- chapter 6: a layout of a program's graphics, in bank 1
; ($4000-$7fff). The screen at $5c00, the bitmap at $6000,
; the sprites from $4000 (block 0 of the bank). $D018 = $78.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #0                  ; the border
        sta BORDER
        lda #0                  ; the background
        sta BACKGROUND
        lda #<(rings_bitmap)    ; the bitmap
        sta $fb
        lda #>(rings_bitmap)
        sta $fc
        lda #<($6000)
        sta $fd
        lda #>($6000)
        sta $fe
        lda #<8000
        sta $02
        lda #>8000
        sta $03
        jsr copy
        lda #<(rings_screen)    ; its colours
        sta $fb
        lda #>(rings_screen)
        sta $fc
        lda #<($5c00)
        sta $fd
        lda #>($5c00)
        sta $fe
        lda #<1000
        sta $02
        lda #>1000
        sta $03
        jsr copy
        lda #<(shape)           ; the sprite's shape: block 0
        sta $fb
        lda #>(shape)
        sta $fc
        lda #<($4000)
        sta $fd
        lda #>($4000)
        sta $fe
        lda #<63
        sta $02
        lda #>63
        sta $03
        jsr copy
        lda #0                  ; its pointer, the screen's last eight bytes
        sta $5ff8
        lda #80
        sta SP0X
        lda #80
        sta SP0Y
        lda #1
        sta SP0COL
        lda #1
        sta SPENA
        lda CIA2PRA             ; bank 1: bits 0-1 = %10
        and #%11111100
        ora #%00000010
        sta CIA2PRA
        lda #$78                ; the screen and the bitmap
        sta MEMPTR
        lda #$3b                ; bitmap mode
        sta CTRL1
done    clc                     ; everything is in place: the monitor saves the RAM here
-       bcc -                   ; and the program waits for ever

; ---- copy: ($02/$03) bytes from ($fb/$fc) to ($fd/$fe), one at a time
copy    ldy #0
-       lda ($fb),y
        sta ($fd),y
        inc $fb                 ; the next byte to read...
        bne +
        inc $fc
+       inc $fd                 ; ...and to write
        bne +
        inc $fe
+       lda $02                 ; one fewer to copy
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne -
        rts

shape   !byte $00, $ff, $00
        !byte $03, $ff, $c0
        !byte $07, $ff, $e0
        !byte $0f, $c3, $f0
        !byte $1f, $00, $f8
        !byte $1e, $00, $78
        !byte $3c, $00, $3c
        !byte $3c, $00, $3c
        !byte $3c, $00, $3c
        !byte $3c, $00, $3c
        !byte $3c, $00, $3c
        !byte $3c, $00, $3c
        !byte $3c, $00, $3c
        !byte $1e, $00, $78
        !byte $1f, $00, $f8
        !byte $0f, $c3, $f0
        !byte $07, $ff, $e0
        !byte $03, $ff, $c0
        !byte $00, $ff, $00
        !byte $00, $00, $00
        !byte $00, $00, $00
rings_bitmap !binary "rings_bitmap.bin"
rings_screen !binary "rings_screen.bin"
!if * > $4000 { !error "the program runs into bank 1" }
