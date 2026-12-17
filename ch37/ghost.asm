; ghost.asm -- chapter 37: the bottom border open, and in each of lines
; 252-287 a store of $FF to $3FFF one cycle later than in the line before; a
; store of 0 after the line's last read clears it
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 11              ; dark grey
GHOST   = $3fff                 ; what the idle state reads
frames  = $02                   ; one more each frame
za      = $04                   ; the stable handler keeps A here...
zx      = $05                   ; ...and X here
        * = $0810
start   jmp setup               ; the program is at $1000

* = $1000
setup   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #BORDER_COLOUR
        sta BORDER
        lda #0                  ; no sprites
        sta SPENA
        lda #$0b                ; the screen off while it is set up
        sta CTRL1
        lda #1                  ; white paper
        sta BACKGROUND
        lda #$20                ; the screen: spaces
        ldx #0
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #$14                ; the screen at $0400, the ROM's letters
        sta MEMPTR
        lda #$08                ; 40 columns, XSCROLL 0
        sta CTRL2
        lda #$00                ; the idle state's byte: nothing
        sta GHOST
        lda #0
        sta frames
        jsr stable_init         ; timer A in step with the lines (screen off)
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #<girq              ; the first interrupt
        sta $fffe
        lda #>girq
        sta $ffff
        lda #244
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens

; ---- the main program: nothing
main    jmp main

; ---- the interrupt: line 244
!align 255, 0
girq    +stable za, zx          ; the handler's first instructions: cycle 42
        lda #$13                ; 24 rows: RSEL 0...
        !fill 149, $ea          ; 149 NOPs: 298 cycles
        sta CTRL1               ; ...in line 249: the bottom border never closes
        ldx #$fe                ; X: seven pixels of ink, one of paper
        lda #$00                ; A: none
; line 252
        jmp * + 3               ; 3 cycles
        !fill 80, $ea           ; 80 NOPs: 160 cycles
        stx GHOST               ; cycle 12
        jmp * + 3               ; 3 cycles
        !fill 19, $ea           ; 19 NOPs: 38 cycles
        sta GHOST               ; cycle 57: after the last read
; line 253
        jmp * + 3               ; 3 cycles
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        stx GHOST               ; cycle 13
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        sta GHOST               ; cycle 57: after the last read
; line 254
        !fill 8, $ea            ; 8 NOPs: 16 cycles
        stx GHOST               ; cycle 14
        jmp * + 3               ; 3 cycles
        !fill 18, $ea           ; 18 NOPs: 36 cycles
        sta GHOST               ; cycle 57: after the last read
; line 255
        jmp * + 3               ; 3 cycles
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        stx GHOST               ; cycle 15
        !fill 19, $ea           ; 19 NOPs: 38 cycles
        sta GHOST               ; cycle 57: after the last read
; line 256
        !fill 9, $ea            ; 9 NOPs: 18 cycles
        stx GHOST               ; cycle 16
        jmp * + 3               ; 3 cycles
        !fill 17, $ea           ; 17 NOPs: 34 cycles
        sta GHOST               ; cycle 57: after the last read
; line 257
        jmp * + 3               ; 3 cycles
        !fill 8, $ea            ; 8 NOPs: 16 cycles
        stx GHOST               ; cycle 17
        !fill 18, $ea           ; 18 NOPs: 36 cycles
        sta GHOST               ; cycle 57: after the last read
; line 258
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        stx GHOST               ; cycle 18
        jmp * + 3               ; 3 cycles
        !fill 16, $ea           ; 16 NOPs: 32 cycles
        sta GHOST               ; cycle 57: after the last read
; line 259
        jmp * + 3               ; 3 cycles
        !fill 9, $ea            ; 9 NOPs: 18 cycles
        stx GHOST               ; cycle 19
        !fill 17, $ea           ; 17 NOPs: 34 cycles
        sta GHOST               ; cycle 57: after the last read
; line 260
        !fill 11, $ea           ; 11 NOPs: 22 cycles
        stx GHOST               ; cycle 20
        jmp * + 3               ; 3 cycles
        !fill 15, $ea           ; 15 NOPs: 30 cycles
        sta GHOST               ; cycle 57: after the last read
; line 261
        jmp * + 3               ; 3 cycles
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        stx GHOST               ; cycle 21
        !fill 16, $ea           ; 16 NOPs: 32 cycles
        sta GHOST               ; cycle 57: after the last read
; line 262
        !fill 12, $ea           ; 12 NOPs: 24 cycles
        stx GHOST               ; cycle 22
        jmp * + 3               ; 3 cycles
        !fill 14, $ea           ; 14 NOPs: 28 cycles
        sta GHOST               ; cycle 57: after the last read
; line 263
        jmp * + 3               ; 3 cycles
        !fill 11, $ea           ; 11 NOPs: 22 cycles
        stx GHOST               ; cycle 23
        !fill 15, $ea           ; 15 NOPs: 30 cycles
        sta GHOST               ; cycle 57: after the last read
; line 264
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        stx GHOST               ; cycle 24
        jmp * + 3               ; 3 cycles
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        sta GHOST               ; cycle 57: after the last read
; line 265
        jmp * + 3               ; 3 cycles
        !fill 12, $ea           ; 12 NOPs: 24 cycles
        stx GHOST               ; cycle 25
        !fill 14, $ea           ; 14 NOPs: 28 cycles
        sta GHOST               ; cycle 57: after the last read
; line 266
        !fill 14, $ea           ; 14 NOPs: 28 cycles
        stx GHOST               ; cycle 26
        jmp * + 3               ; 3 cycles
        !fill 12, $ea           ; 12 NOPs: 24 cycles
        sta GHOST               ; cycle 57: after the last read
; line 267
        jmp * + 3               ; 3 cycles
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        stx GHOST               ; cycle 27
        !fill 13, $ea           ; 13 NOPs: 26 cycles
        sta GHOST               ; cycle 57: after the last read
; line 268
        !fill 15, $ea           ; 15 NOPs: 30 cycles
        stx GHOST               ; cycle 28
        jmp * + 3               ; 3 cycles
        !fill 11, $ea           ; 11 NOPs: 22 cycles
        sta GHOST               ; cycle 57: after the last read
; line 269
        jmp * + 3               ; 3 cycles
        !fill 14, $ea           ; 14 NOPs: 28 cycles
        stx GHOST               ; cycle 29
        !fill 12, $ea           ; 12 NOPs: 24 cycles
        sta GHOST               ; cycle 57: after the last read
; line 270
        !fill 16, $ea           ; 16 NOPs: 32 cycles
        stx GHOST               ; cycle 30
        jmp * + 3               ; 3 cycles
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        sta GHOST               ; cycle 57: after the last read
; line 271
        jmp * + 3               ; 3 cycles
        !fill 15, $ea           ; 15 NOPs: 30 cycles
        stx GHOST               ; cycle 31
        !fill 11, $ea           ; 11 NOPs: 22 cycles
        sta GHOST               ; cycle 57: after the last read
; line 272
        !fill 17, $ea           ; 17 NOPs: 34 cycles
        stx GHOST               ; cycle 32
        jmp * + 3               ; 3 cycles
        !fill 9, $ea            ; 9 NOPs: 18 cycles
        sta GHOST               ; cycle 57: after the last read
; line 273
        jmp * + 3               ; 3 cycles
        !fill 16, $ea           ; 16 NOPs: 32 cycles
        stx GHOST               ; cycle 33
        !fill 10, $ea           ; 10 NOPs: 20 cycles
        sta GHOST               ; cycle 57: after the last read
; line 274
        !fill 18, $ea           ; 18 NOPs: 36 cycles
        stx GHOST               ; cycle 34
        jmp * + 3               ; 3 cycles
        !fill 8, $ea            ; 8 NOPs: 16 cycles
        sta GHOST               ; cycle 57: after the last read
; line 275
        jmp * + 3               ; 3 cycles
        !fill 17, $ea           ; 17 NOPs: 34 cycles
        stx GHOST               ; cycle 35
        !fill 9, $ea            ; 9 NOPs: 18 cycles
        sta GHOST               ; cycle 57: after the last read
; line 276
        !fill 19, $ea           ; 19 NOPs: 38 cycles
        stx GHOST               ; cycle 36
        jmp * + 3               ; 3 cycles
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta GHOST               ; cycle 57: after the last read
; line 277
        jmp * + 3               ; 3 cycles
        !fill 18, $ea           ; 18 NOPs: 36 cycles
        stx GHOST               ; cycle 37
        !fill 8, $ea            ; 8 NOPs: 16 cycles
        sta GHOST               ; cycle 57: after the last read
; line 278
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        stx GHOST               ; cycle 38
        jmp * + 3               ; 3 cycles
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta GHOST               ; cycle 57: after the last read
; line 279
        jmp * + 3               ; 3 cycles
        !fill 19, $ea           ; 19 NOPs: 38 cycles
        stx GHOST               ; cycle 39
        !fill 7, $ea            ; 7 NOPs: 14 cycles
        sta GHOST               ; cycle 57: after the last read
; line 280
        !fill 21, $ea           ; 21 NOPs: 42 cycles
        stx GHOST               ; cycle 40
        jmp * + 3               ; 3 cycles
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta GHOST               ; cycle 57: after the last read
; line 281
        jmp * + 3               ; 3 cycles
        !fill 20, $ea           ; 20 NOPs: 40 cycles
        stx GHOST               ; cycle 41
        !fill 6, $ea            ; 6 NOPs: 12 cycles
        sta GHOST               ; cycle 57: after the last read
; line 282
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        stx GHOST               ; cycle 42
        jmp * + 3               ; 3 cycles
        !fill 4, $ea            ; 4 NOPs: 8 cycles
        sta GHOST               ; cycle 57: after the last read
; line 283
        jmp * + 3               ; 3 cycles
        !fill 21, $ea           ; 21 NOPs: 42 cycles
        stx GHOST               ; cycle 43
        !fill 5, $ea            ; 5 NOPs: 10 cycles
        sta GHOST               ; cycle 57: after the last read
; line 284
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        stx GHOST               ; cycle 44
        jmp * + 3               ; 3 cycles
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        sta GHOST               ; cycle 57: after the last read
; line 285
        jmp * + 3               ; 3 cycles
        !fill 22, $ea           ; 22 NOPs: 44 cycles
        stx GHOST               ; cycle 45
        !fill 4, $ea            ; 4 NOPs: 8 cycles
        sta GHOST               ; cycle 57: after the last read
; line 286
        !fill 24, $ea           ; 24 NOPs: 48 cycles
        stx GHOST               ; cycle 46
        jmp * + 3               ; 3 cycles
        !fill 2, $ea            ; 2 NOPs: 4 cycles
        sta GHOST               ; cycle 57: after the last read
; line 287
        jmp * + 3               ; 3 cycles
        !fill 23, $ea           ; 23 NOPs: 46 cycles
        stx GHOST               ; cycle 47
        !fill 3, $ea            ; 3 NOPs: 6 cycles
        sta GHOST               ; cycle 57: after the last read
        lda #$1b                ; 25 rows again...
        !fill 15, $ea           ; 15 NOPs: 30 cycles
        sta CTRL1               ; ...in line 288
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$BFFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #<girq              ; the same line next frame
        sta $fffe
        lda #>girq
        sta $ffff
        lda #244
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
gout    rti

nmi     rti                     ; RESTORE: back at once

!align 255, 0                  ; stable_init's loop must not cross a page
+stable_code
