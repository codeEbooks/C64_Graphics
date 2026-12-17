; tests.inc -- appendix E: every documented instruction of the 6510, timed by
; VICE's CPU history, a turn for each cycle a bad line can fall on. cycles.asm
; and bus.asm set VIEW and take it in.
!source "vic.inc"
!source "stub.inc"
TA_LO   = $dc04                 ; CIA 1, timer A
TA_HI   = $dc05
TA_CTRL = $dc0e
HOLD    = 8                     ; corr when a look is as late as the first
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

; test 1: $00 brk
t001    lda #<slide+27          ; the longest wait first
        sta DVEC
l001    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f001    brk                     ; the KERNAL, CBINV, and back by RTI
        !byte 0                 ; the byte BRK skips
n001    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l001
        jsr pass

; test 2: $01 ora (PTRX,x)
t002    lda #<slide+27          ; the longest wait first
        sta DVEC
l002    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f002    ora (PTRX,x)
n002    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l002
        jsr pass

; test 3: $05 ora DATA
t003    lda #<slide+27          ; the longest wait first
        sta DVEC
l003    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f003    ora DATA
n003    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l003
        jsr pass

; test 4: $06 asl DATA
t004    lda #<slide+27          ; the longest wait first
        sta DVEC
l004    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f004    asl DATA
n004    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l004
        jsr pass

; test 5: $08 php
t005    lda #<slide+27          ; the longest wait first
        sta DVEC
l005    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f005    php
        plp                     ; the stack as it was
n005    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l005
        jsr pass

; test 6: $09 ora #$40
t006    lda #<slide+27          ; the longest wait first
        sta DVEC
l006    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f006    ora #$40
n006    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l006
        jsr pass

; test 7: $0A asl
t007    lda #<slide+27          ; the longest wait first
        sta DVEC
l007    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f007    asl
n007    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l007
        jsr pass

; test 8: $0D ora BUF
t008    lda #<slide+27          ; the longest wait first
        sta DVEC
l008    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f008    ora BUF
n008    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l008
        jsr pass

; test 9: $0E asl BUF
t009    lda #<slide+27          ; the longest wait first
        sta DVEC
l009    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f009    asl BUF
n009    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l009
        jsr pass

; test 10: $10 bpl, not taken
t010    lda #<slide+29          ; the longest wait first
        sta DVEC
l010    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #$80                ; the branch falls through
f010    bpl * + 2
n010    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l010
        jsr pass

; test 11: $10 bpl, taken
t011    lda #<slide+29          ; the longest wait first
        sta DVEC
l011    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
f011    bpl * + 2
n011    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l011
        jsr pass

; test 12: $10 bpl, taken, to the next page
t012    lda #<slide+32          ; the longest wait first
        sta DVEC
l012    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
        jmp f012                ; to the end of the page
        !align 255, 252, 0
f012    bpl f012+4              ; over two bytes, to $xx00
        !byte 0, 0
n012    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+46
        beq x012
        jmp l012
x012    jsr pass
        !if <n012 != 0 { !error "test 12: not on a new page" }

; test 13: $11 ora (PTR),y
t013    lda #<slide+27          ; the longest wait first
        sta DVEC
l013    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f013    ora (PTR),y
n013    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l013
        jsr pass

; test 14: $11 ora (PTRC),y, across a page
t014    lda #<slide+27          ; the longest wait first
        sta DVEC
l014    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f014    ora (PTRC),y
n014    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l014
        jsr pass

; test 15: $15 ora BASE,x
t015    lda #<slide+27          ; the longest wait first
        sta DVEC
l015    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f015    ora BASE,x
n015    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l015
        jsr pass

; test 16: $16 asl BASE,x
t016    lda #<slide+27          ; the longest wait first
        sta DVEC
l016    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f016    asl BASE,x
n016    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l016
        jsr pass

; test 17: $18 clc
t017    lda #<slide+27          ; the longest wait first
        sta DVEC
l017    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f017    clc
n017    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l017
        jsr pass

; test 18: $19 ora BUF,y
t018    lda #<slide+27          ; the longest wait first
        sta DVEC
l018    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f018    ora BUF,y
n018    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l018
        jsr pass

; test 19: $19 ora BUF+$ff,y, across a page
t019    lda #<slide+27          ; the longest wait first
        sta DVEC
l019    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f019    ora BUF+$ff,y
n019    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l019
        jsr pass

; test 20: $1D ora BUF,x
t020    lda #<slide+27          ; the longest wait first
        sta DVEC
l020    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f020    ora BUF,x
n020    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l020
        jsr pass

; test 21: $1D ora BUF+$ff,x, across a page
t021    lda #<slide+27          ; the longest wait first
        sta DVEC
l021    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f021    ora BUF+$ff,x
n021    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l021
        jsr pass

; test 22: $1E asl BUF,x
t022    lda #<slide+27          ; the longest wait first
        sta DVEC
l022    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f022    asl BUF,x
n022    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l022
        jsr pass

; test 23: $1E asl BUF+$ff,x, across a page
t023    lda #<slide+27          ; the longest wait first
        sta DVEC
l023    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f023    asl BUF+$ff,x
n023    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l023
        jsr pass

; test 24: $20 jsr, to the next instruction
t024    lda #<slide+27          ; the longest wait first
        sta DVEC
l024    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f024    jsr s024
s024    pla                     ; the return address, thrown away
        pla
n024    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l024
        jsr pass

; test 25: $21 and (PTRX,x)
t025    lda #<slide+27          ; the longest wait first
        sta DVEC
l025    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f025    and (PTRX,x)
n025    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l025
        jsr pass

; test 26: $24 bit DATA
t026    lda #<slide+27          ; the longest wait first
        sta DVEC
l026    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f026    bit DATA
n026    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l026
        jsr pass

; test 27: $25 and DATA
t027    lda #<slide+27          ; the longest wait first
        sta DVEC
l027    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f027    and DATA
n027    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l027
        jsr pass

; test 28: $26 rol DATA
t028    lda #<slide+27          ; the longest wait first
        sta DVEC
l028    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f028    rol DATA
n028    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l028
        jsr pass

; test 29: $28 plp
t029    lda #<slide+27          ; the longest wait first
        sta DVEC
l029    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        php                     ; a byte to pull
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f029    plp
n029    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l029
        jsr pass

; test 30: $29 and #$40
t030    lda #<slide+27          ; the longest wait first
        sta DVEC
l030    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f030    and #$40
n030    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l030
        jsr pass

; test 31: $2A rol
t031    lda #<slide+27          ; the longest wait first
        sta DVEC
l031    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f031    rol
n031    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l031
        jsr pass

; test 32: $2C bit BUF
t032    lda #<slide+27          ; the longest wait first
        sta DVEC
l032    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f032    bit BUF
n032    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l032
        jsr pass

; test 33: $2D and BUF
t033    lda #<slide+27          ; the longest wait first
        sta DVEC
l033    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f033    and BUF
n033    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l033
        jsr pass

; test 34: $2E rol BUF
t034    lda #<slide+27          ; the longest wait first
        sta DVEC
l034    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f034    rol BUF
n034    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l034
        jsr pass

; test 35: $30 bmi, not taken
t035    lda #<slide+29          ; the longest wait first
        sta DVEC
l035    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch falls through
f035    bmi * + 2
n035    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l035
        jsr pass

; test 36: $30 bmi, taken
t036    lda #<slide+29          ; the longest wait first
        sta DVEC
l036    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #$80                ; the branch is taken
f036    bmi * + 2
n036    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l036
        jsr pass

; test 37: $30 bmi, taken, to the next page
t037    lda #<slide+32          ; the longest wait first
        sta DVEC
l037    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #$80                ; the branch is taken
        jmp f037                ; to the end of the page
        !align 255, 252, 0
f037    bmi f037+4              ; over two bytes, to $xx00
        !byte 0, 0
n037    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+46
        beq x037
        jmp l037
x037    jsr pass
        !if <n037 != 0 { !error "test 37: not on a new page" }

; test 38: $31 and (PTR),y
t038    lda #<slide+27          ; the longest wait first
        sta DVEC
l038    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f038    and (PTR),y
n038    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l038
        jsr pass

; test 39: $31 and (PTRC),y, across a page
t039    lda #<slide+27          ; the longest wait first
        sta DVEC
l039    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f039    and (PTRC),y
n039    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l039
        jsr pass

; test 40: $35 and BASE,x
t040    lda #<slide+27          ; the longest wait first
        sta DVEC
l040    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f040    and BASE,x
n040    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l040
        jsr pass

; test 41: $36 rol BASE,x
t041    lda #<slide+27          ; the longest wait first
        sta DVEC
l041    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f041    rol BASE,x
n041    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l041
        jsr pass

; test 42: $38 sec
t042    lda #<slide+27          ; the longest wait first
        sta DVEC
l042    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f042    sec
n042    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l042
        jsr pass

; test 43: $39 and BUF,y
t043    lda #<slide+27          ; the longest wait first
        sta DVEC
l043    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f043    and BUF,y
n043    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l043
        jsr pass

; test 44: $39 and BUF+$ff,y, across a page
t044    lda #<slide+27          ; the longest wait first
        sta DVEC
l044    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f044    and BUF+$ff,y
n044    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l044
        jsr pass

; test 45: $3D and BUF,x
t045    lda #<slide+27          ; the longest wait first
        sta DVEC
l045    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f045    and BUF,x
n045    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l045
        jsr pass

; test 46: $3D and BUF+$ff,x, across a page
t046    lda #<slide+27          ; the longest wait first
        sta DVEC
l046    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f046    and BUF+$ff,x
n046    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l046
        jsr pass

; test 47: $3E rol BUF,x
t047    lda #<slide+27          ; the longest wait first
        sta DVEC
l047    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f047    rol BUF,x
n047    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l047
        jsr pass

; test 48: $3E rol BUF+$ff,x, across a page
t048    lda #<slide+27          ; the longest wait first
        sta DVEC
l048    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f048    rol BUF+$ff,x
n048    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l048
        jsr pass

; test 49: $40 rti
t049    lda #<slide+27          ; the longest wait first
        sta DVEC
l049    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        lda #>n049              ; where RTI goes, and P
        pha
        lda #<n049
        pha
        php
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f049    rti
n049    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l049
        jsr pass

; test 50: $41 eor (PTRX,x)
t050    lda #<slide+27          ; the longest wait first
        sta DVEC
l050    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f050    eor (PTRX,x)
n050    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l050
        jsr pass

; test 51: $45 eor DATA
t051    lda #<slide+27          ; the longest wait first
        sta DVEC
l051    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f051    eor DATA
n051    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l051
        jsr pass

; test 52: $46 lsr DATA
t052    lda #<slide+27          ; the longest wait first
        sta DVEC
l052    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f052    lsr DATA
n052    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l052
        jsr pass

; test 53: $48 pha
t053    lda #<slide+27          ; the longest wait first
        sta DVEC
l053    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f053    pha
        pla                     ; the stack as it was
n053    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l053
        jsr pass

; test 54: $49 eor #$40
t054    lda #<slide+27          ; the longest wait first
        sta DVEC
l054    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f054    eor #$40
n054    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l054
        jsr pass

; test 55: $4A lsr
t055    lda #<slide+27          ; the longest wait first
        sta DVEC
l055    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f055    lsr
n055    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l055
        jsr pass

; test 56: $4C jmp, to the next instruction
t056    lda #<slide+27          ; the longest wait first
        sta DVEC
l056    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f056    jmp n056
n056    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l056
        jsr pass

; test 57: $4D eor BUF
t057    lda #<slide+27          ; the longest wait first
        sta DVEC
l057    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f057    eor BUF
n057    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l057
        jsr pass

; test 58: $4E lsr BUF
t058    lda #<slide+27          ; the longest wait first
        sta DVEC
l058    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f058    lsr BUF
n058    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l058
        jsr pass

; test 59: $50 bvc, not taken
t059    lda #<slide+31          ; the longest wait first
        sta DVEC
l059    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        bit vbit                ; the branch falls through
f059    bvc * + 2
n059    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l059
        jsr pass

; test 60: $50 bvc, taken
t060    lda #<slide+29          ; the longest wait first
        sta DVEC
l060    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clv                     ; the branch is taken
f060    bvc * + 2
n060    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l060
        jsr pass

; test 61: $50 bvc, taken, to the next page
t061    lda #<slide+32          ; the longest wait first
        sta DVEC
l061    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clv                     ; the branch is taken
        jmp f061                ; to the end of the page
        !align 255, 252, 0
f061    bvc f061+4              ; over two bytes, to $xx00
        !byte 0, 0
n061    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+46
        beq x061
        jmp l061
x061    jsr pass
        !if <n061 != 0 { !error "test 61: not on a new page" }

; test 62: $51 eor (PTR),y
t062    lda #<slide+27          ; the longest wait first
        sta DVEC
l062    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f062    eor (PTR),y
n062    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l062
        jsr pass

; test 63: $51 eor (PTRC),y, across a page
t063    lda #<slide+27          ; the longest wait first
        sta DVEC
l063    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f063    eor (PTRC),y
n063    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l063
        jsr pass

; test 64: $55 eor BASE,x
t064    lda #<slide+27          ; the longest wait first
        sta DVEC
l064    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f064    eor BASE,x
n064    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l064
        jsr pass

; test 65: $56 lsr BASE,x
t065    lda #<slide+27          ; the longest wait first
        sta DVEC
l065    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f065    lsr BASE,x
n065    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l065
        jsr pass

; test 66: $58 cli
t066    lda #<slide+27          ; the longest wait first
        sta DVEC
l066    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f066    cli
        sei
n066    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l066
        jsr pass

; test 67: $59 eor BUF,y
t067    lda #<slide+27          ; the longest wait first
        sta DVEC
l067    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f067    eor BUF,y
n067    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l067
        jsr pass

; test 68: $59 eor BUF+$ff,y, across a page
t068    lda #<slide+27          ; the longest wait first
        sta DVEC
l068    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f068    eor BUF+$ff,y
n068    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l068
        jsr pass

; test 69: $5D eor BUF,x
t069    lda #<slide+27          ; the longest wait first
        sta DVEC
l069    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f069    eor BUF,x
n069    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l069
        jsr pass

; test 70: $5D eor BUF+$ff,x, across a page
t070    lda #<slide+27          ; the longest wait first
        sta DVEC
l070    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f070    eor BUF+$ff,x
n070    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l070
        jsr pass

; test 71: $5E lsr BUF,x
t071    lda #<slide+27          ; the longest wait first
        sta DVEC
l071    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f071    lsr BUF,x
n071    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l071
        jsr pass

; test 72: $5E lsr BUF+$ff,x, across a page
t072    lda #<slide+27          ; the longest wait first
        sta DVEC
l072    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f072    lsr BUF+$ff,x
n072    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l072
        jsr pass

; test 73: $60 rts
t073    lda #<slide+27          ; the longest wait first
        sta DVEC
l073    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        lda #>n073-1            ; where RTS goes: the address less one
        pha
        lda #<n073-1
        pha
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f073    rts
n073    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l073
        jsr pass

; test 74: $61 adc (PTRX,x)
t074    lda #<slide+27          ; the longest wait first
        sta DVEC
l074    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f074    adc (PTRX,x)
n074    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l074
        jsr pass

; test 75: $65 adc DATA
t075    lda #<slide+27          ; the longest wait first
        sta DVEC
l075    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f075    adc DATA
n075    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l075
        jsr pass

; test 76: $66 ror DATA
t076    lda #<slide+27          ; the longest wait first
        sta DVEC
l076    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f076    ror DATA
n076    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l076
        jsr pass

; test 77: $68 pla
t077    lda #<slide+27          ; the longest wait first
        sta DVEC
l077    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        pha                     ; a byte to pull
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f077    pla
n077    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l077
        jsr pass

; test 78: $69 adc #$40
t078    lda #<slide+27          ; the longest wait first
        sta DVEC
l078    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f078    adc #$40
n078    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l078
        jsr pass

; test 79: $6A ror
t079    lda #<slide+27          ; the longest wait first
        sta DVEC
l079    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f079    ror
n079    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l079
        jsr pass

; test 80: $6C jmp (), through a vector
t080    lda #<slide+27          ; the longest wait first
        sta DVEC
l080    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f080    jmp (v080)
n080    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l080
        jsr pass

; test 81: $6D adc BUF
t081    lda #<slide+27          ; the longest wait first
        sta DVEC
l081    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f081    adc BUF
n081    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l081
        jsr pass

; test 82: $6E ror BUF
t082    lda #<slide+27          ; the longest wait first
        sta DVEC
l082    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f082    ror BUF
n082    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l082
        jsr pass

; test 83: $70 bvs, not taken
t083    lda #<slide+29          ; the longest wait first
        sta DVEC
l083    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clv                     ; the branch falls through
f083    bvs * + 2
n083    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l083
        jsr pass

; test 84: $70 bvs, taken
t084    lda #<slide+31          ; the longest wait first
        sta DVEC
l084    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        bit vbit                ; the branch is taken
f084    bvs * + 2
n084    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l084
        jsr pass

; test 85: $70 bvs, taken, to the next page
t085    lda #<slide+34          ; the longest wait first
        sta DVEC
l085    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        bit vbit                ; the branch is taken
        jmp f085                ; to the end of the page
        !align 255, 252, 0
f085    bvs f085+4              ; over two bytes, to $xx00
        !byte 0, 0
n085    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+48
        beq x085
        jmp l085
x085    jsr pass
        !if <n085 != 0 { !error "test 85: not on a new page" }

; test 86: $71 adc (PTR),y
t086    lda #<slide+27          ; the longest wait first
        sta DVEC
l086    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f086    adc (PTR),y
n086    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l086
        jsr pass

; test 87: $71 adc (PTRC),y, across a page
t087    lda #<slide+27          ; the longest wait first
        sta DVEC
l087    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f087    adc (PTRC),y
n087    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l087
        jsr pass

; test 88: $75 adc BASE,x
t088    lda #<slide+27          ; the longest wait first
        sta DVEC
l088    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f088    adc BASE,x
n088    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l088
        jsr pass

; test 89: $76 ror BASE,x
t089    lda #<slide+27          ; the longest wait first
        sta DVEC
l089    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f089    ror BASE,x
n089    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l089
        jsr pass

; test 90: $78 sei
t090    lda #<slide+27          ; the longest wait first
        sta DVEC
l090    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f090    sei
n090    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l090
        jsr pass

; test 91: $79 adc BUF,y
t091    lda #<slide+27          ; the longest wait first
        sta DVEC
l091    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f091    adc BUF,y
n091    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l091
        jsr pass

; test 92: $79 adc BUF+$ff,y, across a page
t092    lda #<slide+27          ; the longest wait first
        sta DVEC
l092    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f092    adc BUF+$ff,y
n092    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l092
        jsr pass

; test 93: $7D adc BUF,x
t093    lda #<slide+27          ; the longest wait first
        sta DVEC
l093    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f093    adc BUF,x
n093    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l093
        jsr pass

; test 94: $7D adc BUF+$ff,x, across a page
t094    lda #<slide+27          ; the longest wait first
        sta DVEC
l094    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f094    adc BUF+$ff,x
n094    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l094
        jsr pass

; test 95: $7E ror BUF,x
t095    lda #<slide+27          ; the longest wait first
        sta DVEC
l095    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f095    ror BUF,x
n095    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l095
        jsr pass

; test 96: $7E ror BUF+$ff,x, across a page
t096    lda #<slide+27          ; the longest wait first
        sta DVEC
l096    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f096    ror BUF+$ff,x
n096    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l096
        jsr pass

; test 97: $81 sta (PTRX,x)
t097    lda #<slide+27          ; the longest wait first
        sta DVEC
l097    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f097    sta (PTRX,x)
n097    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l097
        jsr pass

; test 98: $84 sty DATA
t098    lda #<slide+27          ; the longest wait first
        sta DVEC
l098    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f098    sty DATA
n098    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l098
        jsr pass

; test 99: $85 sta DATA
t099    lda #<slide+27          ; the longest wait first
        sta DVEC
l099    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f099    sta DATA
n099    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l099
        jsr pass

; test 100: $86 stx DATA
t100    lda #<slide+27          ; the longest wait first
        sta DVEC
l100    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f100    stx DATA
n100    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l100
        jsr pass

; test 101: $88 dey
t101    lda #<slide+27          ; the longest wait first
        sta DVEC
l101    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f101    dey
n101    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l101
        jsr pass

; test 102: $8A txa
t102    lda #<slide+27          ; the longest wait first
        sta DVEC
l102    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f102    txa
n102    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l102
        jsr pass

; test 103: $8C sty BUF
t103    lda #<slide+27          ; the longest wait first
        sta DVEC
l103    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f103    sty BUF
n103    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l103
        jsr pass

; test 104: $8D sta BUF
t104    lda #<slide+27          ; the longest wait first
        sta DVEC
l104    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f104    sta BUF
n104    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l104
        jsr pass

; test 105: $8E stx BUF
t105    lda #<slide+27          ; the longest wait first
        sta DVEC
l105    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f105    stx BUF
n105    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l105
        jsr pass

; test 106: $90 bcc, not taken
t106    lda #<slide+29          ; the longest wait first
        sta DVEC
l106    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        sec                     ; the branch falls through
f106    bcc * + 2
n106    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l106
        jsr pass

; test 107: $90 bcc, taken
t107    lda #<slide+29          ; the longest wait first
        sta DVEC
l107    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clc                     ; the branch is taken
f107    bcc * + 2
n107    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l107
        jsr pass

; test 108: $90 bcc, taken, to the next page
t108    lda #<slide+32          ; the longest wait first
        sta DVEC
l108    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clc                     ; the branch is taken
        jmp f108                ; to the end of the page
        !align 255, 252, 0
f108    bcc f108+4              ; over two bytes, to $xx00
        !byte 0, 0
n108    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+46
        beq x108
        jmp l108
x108    jsr pass
        !if <n108 != 0 { !error "test 108: not on a new page" }

; test 109: $91 sta (PTR),y
t109    lda #<slide+27          ; the longest wait first
        sta DVEC
l109    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f109    sta (PTR),y
n109    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l109
        jsr pass

; test 110: $91 sta (PTRC),y, across a page
t110    lda #<slide+27          ; the longest wait first
        sta DVEC
l110    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f110    sta (PTRC),y
n110    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l110
        jsr pass

; test 111: $94 sty BASE,x
t111    lda #<slide+27          ; the longest wait first
        sta DVEC
l111    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f111    sty BASE,x
n111    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l111
        jsr pass

; test 112: $95 sta BASE,x
t112    lda #<slide+27          ; the longest wait first
        sta DVEC
l112    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f112    sta BASE,x
n112    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l112
        jsr pass

; test 113: $96 stx BASE,y
t113    lda #<slide+27          ; the longest wait first
        sta DVEC
l113    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f113    stx BASE,y
n113    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l113
        jsr pass

; test 114: $98 tya
t114    lda #<slide+27          ; the longest wait first
        sta DVEC
l114    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f114    tya
n114    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l114
        jsr pass

; test 115: $99 sta BUF,y
t115    lda #<slide+27          ; the longest wait first
        sta DVEC
l115    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f115    sta BUF,y
n115    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l115
        jsr pass

; test 116: $99 sta BUF+$ff,y, across a page
t116    lda #<slide+27          ; the longest wait first
        sta DVEC
l116    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f116    sta BUF+$ff,y
n116    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l116
        jsr pass

; test 117: $9A txs
t117    lda #<slide+27          ; the longest wait first
        sta DVEC
l117    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        tsx                     ; X: the stack pointer, as it is
f117    txs
n117    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l117
        jsr pass

; test 118: $9D sta BUF,x
t118    lda #<slide+27          ; the longest wait first
        sta DVEC
l118    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f118    sta BUF,x
n118    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l118
        jsr pass

; test 119: $9D sta BUF+$ff,x, across a page
t119    lda #<slide+27          ; the longest wait first
        sta DVEC
l119    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f119    sta BUF+$ff,x
n119    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l119
        jsr pass

; test 120: $A0 ldy #$40
t120    lda #<slide+27          ; the longest wait first
        sta DVEC
l120    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f120    ldy #$40
n120    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l120
        jsr pass

; test 121: $A1 lda (PTRX,x)
t121    lda #<slide+27          ; the longest wait first
        sta DVEC
l121    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f121    lda (PTRX,x)
n121    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l121
        jsr pass

; test 122: $A2 ldx #$40
t122    lda #<slide+27          ; the longest wait first
        sta DVEC
l122    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f122    ldx #$40
n122    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l122
        jsr pass

; test 123: $A4 ldy DATA
t123    lda #<slide+27          ; the longest wait first
        sta DVEC
l123    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f123    ldy DATA
n123    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l123
        jsr pass

; test 124: $A5 lda DATA
t124    lda #<slide+27          ; the longest wait first
        sta DVEC
l124    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f124    lda DATA
n124    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l124
        jsr pass

; test 125: $A6 ldx DATA
t125    lda #<slide+27          ; the longest wait first
        sta DVEC
l125    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f125    ldx DATA
n125    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l125
        jsr pass

; test 126: $A8 tay
t126    lda #<slide+27          ; the longest wait first
        sta DVEC
l126    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f126    tay
n126    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l126
        jsr pass

; test 127: $A9 lda #$40
t127    lda #<slide+27          ; the longest wait first
        sta DVEC
l127    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f127    lda #$40
n127    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l127
        jsr pass

; test 128: $AA tax
t128    lda #<slide+27          ; the longest wait first
        sta DVEC
l128    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f128    tax
n128    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l128
        jsr pass

; test 129: $AC ldy BUF
t129    lda #<slide+27          ; the longest wait first
        sta DVEC
l129    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f129    ldy BUF
n129    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l129
        jsr pass

; test 130: $AD lda BUF
t130    lda #<slide+27          ; the longest wait first
        sta DVEC
l130    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f130    lda BUF
n130    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l130
        jsr pass

; test 131: $AE ldx BUF
t131    lda #<slide+27          ; the longest wait first
        sta DVEC
l131    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f131    ldx BUF
n131    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l131
        jsr pass

; test 132: $B0 bcs, not taken
t132    lda #<slide+29          ; the longest wait first
        sta DVEC
l132    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        clc                     ; the branch falls through
f132    bcs * + 2
n132    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l132
        jsr pass

; test 133: $B0 bcs, taken
t133    lda #<slide+29          ; the longest wait first
        sta DVEC
l133    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        sec                     ; the branch is taken
f133    bcs * + 2
n133    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l133
        jsr pass

; test 134: $B0 bcs, taken, to the next page
t134    lda #<slide+32          ; the longest wait first
        sta DVEC
l134    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        sec                     ; the branch is taken
        jmp f134                ; to the end of the page
        !align 255, 252, 0
f134    bcs f134+4              ; over two bytes, to $xx00
        !byte 0, 0
n134    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+46
        beq x134
        jmp l134
x134    jsr pass
        !if <n134 != 0 { !error "test 134: not on a new page" }

; test 135: $B1 lda (PTR),y
t135    lda #<slide+27          ; the longest wait first
        sta DVEC
l135    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f135    lda (PTR),y
n135    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l135
        jsr pass

; test 136: $B1 lda (PTRC),y, across a page
t136    lda #<slide+27          ; the longest wait first
        sta DVEC
l136    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f136    lda (PTRC),y
n136    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l136
        jsr pass

; test 137: $B4 ldy BASE,x
t137    lda #<slide+27          ; the longest wait first
        sta DVEC
l137    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f137    ldy BASE,x
n137    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l137
        jsr pass

; test 138: $B5 lda BASE,x
t138    lda #<slide+27          ; the longest wait first
        sta DVEC
l138    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f138    lda BASE,x
n138    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l138
        jsr pass

; test 139: $B6 ldx BASE,y
t139    lda #<slide+27          ; the longest wait first
        sta DVEC
l139    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f139    ldx BASE,y
n139    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l139
        jsr pass

; test 140: $B8 clv
t140    lda #<slide+27          ; the longest wait first
        sta DVEC
l140    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f140    clv
n140    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l140
        jsr pass

; test 141: $B9 lda BUF,y
t141    lda #<slide+27          ; the longest wait first
        sta DVEC
l141    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f141    lda BUF,y
n141    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l141
        jsr pass

; test 142: $B9 lda BUF+$ff,y, across a page
t142    lda #<slide+27          ; the longest wait first
        sta DVEC
l142    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f142    lda BUF+$ff,y
n142    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l142
        jsr pass

; test 143: $BA tsx
t143    lda #<slide+27          ; the longest wait first
        sta DVEC
l143    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f143    tsx
n143    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l143
        jsr pass

; test 144: $BC ldy BUF,x
t144    lda #<slide+27          ; the longest wait first
        sta DVEC
l144    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f144    ldy BUF,x
n144    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l144
        jsr pass

; test 145: $BC ldy BUF+$ff,x, across a page
t145    lda #<slide+27          ; the longest wait first
        sta DVEC
l145    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f145    ldy BUF+$ff,x
n145    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l145
        jsr pass

; test 146: $BD lda BUF,x
t146    lda #<slide+27          ; the longest wait first
        sta DVEC
l146    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f146    lda BUF,x
n146    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l146
        jsr pass

; test 147: $BD lda BUF+$ff,x, across a page
t147    lda #<slide+27          ; the longest wait first
        sta DVEC
l147    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f147    lda BUF+$ff,x
n147    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l147
        jsr pass

; test 148: $BE ldx BUF,y
t148    lda #<slide+27          ; the longest wait first
        sta DVEC
l148    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f148    ldx BUF,y
n148    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l148
        jsr pass

; test 149: $BE ldx BUF+$ff,y, across a page
t149    lda #<slide+27          ; the longest wait first
        sta DVEC
l149    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f149    ldx BUF+$ff,y
n149    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l149
        jsr pass

; test 150: $C0 cpy #$40
t150    lda #<slide+27          ; the longest wait first
        sta DVEC
l150    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f150    cpy #$40
n150    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l150
        jsr pass

; test 151: $C1 cmp (PTRX,x)
t151    lda #<slide+27          ; the longest wait first
        sta DVEC
l151    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f151    cmp (PTRX,x)
n151    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l151
        jsr pass

; test 152: $C4 cpy DATA
t152    lda #<slide+27          ; the longest wait first
        sta DVEC
l152    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f152    cpy DATA
n152    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l152
        jsr pass

; test 153: $C5 cmp DATA
t153    lda #<slide+27          ; the longest wait first
        sta DVEC
l153    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f153    cmp DATA
n153    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l153
        jsr pass

; test 154: $C6 dec DATA
t154    lda #<slide+27          ; the longest wait first
        sta DVEC
l154    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f154    dec DATA
n154    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l154
        jsr pass

; test 155: $C8 iny
t155    lda #<slide+27          ; the longest wait first
        sta DVEC
l155    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f155    iny
n155    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l155
        jsr pass

; test 156: $C9 cmp #$40
t156    lda #<slide+27          ; the longest wait first
        sta DVEC
l156    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f156    cmp #$40
n156    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l156
        jsr pass

; test 157: $CA dex
t157    lda #<slide+27          ; the longest wait first
        sta DVEC
l157    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f157    dex
n157    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l157
        jsr pass

; test 158: $CC cpy BUF
t158    lda #<slide+27          ; the longest wait first
        sta DVEC
l158    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f158    cpy BUF
n158    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l158
        jsr pass

; test 159: $CD cmp BUF
t159    lda #<slide+27          ; the longest wait first
        sta DVEC
l159    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f159    cmp BUF
n159    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l159
        jsr pass

; test 160: $CE dec BUF
t160    lda #<slide+27          ; the longest wait first
        sta DVEC
l160    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f160    dec BUF
n160    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l160
        jsr pass

; test 161: $D0 bne, not taken
t161    lda #<slide+29          ; the longest wait first
        sta DVEC
l161    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch falls through
f161    bne * + 2
n161    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l161
        jsr pass

; test 162: $D0 bne, taken
t162    lda #<slide+29          ; the longest wait first
        sta DVEC
l162    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #1                  ; the branch is taken
f162    bne * + 2
n162    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l162
        jsr pass

; test 163: $D0 bne, taken, to the next page
t163    lda #<slide+32          ; the longest wait first
        sta DVEC
l163    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #1                  ; the branch is taken
        jmp f163                ; to the end of the page
        !align 255, 252, 0
f163    bne f163+4              ; over two bytes, to $xx00
        !byte 0, 0
n163    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+46
        beq x163
        jmp l163
x163    jsr pass
        !if <n163 != 0 { !error "test 163: not on a new page" }

; test 164: $D1 cmp (PTR),y
t164    lda #<slide+27          ; the longest wait first
        sta DVEC
l164    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f164    cmp (PTR),y
n164    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l164
        jsr pass

; test 165: $D1 cmp (PTRC),y, across a page
t165    lda #<slide+27          ; the longest wait first
        sta DVEC
l165    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f165    cmp (PTRC),y
n165    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l165
        jsr pass

; test 166: $D5 cmp BASE,x
t166    lda #<slide+27          ; the longest wait first
        sta DVEC
l166    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f166    cmp BASE,x
n166    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l166
        jsr pass

; test 167: $D6 dec BASE,x
t167    lda #<slide+27          ; the longest wait first
        sta DVEC
l167    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f167    dec BASE,x
n167    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l167
        jsr pass

; test 168: $D8 cld
t168    lda #<slide+27          ; the longest wait first
        sta DVEC
l168    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f168    cld
n168    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l168
        jsr pass

; test 169: $D9 cmp BUF,y
t169    lda #<slide+27          ; the longest wait first
        sta DVEC
l169    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f169    cmp BUF,y
n169    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l169
        jsr pass

; test 170: $D9 cmp BUF+$ff,y, across a page
t170    lda #<slide+27          ; the longest wait first
        sta DVEC
l170    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f170    cmp BUF+$ff,y
n170    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l170
        jsr pass

; test 171: $DD cmp BUF,x
t171    lda #<slide+27          ; the longest wait first
        sta DVEC
l171    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f171    cmp BUF,x
n171    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l171
        jsr pass

; test 172: $DD cmp BUF+$ff,x, across a page
t172    lda #<slide+27          ; the longest wait first
        sta DVEC
l172    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f172    cmp BUF+$ff,x
n172    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l172
        jsr pass

; test 173: $DE dec BUF,x
t173    lda #<slide+27          ; the longest wait first
        sta DVEC
l173    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f173    dec BUF,x
n173    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l173
        jsr pass

; test 174: $DE dec BUF+$ff,x, across a page
t174    lda #<slide+27          ; the longest wait first
        sta DVEC
l174    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f174    dec BUF+$ff,x
n174    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l174
        jsr pass

; test 175: $E0 cpx #$40
t175    lda #<slide+27          ; the longest wait first
        sta DVEC
l175    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f175    cpx #$40
n175    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l175
        jsr pass

; test 176: $E1 sbc (PTRX,x)
t176    lda #<slide+27          ; the longest wait first
        sta DVEC
l176    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f176    sbc (PTRX,x)
n176    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l176
        jsr pass

; test 177: $E4 cpx DATA
t177    lda #<slide+27          ; the longest wait first
        sta DVEC
l177    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f177    cpx DATA
n177    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l177
        jsr pass

; test 178: $E5 sbc DATA
t178    lda #<slide+27          ; the longest wait first
        sta DVEC
l178    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f178    sbc DATA
n178    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+40
        bne l178
        jsr pass

; test 179: $E6 inc DATA
t179    lda #<slide+27          ; the longest wait first
        sta DVEC
l179    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f179    inc DATA
n179    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l179
        jsr pass

; test 180: $E8 inx
t180    lda #<slide+27          ; the longest wait first
        sta DVEC
l180    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f180    inx
n180    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l180
        jsr pass

; test 181: $E9 sbc #$40
t181    lda #<slide+27          ; the longest wait first
        sta DVEC
l181    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f181    sbc #$40
n181    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l181
        jsr pass

; test 182: $EA nop
t182    lda #<slide+27          ; the longest wait first
        sta DVEC
l182    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f182    nop
n182    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l182
        jsr pass

; test 183: $EC cpx BUF
t183    lda #<slide+27          ; the longest wait first
        sta DVEC
l183    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f183    cpx BUF
n183    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l183
        jsr pass

; test 184: $ED sbc BUF
t184    lda #<slide+27          ; the longest wait first
        sta DVEC
l184    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f184    sbc BUF
n184    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l184
        jsr pass

; test 185: $EE inc BUF
t185    lda #<slide+27          ; the longest wait first
        sta DVEC
l185    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f185    inc BUF
n185    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l185
        jsr pass

; test 186: $F0 beq, not taken
t186    lda #<slide+29          ; the longest wait first
        sta DVEC
l186    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #1                  ; the branch falls through
f186    beq * + 2
n186    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l186
        jsr pass

; test 187: $F0 beq, taken
t187    lda #<slide+29          ; the longest wait first
        sta DVEC
l187    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
f187    beq * + 2
n187    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l187
        jsr pass

; test 188: $F0 beq, taken, to the next page
t188    lda #<slide+32          ; the longest wait first
        sta DVEC
l188    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
        lda #0                  ; the branch is taken
        jmp f188                ; to the end of the page
        !align 255, 252, 0
f188    beq f188+4              ; over two bytes, to $xx00
        !byte 0, 0
n188    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+46
        beq x188
        jmp l188
x188    jsr pass
        !if <n188 != 0 { !error "test 188: not on a new page" }

; test 189: $F1 sbc (PTR),y
t189    lda #<slide+27          ; the longest wait first
        sta DVEC
l189    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f189    sbc (PTR),y
n189    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l189
        jsr pass

; test 190: $F1 sbc (PTRC),y, across a page
t190    lda #<slide+27          ; the longest wait first
        sta DVEC
l190    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f190    sbc (PTRC),y
n190    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l190
        jsr pass

; test 191: $F5 sbc BASE,x
t191    lda #<slide+27          ; the longest wait first
        sta DVEC
l191    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f191    sbc BASE,x
n191    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l191
        jsr pass

; test 192: $F6 inc BASE,x
t192    lda #<slide+27          ; the longest wait first
        sta DVEC
l192    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f192    inc BASE,x
n192    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+43
        bne l192
        jsr pass

; test 193: $F8 sed
t193    lda #<slide+27          ; the longest wait first
        sta DVEC
l193    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f193    sed
        cld                     ; no decimal mode for the tests after
n193    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+39
        bne l193
        jsr pass

; test 194: $F9 sbc BUF,y
t194    lda #<slide+27          ; the longest wait first
        sta DVEC
l194    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f194    sbc BUF,y
n194    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l194
        jsr pass

; test 195: $F9 sbc BUF+$ff,y, across a page
t195    lda #<slide+27          ; the longest wait first
        sta DVEC
l195    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f195    sbc BUF+$ff,y
n195    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l195
        jsr pass

; test 196: $FD sbc BUF,x
t196    lda #<slide+27          ; the longest wait first
        sta DVEC
l196    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f196    sbc BUF,x
n196    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+41
        bne l196
        jsr pass

; test 197: $FD sbc BUF+$ff,x, across a page
t197    lda #<slide+27          ; the longest wait first
        sta DVEC
l197    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f197    sbc BUF+$ff,x
n197    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+42
        bne l197
        jsr pass

; test 198: $FE inc BUF,x
t198    lda #<slide+27          ; the longest wait first
        sta DVEC
l198    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f198    inc BUF,x
n198    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l198
        jsr pass

; test 199: $FE inc BUF+$ff,x, across a page
t199    lda #<slide+27          ; the longest wait first
        sta DVEC
l199    ldy #1                  ; Y: 1, for nn,Y and (nn),Y
        jsr wait                ; the line before a bad line
        jsr delay               ; the turn's cycles
        ldx #1                  ; X: 1
f199    inc BUF+$ff,x
n199    inc DVEC                ; one cycle less next time
        lda DVEC
        cmp #<slide+44
        bne l199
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
v080    !word n080              ; JMP () goes through here
        !if <v080 = $ff { !error "a vector across a page" }

; delay: JMP (VEC) into the slide; every byte later, one cycle less
        !align 255, 0
delay   jmp (VEC)
slide   !fill 48, $c9           ; CMP #$C9 ...
        !byte $c5, $ea          ; CMP $EA, or CMP #$C5 and NOP
slidend rts
corr    !fill 65, 0             ; the cycles to take off, by the count
        !if >slide != >corr+64 { !error "the slide crosses a page" }
        !if * > BUF { !error "the program runs into BUF" }

!source "detect.inc"
