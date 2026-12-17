; rle.asm -- chapter 13: the fixed picture packed by tools/rle.py, 10,001 bytes
; in 6,935, taken in at $2000; unrle unpacks it to $6000, with the screen off,
; and show puts it on the screen. The monitor stops at unpack and unpack_end.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
KOALA   = $6000                 ; a Koala file: the bitmap...
KSCREEN = $7f40                 ; ...the screen bytes...
KCOLOUR = $8328                 ; ...Color RAM...
KBACK   = $8710                 ; ...and the background
VSCREEN = $4400                 ; the screen the VIC-II reads, in bank 1
; ---- zero page
src     = $fb                   ; unrle: where it reads, $fb/$fc...
dst     = $fd                   ; ...and where it writes, $fd/$fe
wait    = $02                   ; fade: the frames still to wait...
steps   = $03                   ; ...the steps still to do
hi      = $04                   ; mkfade: the high nybble
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #0
        sta BORDER
        lda #$0b                ; the screen off: no bad lines while unpacking
        sta CTRL1
        lda #<$2000
        sta src
        lda #>$2000
        sta src+1
        lda #<$6000
        sta dst
        lda #>$6000
        sta dst+1
unpack  jsr unrle
unpack_end jsr show
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- unrle: the packed stream at (src) unpacked to (dst). A control byte c:
; ---- $00-$7f, the next c+1 bytes as they are; $80-$fe, the next byte c-$7e
; ---- times; $ff, the end. Y stays 0; src and dst move one byte at a time
unrle   ldy #0
urnext  lda (src),y             ; the control byte
        inc src
        bne urc1
        inc src+1
urc1    cmp #$ff
        beq urdone
        cmp #$80
        bcs urrun
        tax                     ; $00-$7f: c+1 bytes to copy
        inx
urcopy  lda (src),y
        sta (dst),y
        inc src
        bne urc2
        inc src+1
urc2    inc dst
        bne urc3
        inc dst+1
urc3    dex
        bne urcopy
        beq urnext
urrun   sbc #$7e                ; carry set: c-$7e, 2-128 times...
        tax
        lda (src),y             ; ...this byte
        inc src
        bne urrep
        inc src+1
urrep   sta (dst),y
        inc dst
        bne urc4
        inc dst+1
urc4    dex
        bne urrep
        beq urnext
urdone  rts

; ---- show: the Koala file at $6000 on the screen, cleanly. The screen goes
; ---- off first: the VIC-II reads DEN once a frame, so the frame being drawn
; ---- ends as it began and the next ones are border only. Then the colours,
; ---- the bank and the mode; DEN goes on last, and the picture appears whole
show    lda #$0b                ; DEN off
        sta CTRL1
copy    ldx #0                  ; 1,000 screen bytes and 1,000 of Color RAM
cploop  lda KSCREEN,x
        sta VSCREEN,x
        lda KSCREEN+$100,x
        sta VSCREEN+$100,x
        lda KSCREEN+$200,x
        sta VSCREEN+$200,x
        lda KSCREEN+$2e8,x
        sta VSCREEN+$2e8,x
        lda KCOLOUR,x
        sta COLRAM,x
        lda KCOLOUR+$100,x
        sta COLRAM+$100,x
        lda KCOLOUR+$200,x
        sta COLRAM+$200,x
        lda KCOLOUR+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne cploop
copy_end lda KBACK              ; the background
        sta BACKGROUND
        lda CIA2PRA
        and #%11111100
        ora #%00000010              ; bank 1: $4000-$7fff
        sta CIA2PRA
        lda #$18                ; the screen at $4400, the bitmap at $6000
        sta MEMPTR
        lda #$d8                ; MCM on
        sta CTRL2
        lda #$3b                ; BMM and DEN on
        sta CTRL1
shown   rts

; ---- the packed picture, without its load address
        * = $2000
packed  !binary "sunset_fixed.rle",,2
