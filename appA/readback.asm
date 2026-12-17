; readback.asm -- appendix A: what each of the VIC-II's 64 places gives back,
; written with $00 and with $FF; its 16 copies; the Color RAM's upper nybble
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BOOT    = $c000                 ; the 64 places as the program found them
PORTS   = $c040                 ; $00, $01, $DD00, $DD02 as the program found them
READ0   = $c044                 ; each place, written with $00 and read at once
READFF  = $c084                 ; each place, written with $FF and read at once
COPIES  = $c0c4                 ; copy k written with k, read through $D020
BACK    = $c0d4                 ; $D020 written with 15 - k, read through copy k
EMPTY   = $c0e4                 ; $D03F of copy k, read
COLOUR  = $c0f4                 ; $D800, read in the lower border
GHOST   = $3fff                 ; the byte of the idle state
LINE0   = 252                   ; the first line of the Color RAM's reads

!macro probe .r {                ; one place: $00, read; $FF, read; back
        lda #$00
        sta .r
        lda .r                  ; absolute: no read before the write
        sta READ0 + .r - VIC
        lda #$ff
        sta .r
        lda .r
        sta READFF + .r - VIC
        lda BOOT + .r - VIC     ; what it held
        sta .r
}

start   sei                     ; the KERNAL's interrupt would read $DC0D
        ldx #0
keep    lda VIC,x               ; LDA abs,X reads once: no side effect
        sta BOOT,x              ; but $D01E and $D01F, cleared
        inx
        cpx #64
        bne keep
        lda $00                 ; the 6510's port: direction...
        sta PORTS
        lda $01                 ; ...and data
        sta PORTS+1
        lda CIA2PRA             ; CIA 2: the bank...
        sta PORTS+2
        lda CIA2PRA+2           ; ...and the port's direction
        sta PORTS+3
        !for .p, 0, 63 { +probe VIC + .p }
        !for .k, 0, 15 {        ; the 16 copies
        lda #.k
        sta BORDER + $40 * .k   ; written through copy k...
        lda BORDER              ; ...read through the first
        sta COPIES + .k
        lda #15 - .k
        sta BORDER              ; written through the first...
        lda BORDER + $40 * .k   ; ...read through copy k
        sta BACK + .k
        lda VIC + $3f + $40 * .k ; the last place of copy k
        sta EMPTY + .k
}
        lda BOOT + BORDER - VIC
        sta BORDER
        ldx #0
cram    lda ghosts,x
        sta GHOST               ; what the chip reads in its idle cycles
        lda nybbles,x
        sta COLRAM              ; four bits are kept
        txa
        clc
        adc #LINE0              ; one line each: 252-255
wait    cmp RASTER
        bne wait
        !fill 10, $ea           ; 10 NOPs: the read in cycles 16-55
        lda COLRAM
        sta COLOUR,x
        inx
        cpx #4
        bne cram
        cli
done    nop                     ; capA.py reads RESULT here
idle    jmp idle
ghosts  !byte $a5, $5a, $a5, $5a
nybbles !byte $0f, $0f, $f0, $f0
