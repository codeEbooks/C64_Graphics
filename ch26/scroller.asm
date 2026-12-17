; scroller.asm -- chapter 26: a line of text moving left, one pixel a frame:
; XSCROLL on its row only, and a copy of 39 bytes every eighth frame
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
frames  = $02                   ; one more each frame
scroll  = $03                   ; XSCROLL or YSCROLL, 0-7
msgidx  = $06                   ; the message's next character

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
        ldx #39                 ; the rows above and below: digits
-       lda digits,x
        sta SCREEN+440,x
        sta SCREEN+520,x
        dex
        bpl -
        lda #0                  ; the message from its start
        sta msgidx
        lda #7                  ; XSCROLL 7: the text enters from the right
        sta scroll
        lda #$c0                ; 38 columns, XSCROLL 0
        sta CTRL2
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #<irqon             ; the processor jumps through $FFFE
        sta $fffe
        lda #>irqon
        sta $ffff
        lda #146                ; the interrupt's line
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing
nmi     rti

; ---- line 146, the row's last line before: its XSCROLL
irqon   pha
        txa
        pha
        ldx #6                  ; the wait for the right border
-       dex
        bne -
        lda scroll              ; XSCROLL...
        ora #$c0                ; ...in 38 columns...
        sta CTRL2               ; ...in the right border
        lda #<irqoff            ; next: line 154
        sta $fffe
        lda #>irqoff
        sta $ffff
        lda #154
        sta RASTER
        lda #1                  ; the interrupt answered
        sta IRR
        pla
        tax
        pla
        rti

; ---- line 154, the row's last line: XSCROLL 0 again, then the next frame's
irqoff  pha
        txa
        pha
        ldx #7                  ; the wait for the right border
-       dex
        bne -
        lda #$c0                ; XSCROLL 0 for the rows below
        sta CTRL2
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$07FF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        dec scroll              ; one pixel further left
        bpl done                ; 0-7: that is all
        lda #7                  ; past 0: XSCROLL 7...
        sta scroll
copy    ldx #0                  ; ...and the row a character left
-       lda SCREEN+480+1,x      ; cell x + 1...
        sta SCREEN+480,x        ; ...to cell x
        inx
        cpx #39
        bne -
        ldx msgidx              ; the next character, into cell 39
        lda message,x
        bne +
        ldx #0                  ; the end of the message: from the start
        lda message
+       sta SCREEN+480+39
        inx
        stx msgidx
done    lda #<irqon             ; next: line 146
        sta $fffe
        lda #>irqon
        sta $ffff
        lda #146
        sta RASTER
        lda #1                  ; the interrupt answered
        sta IRR
        pla
        tax
        pla
        rti

digits  !byte $30, $31, $32, $33, $34, $35, $36, $37, $38, $39, $30, $31
        !byte $32, $33, $34, $35, $36, $37, $38, $39, $30, $31, $32, $33
        !byte $34, $35, $36, $37, $38, $39, $30, $31, $32, $33, $34, $35
        !byte $36, $37, $38, $39
message !scr "smooth scrolling: eight pixels, then a copy. one pixel a fra"
        !scr "me, fifty frames a second, and the row moves by a whole char"
        !scr "acter every eighth frame...   "
        !byte 0                 ; the end
