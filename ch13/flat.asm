; flat.asm -- chapter 13: the picture of tools/mcconv.py, each wide pixel the
; nearest of the sixteen colours: a Koala file, taken in at $6000 and shown
; cleanly: the screen off, the screen bytes copied to $4400 and Color RAM from
; the file, the background set, bank 1 chosen, the multicolour bitmap on, and
; the screen on again.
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
        jsr show
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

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

; ---- the Koala file, without its two bytes of load address: they say $6000
        * = KOALA
        !binary "sunset_flat.koa",,2
