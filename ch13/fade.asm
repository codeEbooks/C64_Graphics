; fade.asm -- chapter 13: the fixed picture faded to black: every colour one
; step darker down its ramp of chapter 7, five times, each level on the screen
; for 25 frames. The monitor stops at step and stepped.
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
fade2   = $c000                 ; 256 bytes: both nybbles of a screen byte, darker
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
        jsr mkfade
        jsr show
        lda #5                  ; 5 steps
        sta steps
level   lda #25                 ; each level 25 frames
        sta wait
hold    jsr frame
        dec wait
        bne hold
step    jsr fstep
stepped dec steps
        bne level
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen

; ---- mkfade: fade2, 256 bytes at $c000: for every screen byte, both its
; ---- colours one step darker
mkfade  ldx #0
mkloop  txa
        lsr
        lsr
        lsr
        lsr
        tay
        lda fade,y              ; the high nybble's colour, darker...
        asl
        asl
        asl
        asl
        sta hi
        txa
        and #$0f
        tay
        lda fade,y              ; ...and the low one's
        ora hi
        sta fade2,x
        inx
        bne mkloop
        rts

; ---- fstep: every colour of the picture one step darker. The screen in four
; ---- parts of 250 bytes, each once: an in-place step must not see a byte twice
fstep   ldx #250
fsloop  ldy VSCREEN-1,x
        lda fade2,y
        sta VSCREEN-1,x
        ldy VSCREEN+249,x
        lda fade2,y
        sta VSCREEN+249,x
        ldy VSCREEN+499,x
        lda fade2,y
        sta VSCREEN+499,x
        ldy VSCREEN+749,x
        lda fade2,y
        sta VSCREEN+749,x
        lda COLRAM-1,x          ; Color RAM has four bits: the rest is noise
        and #$0f
        tay
        lda fade,y
        sta COLRAM-1,x
        lda COLRAM+249,x
        and #$0f
        tay
        lda fade,y
        sta COLRAM+249,x
        lda COLRAM+499,x
        and #$0f
        tay
        lda fade,y
        sta COLRAM+499,x
        lda COLRAM+749,x
        and #$0f
        tay
        lda fade,y
        sta COLRAM+749,x
        dex
        bne fsloop
        lda BACKGROUND          ; and the background
        and #$0f
        tay
        lda fade,y
        sta BACKGROUND
        rts

; ---- frame: waits for line 251, the lower border, and for its end
frame   lda #251
frw1    cmp RASTER
        bne frw1
frw2    cmp RASTER
        beq frw2
        rts

; ---- each colour one step darker: 0-15
fade    !byte 0, 15, 9, 14, 6, 11, 0, 10, 2, 0, 8, 0, 11, 5, 6, 12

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

        * = KOALA
        !binary "sunset_fixed.koa",,2
