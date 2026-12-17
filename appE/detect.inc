; detect.inc -- chapter 25: which VIC-II is this? Kept for the chapters after
; it. It counts the lines of a frame, as chapter 16 did, and the cycles from
; line 100 to line 200 with CIA 1's timer B, which counts every cycle,
; stolen or not; the two together name the chip.
;
;   !source "detect.inc"  at the end of a program: it holds code
;   jsr detect      with the interrupts off, from anywhere in a frame; back
;                   within three frames. Lines 100 and 200 must not be bad
;                   lines (with YSCROLL 3, as after power-on, they are not),
;                   and no sprite may be on them or on the line before. Timer
;                   B is left stopped
;   A, dchip        0 the 6569 (PAL), 1 the 6567R8 (NTSC), 2 the 6567R56A (the
;                   first NTSC chip), 3 the 6572 (PAL-N: the Drean C64),
;                   4 none of these
;   dlines          lines in a frame, two bytes
;   dcount          cycles from line 100 to line 200, two bytes: 100 lines
;   dcyc            cycles in a line, 63, 64 or 65; 0 if none fits
TB_LO   = $dc06                 ; CIA 1, timer B
TB_HI   = $dc07
TB_CTRL = $dc0f
DETECT_FROM = 100
DETECT_TO = 200

detect  lda #0
        sta dlast
-       bit CTRL1               ; wait until bit 8 of the line is 0...
        bmi -
-       bit CTRL1               ; ...then 1: line 256
        bpl -
dt1     lda CTRL1               ; bit 8 first...
        bpl dt2                 ; ...0: the frame is over
        ldx RASTER              ; then the low eight bits
        cpx dlast
        bcc dt1
        stx dlast               ; the highest so far
        bcs dt1                 ; (always)
dt2     lda dlast               ; lines = 256 + the highest + 1
        clc
        adc #1
        sta dlines
        lda #1
        adc #0
        sta dlines+1
        lda #$ff                ; timer B from $FFFF...
        sta TB_LO
        sta TB_HI
        lda #%00010000          ; ...loaded, and stopped
        sta TB_CTRL
        ldx #%00000001          ; X: go, counting cycles
        ldy #%00000000          ; Y: stop
        lda #DETECT_FROM - 1
-       cmp RASTER              ; the line before...
        bne -
        lda #DETECT_FROM
-       cmp RASTER              ; ...then the line: up to 6 cycles late
        bne -
        stx TB_CTRL             ; go
        lda #DETECT_TO - 1
-       cmp RASTER
        bne -
        lda #DETECT_TO
-       cmp RASTER              ; the same loop: as late, give or take 6
        bne -
        sty TB_CTRL             ; stop
        lda #$ff                ; the count: $FFFF less what is left
        sec
        sbc TB_LO
        sta dcount
        lda #$ff
        sbc TB_HI
        sta dcount+1
        ldx #3                  ; the length of a line: the highest limit
-       lda dcount              ; the count reaches
        cmp dlimlo,x
        lda dcount+1
        sbc dlimhi,x
        bcs +
        dex
        bpl -
+       inx                     ; -1 ... 3 -> 0 ... 4
        lda dlen,x
        sta dcyc
        ldx #3                  ; the chip: lines and length, in the table
-       lda dcyc
        cmp dtcyc,x
        bne +
        lda dlines
        cmp dtlo,x
        bne +
        lda dlines+1
        cmp dthi,x
        beq dt3
+       dex
        bpl -
        ldx #4                  ; none of the four
dt3     txa
        sta dchip
        rts

dlimlo  !byte <6250, <6350, <6450, <6550   ; 6250, 6350, 6450, 6550 cycles
dlimhi  !byte >6250, >6350, >6450, >6550
dlen    !byte 0, 63, 64, 65, 0      ; below, between, above the limits
dtcyc   !byte 63, 65, 64, 65          ; 6569, 6567R8, 6567R56A, 6572
dtlo    !byte <312, <263, <262, <312
dthi    !byte >312, >263, >262, >312
dlast   !byte 0
dlines  !word 0
dcount  !word 0
dcyc    !byte 0
dchip   !byte 0
