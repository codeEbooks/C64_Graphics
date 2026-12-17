; irq.asm -- appendix E: when the 6510 takes an interrupt. The tests of
; tests.inc with the screen off, and a raster interrupt two lines after each
; look, its line going low on each cycle of each instruction in turn.
!cpu 6510
VIEW    = $0b                   ; CTRL1: the screen off
!source "vic.inc"
!source "stub.inc"
TA_LO   = $dc04                 ; CIA 1, timer A
TA_HI   = $dc05
TA_CTRL = $dc0e
HOLD    = 8                     ; corr when a look is as late as the first
CINV    = $0314                 ; the KERNAL's vector for an interrupt
CBINV   = $0316                 ; the KERNAL's vector for BRK
IRQ_EXIT = $ea81                ; the KERNAL's end of an interrupt:
                                ; PLA TAY PLA TAX PLA RTI
DATA    = $fb                   ; the zero page byte the tests use
BASE    = $fa                   ; DATA less 1: nn,X and nn,Y with 1
PTRX    = $fc                   ; (PTRX,X) with 1: the pointer PTR
PTR     = $fd                   ; a pointer to BUF
PTRC    = $f7                   ; a pointer to BUF + $ff
NEXT    = $f9                   ; the line before the next bad line
DVEC    = $02                   ; the turn's place in the slide, before corr
VEC     = $03                   ; JMP (VEC): DVEC less corr, two bytes
BUF     = $c000                 ; the memory the tests read and write
FIRST   = $32                   ; the line before the first bad line
LAST    = $f2                   ; ...and before the last

start   sei
        cld
        lda #$7f                ; no interrupt from CIA 1...
        sta CIA1ICR
        lda CIA1ICR
        lda #0                  ; ...nor from the VIC-II; no sprites
        sta IMR
        sta SPENA
        lda #<IRQ_EXIT          ; BRK: the KERNAL's entry, then its exit
        sta CBINV
        lda #>IRQ_EXIT
        sta CBINV+1
        lda #<BUF               ; the pointers
        sta PTR
        lda #>BUF
        sta PTR+1
        lda #<BUF+$ff
        sta PTRC
        lda #>BUF+$ff
        sta PTRC+1
        lda #>slide
        sta VEC+1
        jsr detect              ; dcyc: the cycles of a line (chapter 25)
        ldx dcyc                ; CIA 1's timer A: a line long, so that
        dex                     ; its count tells the cycle of the line
        stx TA_LO
        lda #0
        sta TA_HI
        lda #%00010001          ; load, start, continuous, count cycles
        sta TA_CTRL
        lda #VIEW
        sta CTRL1
        lda #LAST               ; the first wait begins a new frame
        sta NEXT
        jsr wait                ; one look at a line: X, the count then
        stx seen
        lda #8                  ; corr for a count of 0: HOLD - seen,
        sec                     ; modulo the line
        sbc seen
        bcs +
        adc dcyc
+       ldx #0                  ; corr,X: (X - seen + HOLD) modulo the line
-       sta corr,x
        clc
        adc #1
        cmp dcyc
        bcc +
        lda #0
+       inx
        cpx dcyc
        bne -
        lda #<irq               ; the interrupt: the KERNAL's entry, then irq
        sta CINV
        lda #>irq
        sta CINV+1
        lda #$0f                ; the latch cleared, the raster's
        sta IRR                 ; interrupt on, and I: 0
        lda #1
        sta IMR
        cli

; test 1: $01 ora (PTRX,x)
t001    lda #<slide+19          ; the longest wait first
        sta DVEC
l001    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f001    ora (PTRX,x)
n001    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l001
        jsr pass

; test 2: $05 ora DATA
t002    lda #<slide+19          ; the longest wait first
        sta DVEC
l002    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f002    ora DATA
n002    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l002
        jsr pass

; test 3: $06 asl DATA
t003    lda #<slide+19          ; the longest wait first
        sta DVEC
l003    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f003    asl DATA
n003    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l003
        jsr pass

; test 4: $08 php
t004    lda #<slide+19          ; the longest wait first
        sta DVEC
l004    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f004    php
        plp                     ; the stack as it was
n004    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l004
        jsr pass

; test 5: $09 ora #$40
t005    lda #<slide+19          ; the longest wait first
        sta DVEC
l005    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f005    ora #$40
n005    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l005
        jsr pass

; test 6: $0A asl
t006    lda #<slide+19          ; the longest wait first
        sta DVEC
l006    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f006    asl
n006    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l006
        jsr pass

; test 7: $0D ora BUF
t007    lda #<slide+19          ; the longest wait first
        sta DVEC
l007    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f007    ora BUF
n007    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l007
        jsr pass

; test 8: $0E asl BUF
t008    lda #<slide+19          ; the longest wait first
        sta DVEC
l008    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f008    asl BUF
n008    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l008
        jsr pass

; test 9: $10 bpl, not taken
t009    lda #<slide+21          ; the longest wait first
        sta DVEC
l009    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #$80                ; the branch falls through
f009    bpl * + 2
n009    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l009
        jsr pass

; test 10: $10 bpl, taken
t010    lda #<slide+21          ; the longest wait first
        sta DVEC
l010    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
f010    bpl * + 2
n010    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l010
        jsr pass

; test 11: $10 bpl, taken, to the next page
t011    lda #<slide+24          ; the longest wait first
        sta DVEC
l011    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
        jmp f011                ; to the end of the page
        !align 255, 252, 0
f011    bpl f011+4              ; over two bytes, to $xx00
        !byte 0, 0
n011    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        beq x011
        jmp l011
x011    jsr pass
        !if <n011 != 0 { !error "test 11: not on a new page" }

; test 12: $11 ora (PTR),y
t012    lda #<slide+19          ; the longest wait first
        sta DVEC
l012    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f012    ora (PTR),y
n012    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l012
        jsr pass

; test 13: $11 ora (PTRC),y, across a page
t013    lda #<slide+19          ; the longest wait first
        sta DVEC
l013    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f013    ora (PTRC),y
n013    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l013
        jsr pass

; test 14: $15 ora BASE,x
t014    lda #<slide+19          ; the longest wait first
        sta DVEC
l014    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f014    ora BASE,x
n014    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l014
        jsr pass

; test 15: $16 asl BASE,x
t015    lda #<slide+19          ; the longest wait first
        sta DVEC
l015    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f015    asl BASE,x
n015    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l015
        jsr pass

; test 16: $18 clc
t016    lda #<slide+19          ; the longest wait first
        sta DVEC
l016    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f016    clc
n016    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l016
        jsr pass

; test 17: $19 ora BUF,y
t017    lda #<slide+19          ; the longest wait first
        sta DVEC
l017    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f017    ora BUF,y
n017    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l017
        jsr pass

; test 18: $19 ora BUF+$ff,y, across a page
t018    lda #<slide+19          ; the longest wait first
        sta DVEC
l018    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f018    ora BUF+$ff,y
n018    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l018
        jsr pass

; test 19: $1D ora BUF,x
t019    lda #<slide+19          ; the longest wait first
        sta DVEC
l019    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f019    ora BUF,x
n019    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l019
        jsr pass

; test 20: $1D ora BUF+$ff,x, across a page
t020    lda #<slide+19          ; the longest wait first
        sta DVEC
l020    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f020    ora BUF+$ff,x
n020    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l020
        jsr pass

; test 21: $1E asl BUF,x
t021    lda #<slide+19          ; the longest wait first
        sta DVEC
l021    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f021    asl BUF,x
n021    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l021
        jsr pass

; test 22: $1E asl BUF+$ff,x, across a page
t022    lda #<slide+19          ; the longest wait first
        sta DVEC
l022    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f022    asl BUF+$ff,x
n022    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l022
        jsr pass

; test 23: $20 jsr, to the next instruction
t023    lda #<slide+19          ; the longest wait first
        sta DVEC
l023    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f023    jsr s023
s023    pla                     ; the return address, thrown away
        pla
n023    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l023
        jsr pass

; test 24: $21 and (PTRX,x)
t024    lda #<slide+19          ; the longest wait first
        sta DVEC
l024    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f024    and (PTRX,x)
n024    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l024
        jsr pass

; test 25: $24 bit DATA
t025    lda #<slide+19          ; the longest wait first
        sta DVEC
l025    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f025    bit DATA
n025    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l025
        jsr pass

; test 26: $25 and DATA
t026    lda #<slide+19          ; the longest wait first
        sta DVEC
l026    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f026    and DATA
n026    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l026
        jsr pass

; test 27: $26 rol DATA
t027    lda #<slide+19          ; the longest wait first
        sta DVEC
l027    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f027    rol DATA
n027    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l027
        jsr pass

; test 28: $28 plp
t028    lda #<slide+19          ; the longest wait first
        sta DVEC
l028    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        php                     ; a byte to pull
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f028    plp
n028    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l028
        jsr pass

; test 29: $28 plp, I from 1 to 0
t029    lda #<slide+19          ; the longest wait first
        sta DVEC
l029    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        php                     ; P with I 0, to pull
        sei                     ; I: 1
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f029    plp
n029    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l029
        jsr pass

; test 30: $28 plp, I from 0 to 1
t030    lda #<slide+19          ; the longest wait first
        sta DVEC
l030    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        sei                     ; P with I 1, to pull
        php
        cli                     ; I: 0
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f030    plp
        cli                     ; I: 0 again
n030    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l030
        jsr pass

; test 31: $29 and #$40
t031    lda #<slide+19          ; the longest wait first
        sta DVEC
l031    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f031    and #$40
n031    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l031
        jsr pass

; test 32: $2A rol
t032    lda #<slide+19          ; the longest wait first
        sta DVEC
l032    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f032    rol
n032    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l032
        jsr pass

; test 33: $2C bit BUF
t033    lda #<slide+19          ; the longest wait first
        sta DVEC
l033    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f033    bit BUF
n033    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l033
        jsr pass

; test 34: $2D and BUF
t034    lda #<slide+19          ; the longest wait first
        sta DVEC
l034    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f034    and BUF
n034    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l034
        jsr pass

; test 35: $2E rol BUF
t035    lda #<slide+19          ; the longest wait first
        sta DVEC
l035    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f035    rol BUF
n035    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l035
        jsr pass

; test 36: $30 bmi, not taken
t036    lda #<slide+21          ; the longest wait first
        sta DVEC
l036    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch falls through
f036    bmi * + 2
n036    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l036
        jsr pass

; test 37: $30 bmi, taken
t037    lda #<slide+21          ; the longest wait first
        sta DVEC
l037    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #$80                ; the branch is taken
f037    bmi * + 2
n037    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l037
        jsr pass

; test 38: $30 bmi, taken, to the next page
t038    lda #<slide+24          ; the longest wait first
        sta DVEC
l038    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #$80                ; the branch is taken
        jmp f038                ; to the end of the page
        !align 255, 252, 0
f038    bmi f038+4              ; over two bytes, to $xx00
        !byte 0, 0
n038    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        beq x038
        jmp l038
x038    jsr pass
        !if <n038 != 0 { !error "test 38: not on a new page" }

; test 39: $31 and (PTR),y
t039    lda #<slide+19          ; the longest wait first
        sta DVEC
l039    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f039    and (PTR),y
n039    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l039
        jsr pass

; test 40: $31 and (PTRC),y, across a page
t040    lda #<slide+19          ; the longest wait first
        sta DVEC
l040    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f040    and (PTRC),y
n040    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l040
        jsr pass

; test 41: $35 and BASE,x
t041    lda #<slide+19          ; the longest wait first
        sta DVEC
l041    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f041    and BASE,x
n041    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l041
        jsr pass

; test 42: $36 rol BASE,x
t042    lda #<slide+19          ; the longest wait first
        sta DVEC
l042    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f042    rol BASE,x
n042    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l042
        jsr pass

; test 43: $38 sec
t043    lda #<slide+19          ; the longest wait first
        sta DVEC
l043    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f043    sec
n043    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l043
        jsr pass

; test 44: $39 and BUF,y
t044    lda #<slide+19          ; the longest wait first
        sta DVEC
l044    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f044    and BUF,y
n044    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l044
        jsr pass

; test 45: $39 and BUF+$ff,y, across a page
t045    lda #<slide+19          ; the longest wait first
        sta DVEC
l045    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f045    and BUF+$ff,y
n045    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l045
        jsr pass

; test 46: $3D and BUF,x
t046    lda #<slide+19          ; the longest wait first
        sta DVEC
l046    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f046    and BUF,x
n046    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l046
        jsr pass

; test 47: $3D and BUF+$ff,x, across a page
t047    lda #<slide+19          ; the longest wait first
        sta DVEC
l047    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f047    and BUF+$ff,x
n047    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l047
        jsr pass

; test 48: $3E rol BUF,x
t048    lda #<slide+19          ; the longest wait first
        sta DVEC
l048    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f048    rol BUF,x
n048    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l048
        jsr pass

; test 49: $3E rol BUF+$ff,x, across a page
t049    lda #<slide+19          ; the longest wait first
        sta DVEC
l049    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f049    rol BUF+$ff,x
n049    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l049
        jsr pass

; test 50: $40 rti
t050    lda #<slide+19          ; the longest wait first
        sta DVEC
l050    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        lda #>n050              ; where RTI goes, and P
        pha
        lda #<n050
        pha
        php
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f050    rti
n050    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l050
        jsr pass

; test 51: $40 rti, I from 1 to 0
t051    lda #<slide+19          ; the longest wait first
        sta DVEC
l051    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        lda #>n051              ; where RTI goes, and P
        pha
        lda #<n051
        pha
        php                     ; P with I 0, to pull
        sei                     ; I: 1
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f051    rti
n051    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l051
        jsr pass

; test 52: $40 rti, I from 0 to 1
t052    lda #<slide+19          ; the longest wait first
        sta DVEC
l052    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        lda #>r052              ; where RTI goes, and P
        pha
        lda #<r052
        pha
        sei                     ; P with I 1, to pull
        php
        cli                     ; I: 0
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f052    rti
r052    cli                     ; I: 0 again
n052    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l052
        jsr pass

; test 53: $41 eor (PTRX,x)
t053    lda #<slide+19          ; the longest wait first
        sta DVEC
l053    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f053    eor (PTRX,x)
n053    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l053
        jsr pass

; test 54: $45 eor DATA
t054    lda #<slide+19          ; the longest wait first
        sta DVEC
l054    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f054    eor DATA
n054    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l054
        jsr pass

; test 55: $46 lsr DATA
t055    lda #<slide+19          ; the longest wait first
        sta DVEC
l055    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f055    lsr DATA
n055    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l055
        jsr pass

; test 56: $48 pha
t056    lda #<slide+19          ; the longest wait first
        sta DVEC
l056    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f056    pha
        pla                     ; the stack as it was
n056    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l056
        jsr pass

; test 57: $49 eor #$40
t057    lda #<slide+19          ; the longest wait first
        sta DVEC
l057    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f057    eor #$40
n057    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l057
        jsr pass

; test 58: $4A lsr
t058    lda #<slide+19          ; the longest wait first
        sta DVEC
l058    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f058    lsr
n058    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l058
        jsr pass

; test 59: $4C jmp, to the next instruction
t059    lda #<slide+19          ; the longest wait first
        sta DVEC
l059    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f059    jmp n059
n059    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l059
        jsr pass

; test 60: $4D eor BUF
t060    lda #<slide+19          ; the longest wait first
        sta DVEC
l060    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f060    eor BUF
n060    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l060
        jsr pass

; test 61: $4E lsr BUF
t061    lda #<slide+19          ; the longest wait first
        sta DVEC
l061    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f061    lsr BUF
n061    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l061
        jsr pass

; test 62: $50 bvc, not taken
t062    lda #<slide+23          ; the longest wait first
        sta DVEC
l062    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        bit vbit                ; the branch falls through
f062    bvc * + 2
n062    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l062
        jsr pass

; test 63: $50 bvc, taken
t063    lda #<slide+21          ; the longest wait first
        sta DVEC
l063    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clv                     ; the branch is taken
f063    bvc * + 2
n063    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l063
        jsr pass

; test 64: $50 bvc, taken, to the next page
t064    lda #<slide+24          ; the longest wait first
        sta DVEC
l064    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clv                     ; the branch is taken
        jmp f064                ; to the end of the page
        !align 255, 252, 0
f064    bvc f064+4              ; over two bytes, to $xx00
        !byte 0, 0
n064    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        beq x064
        jmp l064
x064    jsr pass
        !if <n064 != 0 { !error "test 64: not on a new page" }

; test 65: $51 eor (PTR),y
t065    lda #<slide+19          ; the longest wait first
        sta DVEC
l065    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f065    eor (PTR),y
n065    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l065
        jsr pass

; test 66: $51 eor (PTRC),y, across a page
t066    lda #<slide+19          ; the longest wait first
        sta DVEC
l066    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f066    eor (PTRC),y
n066    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l066
        jsr pass

; test 67: $55 eor BASE,x
t067    lda #<slide+19          ; the longest wait first
        sta DVEC
l067    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f067    eor BASE,x
n067    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l067
        jsr pass

; test 68: $56 lsr BASE,x
t068    lda #<slide+19          ; the longest wait first
        sta DVEC
l068    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f068    lsr BASE,x
n068    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l068
        jsr pass

; test 69: $58 cli
t069    lda #<slide+19          ; the longest wait first
        sta DVEC
l069    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f069    cli
n069    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l069
        jsr pass

; test 70: $58 cli, I from 1 to 0
t070    lda #<slide+19          ; the longest wait first
        sta DVEC
l070    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        sei                     ; I: 1
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f070    cli
n070    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l070
        jsr pass

; test 71: $59 eor BUF,y
t071    lda #<slide+19          ; the longest wait first
        sta DVEC
l071    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f071    eor BUF,y
n071    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l071
        jsr pass

; test 72: $59 eor BUF+$ff,y, across a page
t072    lda #<slide+19          ; the longest wait first
        sta DVEC
l072    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f072    eor BUF+$ff,y
n072    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l072
        jsr pass

; test 73: $5D eor BUF,x
t073    lda #<slide+19          ; the longest wait first
        sta DVEC
l073    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f073    eor BUF,x
n073    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l073
        jsr pass

; test 74: $5D eor BUF+$ff,x, across a page
t074    lda #<slide+19          ; the longest wait first
        sta DVEC
l074    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f074    eor BUF+$ff,x
n074    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l074
        jsr pass

; test 75: $5E lsr BUF,x
t075    lda #<slide+19          ; the longest wait first
        sta DVEC
l075    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f075    lsr BUF,x
n075    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l075
        jsr pass

; test 76: $5E lsr BUF+$ff,x, across a page
t076    lda #<slide+19          ; the longest wait first
        sta DVEC
l076    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f076    lsr BUF+$ff,x
n076    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l076
        jsr pass

; test 77: $60 rts
t077    lda #<slide+19          ; the longest wait first
        sta DVEC
l077    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        lda #>n077-1            ; where RTS goes: the address less one
        pha
        lda #<n077-1
        pha
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f077    rts
n077    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l077
        jsr pass

; test 78: $61 adc (PTRX,x)
t078    lda #<slide+19          ; the longest wait first
        sta DVEC
l078    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f078    adc (PTRX,x)
n078    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l078
        jsr pass

; test 79: $65 adc DATA
t079    lda #<slide+19          ; the longest wait first
        sta DVEC
l079    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f079    adc DATA
n079    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l079
        jsr pass

; test 80: $66 ror DATA
t080    lda #<slide+19          ; the longest wait first
        sta DVEC
l080    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f080    ror DATA
n080    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l080
        jsr pass

; test 81: $68 pla
t081    lda #<slide+19          ; the longest wait first
        sta DVEC
l081    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        pha                     ; a byte to pull
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f081    pla
n081    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l081
        jsr pass

; test 82: $69 adc #$40
t082    lda #<slide+19          ; the longest wait first
        sta DVEC
l082    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f082    adc #$40
n082    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l082
        jsr pass

; test 83: $6A ror
t083    lda #<slide+19          ; the longest wait first
        sta DVEC
l083    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f083    ror
n083    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l083
        jsr pass

; test 84: $6C jmp (), through a vector
t084    lda #<slide+19          ; the longest wait first
        sta DVEC
l084    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f084    jmp (v084)
n084    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l084
        jsr pass

; test 85: $6D adc BUF
t085    lda #<slide+19          ; the longest wait first
        sta DVEC
l085    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f085    adc BUF
n085    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l085
        jsr pass

; test 86: $6E ror BUF
t086    lda #<slide+19          ; the longest wait first
        sta DVEC
l086    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f086    ror BUF
n086    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l086
        jsr pass

; test 87: $70 bvs, not taken
t087    lda #<slide+21          ; the longest wait first
        sta DVEC
l087    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clv                     ; the branch falls through
f087    bvs * + 2
n087    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l087
        jsr pass

; test 88: $70 bvs, taken
t088    lda #<slide+23          ; the longest wait first
        sta DVEC
l088    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        bit vbit                ; the branch is taken
f088    bvs * + 2
n088    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l088
        jsr pass

; test 89: $70 bvs, taken, to the next page
t089    lda #<slide+26          ; the longest wait first
        sta DVEC
l089    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        bit vbit                ; the branch is taken
        jmp f089                ; to the end of the page
        !align 255, 252, 0
f089    bvs f089+4              ; over two bytes, to $xx00
        !byte 0, 0
n089    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        beq x089
        jmp l089
x089    jsr pass
        !if <n089 != 0 { !error "test 89: not on a new page" }

; test 90: $71 adc (PTR),y
t090    lda #<slide+19          ; the longest wait first
        sta DVEC
l090    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f090    adc (PTR),y
n090    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l090
        jsr pass

; test 91: $71 adc (PTRC),y, across a page
t091    lda #<slide+19          ; the longest wait first
        sta DVEC
l091    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f091    adc (PTRC),y
n091    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l091
        jsr pass

; test 92: $75 adc BASE,x
t092    lda #<slide+19          ; the longest wait first
        sta DVEC
l092    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f092    adc BASE,x
n092    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l092
        jsr pass

; test 93: $76 ror BASE,x
t093    lda #<slide+19          ; the longest wait first
        sta DVEC
l093    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f093    ror BASE,x
n093    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l093
        jsr pass

; test 94: $78 sei, I from 0 to 1
t094    lda #<slide+19          ; the longest wait first
        sta DVEC
l094    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f094    sei
        cli                     ; I: 0 again
n094    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l094
        jsr pass

; test 95: $79 adc BUF,y
t095    lda #<slide+19          ; the longest wait first
        sta DVEC
l095    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f095    adc BUF,y
n095    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l095
        jsr pass

; test 96: $79 adc BUF+$ff,y, across a page
t096    lda #<slide+19          ; the longest wait first
        sta DVEC
l096    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f096    adc BUF+$ff,y
n096    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l096
        jsr pass

; test 97: $7D adc BUF,x
t097    lda #<slide+19          ; the longest wait first
        sta DVEC
l097    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f097    adc BUF,x
n097    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l097
        jsr pass

; test 98: $7D adc BUF+$ff,x, across a page
t098    lda #<slide+19          ; the longest wait first
        sta DVEC
l098    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f098    adc BUF+$ff,x
n098    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l098
        jsr pass

; test 99: $7E ror BUF,x
t099    lda #<slide+19          ; the longest wait first
        sta DVEC
l099    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f099    ror BUF,x
n099    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l099
        jsr pass

; test 100: $7E ror BUF+$ff,x, across a page
t100    lda #<slide+19          ; the longest wait first
        sta DVEC
l100    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f100    ror BUF+$ff,x
n100    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l100
        jsr pass

; test 101: $81 sta (PTRX,x)
t101    lda #<slide+19          ; the longest wait first
        sta DVEC
l101    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f101    sta (PTRX,x)
n101    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l101
        jsr pass

; test 102: $84 sty DATA
t102    lda #<slide+19          ; the longest wait first
        sta DVEC
l102    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f102    sty DATA
n102    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l102
        jsr pass

; test 103: $85 sta DATA
t103    lda #<slide+19          ; the longest wait first
        sta DVEC
l103    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f103    sta DATA
n103    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l103
        jsr pass

; test 104: $86 stx DATA
t104    lda #<slide+19          ; the longest wait first
        sta DVEC
l104    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f104    stx DATA
n104    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l104
        jsr pass

; test 105: $88 dey
t105    lda #<slide+19          ; the longest wait first
        sta DVEC
l105    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f105    dey
n105    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l105
        jsr pass

; test 106: $8A txa
t106    lda #<slide+19          ; the longest wait first
        sta DVEC
l106    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f106    txa
n106    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l106
        jsr pass

; test 107: $8C sty BUF
t107    lda #<slide+19          ; the longest wait first
        sta DVEC
l107    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f107    sty BUF
n107    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l107
        jsr pass

; test 108: $8D sta BUF
t108    lda #<slide+19          ; the longest wait first
        sta DVEC
l108    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f108    sta BUF
n108    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l108
        jsr pass

; test 109: $8E stx BUF
t109    lda #<slide+19          ; the longest wait first
        sta DVEC
l109    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f109    stx BUF
n109    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l109
        jsr pass

; test 110: $90 bcc, not taken
t110    lda #<slide+21          ; the longest wait first
        sta DVEC
l110    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        sec                     ; the branch falls through
f110    bcc * + 2
n110    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l110
        jsr pass

; test 111: $90 bcc, taken
t111    lda #<slide+21          ; the longest wait first
        sta DVEC
l111    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clc                     ; the branch is taken
f111    bcc * + 2
n111    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l111
        jsr pass

; test 112: $90 bcc, taken, to the next page
t112    lda #<slide+24          ; the longest wait first
        sta DVEC
l112    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clc                     ; the branch is taken
        jmp f112                ; to the end of the page
        !align 255, 252, 0
f112    bcc f112+4              ; over two bytes, to $xx00
        !byte 0, 0
n112    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        beq x112
        jmp l112
x112    jsr pass
        !if <n112 != 0 { !error "test 112: not on a new page" }

; test 113: $91 sta (PTR),y
t113    lda #<slide+19          ; the longest wait first
        sta DVEC
l113    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f113    sta (PTR),y
n113    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l113
        jsr pass

; test 114: $91 sta (PTRC),y, across a page
t114    lda #<slide+19          ; the longest wait first
        sta DVEC
l114    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f114    sta (PTRC),y
n114    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l114
        jsr pass

; test 115: $94 sty BASE,x
t115    lda #<slide+19          ; the longest wait first
        sta DVEC
l115    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f115    sty BASE,x
n115    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l115
        jsr pass

; test 116: $95 sta BASE,x
t116    lda #<slide+19          ; the longest wait first
        sta DVEC
l116    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f116    sta BASE,x
n116    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l116
        jsr pass

; test 117: $96 stx BASE,y
t117    lda #<slide+19          ; the longest wait first
        sta DVEC
l117    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f117    stx BASE,y
n117    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l117
        jsr pass

; test 118: $98 tya
t118    lda #<slide+19          ; the longest wait first
        sta DVEC
l118    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f118    tya
n118    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l118
        jsr pass

; test 119: $99 sta BUF,y
t119    lda #<slide+19          ; the longest wait first
        sta DVEC
l119    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f119    sta BUF,y
n119    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l119
        jsr pass

; test 120: $99 sta BUF+$ff,y, across a page
t120    lda #<slide+19          ; the longest wait first
        sta DVEC
l120    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f120    sta BUF+$ff,y
n120    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l120
        jsr pass

; test 121: $9A txs
t121    lda #<slide+19          ; the longest wait first
        sta DVEC
l121    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        tsx                     ; X: the stack pointer, as it is
f121    txs
n121    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l121
        jsr pass

; test 122: $9D sta BUF,x
t122    lda #<slide+19          ; the longest wait first
        sta DVEC
l122    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f122    sta BUF,x
n122    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l122
        jsr pass

; test 123: $9D sta BUF+$ff,x, across a page
t123    lda #<slide+19          ; the longest wait first
        sta DVEC
l123    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f123    sta BUF+$ff,x
n123    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l123
        jsr pass

; test 124: $A0 ldy #$40
t124    lda #<slide+19          ; the longest wait first
        sta DVEC
l124    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f124    ldy #$40
n124    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l124
        jsr pass

; test 125: $A1 lda (PTRX,x)
t125    lda #<slide+19          ; the longest wait first
        sta DVEC
l125    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f125    lda (PTRX,x)
n125    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l125
        jsr pass

; test 126: $A2 ldx #$40
t126    lda #<slide+19          ; the longest wait first
        sta DVEC
l126    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f126    ldx #$40
n126    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l126
        jsr pass

; test 127: $A4 ldy DATA
t127    lda #<slide+19          ; the longest wait first
        sta DVEC
l127    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f127    ldy DATA
n127    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l127
        jsr pass

; test 128: $A5 lda DATA
t128    lda #<slide+19          ; the longest wait first
        sta DVEC
l128    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f128    lda DATA
n128    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l128
        jsr pass

; test 129: $A6 ldx DATA
t129    lda #<slide+19          ; the longest wait first
        sta DVEC
l129    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f129    ldx DATA
n129    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l129
        jsr pass

; test 130: $A8 tay
t130    lda #<slide+19          ; the longest wait first
        sta DVEC
l130    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f130    tay
n130    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l130
        jsr pass

; test 131: $A9 lda #$40
t131    lda #<slide+19          ; the longest wait first
        sta DVEC
l131    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f131    lda #$40
n131    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l131
        jsr pass

; test 132: $AA tax
t132    lda #<slide+19          ; the longest wait first
        sta DVEC
l132    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f132    tax
n132    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l132
        jsr pass

; test 133: $AC ldy BUF
t133    lda #<slide+19          ; the longest wait first
        sta DVEC
l133    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f133    ldy BUF
n133    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l133
        jsr pass

; test 134: $AD lda BUF
t134    lda #<slide+19          ; the longest wait first
        sta DVEC
l134    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f134    lda BUF
n134    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l134
        jsr pass

; test 135: $AE ldx BUF
t135    lda #<slide+19          ; the longest wait first
        sta DVEC
l135    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f135    ldx BUF
n135    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l135
        jsr pass

; test 136: $B0 bcs, not taken
t136    lda #<slide+21          ; the longest wait first
        sta DVEC
l136    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clc                     ; the branch falls through
f136    bcs * + 2
n136    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l136
        jsr pass

; test 137: $B0 bcs, taken
t137    lda #<slide+21          ; the longest wait first
        sta DVEC
l137    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        sec                     ; the branch is taken
f137    bcs * + 2
n137    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l137
        jsr pass

; test 138: $B0 bcs, taken, to the next page
t138    lda #<slide+24          ; the longest wait first
        sta DVEC
l138    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        sec                     ; the branch is taken
        jmp f138                ; to the end of the page
        !align 255, 252, 0
f138    bcs f138+4              ; over two bytes, to $xx00
        !byte 0, 0
n138    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        beq x138
        jmp l138
x138    jsr pass
        !if <n138 != 0 { !error "test 138: not on a new page" }

; test 139: $B1 lda (PTR),y
t139    lda #<slide+19          ; the longest wait first
        sta DVEC
l139    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f139    lda (PTR),y
n139    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l139
        jsr pass

; test 140: $B1 lda (PTRC),y, across a page
t140    lda #<slide+19          ; the longest wait first
        sta DVEC
l140    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f140    lda (PTRC),y
n140    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l140
        jsr pass

; test 141: $B4 ldy BASE,x
t141    lda #<slide+19          ; the longest wait first
        sta DVEC
l141    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f141    ldy BASE,x
n141    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l141
        jsr pass

; test 142: $B5 lda BASE,x
t142    lda #<slide+19          ; the longest wait first
        sta DVEC
l142    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f142    lda BASE,x
n142    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l142
        jsr pass

; test 143: $B6 ldx BASE,y
t143    lda #<slide+19          ; the longest wait first
        sta DVEC
l143    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f143    ldx BASE,y
n143    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l143
        jsr pass

; test 144: $B8 clv
t144    lda #<slide+19          ; the longest wait first
        sta DVEC
l144    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f144    clv
n144    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l144
        jsr pass

; test 145: $B9 lda BUF,y
t145    lda #<slide+19          ; the longest wait first
        sta DVEC
l145    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f145    lda BUF,y
n145    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l145
        jsr pass

; test 146: $B9 lda BUF+$ff,y, across a page
t146    lda #<slide+19          ; the longest wait first
        sta DVEC
l146    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f146    lda BUF+$ff,y
n146    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l146
        jsr pass

; test 147: $BA tsx
t147    lda #<slide+19          ; the longest wait first
        sta DVEC
l147    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f147    tsx
n147    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l147
        jsr pass

; test 148: $BC ldy BUF,x
t148    lda #<slide+19          ; the longest wait first
        sta DVEC
l148    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f148    ldy BUF,x
n148    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l148
        jsr pass

; test 149: $BC ldy BUF+$ff,x, across a page
t149    lda #<slide+19          ; the longest wait first
        sta DVEC
l149    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f149    ldy BUF+$ff,x
n149    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l149
        jsr pass

; test 150: $BD lda BUF,x
t150    lda #<slide+19          ; the longest wait first
        sta DVEC
l150    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f150    lda BUF,x
n150    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l150
        jsr pass

; test 151: $BD lda BUF+$ff,x, across a page
t151    lda #<slide+19          ; the longest wait first
        sta DVEC
l151    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f151    lda BUF+$ff,x
n151    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l151
        jsr pass

; test 152: $BE ldx BUF,y
t152    lda #<slide+19          ; the longest wait first
        sta DVEC
l152    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f152    ldx BUF,y
n152    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l152
        jsr pass

; test 153: $BE ldx BUF+$ff,y, across a page
t153    lda #<slide+19          ; the longest wait first
        sta DVEC
l153    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f153    ldx BUF+$ff,y
n153    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l153
        jsr pass

; test 154: $C0 cpy #$40
t154    lda #<slide+19          ; the longest wait first
        sta DVEC
l154    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f154    cpy #$40
n154    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l154
        jsr pass

; test 155: $C1 cmp (PTRX,x)
t155    lda #<slide+19          ; the longest wait first
        sta DVEC
l155    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f155    cmp (PTRX,x)
n155    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l155
        jsr pass

; test 156: $C4 cpy DATA
t156    lda #<slide+19          ; the longest wait first
        sta DVEC
l156    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f156    cpy DATA
n156    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l156
        jsr pass

; test 157: $C5 cmp DATA
t157    lda #<slide+19          ; the longest wait first
        sta DVEC
l157    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f157    cmp DATA
n157    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l157
        jsr pass

; test 158: $C6 dec DATA
t158    lda #<slide+19          ; the longest wait first
        sta DVEC
l158    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f158    dec DATA
n158    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l158
        jsr pass

; test 159: $C8 iny
t159    lda #<slide+19          ; the longest wait first
        sta DVEC
l159    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f159    iny
n159    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l159
        jsr pass

; test 160: $C9 cmp #$40
t160    lda #<slide+19          ; the longest wait first
        sta DVEC
l160    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f160    cmp #$40
n160    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l160
        jsr pass

; test 161: $CA dex
t161    lda #<slide+19          ; the longest wait first
        sta DVEC
l161    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f161    dex
n161    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l161
        jsr pass

; test 162: $CC cpy BUF
t162    lda #<slide+19          ; the longest wait first
        sta DVEC
l162    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f162    cpy BUF
n162    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l162
        jsr pass

; test 163: $CD cmp BUF
t163    lda #<slide+19          ; the longest wait first
        sta DVEC
l163    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f163    cmp BUF
n163    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l163
        jsr pass

; test 164: $CE dec BUF
t164    lda #<slide+19          ; the longest wait first
        sta DVEC
l164    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f164    dec BUF
n164    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l164
        jsr pass

; test 165: $D0 bne, not taken
t165    lda #<slide+21          ; the longest wait first
        sta DVEC
l165    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch falls through
f165    bne * + 2
n165    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l165
        jsr pass

; test 166: $D0 bne, taken
t166    lda #<slide+21          ; the longest wait first
        sta DVEC
l166    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #1                  ; the branch is taken
f166    bne * + 2
n166    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l166
        jsr pass

; test 167: $D0 bne, taken, to the next page
t167    lda #<slide+24          ; the longest wait first
        sta DVEC
l167    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #1                  ; the branch is taken
        jmp f167                ; to the end of the page
        !align 255, 252, 0
f167    bne f167+4              ; over two bytes, to $xx00
        !byte 0, 0
n167    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        beq x167
        jmp l167
x167    jsr pass
        !if <n167 != 0 { !error "test 167: not on a new page" }

; test 168: $D1 cmp (PTR),y
t168    lda #<slide+19          ; the longest wait first
        sta DVEC
l168    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f168    cmp (PTR),y
n168    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l168
        jsr pass

; test 169: $D1 cmp (PTRC),y, across a page
t169    lda #<slide+19          ; the longest wait first
        sta DVEC
l169    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f169    cmp (PTRC),y
n169    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l169
        jsr pass

; test 170: $D5 cmp BASE,x
t170    lda #<slide+19          ; the longest wait first
        sta DVEC
l170    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f170    cmp BASE,x
n170    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l170
        jsr pass

; test 171: $D6 dec BASE,x
t171    lda #<slide+19          ; the longest wait first
        sta DVEC
l171    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f171    dec BASE,x
n171    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l171
        jsr pass

; test 172: $D8 cld
t172    lda #<slide+19          ; the longest wait first
        sta DVEC
l172    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f172    cld
n172    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l172
        jsr pass

; test 173: $D9 cmp BUF,y
t173    lda #<slide+19          ; the longest wait first
        sta DVEC
l173    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f173    cmp BUF,y
n173    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l173
        jsr pass

; test 174: $D9 cmp BUF+$ff,y, across a page
t174    lda #<slide+19          ; the longest wait first
        sta DVEC
l174    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f174    cmp BUF+$ff,y
n174    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l174
        jsr pass

; test 175: $DD cmp BUF,x
t175    lda #<slide+19          ; the longest wait first
        sta DVEC
l175    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f175    cmp BUF,x
n175    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l175
        jsr pass

; test 176: $DD cmp BUF+$ff,x, across a page
t176    lda #<slide+19          ; the longest wait first
        sta DVEC
l176    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f176    cmp BUF+$ff,x
n176    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l176
        jsr pass

; test 177: $DE dec BUF,x
t177    lda #<slide+19          ; the longest wait first
        sta DVEC
l177    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f177    dec BUF,x
n177    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l177
        jsr pass

; test 178: $DE dec BUF+$ff,x, across a page
t178    lda #<slide+19          ; the longest wait first
        sta DVEC
l178    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f178    dec BUF+$ff,x
n178    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l178
        jsr pass

; test 179: $E0 cpx #$40
t179    lda #<slide+19          ; the longest wait first
        sta DVEC
l179    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f179    cpx #$40
n179    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l179
        jsr pass

; test 180: $E1 sbc (PTRX,x)
t180    lda #<slide+19          ; the longest wait first
        sta DVEC
l180    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f180    sbc (PTRX,x)
n180    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l180
        jsr pass

; test 181: $E4 cpx DATA
t181    lda #<slide+19          ; the longest wait first
        sta DVEC
l181    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f181    cpx DATA
n181    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l181
        jsr pass

; test 182: $E5 sbc DATA
t182    lda #<slide+19          ; the longest wait first
        sta DVEC
l182    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f182    sbc DATA
n182    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+35
        bne l182
        jsr pass

; test 183: $E6 inc DATA
t183    lda #<slide+19          ; the longest wait first
        sta DVEC
l183    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f183    inc DATA
n183    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l183
        jsr pass

; test 184: $E8 inx
t184    lda #<slide+19          ; the longest wait first
        sta DVEC
l184    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f184    inx
n184    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l184
        jsr pass

; test 185: $E9 sbc #$40
t185    lda #<slide+19          ; the longest wait first
        sta DVEC
l185    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f185    sbc #$40
n185    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l185
        jsr pass

; test 186: $EA nop
t186    lda #<slide+19          ; the longest wait first
        sta DVEC
l186    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f186    nop
n186    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l186
        jsr pass

; test 187: $EC cpx BUF
t187    lda #<slide+19          ; the longest wait first
        sta DVEC
l187    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f187    cpx BUF
n187    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l187
        jsr pass

; test 188: $ED sbc BUF
t188    lda #<slide+19          ; the longest wait first
        sta DVEC
l188    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f188    sbc BUF
n188    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l188
        jsr pass

; test 189: $EE inc BUF
t189    lda #<slide+19          ; the longest wait first
        sta DVEC
l189    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f189    inc BUF
n189    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l189
        jsr pass

; test 190: $F0 beq, not taken
t190    lda #<slide+21          ; the longest wait first
        sta DVEC
l190    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #1                  ; the branch falls through
f190    beq * + 2
n190    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l190
        jsr pass

; test 191: $F0 beq, taken
t191    lda #<slide+21          ; the longest wait first
        sta DVEC
l191    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
f191    beq * + 2
n191    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l191
        jsr pass

; test 192: $F0 beq, taken, to the next page
t192    lda #<slide+24          ; the longest wait first
        sta DVEC
l192    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
        jmp f192                ; to the end of the page
        !align 255, 252, 0
f192    beq f192+4              ; over two bytes, to $xx00
        !byte 0, 0
n192    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        beq x192
        jmp l192
x192    jsr pass
        !if <n192 != 0 { !error "test 192: not on a new page" }

; test 193: $F1 sbc (PTR),y
t193    lda #<slide+19          ; the longest wait first
        sta DVEC
l193    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f193    sbc (PTR),y
n193    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l193
        jsr pass

; test 194: $F1 sbc (PTRC),y, across a page
t194    lda #<slide+19          ; the longest wait first
        sta DVEC
l194    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f194    sbc (PTRC),y
n194    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l194
        jsr pass

; test 195: $F5 sbc BASE,x
t195    lda #<slide+19          ; the longest wait first
        sta DVEC
l195    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f195    sbc BASE,x
n195    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l195
        jsr pass

; test 196: $F6 inc BASE,x
t196    lda #<slide+19          ; the longest wait first
        sta DVEC
l196    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f196    inc BASE,x
n196    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+38
        bne l196
        jsr pass

; test 197: $F8 sed
t197    lda #<slide+19          ; the longest wait first
        sta DVEC
l197    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f197    sed
        cld                     ; no decimal mode for the tests after
n197    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+34
        bne l197
        jsr pass

; test 198: $F9 sbc BUF,y
t198    lda #<slide+19          ; the longest wait first
        sta DVEC
l198    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f198    sbc BUF,y
n198    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l198
        jsr pass

; test 199: $F9 sbc BUF+$ff,y, across a page
t199    lda #<slide+19          ; the longest wait first
        sta DVEC
l199    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f199    sbc BUF+$ff,y
n199    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l199
        jsr pass

; test 200: $FD sbc BUF,x
t200    lda #<slide+19          ; the longest wait first
        sta DVEC
l200    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f200    sbc BUF,x
n200    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+36
        bne l200
        jsr pass

; test 201: $FD sbc BUF+$ff,x, across a page
t201    lda #<slide+19          ; the longest wait first
        sta DVEC
l201    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f201    sbc BUF+$ff,x
n201    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+37
        bne l201
        jsr pass

; test 202: $FE inc BUF,x
t202    lda #<slide+19          ; the longest wait first
        sta DVEC
l202    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f202    inc BUF,x
n202    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l202
        jsr pass

; test 203: $FE inc BUF+$ff,x, across a page
t203    lda #<slide+19          ; the longest wait first
        sta DVEC
l203    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; two lines before the interrupt
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f203    inc BUF+$ff,x
n203    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l203
        jsr pass

done    nop
idle    jmp idle

; wait: the line before the next bad line, NEXT, then back at once
wait    lda NEXT
        clc
        adc #8
        cmp #LAST+1
        bcc +
-       bit CTRL1               ; past the last: wait for line 256...
        bpl -
-       bit CTRL1               ; ...and for line 0
        bmi -
        lda #FIRST
+       sta NEXT
        clc                     ; the interrupt: two lines later
        adc #2
        sta RASTER
        lda NEXT
poll    cmp RASTER              ; read in the instruction's 4th cycle
        bne poll
phase   ldx TA_LO               ; the cycle of the line, as the timer has it:
        lda DVEC                ; a look that came c cycles later waits c
        sec                     ; cycles less in the slide
        sbc corr,x
        sta VEC
back    rts

; pass: the monitor stops here after each test
pass    rts
seen    !byte 0                 ; the count the first look saw

vbit    !byte $40               ; BIT vbit: V set

; irq: after the KERNAL's entry; its exit gives back Y, X and A
irq     lda #1                  ; the raster's interrupt acknowledged
        sta IRR
        jmp IRQ_EXIT
irqend
v084    !word n084              ; JMP () goes through here
        !if <v084 = $ff { !error "a vector across a page" }

; delay: JMP (VEC) into the slide; every byte later, one cycle less
        !align 255, 0
delay   jmp (VEC)
slide   !fill 96, $c9           ; CMP #$C9 ...
        !byte $c5, $ea          ; CMP $EA, or CMP #$C5 and NOP
slidend rts
corr    !fill 65, 0             ; the cycles to take off, by the count
        !if >slide != >corr+64 { !error "the slide crosses a page" }
        !if * > BUF { !error "the program runs into BUF" }

!source "detect.inc"
