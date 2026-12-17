; covered.asm -- chapter 5: what the border covers.
; 24 rows and 38 columns, every cell a reverse space. Eight sprites, each
; a solid 24 x 21 block: some in the window, some under the border, over
; the text there or over each other. After a whole frame the program
; reads the two collision registers and prints them, bit by bit.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

BLOCK   = 13                    ; the shape at 13 * 64 = $0340

start   sei
        lda #12                 ; the border grey
        sta BORDER
        lda #0                  ; the paper black
        sta BACKGROUND
        ldx #0
-       lda #$a0                ; a reverse space in every cell
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #<COLRAM            ; the ink: white and black like a chessboard
        sta $fb
        lda #>COLRAM
        sta $fc
        ldx #0                  ; X: the row
crow    txa
        and #1
        ldy #0
ccell   eor #1                  ; the other colour
        sta ($fb),y
        iny
        cpy #40
        bne ccell
        clc
        lda $fb
        adc #40
        sta $fb
        bcc +
        inc $fc
+       inx
        cpx #25
        bne crow
        ldx #62                 ; the shape: 63 bytes of $ff
        lda #$ff
-       sta BLOCK*64,x
        dex
        bpl -
        ldx #7
-       lda #BLOCK              ; every pointer: block 13
        sta SCREEN+$3f8,x
        lda colours,x
        sta SP0COL,x
        dex
        bpl -
        ldx #15                 ; X and Y of the eight
-       lda places,x
        sta SP0X,x
        dex
        bpl -
        lda #%00000001          ; the ninth bits of X
        sta MSIGX
        ldx #12                 ; rows 15 and 16, columns 1-13: room for the report
-       lda #$20
        sta SCREEN+601,x
        sta SCREEN+641,x
        lda #1
        sta COLRAM+601,x        ; white on black
        sta COLRAM+641,x
        dex
        bpl -
        lda #$30                ; a key for the reader of the photograph: 0 and 1
        sta SCREEN+602          ; (column 0 is under the border)
        lda #$31
        sta SCREEN+603
        lda #$13                ; DEN 1, RSEL 0: 24 rows
        sta CTRL1
        lda #$c0                ; CSEL 0: 38 columns
        sta CTRL2
        lda #$ff                ; the eight sprites on
        sta SPENA
-       bit CTRL1               ; a whole frame with the sprites on...
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        lda SSCOLL              ; ...forget what it saw (reading clears)
        lda SBCOLL
-       bit CTRL1               ; one more whole frame
        bpl -
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        lda SSCOLL              ; what that frame saw
        sta $fa
        lda SBCOLL
        sta $f9
        ldy #0                  ; print both, bit 7 first: '1' or '0'
-       lda #$30
        asl $fa
        adc #0
        sta SCREEN+605,y        ; row 15: $D01E
        lda #$30
        asl $f9
        adc #0
        sta SCREEN+645,y        ; row 16: $D01F
        iny
        cpy #8
        bne -
        jmp *
colours !byte 2, 5, 7, 8, 3, 13, 10, 4
places                          ; X (low eight bits), Y
        !byte 80, 120         ; 0: X 336, under the right border, over column 39
        !byte 100, 246        ; 1: X 100, under the bottom border, over row 24
        !byte 200, 252        ; 2: X 200, under the bottom border, over sprite 3
        !byte 200, 252        ; 3: X 200, under the bottom border, over sprite 2
        !byte 160, 70         ; 4: X 160, in the window, over the text
        !byte 240, 70         ; 5: X 240, in the window, over sprite 6
        !byte 248, 70         ; 6: X 248, in the window, over sprite 5
        !byte 0, 140          ; 7: X 0, under the left border, over nothing
