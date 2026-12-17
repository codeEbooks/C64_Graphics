; cover.asm -- day 0: the four instructions printed on the front cover,
; assembled, so that every byte there is the assembler's and not a guess.
; The cover shows them as VICE's monitor lists them, from $c000:
;   .C:c000  A9 3B     LDA #$3B      bitmap mode on, screen on, 25 rows
;   .C:c002  8D 11 D0  STA $D011
;   .C:c005  A9 18     LDA #$18      multicolour on, 40 columns
;   .C:c007  8D 16 D0  STA $D016
!cpu 6510
* = $c000
        lda #$3b
        sta $d011
        lda #$18
        sta $d016
