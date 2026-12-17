; hello.asm -- chapter 4: the four POKEs of hello.bas, in machine code.
; Each is an LDA of the value and an STA to the address.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   lda #0                  ; the border: black
        sta BORDER              ; $d020, 53280
        lda #1                  ; the background: white
        sta BACKGROUND          ; $d021, 53281
        lda #1                  ; the top-left cell: screen code 1, the letter A
        sta SCREEN              ; $0400, 1024
        lda #0                  ; its colour, in Color RAM: black
        sta COLRAM              ; $d800, 55296
        rts                     ; back to BASIC: READY.
