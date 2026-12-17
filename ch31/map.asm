; map.asm -- chapter 31: the map in a window of 38 x 19 cells over the panel:
; chapter 28's engine, standing still
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
SCREEN_B = $3800                ; the second screen; the first is SCREEN
MAP     = $4000                 ; the map: 64 x 32 cells, a byte a cell
frames  = $02                   ; one more each frame
front   = $03                   ; 0: SCREEN is shown, 1: SCREEN_B
xs      = $04                   ; XSCROLL
ys      = $05                   ; YSCROLL
mx      = $06                   ; the map's column and row at the
my      = $07                   ; screen's cell 0, 0
mdx     = $09                   ; the move this frame: -1, 0 or 1
mdy     = $0a
cdx     = $0b                   ; a coarse step: the cells move
cdy     = $0c                   ; by -1, 0 or 1
x0      = $0d                   ; the copy: first column written,
y0      = $0e                   ; first column read,
x1      = $0f                   ; column after the last
band    = $10                   ; eight.asm: $70 + YSCROLL
nmx     = $11                   ; the map's column and row after
nmy     = $12                   ; the coarse step
tmp     = $13
ptr     = $fb                   ; pointers
dst     = $fd
tick    = $20                   ; 1: the frame's interrupt swapped the lists
ready   = $21                   ; 1: the list behind is built
pdx     = $5b                   ; the move the next frame makes
pdy     = $5c
go      = $5d                   ; 1: the frame moved; copy for the next move

start   sei                     ; no interrupts from the processor's side...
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
        lda #0
        sta SPENA               ; no sprites yet
        sta frames              ; no frames yet
        sta front               ; SCREEN in front
        sta tick
        sta ready
        lda #7                  ; the camera at X 0, Y 11
        sta xs
        lda #4
        sta ys
        lda #0
        sta mx
        lda #1
        sta my
        lda #BORDER_COLOUR      ; a light grey border...
        sta BORDER
        lda #0                  ; ...round black
        sta BACKGROUND
        lda #9                  ; the two colours every cell shares
        sta BG1
        lda #12
        sta BG2
        ldx #0                  ; the Color RAM: the map's rows all one colour
        lda #15                 ; + 8: multicolour
-       sta COLRAM,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$2e8,x
        inx
        bne -
        ldx #39                 ; rows 19-24: the panel, hires, on both screens
-       lda #$4c
        sta SCREEN+760,x
        sta SCREEN_B+760,x
        lda #2
        sta COLRAM+760,x
        lda #$20
        sta SCREEN+800,x
        sta SCREEN_B+800,x
        lda #1
        sta COLRAM+800,x
        lda #$20
        sta SCREEN+840,x
        sta SCREEN_B+840,x
        lda #1
        sta COLRAM+840,x
        lda #$20
        sta SCREEN+880,x
        sta SCREEN_B+880,x
        lda #5
        sta COLRAM+880,x
        lda #$20
        sta SCREEN+920,x
        sta SCREEN_B+920,x
        lda #1
        sta COLRAM+920,x
        lda #$4c
        sta SCREEN+960,x
        sta SCREEN_B+960,x
        lda #2
        sta COLRAM+960,x
        dex
        bpl -
        ldx #panel_end-panel_text-1 ; the panel's words and first numbers
-       lda panel_text,x
        ldy panel_where,x
        sta SCREEN+800,y
        sta SCREEN_B+800,y
        dex
        bpl -
        lda mx                  ; the map's rows 0-18 into SCREEN
        sta nmx
        lda my
        sta nmy
        lda #0
        sta x1                  ; the row: x1, which the copies use later
-       ldx x1
        lda #<SCREEN
        sta dst
        lda #>SCREEN
        sta dst+1
        jsr putrow
        inc x1
        lda x1
        cmp #19
        bne -
        jsr regs                ; the registers for the first frame
        lda #$1c                ; SCREEN, and our set at $3000
        sta MEMPTR
        lda #<irq               ; the frame's interrupt
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; the raster interrupt on
        sta IMR
        sta IRR
        lda #1                  ; the first interrupt starts the main program
        sta ready
        cli
hold    jmp hold                ; the main program: nothing
nmi     rti

; ---- line 251, below the window: once a frame. If the main program's
; pass is done: the lists swap, the camera makes the move planned a pass ago,
; and the screen behind is copied for the move just planned
irq     pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        inc frames              ; one frame more
dump0   nop                     ; the monitor takes the RAM...
dump1   nop                     ; ...saves $0000-$3FFF...
dump2   nop                     ; ...takes the I/O...
dump3   nop                     ; ...and saves $D000-$DBFF
dump4   nop                     ; ...takes the RAM again...
dump5   nop                     ; ...and saves the map, $4000-$47FF
        jsr regs                ; the registers for the next frame: the same
        lda #0
        sta go
group   jmp idle
idle    lda #<cut               ; the panel's interrupt next
        sta $fffe
        lda #>cut
        sta $ffff
        lda #197
        sta RASTER
copy    nop                     ; nothing to copy: the map stands still
out     pla
        tay
        pla
        tax
        pla
        rti

; ---- line 197: the panel. Each store waits for its line in RASTER, so that
; it lands early in the line whatever the bad lines did before
cut     pha
        txa
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        ldx band                ; the invalid mode, YSCROLL unchanged
        lda #199
-       cmp RASTER
        bne -
black   stx CTRL1               ; line 199: black from its left edge
        lda #$76                ; YSCROLL 6: no bad line before line 206
ys6     sta CTRL1               ; after line 199's bad line, if YSCROLL was 7
        lda #$d7                ; the panel's XSCROLL, unseen
        sta CTRL2
        ldx #$77                ; YSCROLL 7, still black
        lda #200
-       cmp RASTER
        bne -
ys7     stx CTRL1               ; line 200: the next bad line is 207
        ldx #$17                ; a valid mode again
        lda #207
-       cmp RASTER
        bne -
show    stx CTRL1               ; line 207, before its bad line takes the bus
        lda #<irq               ; the frame's interrupt again
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        pla
        tax
        pla
        rti

; ---- this frame's move, mdx and mdy: XSCROLL and YSCROLL, and when one
; passes 0 or 7 the coarse step, cdx and cdy, and the map's corner
shift   lda #0
        sta cdx
        sta cdy
        lda mdx
        beq vert                ; no move across
        bmi left
        dec xs                  ; right: the map one pixel left
        bpl vert
        lda #7
        sta xs
        inc mx
        inc cdx                 ; cells left
        jmp vert
left    inc xs                  ; left: the map one pixel right
        lda xs
        cmp #8
        bne vert
        lda #0
        sta xs
        dec mx
        dec cdx                 ; cells right
vert    lda mdy
        beq shifted               ; no move up or down
        bmi up
        dec ys                  ; down: the map one pixel up
        bpl shifted
        lda #7
        sta ys
        inc my
        inc cdy                 ; cells up
        rts
up      inc ys                  ; up: the map one pixel down
        lda ys
        cmp #8
        bne shifted
        lda #0
        sta ys
        dec my
        dec cdy                 ; cells down
shifted rts

regs    lda xs
        ora #$d0                ; multicolour, 38 columns
        sta CTRL2
        lda ys
        ora #$10                ; screen on, 24 rows
        sta CTRL1
        ora #$70                ; and for the cut, the invalid mode
        sta band
        rts

flip    lda front
        eor #1
        sta front
        tax
        lda memptrs,x
        sta MEMPTR
        rts
memptrs !byte $1c, $ec          ; SCREEN or SCREEN_B, our set at $3000

; ---- the next frame's move: if it makes a coarse step, the screen behind
; gets the screen in front moved by cdx and cdy, the new column and the new
; row, now; the next frame's interrupt shows it
ahead   lda #0                  ; the next move: pdx and pdy
        sta cdx
        sta cdy
        lda pdx
        beq +                   ; no move across: no step
        bmi ++
        lda xs                  ; right: a step if XSCROLL is 0
        bne +
        lda #1
        sta cdx
        jmp +
++      lda xs                  ; left: a step if XSCROLL is 7
        cmp #7
        bne +
        lda #$ff
        sta cdx
+       lda pdy
        beq +                   ; no move up or down: no step
        bmi ++
        lda ys                  ; down: a step if YSCROLL is 0
        bne +
        lda #1
        sta cdy
        jmp +
++      lda ys                  ; up: a step if YSCROLL is 7
        cmp #7
        bne +
        lda #$ff
        sta cdy
+       lda cdx
        ora cdy
        bne +
        rts                     ; no coarse step next frame
+       lda mx                  ; the map's corner after the step
        clc
        adc cdx
        sta nmx
        lda my
        clc
        adc cdy
        sta nmy
        ldx #0                  ; the columns: cdx 0, 0-39 from 0-39
        ldy #0
        lda #40
        sta x1
        lda cdx
        beq ++
        bmi +
        iny                     ; cdx 1: 0-38 from 1-39
        dec x1
        jmp ++
+       inx                     ; cdx -1: 1-39 from 0-38
++      stx x0
        sty y0
        lda cdy                 ; the rows: a routine for each cdy and screen
        clc
        adc #1
        asl
        ora front
        asl
        tax
        lda copytab,x
        sta jump+1
        lda copytab+1,x
        sta jump+2
jump    jsr $ffff               ; the copy, between the two screens
copied  lda front               ; the screen behind, for the new column and row
        eor #1
        tax
        lda cdx
        beq therow              ; no new column
        lda #39                 ; cdx 1: column 39
        ldy cdx
        bpl +
        lda #0                  ; cdx -1: column 0
+       jsr putcol
therow  lda cdy
        beq done                ; no new row
        ldy #0                  ; cdy -1: row 0
        lda cdy
        bmi +
        ldy #18                 ; cdy 1: row 18
+       lda front
        eor #1
        tax
        tya
        jsr putrowx             ; the corner too, the same byte again
done    rts
copytab !word ab_m, ba_m, ab_0, ba_0, ab_p, ba_p ; cdy -1, 0, 1; each screen
; ---- the map's row nmy + a, from its column nmx, into row a of SCREEN
; (x = 0) or SCREEN_B (x = 1); putrow takes the row in x and SCREEN at dst
putrowx pha
        lda screens,x
        sta dst+1
        lda #0
        sta dst
        pla
        tax
putrow  txa
        clc
        adc nmy                 ; the map's row...
        lsr                     ; ...times 64: its address
        ror tmp
        lsr
        ror tmp
        ora #>MAP
        sta ptr+1
        lda tmp
        and #$c0
        clc
        adc nmx
        sta ptr
        lda dst                 ; the screen's row x
        clc
        adc row40lo,x
        sta dst
        lda dst+1
        adc row40hi,x
        sta dst+1
        ldy #39                 ; 40 cells
-       lda (ptr),y
        sta (dst),y
        dey
        bpl -
        rts

; ---- the map's column nmx + a, from its row nmy, into column a of the
; screen x: 19 cells, 64 bytes apart in the map, 40 on the screen
putcol  sta tmp
        lda screens,x
        sta dst+1
        lda tmp
        sta dst
        lda nmy
        lsr
        ror ptr
        lsr
        ror ptr
        ora #>MAP
        sta ptr+1
        lda ptr
        and #$c0
        clc
        adc nmx
        clc
        adc tmp
        sta ptr
        ldx #19
-       ldy #0
        lda (ptr),y
        sta (dst),y
        lda ptr
        clc
        adc #64
        sta ptr
        bcc +
        inc ptr+1
+       lda dst
        clc
        adc #40
        sta dst
        bcc +
        inc dst+1
+       dex
        bne -
        rts
screens !byte >SCREEN, >SCREEN_B
row40lo !byte <0, <40, <80, <120, <160, <200, <240, <280, <320
        !byte <360, <400, <440, <480, <520, <560, <600, <640
        !byte <680, <720, <760, <800, <840, <880, <920, <960
row40hi !byte >0, >40, >80, >120, >160, >200, >240, >280, >320
        !byte >360, >400, >440, >480, >520, >560, >600, >640
        !byte >680, >720, >760, >800, >840, >880, >920, >960

; ---- the copies: the screen in front into the screen behind, moved by
; cdx and cdy. A routine for each cdy: x the column written, y the column
; read, y = x + cdx; the rows written out, the columns a loop

; cdy -1: rows 0-17 into 1-18, SCREEN to SCREEN_B
ab_m    ldx x0
        ldy y0
-       lda SCREEN,y            ; row 0 into row 1
        sta SCREEN_B+40,x
        lda SCREEN+40,y
        sta SCREEN_B+80,x
        lda SCREEN+80,y
        sta SCREEN_B+120,x
        lda SCREEN+120,y
        sta SCREEN_B+160,x
        lda SCREEN+160,y
        sta SCREEN_B+200,x
        lda SCREEN+200,y
        sta SCREEN_B+240,x
        lda SCREEN+240,y
        sta SCREEN_B+280,x
        lda SCREEN+280,y
        sta SCREEN_B+320,x
        lda SCREEN+320,y
        sta SCREEN_B+360,x
        lda SCREEN+360,y
        sta SCREEN_B+400,x
        lda SCREEN+400,y
        sta SCREEN_B+440,x
        lda SCREEN+440,y
        sta SCREEN_B+480,x
        lda SCREEN+480,y
        sta SCREEN_B+520,x
        lda SCREEN+520,y
        sta SCREEN_B+560,x
        lda SCREEN+560,y
        sta SCREEN_B+600,x
        lda SCREEN+600,y
        sta SCREEN_B+640,x
        lda SCREEN+640,y
        sta SCREEN_B+680,x
        lda SCREEN+680,y
        sta SCREEN_B+720,x
        inx
        iny
        cpx x1
        bne -
ab_mx   rts

; cdy -1: rows 0-17 into 1-18, SCREEN_B to SCREEN
ba_m    ldx x0
        ldy y0
-       lda SCREEN_B,y          ; row 0 into row 1
        sta SCREEN+40,x
        lda SCREEN_B+40,y
        sta SCREEN+80,x
        lda SCREEN_B+80,y
        sta SCREEN+120,x
        lda SCREEN_B+120,y
        sta SCREEN+160,x
        lda SCREEN_B+160,y
        sta SCREEN+200,x
        lda SCREEN_B+200,y
        sta SCREEN+240,x
        lda SCREEN_B+240,y
        sta SCREEN+280,x
        lda SCREEN_B+280,y
        sta SCREEN+320,x
        lda SCREEN_B+320,y
        sta SCREEN+360,x
        lda SCREEN_B+360,y
        sta SCREEN+400,x
        lda SCREEN_B+400,y
        sta SCREEN+440,x
        lda SCREEN_B+440,y
        sta SCREEN+480,x
        lda SCREEN_B+480,y
        sta SCREEN+520,x
        lda SCREEN_B+520,y
        sta SCREEN+560,x
        lda SCREEN_B+560,y
        sta SCREEN+600,x
        lda SCREEN_B+600,y
        sta SCREEN+640,x
        lda SCREEN_B+640,y
        sta SCREEN+680,x
        lda SCREEN_B+680,y
        sta SCREEN+720,x
        inx
        iny
        cpx x1
        bne -
ba_mx   rts

; cdy 0: rows 0-18 into 0-18, SCREEN to SCREEN_B
ab_0    ldx x0
        ldy y0
-       lda SCREEN,y            ; row 0 into row 0
        sta SCREEN_B,x
        lda SCREEN+40,y
        sta SCREEN_B+40,x
        lda SCREEN+80,y
        sta SCREEN_B+80,x
        lda SCREEN+120,y
        sta SCREEN_B+120,x
        lda SCREEN+160,y
        sta SCREEN_B+160,x
        lda SCREEN+200,y
        sta SCREEN_B+200,x
        lda SCREEN+240,y
        sta SCREEN_B+240,x
        lda SCREEN+280,y
        sta SCREEN_B+280,x
        lda SCREEN+320,y
        sta SCREEN_B+320,x
        lda SCREEN+360,y
        sta SCREEN_B+360,x
        lda SCREEN+400,y
        sta SCREEN_B+400,x
        lda SCREEN+440,y
        sta SCREEN_B+440,x
        lda SCREEN+480,y
        sta SCREEN_B+480,x
        lda SCREEN+520,y
        sta SCREEN_B+520,x
        lda SCREEN+560,y
        sta SCREEN_B+560,x
        lda SCREEN+600,y
        sta SCREEN_B+600,x
        lda SCREEN+640,y
        sta SCREEN_B+640,x
        lda SCREEN+680,y
        sta SCREEN_B+680,x
        lda SCREEN+720,y
        sta SCREEN_B+720,x
        inx
        iny
        cpx x1
        bne -
ab_0x   rts

; cdy 0: rows 0-18 into 0-18, SCREEN_B to SCREEN
ba_0    ldx x0
        ldy y0
-       lda SCREEN_B,y          ; row 0 into row 0
        sta SCREEN,x
        lda SCREEN_B+40,y
        sta SCREEN+40,x
        lda SCREEN_B+80,y
        sta SCREEN+80,x
        lda SCREEN_B+120,y
        sta SCREEN+120,x
        lda SCREEN_B+160,y
        sta SCREEN+160,x
        lda SCREEN_B+200,y
        sta SCREEN+200,x
        lda SCREEN_B+240,y
        sta SCREEN+240,x
        lda SCREEN_B+280,y
        sta SCREEN+280,x
        lda SCREEN_B+320,y
        sta SCREEN+320,x
        lda SCREEN_B+360,y
        sta SCREEN+360,x
        lda SCREEN_B+400,y
        sta SCREEN+400,x
        lda SCREEN_B+440,y
        sta SCREEN+440,x
        lda SCREEN_B+480,y
        sta SCREEN+480,x
        lda SCREEN_B+520,y
        sta SCREEN+520,x
        lda SCREEN_B+560,y
        sta SCREEN+560,x
        lda SCREEN_B+600,y
        sta SCREEN+600,x
        lda SCREEN_B+640,y
        sta SCREEN+640,x
        lda SCREEN_B+680,y
        sta SCREEN+680,x
        lda SCREEN_B+720,y
        sta SCREEN+720,x
        inx
        iny
        cpx x1
        bne -
ba_0x   rts

; cdy 1: rows 1-18 into 0-17, SCREEN to SCREEN_B
ab_p    ldx x0
        ldy y0
-       lda SCREEN+40,y         ; row 1 into row 0
        sta SCREEN_B,x
        lda SCREEN+80,y
        sta SCREEN_B+40,x
        lda SCREEN+120,y
        sta SCREEN_B+80,x
        lda SCREEN+160,y
        sta SCREEN_B+120,x
        lda SCREEN+200,y
        sta SCREEN_B+160,x
        lda SCREEN+240,y
        sta SCREEN_B+200,x
        lda SCREEN+280,y
        sta SCREEN_B+240,x
        lda SCREEN+320,y
        sta SCREEN_B+280,x
        lda SCREEN+360,y
        sta SCREEN_B+320,x
        lda SCREEN+400,y
        sta SCREEN_B+360,x
        lda SCREEN+440,y
        sta SCREEN_B+400,x
        lda SCREEN+480,y
        sta SCREEN_B+440,x
        lda SCREEN+520,y
        sta SCREEN_B+480,x
        lda SCREEN+560,y
        sta SCREEN_B+520,x
        lda SCREEN+600,y
        sta SCREEN_B+560,x
        lda SCREEN+640,y
        sta SCREEN_B+600,x
        lda SCREEN+680,y
        sta SCREEN_B+640,x
        lda SCREEN+720,y
        sta SCREEN_B+680,x
        inx
        iny
        cpx x1
        bne -
ab_px   rts

; cdy 1: rows 1-18 into 0-17, SCREEN_B to SCREEN
ba_p    ldx x0
        ldy y0
-       lda SCREEN_B+40,y       ; row 1 into row 0
        sta SCREEN,x
        lda SCREEN_B+80,y
        sta SCREEN+40,x
        lda SCREEN_B+120,y
        sta SCREEN+80,x
        lda SCREEN_B+160,y
        sta SCREEN+120,x
        lda SCREEN_B+200,y
        sta SCREEN+160,x
        lda SCREEN_B+240,y
        sta SCREEN+200,x
        lda SCREEN_B+280,y
        sta SCREEN+240,x
        lda SCREEN_B+320,y
        sta SCREEN+280,x
        lda SCREEN_B+360,y
        sta SCREEN+320,x
        lda SCREEN_B+400,y
        sta SCREEN+360,x
        lda SCREEN_B+440,y
        sta SCREEN+400,x
        lda SCREEN_B+480,y
        sta SCREEN+440,x
        lda SCREEN_B+520,y
        sta SCREEN+480,x
        lda SCREEN_B+560,y
        sta SCREEN+520,x
        lda SCREEN_B+600,y
        sta SCREEN+560,x
        lda SCREEN_B+640,y
        sta SCREEN+600,x
        lda SCREEN_B+680,y
        sta SCREEN+640,x
        lda SCREEN_B+720,y
        sta SCREEN+680,x
        inx
        iny
        cpx x1
        bne -
ba_px   rts

; ---- the panel's words, digits and bar: codes, and their places from row 20
panel_text !byte 19, 3, 15, 18, 5, 7, 5, 13, 19, 5, 14, 5, 18, 7, 25, 48
        !byte 48, 48, 48, 48, 48, 48, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96
        !byte 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96
panel_end
panel_where !byte 2, 3, 4, 5, 6, 24, 25, 26, 27, 82, 83, 84, 85, 86, 87, 8
        !byte 9, 10, 11, 12, 29, 30, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98
        !byte 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112

!if * > $2fff { !error "the code reaches the character set" }
; ---- the character set at $3000: chapter 30's letters at $01-$1A, a space at
; $20, the digits at $30-$39, the tiles at $40-$52, the bar at $58-$60
        * = $3000
        !fill 8, 0
        !binary "letters.bin"   ; A-Z
        !fill $3180 - *, 0
        !binary "digits.bin"    ; 0-9
        !fill $3200 - *, 0
        !binary "mctiles.bin"   ; 19 glyphs
        !fill $32c0 - *, 0
        !binary "bar.bin"       ; the bar: 0-8 columns
        !fill $3800 - *, 0
        !fill $400, $20         ; SCREEN_B: spaces, until the first copy

; ---- the shapes: blocks 240-249
        * = $3c00
        !binary "shapes.bin"    ; four enemies, six of the player
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte: idle lines show black

; ---- the map: 64 x 32 cells, row after row, made by world31.py from its
; 32 x 16 tiles
        * = $4000
        !binary "mine31.bin"    ; 2,048 bytes
