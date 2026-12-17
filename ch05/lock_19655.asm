; lock_19655.asm -- chapter 5: a CIA timer with a period of 19,655 cycles.
; Timer A of CIA 1 counts down every cycle of the machine; in continuous
; mode it reloads itself when it runs out, so it runs out every
; 19,655 cycles exactly. Each time, the program reads RASTER. If the
; frame is that long too, it reads the same line every time; if not, the
; line it reads drifts, a line for every 63 (or 65, or 64) cycles of
; difference added up. The screen is off: the VIC-II takes no cycles.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

TA_LO   = $dc04
TA_HI   = $dc05
TA_CTRL = $dc0e
buf     = $4000
PERIOD  = 19655

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #0                  ; timer A stopped
        sta TA_CTRL
        lda #<(PERIOD-1)        ; the latch: PERIOD-1 ... 0, then again
        sta TA_LO
        lda #>(PERIOD-1)
        sta TA_HI
        lda #$0b                ; the screen off
        sta CTRL1
-       bit CTRL1               ; a whole frame with the screen off
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        lda #100                ; wait for line 100
-       cmp RASTER
        bne -
        lda #%00010001          ; load the latch, start, continuous
        sta TA_CTRL
        lda CIA1ICR             ; no flag left from before
        ldx #0
wait    lda CIA1ICR             ; bit 0: timer A ran out (reading clears it)
        lsr
        bcc wait
        lda RASTER              ; where the beam is
        sta buf,x
        inx
        bne wait                ; 256 times
        jsr page
        lda #<(buf)
        sta $fb
        lda #>(buf)
        sta $fc
        lda #<(SCREEN+80)
        sta $fd
        lda #>(SCREEN+80)
        sta $fe
        lda #<256
        sta $02
        lda #>256
        sta $03
        jsr hexout
        jmp *

; ---- page: the screen of a report. Black on white, a grey border, every
; ---- cell a space, and on row 0 the key that tools/screen.py reads
page    lda #0
        sta SPENA
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #1                  ; 1 white paper
        sta BACKGROUND
        lda #12                 ; 12 grey border
        sta BORDER
        ldx #0
-       lda #$20                ; a space in every cell...
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; ...and 0 black ink
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        ldx #keyend-key-1       ; row 0: the key
-       lda key,x
        sta SCREEN,x
        dex
        bpl -
        rts

; ---- hexout: ($02/$03) bytes from ($fb/$fc) as two hexadecimal digits
; ---- each, one after the other from the cell ($fd/$fe): 20 to a row
hexout  ldy #0
        lda ($fb),y
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        iny
        sta ($fd),y
        inc $fb                 ; the next byte
        bne +
        inc $fc
+       clc                     ; two cells further on
        lda $fd
        adc #2
        sta $fd
        bcc +
        inc $fe
+       lda $02                 ; one fewer to print
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne hexout
        rts

key                             ; the key: these characters, in this order
hexdig  !scr "0123456789abcdef"
        !byte $20, $a0          ; a space, a reverse space
        !scr ".x"
keyend

