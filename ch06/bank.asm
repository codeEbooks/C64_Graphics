; bank.asm -- chapter 6: the port that chooses the VIC-II's bank, port A
; of CIA 2 at $DD00, with its direction register at $DD02. It reads both,
; switches to bank 1 and back the right way, changing bits 0-1 alone,
; then the wrong way, with a plain store, reads $DD00 after each change,
; and prints the five bytes, at column 30, and $D018 as it found it.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda MEMPTR              ; $D018 as the KERNAL left it
        sta res+5
        lda $dd02               ; the direction: 1 = an output
        sta res
        lda CIA2PRA             ; the port as the KERNAL left it
        sta res+1
        lda CIA2PRA             ; bank 1, the right way:
        and #%11111100          ; clear bits 0-1, keep the six others...
        ora #%00000010          ; ...and set %10: bank 1, inverted
        sta CIA2PRA
        lda CIA2PRA
        sta res+2
        lda CIA2PRA             ; back to bank 0: %11
        ora #%00000011
        sta CIA2PRA
        lda CIA2PRA
        sta res+3
        lda #%00000011          ; bank 0, the wrong way: the six others to 0
        sta CIA2PRA
        lda CIA2PRA
        sta res+4
        lda res+1               ; the port as it was
        sta CIA2PRA
        jsr page
        lda #<t_dd02
        sta $fb
        lda #>t_dd02
        sta $fc
        lda #<(SCREEN+80)
        sta $fd
        lda #>(SCREEN+80)
        sta $fe
        jsr say
        lda #<(res+0)
        sta $fb
        lda #>(res+0)
        sta $fc
        lda #<(SCREEN+110)
        sta $fd
        lda #>(SCREEN+110)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<t_start
        sta $fb
        lda #>t_start
        sta $fc
        lda #<(SCREEN+160)
        sta $fd
        lda #>(SCREEN+160)
        sta $fe
        jsr say
        lda #<(res+1)
        sta $fb
        lda #>(res+1)
        sta $fc
        lda #<(SCREEN+190)
        sta $fd
        lda #>(SCREEN+190)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<t_right1
        sta $fb
        lda #>t_right1
        sta $fc
        lda #<(SCREEN+240)
        sta $fd
        lda #>(SCREEN+240)
        sta $fe
        jsr say
        lda #<(res+2)
        sta $fb
        lda #>(res+2)
        sta $fc
        lda #<(SCREEN+270)
        sta $fd
        lda #>(SCREEN+270)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<t_right0
        sta $fb
        lda #>t_right0
        sta $fc
        lda #<(SCREEN+320)
        sta $fd
        lda #>(SCREEN+320)
        sta $fe
        jsr say
        lda #<(res+3)
        sta $fb
        lda #>(res+3)
        sta $fc
        lda #<(SCREEN+350)
        sta $fd
        lda #>(SCREEN+350)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<t_wrong0
        sta $fb
        lda #>t_wrong0
        sta $fc
        lda #<(SCREEN+400)
        sta $fd
        lda #>(SCREEN+400)
        sta $fe
        jsr say
        lda #<(res+4)
        sta $fb
        lda #>(res+4)
        sta $fc
        lda #<(SCREEN+430)
        sta $fd
        lda #>(SCREEN+430)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<t_d018
        sta $fb
        lda #>t_d018
        sta $fc
        lda #<(SCREEN+480)
        sta $fd
        lda #>(SCREEN+480)
        sta $fe
        jsr say
        lda #<(res+5)
        sta $fb
        lda #>(res+5)
        sta $fc
        lda #<(SCREEN+510)
        sta $fd
        lda #>(SCREEN+510)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
-       jmp -                   ; done: the report stays on the screen

; ---- page: the screen of a report. Black on white, a grey border, every
; ---- cell a space, and on row 0 the key that tools/screen.py reads
page    lda #0
        sta SPENA
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$15                ; the screen at $0400, the characters of the ROM
        sta MEMPTR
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
        ldx #16                 ; row 0: the key
-       lda hexdig,x
        sta SCREEN,x
        dex
        bpl -
        rts

; ---- hexout: ($02/$03) bytes from ($fb/$fc) as two hexadecimal digits
; ---- each, one after the other from the cell ($fd/$fe)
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

; ---- say: screen codes from ($fb/$fc), up to a 0, from the cell ($fd/$fe)
say     ldy #0
-       lda ($fb),y
        beq +
        sta ($fd),y
        iny
        bne -
+       rts

hexdig  !scr "0123456789abcdef "    ; the key: the digits, then a space

res     !fill 6, 0
t_dd02  !scr "$dd02: the bits' direction"
        !byte 0
t_start !scr "$dd00 at the start"
        !byte 0
t_right1 !scr "and/ora: bank 1"
        !byte 0
t_right0 !scr "ora #%11: bank 0"
        !byte 0
t_wrong0 !scr "lda #%11, sta: bank 0"
        !byte 0
t_d018  !scr "$d018 at the start"
        !byte 0
