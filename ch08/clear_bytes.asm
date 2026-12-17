; clear_bytes.asm -- chapter 8: the screen and Color RAM cleared one cell at a time, through a pointer,
; once in every frame from line 0, with the border black while it runs.
; The monitor stops at `go`, the call, and at `back`, after it.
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
        jsr page
        lda #0                  ; the KERNAL's colour: black
        sta $0286
frame   bit CTRL1               ; wait for the lower half of a frame...
        bpl frame
-       bit CTRL1               ; ...then for line 0 of the next
        bmi -
        lda #0                  ; the border black...
        sta BORDER
go      jsr clear               ; ...while the clear runs
back    lda #12
        sta BORDER
        jmp frame

clear   lda #<SCREEN            ; one cell at a time, as a pointer moves
        sta $fd
        lda #>SCREEN
        sta $fe
        lda #<COLRAM
        sta $fb
        lda #>COLRAM
        sta $fc
        lda #<1000              ; 1,000 cells to go
        sta $02
        lda #>1000
        sta $03
        ldy #0
-       lda #$20                ; a space...
        sta ($fd),y
        lda #0                  ; ...and its colour
        sta ($fb),y
        inc $fd                 ; the next cell
        bne +
        inc $fe
+       inc $fb
        bne +
        inc $fc
+       lda $02                 ; one fewer to go
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne -
        rts

; ---- page: black on white, a grey border, a space in every cell
page    lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$15                ; the screen at $0400, set 1 of the ROM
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
        rts

