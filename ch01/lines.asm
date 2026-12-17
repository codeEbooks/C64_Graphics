; lines.asm -- chapter 1: how many lines a frame has. The program watches
; RASTER and the top bit of CTRL1 (bit 8 of the line) for 10 frames,
; keeps the highest line it sees, and prints the count of lines in row 2.
; Row 0 is the key that tools/screen.py reads the photograph with.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        sta BACKGROUND
        ldx #0                  ; 1,000 spaces in white: four strips of 256,
-       lda #$20                ; the last one overlapping the third
        sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        lda #1                  ; 1 white
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -

        ldx #16
-       lda key,x               ; row 0: the key
        sta SCREEN,x
        dex
        bpl -

        lda #10
        sta frames
        lda #0
        sta best
high    lda CTRL1               ; wait for line 256: bit 7 of CTRL1 is
        bpl high                ; bit 8 of the line number
sample  ldx RASTER              ; the low eight bits of the line,
        lda CTRL1               ; and bit 8 again, after them:
        bpl wrapped             ; 0 means the frame began in between
        cpx best
        bcc sample
        stx best                ; the highest so far
        jmp sample
wrapped dec frames
        bne high

        clc                     ; lines = 256 + best + 1
        lda best
        adc #1
        sta nlo
        lda #1
        sta nhi
        ldy #0                  ; three digits, for 100, 10 and 1
        ldx #2
digit   lda #$30                ; screen code of 0
        sta d
sub     sec                     ; subtract the power of ten while it goes
        lda nlo
        sbc pow,x
        sta t
        lda nhi
        sbc #0
        bcc next
        sta nhi
        lda t
        sta nlo
        inc d
        jmp sub
next    lda d
        sta SCREEN + 80,y       ; row 2
        iny
        dex
        bpl digit
done    jmp done

pow     !byte 1, 10, 100
frames  !byte 0
best    !byte 0
nlo     !byte 0
nhi     !byte 0
d       !byte 0
t       !byte 0
key
        !byte $30, $31, $32, $33, $34, $35, $36, $37, $38, $39, $01, $02
        !byte $03, $04, $05, $06, $20
