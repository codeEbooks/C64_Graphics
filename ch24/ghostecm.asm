; ghostecm.asm -- chapter 24: ghost.asm with ECM on: the byte comes from $39FF
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 15              ; light grey
za      = $30                   ; the handler keeps A here...
zx      = $31                   ; ...and X
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites, for now
        sta SPENA
        lda #BORDER_COLOUR      ; a light grey border round...
        sta BORDER
        lda #1                  ; ...a white background
        sta BACKGROUND
        lda #$20                ; an empty screen: spaces
        ldx #0
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #$1b                ; screen on, 25 rows, YSCROLL 3
        sta CTRL1
        lda #$15                ; the screen at $0400, the ROM's set
        sta MEMPTR
        lda #$ff                ; the ghost byte: what the idle chip shows
        sta $3fff
        lda #$35                ; the KERNAL and BASIC out, the I/O in
        sta $01
        lda #<nmi               ; RESTORE: nothing
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #$18                ; ECM: the chip reads $39FF instead
        sta $39ff
        lda #$5b                ; screen on, ECM on, 25 rows
        sta CTRL1
        jsr stable_init         ; timer A started, in step with the lines
        lda #<irq               ; the processor jumps through $FFFE
        sta $fffe
        lda #>irq
        sta $ffff
        lda #249                ; the interrupt's line, below 256
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
hold    jmp hold                ; the main program: nothing

!align 255, 0, $ea
; ---- the handler
irq     +stable za, zx          ; the handler's first instructions: cycle 42
        lda #$53                ; 24 rows: line 251 is no longer the bottom
        sta CTRL1
        lda #$ff                ; %11111111: line 251
        !fill 35, $ea           ; 35 NOPs: 70 cycles
        sta $39ff
        lda #$81                ; %10000001: line 252
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$5b                ; 25 rows again
        jmp * + 3               ; 3 cycles
        !fill 12, $ea           ; 12 NOPs: 24 cycles
        sta CTRL1
        lda #$81                ; %10000001: line 253
        !fill 12, $ea           ; 12 NOPs: 24 cycles
        sta $39ff
        lda #$81                ; %10000001: line 254
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$81                ; %10000001: line 255
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$81                ; %10000001: line 256
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$81                ; %10000001: line 257
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$ff                ; %11111111: line 258
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$18                ; %00011000: line 259
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$3c                ; %00111100: line 260
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$7e                ; %01111110: line 261
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$ff                ; %11111111: line 262
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$ff                ; %11111111: line 263
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$7e                ; %01111110: line 264
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$3c                ; %00111100: line 265
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$18                ; %00011000: line 266
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$aa                ; %10101010: line 267
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$55                ; %01010101: line 268
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$aa                ; %10101010: line 269
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$55                ; %01010101: line 270
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$aa                ; %10101010: line 271
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$55                ; %01010101: line 272
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$aa                ; %10101010: line 273
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$55                ; %01010101: line 274
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$80                ; %10000000: line 275
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$40                ; %01000000: line 276
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$20                ; %00100000: line 277
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$10                ; %00010000: line 278
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$08                ; %00001000: line 279
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$04                ; %00000100: line 280
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$02                ; %00000010: line 281
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$01                ; %00000001: line 282
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$10                ; %00010000: line 283
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$30                ; %00110000: line 284
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$7f                ; %01111111: line 285
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$ff                ; %11111111: line 286
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$7f                ; %01111111: line 287
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$30                ; %00110000: line 288
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$10                ; %00010000: line 289
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$00                ; %00000000: line 290
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$00                ; %00000000: line 291
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$00                ; %00000000: line 292
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$ff                ; %11111111: line 293
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$00                ; %00000000: line 294
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$00                ; %00000000: line 295
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$ff                ; %11111111: line 296
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$00                ; %00000000: line 297
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$00                ; %00000000: line 298
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #$18                ; and for the rest of the frame
        jmp * + 3               ; 3 cycles
        !fill 27, $ea           ; 27 NOPs: 54 cycles
        sta $39ff
        lda #1                  ; acknowledged
        sta IRR
        ldx zx
        lda za
back    rti
nmi     rti                     ; RESTORE: back at once

+stable_code
