; lab_text.asm -- chapter 3: the test card with its text written by !text, not !scr.
; A key of the hexadecimal digits on row 0, for tools/screen.py; sixteen
; bars in the sixteen colours; and the frames counted since RUN, written
; once a frame when the beam reaches line 250.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

start   sei                     ; no interrupts: nothing else runs
        lda #$7f
        sta CIA1ICR
        lda #11                 ; the border 11, dark grey
        sta BORDER
        lda #1                  ; the background 1, white
        sta BACKGROUND
        ldx #0                  ; 1,000 cells: spaces, black ink
-       lda #$20
        sta SCREEN + $000,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        lda #0
        sta COLRAM + $000,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne -
        ldx #31                 ; the bars: rows 5-14, columns 4-35
-       lda bars,x              ; the colour of column x
        !for r, 5, 14 { sta COLRAM + r * 40 + 4,x }
        lda #$a0                ; a reversed space: a block of ink
        !for r, 5, 14 { sta SCREEN + r * 40 + 4,x }
        dex
        bpl -
        ldx #15                 ; the key: row 0, column 0
-       lda hexdig,x
        sta SCREEN + 0 * 40 + 0,x
        dex
        bpl -
        ldx #15                 ; the title: row 2, column 12
-       lda t_title,x
        sta SCREEN + 2 * 40 + 12,x
        dex
        bpl -
        ldx #25                 ; the subtitle: row 3, column 8
-       lda t_subtitle,x
        sta SCREEN + 3 * 40 + 8,x
        dex
        bpl -
        ldx #31                 ; the numbers: row 15, column 4
-       lda t_numbers,x
        sta SCREEN + 15 * 40 + 4,x
        dex
        bpl -
        ldx #16                 ; the label: row 18, column 7
-       lda t_label,x
        sta SCREEN + 18 * 40 + 7,x
        dex
        bpl -
        lda #0                  ; the counter starts at 0
        sta counter
        sta counter+1
frame   lda #250                ; wait for line 250
-       cmp RASTER
        bne -
count   inc counter             ; one more frame
        bne +
        inc counter+1
+       lda counter+1           ; the high byte first
        lsr                     ; its high nybble...
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; ...as a digit
        sta SCREEN + 18 * 40 + 25 + 0
        lda counter+1
        and #15                 ; its low nybble
        tax
        lda hexdig,x
        sta SCREEN + 18 * 40 + 25 + 1
        lda counter             ; then the low byte
        lsr                     ; its high nybble...
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; ...as a digit
        sta SCREEN + 18 * 40 + 25 + 2
        lda counter
        and #15                 ; its low nybble
        tax
        lda hexdig,x
        sta SCREEN + 18 * 40 + 25 + 3
shown   lda #250                ; wait for line 250 to end
-       cmp RASTER
        beq -
        jmp frame

counter !word 0                 ; frames since RUN
bars    !for n, 0, 15 { !byte n, n } ; two columns of each colour
hexdig  !text "0123456789abcdef" ; the digits, and the key
t_title !text "the graphics lab"
t_subtitle !text "the test card of chapter 3"
t_numbers !text "0 1 2 3 4 5 6 7 8 9 a b c d e f "
t_label !text "frames since run:"
