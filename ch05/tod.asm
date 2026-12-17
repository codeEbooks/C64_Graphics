; tod.asm -- chapter 5: frames in a minute of the clock of day.
; CIA 1's TOD counts tenths of a second from the mains, 50 or 60 Hz,
; not from the VIC-II. The program sets it to 0, waits for its first
; tenth, then counts the frames until it shows 1:00.1: that many
; minutes, to the tick.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

TOD10   = $dc08                 ; tenths
TODSEC  = $dc09
TODMIN  = $dc0a
TODHR   = $dc0b
CRA     = $dc0e                 ; bit 7: the mains is 50 Hz (1) or 60 (0)
CRB     = $dc0f                 ; bit 7: writes set the alarm (1) or the clock
PALFLAG = $02a6                 ; the KERNAL's: 1 on a PAL machine
frames  = $4000                 ; 2 bytes, high first

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda CRA                 ; the mains: 50 Hz where the KERNAL found PAL
        and #$7f
        ldx PALFLAG
        beq +
        ora #$80
+       sta CRA
        lda CRB                 ; writes go to the clock
        and #$7f
        sta CRB
        lda #0                  ; 0:00:00.0 (writing the hours stops the clock,
        sta TODHR               ; writing the tenths starts it)
        sta TODMIN
        sta TODSEC
        sta TOD10
        sta frames
        sta frames+1
-       lda TOD10               ; wait for the first tenth
        beq -
count   bit CTRL1               ; a new frame: the ninth bit goes 1...
        bpl count
-       bit CTRL1               ; ...then 0
        bmi -
        lda TODMIN              ; has the clock got to the end already?
        cmp #1                  ; 1 minute(s)...
        bne +
        lda TOD10               ; ...and the tenth after it
        bne done                ; yes: this frame began after the end
+       inc frames+1            ; no: one more frame inside the minute
        bne count
        inc frames
        jmp count
done    jsr page
        lda #<(frames)
        sta $fb
        lda #>(frames)
        sta $fc
        lda #<(SCREEN+80)
        sta $fd
        lda #>(SCREEN+80)
        sta $fe
        lda #<2
        sta $02
        lda #>2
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

