; detect.asm -- chapter 25: which VIC-II is this? detect.inc's answer, and the
; KERNAL's
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
kflag   = $02a6                 ; the KERNAL's: 1 PAL, 0 NTSC (chapter 1)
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
        pha
        lda #<ttitle
        sta $fb
        lda #>ttitle
        sta $fc
        ldx #1
        ldy #0
        jsr print
        lda #<tlines
        sta $fb
        lda #>tlines
        sta $fc
        ldx #3
        ldy #0
        jsr print
        lda dlines
        sta $02
        lda dlines+1
        sta $03
        ldx #3
        ldy #25
        jsr at
        jsr dec16
        lda #<tcount
        sta $fb
        lda #>tcount
        sta $fc
        ldx #4
        ldy #0
        jsr print
        lda dcount
        sta $02
        lda dcount+1
        sta $03
        ldx #4
        ldy #25
        jsr at
        jsr dec16
        lda #<tcyc
        sta $fb
        lda #>tcyc
        sta $fc
        ldx #5
        ldy #0
        jsr print
        lda dcyc
        sta $02
        lda #0
        sta $03
        ldx #5
        ldy #25
        jsr at
        jsr dec16
        lda #<tchip
        sta $fb
        lda #>tchip
        sta $fc
        ldx #7
        ldy #0
        jsr print
        pla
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
        ldx #7
        ldy #16
        jsr at
        ldy #13
-       lda ($fb),y
        sta ($fd),y
        dey
        bpl -
        lda #<tkern
        sta $fb
        lda #>tkern
        sta $fc
        ldx #9
        ldy #0
        jsr print
        lda kflag
        sta $02
        lda #0
        sta $03
        ldx #9
        ldy #25
        jsr at
        jsr dec16
        lda #<tkern2
        sta $fb
        lda #>tkern2
        sta $fc
        ldx #10
        ldy #0
        jsr print
        lda #<tkey
        sta $fb
        lda #>tkey
        sta $fc
        ldx #24
        ldy #0
        jsr print
hold    jmp hold                ; the end: nothing more

; ---- the texts, in screen codes
ttitle  !scr "which vic-ii is this?", 0
tlines  !scr "lines in a frame", 0
tcount  !scr "cycles, line 100 to 200", 0
tcyc    !scr "cycles in a line", 0
tchip   !scr "the chip", 0
tkern   !scr "the kernal's flag, $02a6", 0
tkern2  !scr "  1 pal, 0 ntsc", 0
tkey    !scr "0123456789abcdefghijklmnopqrstuvwxyz-,$ ", 0
tname   !scr "6569 pal      "
        !scr "6567r8 ntsc   "
        !scr "6567r56a ntsc "
        !scr "6572 pal-n    "
        !scr "none of these "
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
