; port.asm -- chapter 6: the processor's port $01. Bits 0-2 decide what
; the processor sees at $A000, $D000 and $E000. First the program writes a
; byte of its own into the RAM under each: with the ROMs in, straight
; through them; under the I/O, with $01 = $34. Then it sets the eight
; values of the three bits in turn and reads the three addresses, and
; prints, a row for each: the value, then the three bytes it read.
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
        lda $00                 ; the direction of the port's bits...
        sta ddr
        lda $01                 ; ...and the port, as the KERNAL left it
        sta port
        lda #$44                ; the I/O at $D000: sprite 0's X
        sta SP0X
        lda #$11                ; BASIC is in: the write goes to the RAM under it
        sta $a000
        lda #$33                ; the same under the KERNAL
        sta $e000
        lda #$34                ; all RAM...
        sta $01
        lda #$22                ; ...to write under the I/O
        sta $d000
        lda #$30                ; bits 0-2 = %000
        sta $01
        lda $a000
        sta res+1
        lda $d000
        sta res+2
        lda $e000
        sta res+3
        lda #$31                ; bits 0-2 = %001
        sta $01
        lda $a000
        sta res+5
        lda $d000
        sta res+6
        lda $e000
        sta res+7
        lda #$32                ; bits 0-2 = %010
        sta $01
        lda $a000
        sta res+9
        lda $d000
        sta res+10
        lda $e000
        sta res+11
        lda #$33                ; bits 0-2 = %011
        sta $01
        lda $a000
        sta res+13
        lda $d000
        sta res+14
        lda $e000
        sta res+15
        lda #$34                ; bits 0-2 = %100
        sta $01
        lda $a000
        sta res+17
        lda $d000
        sta res+18
        lda $e000
        sta res+19
        lda #$35                ; bits 0-2 = %101
        sta $01
        lda $a000
        sta res+21
        lda $d000
        sta res+22
        lda $e000
        sta res+23
        lda #$36                ; bits 0-2 = %110
        sta $01
        lda $a000
        sta res+25
        lda $d000
        sta res+26
        lda $e000
        sta res+27
        lda #$37                ; bits 0-2 = %111
        sta $01
        lda $a000
        sta res+29
        lda $d000
        sta res+30
        lda $e000
        sta res+31
        lda #$37                ; as the KERNAL had it
        sta $01
        jsr page
        lda #<t_head
        sta $fb
        lda #>t_head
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
        lda #<(SCREEN+161)
        sta $fd
        lda #>(SCREEN+161)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+1)
        sta $fb
        lda #>(res+1)
        sta $fc
        lda #<(SCREEN+168)
        sta $fd
        lda #>(SCREEN+168)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+2)
        sta $fb
        lda #>(res+2)
        sta $fc
        lda #<(SCREEN+174)
        sta $fd
        lda #>(SCREEN+174)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+3)
        sta $fb
        lda #>(res+3)
        sta $fc
        lda #<(SCREEN+180)
        sta $fd
        lda #>(SCREEN+180)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+4)
        sta $fb
        lda #>(res+4)
        sta $fc
        lda #<(SCREEN+241)
        sta $fd
        lda #>(SCREEN+241)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+5)
        sta $fb
        lda #>(res+5)
        sta $fc
        lda #<(SCREEN+248)
        sta $fd
        lda #>(SCREEN+248)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+6)
        sta $fb
        lda #>(res+6)
        sta $fc
        lda #<(SCREEN+254)
        sta $fd
        lda #>(SCREEN+254)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+7)
        sta $fb
        lda #>(res+7)
        sta $fc
        lda #<(SCREEN+260)
        sta $fd
        lda #>(SCREEN+260)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+8)
        sta $fb
        lda #>(res+8)
        sta $fc
        lda #<(SCREEN+321)
        sta $fd
        lda #>(SCREEN+321)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+9)
        sta $fb
        lda #>(res+9)
        sta $fc
        lda #<(SCREEN+328)
        sta $fd
        lda #>(SCREEN+328)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+10)
        sta $fb
        lda #>(res+10)
        sta $fc
        lda #<(SCREEN+334)
        sta $fd
        lda #>(SCREEN+334)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+11)
        sta $fb
        lda #>(res+11)
        sta $fc
        lda #<(SCREEN+340)
        sta $fd
        lda #>(SCREEN+340)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+12)
        sta $fb
        lda #>(res+12)
        sta $fc
        lda #<(SCREEN+401)
        sta $fd
        lda #>(SCREEN+401)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+13)
        sta $fb
        lda #>(res+13)
        sta $fc
        lda #<(SCREEN+408)
        sta $fd
        lda #>(SCREEN+408)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+14)
        sta $fb
        lda #>(res+14)
        sta $fc
        lda #<(SCREEN+414)
        sta $fd
        lda #>(SCREEN+414)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+15)
        sta $fb
        lda #>(res+15)
        sta $fc
        lda #<(SCREEN+420)
        sta $fd
        lda #>(SCREEN+420)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+16)
        sta $fb
        lda #>(res+16)
        sta $fc
        lda #<(SCREEN+481)
        sta $fd
        lda #>(SCREEN+481)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+17)
        sta $fb
        lda #>(res+17)
        sta $fc
        lda #<(SCREEN+488)
        sta $fd
        lda #>(SCREEN+488)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+18)
        sta $fb
        lda #>(res+18)
        sta $fc
        lda #<(SCREEN+494)
        sta $fd
        lda #>(SCREEN+494)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+19)
        sta $fb
        lda #>(res+19)
        sta $fc
        lda #<(SCREEN+500)
        sta $fd
        lda #>(SCREEN+500)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+20)
        sta $fb
        lda #>(res+20)
        sta $fc
        lda #<(SCREEN+561)
        sta $fd
        lda #>(SCREEN+561)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+21)
        sta $fb
        lda #>(res+21)
        sta $fc
        lda #<(SCREEN+568)
        sta $fd
        lda #>(SCREEN+568)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+22)
        sta $fb
        lda #>(res+22)
        sta $fc
        lda #<(SCREEN+574)
        sta $fd
        lda #>(SCREEN+574)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+23)
        sta $fb
        lda #>(res+23)
        sta $fc
        lda #<(SCREEN+580)
        sta $fd
        lda #>(SCREEN+580)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+24)
        sta $fb
        lda #>(res+24)
        sta $fc
        lda #<(SCREEN+641)
        sta $fd
        lda #>(SCREEN+641)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+25)
        sta $fb
        lda #>(res+25)
        sta $fc
        lda #<(SCREEN+648)
        sta $fd
        lda #>(SCREEN+648)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+26)
        sta $fb
        lda #>(res+26)
        sta $fc
        lda #<(SCREEN+654)
        sta $fd
        lda #>(SCREEN+654)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+27)
        sta $fb
        lda #>(res+27)
        sta $fc
        lda #<(SCREEN+660)
        sta $fd
        lda #>(SCREEN+660)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+28)
        sta $fb
        lda #>(res+28)
        sta $fc
        lda #<(SCREEN+721)
        sta $fd
        lda #>(SCREEN+721)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+29)
        sta $fb
        lda #>(res+29)
        sta $fc
        lda #<(SCREEN+728)
        sta $fd
        lda #>(SCREEN+728)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+30)
        sta $fb
        lda #>(res+30)
        sta $fc
        lda #<(SCREEN+734)
        sta $fd
        lda #>(SCREEN+734)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(res+31)
        sta $fb
        lda #>(res+31)
        sta $fc
        lda #<(SCREEN+740)
        sta $fd
        lda #>(SCREEN+740)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<t_ddr
        sta $fb
        lda #>t_ddr
        sta $fc
        lda #<(SCREEN+840)
        sta $fd
        lda #>(SCREEN+840)
        sta $fe
        jsr say
        lda #<(ddr)
        sta $fb
        lda #>(ddr)
        sta $fc
        lda #<(SCREEN+870)
        sta $fd
        lda #>(SCREEN+870)
        sta $fe
        lda #<1
        sta $02
        lda #>1
        sta $03
        jsr hexout
        lda #<(port)
        sta $fb
        lda #>(port)
        sta $fc
        lda #<(SCREEN+873)
        sta $fd
        lda #>(SCREEN+873)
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

res     !byte $30, $00, $00, $00
        !byte $31, $00, $00, $00
        !byte $32, $00, $00, $00
        !byte $33, $00, $00, $00
        !byte $34, $00, $00, $00
        !byte $35, $00, $00, $00
        !byte $36, $00, $00, $00
        !byte $37, $00, $00, $00
ddr     !byte 0                 ; $00 and $01 as they were
port    !byte 0
t_head  !scr "$01  $a000 $d000 $e000"
        !byte 0
t_ddr   !scr "$00 and $01 at the start"
        !byte 0
