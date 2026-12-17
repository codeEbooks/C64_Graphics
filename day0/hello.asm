; hello.asm -- day 0: the chain works. Border 0 black, background 6 blue,
; and a line of text written straight into screen memory, in screen codes.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei
        lda #0                  ; 0 black
        sta BORDER
        lda #6                  ; 6 blue
        sta BACKGROUND
        ldx #msg_end - msg - 1
-       lda msg,x
        sta SCREEN + 40*12 + 15,x
        lda #1                  ; 1 white
        sta COLRAM + 40*12 + 15,x
        dex
        bpl -
        jmp *

msg     !scr "hello, vic"       ; !scr: screen codes, not PETSCII
msg_end
