; bands.asm -- chapter 26: eight bands of three rows, XSCROLL 0 to 7 from top
; to bottom, in 38 columns, the window of a program that scrolls
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
frames  = $02                   ; one more each frame
scroll  = $03                   ; XSCROLL or YSCROLL, 0-7
band    = $05                   ; the band the next interrupt starts

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        sta frames              ; no frames yet
        sta $3fff               ; ghost byte: idle lines show the paper
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white window
        sta BACKGROUND
        ldx #0                  ; the screen: spaces
-       lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #0                  ; and their colour
        sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        lda #$15                ; the screen at $0400, the ROM's capitals
        sta MEMPTR
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        ldx #39                 ; the rows, column by column:
-       lda digits,x            ; the column's last digit...
        sta SCREEN,x            ; row 0
        lda checker,x           ; ...a block on the even columns...
        sta SCREEN+40,x
        lda checker+1,x         ; ...and on the odd ones
        sta SCREEN+80,x
        lda digits,x
        sta SCREEN+120,x        ; row 3
        lda checker,x
        sta SCREEN+160,x
        lda checker+1,x
        sta SCREEN+200,x
        lda digits,x
        sta SCREEN+240,x        ; row 6
        lda checker,x
        sta SCREEN+280,x
        lda checker+1,x
        sta SCREEN+320,x
        lda digits,x
        sta SCREEN+360,x        ; row 9
        lda checker,x
        sta SCREEN+400,x
        lda checker+1,x
        sta SCREEN+440,x
        lda digits,x
        sta SCREEN+480,x        ; row 12
        lda checker,x
        sta SCREEN+520,x
        lda checker+1,x
        sta SCREEN+560,x
        lda digits,x
        sta SCREEN+600,x        ; row 15
        lda checker,x
        sta SCREEN+640,x
        lda checker+1,x
        sta SCREEN+680,x
        lda digits,x
        sta SCREEN+720,x        ; row 18
        lda checker,x
        sta SCREEN+760,x
        lda checker+1,x
        sta SCREEN+800,x
        lda digits,x
        sta SCREEN+840,x        ; row 21
        lda checker,x
        sta SCREEN+880,x
        lda checker+1,x
        sta SCREEN+920,x
        lda digits,x
        sta SCREEN+960,x        ; row 24
        dex
        bmi +
        jmp -
+       lda #0                  ; band 0 first
        sta band
        lda #$c0                ; 38 columns, XSCROLL 0
        sta CTRL2
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #50                 ; the interrupt's line
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing
nmi     rti

; ---- the handler: one band, in the last line of the row before
irq     pha                     ; A...
        txa
        pha                     ; ...and X kept
        ldx #6                  ; the wait for the right border
-       dex
        bne -
        ldx band
        lda xscrolls,x          ; this band's XSCROLL...
        sta CTRL2               ; ...in the right border
        inx                     ; the next band
        cpx #8
        bne +
        ldx #0                  ; the frame's last band: band 0 next
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$07FF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
+       stx band
        lda lines,x             ; its line
        sta RASTER
        lda #1                  ; the interrupt answered
        sta IRR
        pla
        tax
        pla
        rti

lines   !byte 50, 74, 98, 122, 146, 170, 194, 218 ; before rows 0, 3, 6...
xscrolls !byte $c0, $c1, $c2, $c3, $c4, $c5, $c6, $c7 ; $D016 for each band
digits  !byte $30, $31, $32, $33, $34, $35, $36, $37, $38, $39, $30, $31
        !byte $32, $33, $34, $35, $36, $37, $38, $39, $30, $31, $32, $33
        !byte $34, $35, $36, $37, $38, $39, $30, $31, $32, $33, $34, $35
        !byte $36, $37, $38, $39
checker !byte $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20
        !byte $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20
        !byte $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0, $20, $a0
