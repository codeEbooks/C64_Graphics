; speed.asm -- chapter 25: three balls, three seconds: one pixel a frame, the
; chip's step a frame, one pixel a tick of a 50 Hz timer
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
SPEED   = 50                    ; pixels a second
TICKS   = 150                   ; 150 ticks of 50 a second: three seconds
x0      = $30                   ; ball 0: the chip's step; pixels...
f0      = $31                   ; ...and 1/256 of a pixel
x1      = $32                   ; ball 1: a pixel a tick
x2      = $33                   ; ball 2: a pixel a frame
ticks   = $34
frames  = $35                   ; two bytes
chip    = $37
stepf   = $38                   ; the chip's step: fraction...
stepi   = $39                   ; ...and pixels
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white window
        sta BACKGROUND
        ldx #0                  ; the screen: spaces in black
-       lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #$15                ; the screen at $0400, the ROM's capitals
        sta MEMPTR
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        jsr detect              ; A: the chip, 0-4
        sta chip
        cmp #4                  ; one of the four?
        bcc known
        lda #2                  ; no: a red border, and the report
        sta BORDER
        jmp report
known   tax                     ; the chip's own numbers, from the tables
        lda tstepf,x
        sta stepf
        lda tstepi,x
        sta stepi
        lda tlatlo,x            ; CIA 2's timer A: a tick every 1/50 s
        sta $dd04
        lda tlathi,x
        sta $dd05
        lda #24                 ; the balls at the left edge
        sta x0
        sta x1
        sta x2
        lda #0
        sta f0
        sta ticks
        sta frames
        sta frames+1
        ldx #62                 ; the ball's shape, to $0340
-       lda ball,x
        sta $0340,x
        dex
        bpl -
        ldx #2                  ; three sprites, block 13, black
-       lda #13
        sta SCREEN+$3f8,x
        lda #0
        sta SP0COL,x
        dex
        bpl -
        lda #144                ; ball 0 on text row 12
        sta SP0Y+0
        lda #168                ; ball 1 on text row 15
        sta SP0Y+2
        lda #192                ; ball 2 on text row 18
        sta SP0Y+4
        lda #%00000111
        sta SPENA
        lda #%00010001          ; the timer: load, go, again and again
        sta $dd0e
        lda $dd0d               ; no tick waiting
        lda #<tone
        sta $fb
        lda #>tone
        sta $fc
        ldx #18
        ldy #28
        jsr print
        lda #<tstep
        sta $fb
        lda #>tstep
        sta $fc
        ldx #12
        ldy #28
        jsr print
        lda #<ttick
        sta $fb
        lda #>ttick
        sta $fc
        ldx #15
        ldy #28
        jsr print
; ---- once a frame, in line 251
frame   lda #250
-       cmp RASTER              ; line 250...
        bne -
        lda #251
-       cmp RASTER              ; ...then 251: once a frame
        bne -
        inc frames
        bne +
        inc frames+1
+       inc x2                  ; ball 2: a pixel a frame
        clc                     ; ball 0: the chip's step
        lda f0
        adc stepf
        sta f0
        lda x0
        adc stepi
        sta x0
        lda $dd0d               ; a tick since the last frame?
        and #1                  ; (never two: a frame is shorter)
        beq +
        inc ticks
        inc x1                  ; ball 1: a pixel a tick
+       lda x0                  ; to the chip
        sta SP0X
        lda x1
        sta SP0X+2
        lda x2
        sta SP0X+4
        lda ticks
        cmp #TICKS              ; three seconds?
        bne frame
; ---- the report
report  lda #0                  ; the timer stopped
        sta $dd0e
        lda #<ttitle
        sta $fb
        lda #>ttitle
        sta $fc
        ldx #1
        ldy #0
        jsr print
        lda #<tchip
        sta $fb
        lda #>tchip
        sta $fc
        ldx #3
        ldy #0
        jsr print
        lda chip
        asl                     ; 14 bytes a name: A x 14...
        sta $02
        asl
        asl
        asl
        sec
        sbc $02                 ; ...is 16A - 2A
        clc
        adc #<tname
        sta $fb
        lda #>tname
        adc #0
        sta $fc
        ldx #3
        ldy #16
        jsr at
        ldy #13
-       lda ($fb),y
        sta ($fd),y
        dey
        bpl -
        lda #<tticks
        sta $fb
        lda #>tticks
        sta $fc
        ldx #5
        ldy #0
        jsr print
        lda ticks
        sta $02
        lda #0
        sta $03
        ldx #5
        ldy #25
        jsr at
        jsr dec16
        lda #<tframes
        sta $fb
        lda #>tframes
        sta $fc
        ldx #6
        ldy #0
        jsr print
        lda frames
        sta $02
        lda frames+1
        sta $03
        ldx #6
        ldy #25
        jsr at
        jsr dec16
        lda #<tx0
        sta $fb
        lda #>tx0
        sta $fc
        ldx #8
        ldy #0
        jsr print
        lda x0
        sta $02
        lda #0
        sta $03
        ldx #8
        ldy #25
        jsr at
        jsr dec16
        lda #<tx1
        sta $fb
        lda #>tx1
        sta $fc
        ldx #9
        ldy #0
        jsr print
        lda x1
        sta $02
        lda #0
        sta $03
        ldx #9
        ldy #25
        jsr at
        jsr dec16
        lda #<tx2
        sta $fb
        lda #>tx2
        sta $fc
        ldx #10
        ldy #0
        jsr print
        lda x2
        sta $02
        lda #0
        sta $03
        ldx #10
        ldy #25
        jsr at
        jsr dec16
        lda #<tkey
        sta $fb
        lda #>tkey
        sta $fc
        ldx #24
        ldy #0
        jsr print
hold    jmp hold                ; the end: nothing more

; ---- the tables: one entry a chip, in detect.inc's order
tstepf  !byte $ff, $d6, $d2, $fe ; 50 pixels a second: 256 x 50 / frames a second
tstepi  !byte 0, 0, 0, 0
tlatlo  !byte <19704, <20454, <20454, <20468 ; cycles a second / 50, less 1
tlathi  !byte >19704, >20454, >20454, >20468
; ---- the texts
ttitle  !scr "three seconds on", 0
tchip   !scr "the chip", 0
tticks  !scr "ticks, 50 a second", 0
tframes !scr "frames", 0
tx0     !scr "x, the chip's step", 0
tx1     !scr "x, a pixel a tick", 0
tx2     !scr "x, a pixel a frame", 0
tstep   !scr "step", 0
ttick   !scr "tick", 0
tone    !scr "frame", 0
tkey    !scr "0123456789abcdefghijklmnopqrstuvwxyz-,$ ", 0
tname   !scr "6569 pal      "
        !scr "6567r8 ntsc   "
        !scr "6567r56a ntsc "
        !scr "6572 pal-n    "
        !scr "none of these "
ball
        !byte $0f, $00, $00, $3f, $c0, $00, $7f, $e0, $00, $7f, $e0, $00
        !byte $ff, $f0, $00, $ff, $f0, $00, $ff, $f0, $00, $ff, $f0, $00
        !byte $7f, $e0, $00, $7f, $e0, $00, $3f, $c0, $00, $0f, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00
; ---- the rows: the address of each row's first cell, in the screen and in
; ---- Color RAM. The low bytes are the same: $0400 and $D800 both end in $00
rowlo   !for r, 0, 24 { !byte <(SCREEN + 40 * r) }
rowhi   !for r, 0, 24 { !byte >(SCREEN + 40 * r) }
colhi   !for r, 0, 24 { !byte >(COLRAM + 40 * r) }

; ---- at: the cell at row X, column Y -> ($fd/$fe)
at      tya
        clc
        adc rowlo,x             ; the row's first cell, plus the column
        sta $fd
        lda rowhi,x
        adc #0                  ; the carry, into the high byte
        sta $fe
        rts
; ---- print: screen codes from ($fb/$fc), up to a 0, at row X, column Y
print   jsr at
        ldy #0
-       lda ($fb),y
        beq +                   ; the 0 at the end
        sta ($fd),y
        iny
        bne -
+       rts

; ---- dec16: the number in $02/$03 as five digits, from the cell ($fd/$fe);
; ---- zeros in front become spaces
dec16   ldy #0                  ; the cell
        ldx #0                  ; the power of ten: 10000, 1000, 100, 10
        stx $04                 ; 0 until a digit other than 0 is printed
power   lda #$30                ; the digit, as a screen code: "0"
        sta $05
-       lda $02                 ; does the power fit?
        cmp plo,x
        lda $03
        sbc phi,x
        bcc +                   ; no: the digit is done
        sta $03                 ; yes: subtract it...
        lda $02
        sbc plo,x
        sta $02
        inc $05                 ; ...and count it
        bne -
+       lda $05
        ora $04                 ; "0" with nothing in front of it...
        cmp #$30
        bne +
        lda #$20                ; ...becomes a space
        sta ($fd),y
        bne next
+       lda $05
        sta ($fd),y
        sta $04
next    iny
        inx
        cpx #4
        bne power
        lda $02                 ; the units, always
        ora #$30
        sta ($fd),y
        rts
plo     !byte <10000, <1000, <100, <10
phi     !byte >10000, >1000, >100, >10

; ---- hex8: A as two hexadecimal digits, at ($fd/$fe) + Y; Y moves on two
hex8    pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        iny
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        sta ($fd),y
        iny
        rts
hexdig  !scr "0123456789abcdef"

!source "detect.inc"            ; the routine to keep: code
