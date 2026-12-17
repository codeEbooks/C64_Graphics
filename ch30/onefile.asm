; onefile.asm -- chapter 30: intro.prg and intro65.prg in one file, packed:
; chapter 25's detect.inc names the machine, and the right one is unpacked
; where it belongs and started
; The packed bytes are tools/pack.py's: intro.pak and intro65.pak.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
HIGH    = $6000                 ; the packed bytes and this code are moved here
LOAD    = $0801                 ; where both programs load
START   = $0810                 ; ...and start
src     = $20                   ; the packed bytes being read (two bytes)
dst     = $22                   ; the byte being written (two bytes)
frm     = $24                   ; a copy's first byte (two bytes)
start   sei                     ; no interrupts: detect wants none
        lda #<moved             ; everything after this code...
        sta src
        lda #>moved
        sta src+1
        lda #<HIGH              ; ...to HIGH, out of the programs' way
        sta dst
        lda #>HIGH
        sta dst+1
        ldx #>(moved_end - moved + 255) ; pages
        ldy #0
-       lda (src),y
        sta (dst),y
        iny
        bne -
        inc src+1
        inc dst+1
        dex
        bne -
        jmp go

moved
!pseudopc HIGH {
go      jsr detect              ; 0: the 6569, 1: the 6567R8 (chapter 25)
        ldx #<pal               ; the PAL program...
        ldy #>pal
        cmp #1
        bne +
        ldx #<ntsc              ; ...or the NTSC one
        ldy #>ntsc
+       stx src
        sty src+1
        lda #<LOAD
        sta dst
        lda #>LOAD
        sta dst+1
unpack  jsr unpacked            ; the program, where it belongs...
        jmp START               ; ...and started

; unpacked: tools/pack.py's pieces, from src to dst, until $ff
unpacked ldy #0
piece   lda (src),y             ; the piece's first byte
        jsr nextsrc
        cmp #$ff                ; the end?
        beq done
        cmp #$80                ; $00-$7f: bytes as they are
        bcs copy
        tax
        inx                     ; n + 1 of them
-       lda (src),y
        sta (dst),y
        jsr nextsrc
        jsr nextdst
        dex
        bne -
        beq piece               ; (always)
copy    and #$7f                ; $80-$fe: a copy, n - $80 + 3 bytes...
        clc
        adc #3
        tax
        lda dst                 ; ...from this many bytes back
        sec
        sbc (src),y
        sta frm
        iny
        lda dst+1
        sbc (src),y
        sta frm+1
        dey
        jsr nextsrc
        jsr nextsrc
-       lda (frm),y
        sta (dst),y
        inc frm
        bne +
        inc frm+1
+       jsr nextdst
        dex
        bne -
        beq piece               ; (always)
done    rts
nextsrc inc src
        bne +
        inc src+1
+       rts
nextdst inc dst
        bne +
        inc dst+1
+       rts

!source "detect.inc"
pal     !binary "intro.pak"     ; intro.prg, packed
ntsc    !binary "intro65.pak"   ; intro65.prg, packed
}
moved_end
