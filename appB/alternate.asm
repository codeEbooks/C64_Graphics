; alternate.asm -- appendix B: the cycles a line takes from the processor,
; seen by a sled of NOPs: the sprites the even ones on one band, the odd ones
; on another; four cycles between the wait and the sled
!cpu 6510
!source "vic.inc"
!source "stub.inc"
FIRST   = 44                    ; the sled starts on this line
RFIRST  = 24                    ; the reads of RASTER start on this line

start   sei                     ; nothing may interrupt the sleds
rwait   lda RASTER
        cmp #RFIRST
        bne rwait
        bit CTRL1
        bmi rwait
        jsr reads               ; 192 reads of the line register
        jsr pass
        ldx #15
place   lda xy,x                ; the eight sprites' X and Y
        sta SP0X,x
        dex
        bpl place
        ldx #7
ptr     lda #13                 ; every sprite's data at $0340
        sta SCREEN + $3f8,x
        dex
        bpl ptr
        lda #0
        sta MSIGX
        lda #$ff
        sta SPENA               ; all eight on
wait    lda RASTER              ; line FIRST, not FIRST + 256
        cmp #FIRST
        bne wait
        bit CTRL1
        bmi wait
        nop                     ; four cycles
        nop
        jsr sled
        jsr pass
        cli
done    jmp done
pass    rts                     ; capB.py reads the CPU history here
xy      !byte 24, 50, 56, 80, 88, 50, 120, 80 ; X and Y, sprites 0-3
        !byte 152, 50, 184, 80, 216, 50, 248, 80 ; sprites 4-7
        !align 255, 0
reads   !for .k, 1, 96 { lda RASTER : lda RASTER : bit $02 }
        rts
        !align 255, 0           ; the sled on a page of its own
sled    !fill 6000, $ea         ; 6000 NOPs: every cycle a read
        rts
