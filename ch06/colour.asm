; colour.asm -- chapter 6: Color RAM. First its 1,024 places: each is
; written with a pattern and read back, then with the opposite pattern,
; and the program counts the reads whose low four bits are wrong. Then
; the four bits it does not have: it reads $D800 256 times with the
; screen off, after filling every byte the VIC-II reads in that state
; with $A0, again with $50, then 256 times with the screen on, and counts
; the high four bits of the reads. It prints the count of wrong reads
; (two bytes), then the three tables of 16 counts (two bytes each).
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
        lda #0                  ; pass 1: the pattern; pass 2: the opposite
        sta mask
pass    lda #>COLRAM
        sta $fc
        lda #0
        sta $fb
        sta $04                 ; the page, 0-3
cpage   ldy #0
-       tya                     ; the value: the place, plus 5 a page, modulo 16
        clc
        adc $04
        and #$0f
        eor mask
        sta ($fb),y
        iny
        bne -
-       tya                     ; read it back
        clc
        adc $04
        and #$0f
        eor mask
        sta $02
        lda ($fb),y
        and #$0f                ; the four bits Color RAM has
        cmp $02
        beq +
        inc errors+1            ; one more wrong (high byte first, for the print)
        bne +
        inc errors
+       iny
        bne -
        inc $fc
        lda $04
        clc
        adc #5
        sta $04
        cmp #20
        bne cpage
        lda mask
        bne +
        lda #$0f
        sta mask
        bne pass
+       lda #$0b                ; the screen off: DEN = 0
        sta CTRL1
-       bit CTRL1               ; wait for the lower half of a frame...
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        lda #$a0                ; the bytes the VIC-II reads with the screen off:
        ldx #0
-       sta $3f00,x             ; the idle reads ($3FFF) and the refresh ($3F00-$3FFF)
        inx
        bne -
        ldx #7
-       sta SCREEN+$3f8,x       ; the eight sprite pointers
        dex
        bpl -
-       bit CTRL1               ; wait for the lower half of a frame...
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        ldx #0
-       lda COLRAM              ; 256 reads of $D800
        sta buf+0,x
        inx
        bne -
        lda #$50                ; the bytes the VIC-II reads with the screen off:
        ldx #0
-       sta $3f00,x             ; the idle reads ($3FFF) and the refresh ($3F00-$3FFF)
        inx
        bne -
        ldx #7
-       sta SCREEN+$3f8,x       ; the eight sprite pointers
        dex
        bpl -
-       bit CTRL1               ; wait for the lower half of a frame...
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        ldx #0
-       lda COLRAM              ; 256 reads of $D800
        sta buf+256,x
        inx
        bne -
        lda #$1b                ; the screen on
        sta CTRL1
-       bit CTRL1               ; wait for the lower half of a frame...
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        ldx #0
-       lda COLRAM
        sta buf+512,x
        inx
        bne -
        ldx #0                  ; count the high four bits of table 1
count0  lda buf+0,x
        lsr
        lsr
        lsr
        lsr
        asl                     ; two bytes a count
        tay
        lda hist+0+1,y          ; low byte second: the print reads high first
        clc
        adc #1
        sta hist+0+1,y
        bcc +
        lda hist+0,y
        adc #0
        sta hist+0,y
+       inx
        bne count0
        ldx #0                  ; count the high four bits of table 2
count1  lda buf+256,x
        lsr
        lsr
        lsr
        lsr
        asl                     ; two bytes a count
        tay
        lda hist+32+1,y         ; low byte second: the print reads high first
        clc
        adc #1
        sta hist+32+1,y
        bcc +
        lda hist+32,y
        adc #0
        sta hist+32,y
+       inx
        bne count1
        ldx #0                  ; count the high four bits of table 3
count2  lda buf+512,x
        lsr
        lsr
        lsr
        lsr
        asl                     ; two bytes a count
        tay
        lda hist+64+1,y         ; low byte second: the print reads high first
        clc
        adc #1
        sta hist+64+1,y
        bcc +
        lda hist+64,y
        adc #0
        sta hist+64,y
+       inx
        bne count2
        jsr page
        lda #<t_err
        sta $fb
        lda #>t_err
        sta $fc
        lda #<(SCREEN+80)
        sta $fd
        lda #>(SCREEN+80)
        sta $fe
        jsr say
        lda #<(errors)
        sta $fb
        lda #>(errors)
        sta $fc
        lda #<(SCREEN+110)
        sta $fd
        lda #>(SCREEN+110)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<t_off1
        sta $fb
        lda #>t_off1
        sta $fc
        lda #<(SCREEN+200)
        sta $fd
        lda #>(SCREEN+200)
        sta $fe
        jsr say
        lda #<(hist+0)
        sta $fb
        lda #>(hist+0)
        sta $fc
        lda #<(SCREEN+240)
        sta $fd
        lda #>(SCREEN+240)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+2)
        sta $fb
        lda #>(hist+2)
        sta $fc
        lda #<(SCREEN+245)
        sta $fd
        lda #>(SCREEN+245)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+4)
        sta $fb
        lda #>(hist+4)
        sta $fc
        lda #<(SCREEN+250)
        sta $fd
        lda #>(SCREEN+250)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+6)
        sta $fb
        lda #>(hist+6)
        sta $fc
        lda #<(SCREEN+255)
        sta $fd
        lda #>(SCREEN+255)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+8)
        sta $fb
        lda #>(hist+8)
        sta $fc
        lda #<(SCREEN+260)
        sta $fd
        lda #>(SCREEN+260)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+10)
        sta $fb
        lda #>(hist+10)
        sta $fc
        lda #<(SCREEN+265)
        sta $fd
        lda #>(SCREEN+265)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+12)
        sta $fb
        lda #>(hist+12)
        sta $fc
        lda #<(SCREEN+270)
        sta $fd
        lda #>(SCREEN+270)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+14)
        sta $fb
        lda #>(hist+14)
        sta $fc
        lda #<(SCREEN+275)
        sta $fd
        lda #>(SCREEN+275)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+16)
        sta $fb
        lda #>(hist+16)
        sta $fc
        lda #<(SCREEN+280)
        sta $fd
        lda #>(SCREEN+280)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+18)
        sta $fb
        lda #>(hist+18)
        sta $fc
        lda #<(SCREEN+285)
        sta $fd
        lda #>(SCREEN+285)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+20)
        sta $fb
        lda #>(hist+20)
        sta $fc
        lda #<(SCREEN+290)
        sta $fd
        lda #>(SCREEN+290)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+22)
        sta $fb
        lda #>(hist+22)
        sta $fc
        lda #<(SCREEN+295)
        sta $fd
        lda #>(SCREEN+295)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+24)
        sta $fb
        lda #>(hist+24)
        sta $fc
        lda #<(SCREEN+300)
        sta $fd
        lda #>(SCREEN+300)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+26)
        sta $fb
        lda #>(hist+26)
        sta $fc
        lda #<(SCREEN+305)
        sta $fd
        lda #>(SCREEN+305)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+28)
        sta $fb
        lda #>(hist+28)
        sta $fc
        lda #<(SCREEN+310)
        sta $fd
        lda #>(SCREEN+310)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+30)
        sta $fb
        lda #>(hist+30)
        sta $fc
        lda #<(SCREEN+315)
        sta $fd
        lda #>(SCREEN+315)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<t_off2
        sta $fb
        lda #>t_off2
        sta $fc
        lda #<(SCREEN+400)
        sta $fd
        lda #>(SCREEN+400)
        sta $fe
        jsr say
        lda #<(hist+32)
        sta $fb
        lda #>(hist+32)
        sta $fc
        lda #<(SCREEN+440)
        sta $fd
        lda #>(SCREEN+440)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+34)
        sta $fb
        lda #>(hist+34)
        sta $fc
        lda #<(SCREEN+445)
        sta $fd
        lda #>(SCREEN+445)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+36)
        sta $fb
        lda #>(hist+36)
        sta $fc
        lda #<(SCREEN+450)
        sta $fd
        lda #>(SCREEN+450)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+38)
        sta $fb
        lda #>(hist+38)
        sta $fc
        lda #<(SCREEN+455)
        sta $fd
        lda #>(SCREEN+455)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+40)
        sta $fb
        lda #>(hist+40)
        sta $fc
        lda #<(SCREEN+460)
        sta $fd
        lda #>(SCREEN+460)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+42)
        sta $fb
        lda #>(hist+42)
        sta $fc
        lda #<(SCREEN+465)
        sta $fd
        lda #>(SCREEN+465)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+44)
        sta $fb
        lda #>(hist+44)
        sta $fc
        lda #<(SCREEN+470)
        sta $fd
        lda #>(SCREEN+470)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+46)
        sta $fb
        lda #>(hist+46)
        sta $fc
        lda #<(SCREEN+475)
        sta $fd
        lda #>(SCREEN+475)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+48)
        sta $fb
        lda #>(hist+48)
        sta $fc
        lda #<(SCREEN+480)
        sta $fd
        lda #>(SCREEN+480)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+50)
        sta $fb
        lda #>(hist+50)
        sta $fc
        lda #<(SCREEN+485)
        sta $fd
        lda #>(SCREEN+485)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+52)
        sta $fb
        lda #>(hist+52)
        sta $fc
        lda #<(SCREEN+490)
        sta $fd
        lda #>(SCREEN+490)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+54)
        sta $fb
        lda #>(hist+54)
        sta $fc
        lda #<(SCREEN+495)
        sta $fd
        lda #>(SCREEN+495)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+56)
        sta $fb
        lda #>(hist+56)
        sta $fc
        lda #<(SCREEN+500)
        sta $fd
        lda #>(SCREEN+500)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+58)
        sta $fb
        lda #>(hist+58)
        sta $fc
        lda #<(SCREEN+505)
        sta $fd
        lda #>(SCREEN+505)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+60)
        sta $fb
        lda #>(hist+60)
        sta $fc
        lda #<(SCREEN+510)
        sta $fd
        lda #>(SCREEN+510)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+62)
        sta $fb
        lda #>(hist+62)
        sta $fc
        lda #<(SCREEN+515)
        sta $fd
        lda #>(SCREEN+515)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<t_on
        sta $fb
        lda #>t_on
        sta $fc
        lda #<(SCREEN+600)
        sta $fd
        lda #>(SCREEN+600)
        sta $fe
        jsr say
        lda #<(hist+64)
        sta $fb
        lda #>(hist+64)
        sta $fc
        lda #<(SCREEN+640)
        sta $fd
        lda #>(SCREEN+640)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+66)
        sta $fb
        lda #>(hist+66)
        sta $fc
        lda #<(SCREEN+645)
        sta $fd
        lda #>(SCREEN+645)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+68)
        sta $fb
        lda #>(hist+68)
        sta $fc
        lda #<(SCREEN+650)
        sta $fd
        lda #>(SCREEN+650)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+70)
        sta $fb
        lda #>(hist+70)
        sta $fc
        lda #<(SCREEN+655)
        sta $fd
        lda #>(SCREEN+655)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+72)
        sta $fb
        lda #>(hist+72)
        sta $fc
        lda #<(SCREEN+660)
        sta $fd
        lda #>(SCREEN+660)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+74)
        sta $fb
        lda #>(hist+74)
        sta $fc
        lda #<(SCREEN+665)
        sta $fd
        lda #>(SCREEN+665)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+76)
        sta $fb
        lda #>(hist+76)
        sta $fc
        lda #<(SCREEN+670)
        sta $fd
        lda #>(SCREEN+670)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+78)
        sta $fb
        lda #>(hist+78)
        sta $fc
        lda #<(SCREEN+675)
        sta $fd
        lda #>(SCREEN+675)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+80)
        sta $fb
        lda #>(hist+80)
        sta $fc
        lda #<(SCREEN+680)
        sta $fd
        lda #>(SCREEN+680)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+82)
        sta $fb
        lda #>(hist+82)
        sta $fc
        lda #<(SCREEN+685)
        sta $fd
        lda #>(SCREEN+685)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+84)
        sta $fb
        lda #>(hist+84)
        sta $fc
        lda #<(SCREEN+690)
        sta $fd
        lda #>(SCREEN+690)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+86)
        sta $fb
        lda #>(hist+86)
        sta $fc
        lda #<(SCREEN+695)
        sta $fd
        lda #>(SCREEN+695)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+88)
        sta $fb
        lda #>(hist+88)
        sta $fc
        lda #<(SCREEN+700)
        sta $fd
        lda #>(SCREEN+700)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+90)
        sta $fb
        lda #>(hist+90)
        sta $fc
        lda #<(SCREEN+705)
        sta $fd
        lda #>(SCREEN+705)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+92)
        sta $fb
        lda #>(hist+92)
        sta $fc
        lda #<(SCREEN+710)
        sta $fd
        lda #>(SCREEN+710)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(hist+94)
        sta $fb
        lda #>(hist+94)
        sta $fc
        lda #<(SCREEN+715)
        sta $fd
        lda #>(SCREEN+715)
        sta $fe
        lda #<2
        sta $02
        lda #>2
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

mask    !byte 0
errors  !byte 0, 0
hist    !fill 96, 0             ; three tables of 16 counts
t_err   !scr "wrong reads of 2,048"
        !byte 0
t_off1  !scr "screen off, $a0: high bits 0-f"
        !byte 0
t_off2  !scr "screen off, $50: high bits 0-f"
        !byte 0
t_on    !scr "screen on: high bits 0-f"
        !byte 0
buf     = $c000                 ; three tables of 256 reads
