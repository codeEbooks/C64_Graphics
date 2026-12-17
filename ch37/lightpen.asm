; lightpen.asm -- chapter 37: a falling edge on the light pen's line from CIA
; 1, one cycle later each frame, 64 frames round; $D013 and $D014 kept for
; each and drawn as bars
; Counted for the 6569: 63 cycles a line, 312 lines a frame.
!cpu 6510
!source "vic.inc"
!source "stub.inc"
!source "stable.inc"              ; chapter 22's routine: symbols and macros
BORDER_COLOUR = 11              ; dark grey
CIA1PRB = $dc01                 ; CIA 1, port B: bit 4 is the light pen's line
CIA1DDRB = $dc03                ; ...and its direction: 1 = output
BITMAP  = $2000
tab_x   = $0c00                 ; $D013 for each delay...
tab_y   = $0c40                 ; ...$D014...
tab_2   = $0c80                 ; ...and $D013 after a second edge
done    = $0cc0                 ; 1: the bars are drawn
ptr     = $06                   ; the bitmap byte being drawn
height  = $08                   ; pixels still to draw
bottom  = $09                   ; the bar's bottom line
ysave   = $0a
frames  = $02                   ; one more each frame
zy      = $03                   ; lightpen.asm's handler keeps Y here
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
        lda #$2b                ; the screen off while it is set up
        sta CTRL1
        lda #$ff                ; port B: every line high...
        sta CIA1PRB
        lda #$10                ; ...and bit 4 an output: the light pen's line
        sta CIA1DDRB
        lda #$01                ; black ink on white paper...
        ldx #0
-       sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        inx
        bne -
        lda #<BITMAP            ; ...and the bitmap empty
        sta ptr
        lda #>BITMAP
        sta ptr+1
        lda #0
        tay
        ldx #$20                ; 32 pages
-       sta (ptr),y
        iny
        bne -
        inc ptr+1
        dex
        bne -
        sta done
        sta frames
        lda #$18                ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #$08                ; hires, 40 columns, XSCROLL 0
        sta CTRL2
        jsr stable_init         ; timer A in step with the lines (screen off)
        lda #$3b                ; the bitmap on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #<pirq              ; the first interrupt
        sta $fffe
        lda #>pirq
        sta $ffff
        lda #100
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens

; ---- the main program: after frame 66, the bars, once
main    lda frames
        cmp #66
        bcc main
        jsr draw
        lda #1                  ; drawn
        sta done
idle    jmp idle

; ---- the interrupt: line 100
!align 255, 0
pirq    +stable za, zx          ; the handler's first instructions: cycle 42
        ldx frames              ; 3 cycles: the frame's count...
        lda entry,x             ; 4: ...picks the entry: delay d = count & 63
        sta jump+1              ; 4
        lda #$ef                ; 2: bit 4 low, for the edge
        jmp * + 3               ; 31 cycles: frame 0's edge in line 101, cycle 32
        !fill 14, $ea           ; 14 NOPs: 28 cycles
jump    jmp slide               ; 3: into the slide
slide   !fill 64, $c9           ; CMP #$C9...: entered 64 - d bytes in,
        !byte $c5, $ea          ; ...d + 3 cycles to here
edge    sta CIA1PRB             ; the edge: in this instruction's last cycle
!if >slide != >edge { !error "the slide crosses a page" }
        sty zy                  ; Y kept, for the main program
        lda LPX                 ; the latch: X...
        ldy LPY                 ; ...and the line
        ldx #$ff                ; bit 4 high again
        stx CIA1PRB
        pha
        lda frames              ; the delay, for the tables
        and #63
        tax
        pla
        sta tab_x,x
        tya
        sta tab_y,x
        lda #$ef                ; a second edge, in the same frame...
again   sta CIA1PRB
        lda LPX                 ; ...and the latch again
        sta tab_2,x
        lda #$ff
        sta CIA1PRB
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$BFFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
        lda #<pirq              ; the same line next frame
        sta $fffe
        lda #>pirq
        sta $ffff
        lda #100
        sta RASTER
        lda #1                  ; acknowledged
        sta IRR
        ldy zy
        ldx zx
        lda za
pout    rti

; the slide's entry for each count: 64 - (count & 63) bytes in
!align 255, 0
entry   !for i, 0, 255 { !byte <(slide + 64 - (i & 63)) }

; ---- the bars: for delay k, $D013 / 2 pixels up from line 140 and
; 8 + 16 ($D014 - 101) up from line 190, at X 32 + 4k
draw    jsr base                ; the two baselines first
        ldx #0                  ; delay k
dbar    lda tab_x,x
        lsr                     ; LPX / 2
        sta height
        lda #140
        sta bottom
        jsr bar
        lda tab_y,x
        sec
        sbc #101                ; LPY - 101...
        asl
        asl
        asl
        asl                     ; ...times 16...
        clc
        adc #8                  ; ...plus 8
        sta height
        lda #190
        sta bottom
        jsr bar
        inx
        cpx #64
        bne dbar
        rts

; bar X: `height` pixels, from line `bottom` up
bar     ldy bottom
-       lda height
        beq +
        dec height
        lda rowlo,y             ; the line's first byte...
        clc
        adc barlo,x             ; ...plus the bar's column
        sta ptr
        lda rowhi,y
        adc barhi,x
        sta ptr+1
        sty ysave
        ldy #0
        lda (ptr),y
        ora barmask,x           ; three pixels on
        sta (ptr),y
        ldy ysave
        dey                     ; a line up
        jmp -
+       rts

base
        ldx #0                  ; the baselines: lines 142 and 192
-       lda #$ff
        sta $3566,x
        sta $3e20,x
        txa
        clc
        adc #8                  ; the next column
        tax
        bne -                   ; 32 columns, then X = 0
        rts

; each bitmap line's first byte, and each bar's column and pixels
rowlo   !byte $00, $01, $02, $03, $04, $05, $06, $07, $40, $41, $42, $43
        !byte $44, $45, $46, $47, $80, $81, $82, $83, $84, $85, $86, $87
        !byte $c0, $c1, $c2, $c3, $c4, $c5, $c6, $c7, $00, $01, $02, $03
        !byte $04, $05, $06, $07, $40, $41, $42, $43, $44, $45, $46, $47
        !byte $80, $81, $82, $83, $84, $85, $86, $87, $c0, $c1, $c2, $c3
        !byte $c4, $c5, $c6, $c7, $00, $01, $02, $03, $04, $05, $06, $07
        !byte $40, $41, $42, $43, $44, $45, $46, $47, $80, $81, $82, $83
        !byte $84, $85, $86, $87, $c0, $c1, $c2, $c3, $c4, $c5, $c6, $c7
        !byte $00, $01, $02, $03, $04, $05, $06, $07, $40, $41, $42, $43
        !byte $44, $45, $46, $47, $80, $81, $82, $83, $84, $85, $86, $87
        !byte $c0, $c1, $c2, $c3, $c4, $c5, $c6, $c7, $00, $01, $02, $03
        !byte $04, $05, $06, $07, $40, $41, $42, $43, $44, $45, $46, $47
        !byte $80, $81, $82, $83, $84, $85, $86, $87, $c0, $c1, $c2, $c3
        !byte $c4, $c5, $c6, $c7, $00, $01, $02, $03, $04, $05, $06, $07
        !byte $40, $41, $42, $43, $44, $45, $46, $47, $80, $81, $82, $83
        !byte $84, $85, $86, $87, $c0, $c1, $c2, $c3, $c4, $c5, $c6, $c7
        !byte $00, $01, $02, $03, $04, $05, $06, $07
rowhi   !byte $20, $20, $20, $20, $20, $20, $20, $20, $21, $21, $21, $21
        !byte $21, $21, $21, $21, $22, $22, $22, $22, $22, $22, $22, $22
        !byte $23, $23, $23, $23, $23, $23, $23, $23, $25, $25, $25, $25
        !byte $25, $25, $25, $25, $26, $26, $26, $26, $26, $26, $26, $26
        !byte $27, $27, $27, $27, $27, $27, $27, $27, $28, $28, $28, $28
        !byte $28, $28, $28, $28, $2a, $2a, $2a, $2a, $2a, $2a, $2a, $2a
        !byte $2b, $2b, $2b, $2b, $2b, $2b, $2b, $2b, $2c, $2c, $2c, $2c
        !byte $2c, $2c, $2c, $2c, $2d, $2d, $2d, $2d, $2d, $2d, $2d, $2d
        !byte $2f, $2f, $2f, $2f, $2f, $2f, $2f, $2f, $30, $30, $30, $30
        !byte $30, $30, $30, $30, $31, $31, $31, $31, $31, $31, $31, $31
        !byte $32, $32, $32, $32, $32, $32, $32, $32, $34, $34, $34, $34
        !byte $34, $34, $34, $34, $35, $35, $35, $35, $35, $35, $35, $35
        !byte $36, $36, $36, $36, $36, $36, $36, $36, $37, $37, $37, $37
        !byte $37, $37, $37, $37, $39, $39, $39, $39, $39, $39, $39, $39
        !byte $3a, $3a, $3a, $3a, $3a, $3a, $3a, $3a, $3b, $3b, $3b, $3b
        !byte $3b, $3b, $3b, $3b, $3c, $3c, $3c, $3c, $3c, $3c, $3c, $3c
        !byte $3e, $3e, $3e, $3e, $3e, $3e, $3e, $3e
barlo   !byte $20, $20, $28, $28, $30, $30, $38, $38, $40, $40, $48, $48
        !byte $50, $50, $58, $58, $60, $60, $68, $68, $70, $70, $78, $78
        !byte $80, $80, $88, $88, $90, $90, $98, $98, $a0, $a0, $a8, $a8
        !byte $b0, $b0, $b8, $b8, $c0, $c0, $c8, $c8, $d0, $d0, $d8, $d8
        !byte $e0, $e0, $e8, $e8, $f0, $f0, $f8, $f8, $00, $00, $08, $08
        !byte $10, $10, $18, $18
barhi   !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00
        !byte $00, $00, $00, $00, $00, $00, $00, $00, $01, $01, $01, $01
        !byte $01, $01, $01, $01
barmask !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110, %11100000, %00001110
        !byte %11100000, %00001110, %11100000, %00001110

nmi     rti                     ; RESTORE: back at once

!align 255, 0                  ; stable_init's loop must not cross a page
+stable_code
