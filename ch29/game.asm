; game.asm -- chapter 29: chapter 28's eight.asm, the map in eight directions
; over a panel, with 16 objects on eight sprites; the copy of the screen runs
; with the interrupts on
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
SCREEN_B = $3800                ; the second screen; the first is SCREEN
MAP     = $4000                 ; the map: 64 x 64 cells, a byte a cell
frames  = $02                   ; one more each frame
front   = $03                   ; 0: SCREEN is shown, 1: SCREEN_B
xs      = $04                   ; XSCROLL
ys      = $05                   ; YSCROLL
mx      = $06                   ; the map's column and row at the
my      = $07                   ; screen's cell 0, 0
step    = $08                   ; the frame's place on the octagon, 0-127
mdx     = $09                   ; this frame's move: -1, 0 or 1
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
num     = $14                   ; a number to print
numhi   = $15
ptr     = $fb                   ; pointers
dst     = $fd
tick    = $20                   ; 1: the frame's interrupt swapped the lists
ready   = $21                   ; 1: the list behind is built
cur     = $22                   ; the list the interrupts read: 0 or 1
next    = $23                   ; the next object's record in it
last    = $24                   ; the end of its records
k       = $25                   ; a place in the sorted order
yy      = $26                   ; an object's Y
jn      = $27                   ; an object chosen
ob      = $29                   ; an object
msb     = $2a                   ; $D010, built
nacc    = $2b                   ; objects chosen
key     = $2c                   ; insertion: the object moved
keyy    = $2d                   ; its Y
ii      = $2e                   ; its place
ends    = $32                   ; each list's end: 8 x its objects
masks   = $34                   ; each list's $D015
rec     = $50                   ; the list the interrupts read
wrec    = $52                   ; the list being built
GAP     = 28                    ; a sprite's next object: this far below, or none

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
        sta SPENA               ; no sprites
        sta frames              ; no frames yet
        sta front               ; SCREEN in front
        sta step
        lda #7                  ; XSCROLL 7, YSCROLL 7
        sta xs
        sta ys
        lda #10                 ; the map's cell at the screen's top left
        sta mx
        lda #16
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
-       lda #32
        sta SCREEN+760,x
        sta SCREEN_B+760,x
        sta SCREEN+800,x
        sta SCREEN_B+800,x
        sta SCREEN+840,x
        sta SCREEN_B+840,x
        sta SCREEN+880,x
        sta SCREEN_B+880,x
        sta SCREEN+920,x
        sta SCREEN_B+920,x
        sta SCREEN+960,x
        sta SCREEN_B+960,x
        dex
        bpl -
        ldx #39
-       lda #2
        sta COLRAM+760,x
        lda #1
        sta COLRAM+800,x
        lda #1
        sta COLRAM+840,x
        lda #1
        sta COLRAM+880,x
        lda #1
        sta COLRAM+920,x
        lda #2
        sta COLRAM+960,x
        lda #$4c
        sta SCREEN+760,x
        sta SCREEN_B+760,x
        lda #$4c
        sta SCREEN+960,x
        sta SCREEN_B+960,x
        dex
        bpl -
        lda #$18                ; the letter X
        sta SCREEN+800+6
        sta SCREEN_B+800+6
        lda #$19                ; the letter Y
        sta SCREEN+880+6
        sta SCREEN_B+880+6
        lda mx                  ; the map's rows 0-18 into SCREEN
        sta nmx
        lda my
        sta nmy
        lda #0
        sta num
-       ldx num
        lda #<SCREEN
        sta dst
        lda #>SCREEN
        sta dst+1
        jsr putrow
        inc num
        lda num
        cmp #19
        bne -
        jsr panel               ; the camera's X and Y in the panel
        jsr regs                ; the registers for the first frame
        lda #$1c                ; SCREEN, and our set at $3000
        sta MEMPTR
        lda #0
        sta frames
        sta cur
        sta ready
        sta ends
        sta ends+1
        sta MSIGX
        sta SPENA
        sta rec
        lda #>list0
        sta rec+1
        lda #0
        sta masks
        sta masks+1
        lda #1                  ; the main program starts at once
        sta tick
        lda #<irq               ; the frame's interrupt
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        lda #1                  ; bit 0: the raster interrupt...
        sta IMR                 ; ...on
        sta IRR                 ; nothing waiting
        cli                     ; the processor listens
        jmp main
nmi     rti

; ---- the main program: a frame's work each time the lists swap
main    lda tick
        beq main
        lda #0
        sta tick
        jsr move                ; the objects' new places
        jsr isort               ; insertion: the order kept from the frame before
        jsr chooseup            ; the objects that get a sprite
        jsr build               ; their records, in the list behind
        lda #1
        sta ready
        jmp main

; ---- line 251, below the window: once a frame. The copy runs with the
; interrupts on, so that the objects' interrupts can come in it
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
        inc step                ; the octagon: this frame's move
        lda step
        and #127
        sta step
        lsr                     ; 16 frames a direction
        lsr
        lsr
        lsr
        tax
        lda dxs,x
        sta mdx
        lda dys,x
        sta mdy
        jsr shift               ; XSCROLL, YSCROLL and the map's corner
        lda cdx
        ora cdy
        beq +                   ; no coarse step
swap    jsr flip                ; a coarse step: the screen behind is ready
+       jsr regs                ; the registers for the next frame
        jsr panel               ; the camera's X and Y in the panel
        lda ready               ; a new list?
        beq +
        lda #0
        sta ready
        lda cur                 ; yes: the interrupts read it from now
        eor #1
        sta cur
        lda #1                  ; and the main program builds the next
        sta tick
+       ldx cur
        lda listhi,x
        sta rec+1
        lda ends,x
        sta last
        lda masks,x             ; the sprites in use
        sta SPENA
        ldy #0                  ; the first 8 objects, one in each sprite
first   cpy last
        beq idle                ; no more objects
        cpy #64
        beq firstx
        iny                     ; past the line
        lda (rec),y             ; 2 x the sprite
        tax
        iny
        lda (rec),y             ; Y first: its line may be near
        sta SP0Y,x
        iny
        lda (rec),y             ; X
        sta SP0X,x
        iny
        lda (rec),y             ; the ninth bits, all eight
        sta MSIGX
        iny
        lda (rec),y             ; the sprite
        tax
        iny
        lda (rec),y             ; colour
        sta SP0COL,x
        iny
        lda (rec),y             ; shape
        sta SCREEN+$3f8,x       ; the pointer, in both screens
        sta SCREEN_B+$3f8,x
        iny
        jmp first
firstx  sty next
        lda (rec),y             ; the next object's line
        sta RASTER
        lda #<mux
        sta $fffe
        lda #>mux
        sta $ffff
        jmp copy
idle    lda #<cut               ; no objects' interrupts: the panel's next
        sta $fffe
        lda #>cut
        sta $ffff
        lda #197
        sta RASTER
copy    cli                     ; the objects' interrupts may come now
        jsr ahead               ; the next frame's move: a step? the copy now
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

; ---- an object's sprite is free: its registers; and any object after it
; whose line has come, in the same interrupt
mux     pha
        txa
        pha
        tya
        pha
        lda #1                  ; the interrupt answered
        sta IRR
        ldy next
one     nop                     ; an object
        iny                     ; past the line
        lda (rec),y             ; 2 x the sprite
        tax
        iny
        lda (rec),y             ; Y first: its line may be near
        sta SP0Y,x
        iny
        lda (rec),y             ; X
        sta SP0X,x
        iny
        lda (rec),y             ; the ninth bits, all eight
        sta MSIGX
        iny
        lda (rec),y             ; the sprite
        tax
        iny
        lda (rec),y             ; colour
        sta SP0COL,x
        iny
        lda (rec),y             ; shape
        sta SCREEN+$3f8,x       ; the pointer, in both screens
        sta SCREEN_B+$3f8,x
        iny
        cpy last
        beq mdone               ; the frame's last object
        lda (rec),y             ; the next object's line...
        sec
        sbc #2
        cmp RASTER
        bcc one                 ; ...is here, or next: now
        adc #1                  ; carry set: + 2
        sta RASTER              ; else its own interrupt
        sty next
        jmp mout
mdone   lda #<cut               ; the frame's last object: then
        sta $fffe
        lda #>cut
        sta $ffff
        lda #197
        sta RASTER
mout    pla
        tay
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

; ---- the next frame's XSCROLL and YSCROLL
regs    lda xs
        ora #$d0                ; multicolour, 38 columns
        sta CTRL2
        lda ys
        ora #$10                ; screen on, 24 rows
        sta CTRL1
        ora #$70                ; and for the cut, the invalid mode
        sta band
        rts

; ---- the other screen in front: one store to $D018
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
ahead   lda step
        clc
        adc #1
        and #127
        lsr
        lsr
        lsr
        lsr
        tax
        lda #0
        sta cdx
        sta cdy
        lda dxs,x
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
+       lda dys,x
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

; ---- the camera's X (8 mx + 7 - XSCROLL) and Y (8 my + 7 - YSCROLL),
; in decimal, in the panel of both screens
panel   lda #0
        sta numhi
        lda mx                  ; the camera's X
        asl
        rol numhi
        asl
        rol numhi
        asl
        rol numhi
        ora #7
        sec
        sbc xs
        sta num
        jsr decimal
        ldx #2                  ; three digits
-       lda digits,x
        sta SCREEN+808,x
        sta SCREEN_B+808,x
        dex
        bpl -
        lda #0
        sta numhi
        lda my                  ; the camera's Y
        asl
        rol numhi
        asl
        rol numhi
        asl
        rol numhi
        ora #7
        sec
        sbc ys
        sta num
        jsr decimal
        ldx #2                  ; three digits
-       lda digits,x
        sta SCREEN+888,x
        sta SCREEN_B+888,x
        dex
        bpl -
        rts

; ---- num, numhi (0-999) in three digits
decimal ldx #0                  ; the hundreds, then the tens
--      ldy #0
-       lda num
        sec
        sbc tens,x
        sta tmp
        lda numhi
        sbc #0
        bcc +                   ; below: this digit done
        sta numhi
        lda tmp
        sta num
        iny
        jmp -
+       tya
        ora #$30                ; a digit's screen code
        sta digits,x
        inx
        cpx #2
        bne --
        lda num                 ; the units
        ora #$30
        sta digits+2
        rts
tens    !byte 100, 10
digits  !fill 3, 0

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
dxs     !byte 1, 1, 0, 255, 255, 255, 0, 1 ; the moves: right, down and right...
dys     !byte 0, 1, 1, 1, 0, 255, 255, 255

; ---- each object a step along its two waves
move    ldx #15
-       lda py,x
        clc
        adc sy,x
        sta py,x
        tay
        lda ysin,y
        sta objy,x
        lda px,x
        clc
        adc sx,x
        sta px,x
        tay
        lda xlo,y
        sta objxl,x
        lda xhi,y
        sta objxh,x
        dex
        bpl -
moved   rts

; ---- insertion sort of order by Y: each object moved up past the ones
; below it, from the order of the frame before, which is nearly right
isort   ldx #1
inext   ldy order,x             ; the object to place
        sty key
        lda objy,y
        sta keyy
        stx ii
ishift  ldy order-1,x           ; the one above it
        lda objy,y
        cmp keyy
        bcc iplace              ; smaller Y: stop
        beq iplace              ; the same: stop
        tya
        sta order,x             ; else it goes down one place
        dex
        bne ishift
iplace  lda key
        sta order,x
        ldx ii
        inx
        cpx #16
        bne inext
isorted rts

; ---- the objects that get a sprite, from the top: an object takes the
; sprite of the one 8 places before it, if that one is 28 lines or more
; above it; acc holds them, top first
chooseup ldx #0                 ; chosen so far
        ldy #0                  ; the place in order
cu      sty k
        lda order,y
        sta acc,x
        cpx #8
        bcc cuyes               ; the first 8: a sprite each
        tay
        lda objy,y
        sta yy
        ldy acc-8,x             ; the one whose sprite it would take
        lda objy,y
        clc
        adc #28
        bcs cuno
        cmp yy
        beq cuyes
        bcs cuno                ; too close: no sprite this frame
cuyes   inx
cuno    ldy k
        iny
        cpy #16
        bne cu
        stx nacc
chosen  rts

; ---- the records of the chosen objects, top first, in the list behind:
; line, 2 x sprite, Y, X, $D010, sprite, colour, shape
build   lda cur                 ; the list behind
        eor #1
        tax
        lda listhi,x
        sta wrec+1
        lda #0
        sta wrec
        sta msb
        sta jn
        tay
bnext   ldx jn
        cpx nacc
        beq bdone
        lda acc,x
        sta ob
        lda #0                  ; the first ones need no line
        cpx #8
        bcc +
        lda acc-8,x             ; the object before it in its sprite...
        tax
        lda objy,x
        clc
        adc #23                 ; ...last drawn at Y + 21; a line spare
+       sta (wrec),y
        iny
        ldx jn
        lda slot2s,x
        sta (wrec),y
        iny
        ldx ob
        lda objy,x
        sta (wrec),y
        iny
        lda objxl,x
        sta (wrec),y
        iny
        ldx jn                  ; $D010: this sprite's bit...
        lda msb
        and andms,x
        sta msb
        ldx ob
        lda objxh,x
        beq +
        ldx jn                  ; ...set if X is 256 or more
        lda orms,x
        ora msb
        sta msb
+       lda msb
        sta (wrec),y
        iny
        ldx jn
        lda slots,x
        sta (wrec),y
        iny
        ldx ob
        lda objcol,x
        sta (wrec),y
        iny
        lda objptr,x
        sta (wrec),y
        iny
        inc jn
        jmp bnext
bdone   lda cur
        eor #1
        tax
        sty ends,x              ; 8 x the objects
        ldy jn
        cpy #8
        bcc +
        ldy #8
+       lda spenas,y
        sta masks,x
built   rts

; ---- the objects: their phases and speeds, made by gen29.py
py      !byte 5, 17, 32, 54, 71, 86, 97, 113, 133, 144, 165, 177 ; Y: a phase...
        !byte 199, 213, 229, 244
sy      !byte 1, 2, 1, 1, 1, 2, 1, 1, 3, 1, 3, 2, 1, 2 ; ...and how fast it turns
        !byte 1, 1
px      !byte 135, 183, 160, 14, 141, 104, 172, 37, 94, 165, 4, 71 ; X: the same
        !byte 252, 109, 167, 118
sx      !byte 1, 2, 2, 2, 1, 1, 2, 1, 1, 2, 2, 2, 1, 1, 2, 1
objptr  !byte 240, 241, 242, 243, 240, 241, 242, 243, 240, 241, 242, 243 ; shapes
        !byte 240, 241, 242, 243
objcol  !byte 1, 7, 3, 13, 10, 14, 15, 5, 8, 12, 4, 1, 7, 3, 13, 10 ; colours
objy    !fill 16, 0             ; Y, X and the ninth bit of X, each frame
objxl   !fill 16, 0
objxh   !fill 16, 0
order   !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 ; the order by Y, kept
        !byte 14, 15
rorder  !fill 16, 0             ; the radix sort's order
rtmp    !fill 16, 0             ; its first pass
cnt     !fill 16, 0             ; its counts, then each digit's next place
acc     !fill 16, 0             ; the objects chosen
slots   !byte 0, 1, 2, 3, 4, 5, 6, 7, 0, 1 ; the sprite of the j-th chosen object
        !byte 2, 3, 4, 5, 6, 7
slot2s  !byte 0, 2, 4, 6, 8, 10, 12, 14, 0, 2, 4, 6, 8, 10, 12, 14
andms   !byte 254, 253, 251, 247, 239, 223, 191, 127, 254, 253 ; its bit in $D010
        !byte 251, 247, 239, 223, 191, 127
orms    !byte 1, 2, 4, 8, 16, 32, 64, 128, 1, 2, 4, 8, 16, 32, 64, 128
spenas  !byte 0, 1, 3, 7, 15, 31, 63, 127, 255 ; $D015 for 0-8 objects chosen
listhi  !byte >list0, >list1    ; the two lists' pages

; ---- tables: Y and X of each phase
        !align 255, 0
ysin    !byte 112, 114, 115, 117, 118, 120, 121, 123, 124, 126, 127, 129, 130, 131
        !byte 133, 134, 136, 137, 139, 140, 141, 143, 144, 145, 146, 148, 149, 150
        !byte 151, 152, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 164
        !byte 165, 166, 167, 167, 168, 169, 169, 170, 170, 171, 171, 172, 172, 172
        !byte 173, 173, 173, 174, 174, 174, 174, 174, 174, 174, 174, 174, 174, 174
        !byte 173, 173, 173, 172, 172, 172, 171, 171, 170, 170, 169, 169, 168, 167
        !byte 167, 166, 165, 164, 164, 163, 162, 161, 160, 159, 158, 157, 156, 155
        !byte 154, 152, 151, 150, 149, 148, 146, 145, 144, 143, 141, 140, 139, 137
        !byte 136, 134, 133, 131, 130, 129, 127, 126, 124, 123, 121, 120, 118, 117
        !byte 115, 114, 112, 110, 109, 107, 106, 104, 103, 101, 100, 98, 97, 95
        !byte 94, 93, 91, 90, 88, 87, 85, 84, 83, 81, 80, 79, 78, 76, 75, 74
        !byte 73, 72, 70, 69, 68, 67, 66, 65, 64, 63, 62, 61, 60, 60, 59, 58
        !byte 57, 57, 56, 55, 55, 54, 54, 53, 53, 52, 52, 52, 51, 51, 51, 50
        !byte 50, 50, 50, 50, 50, 50, 50, 50, 50, 50, 51, 51, 51, 52, 52, 52
        !byte 53, 53, 54, 54, 55, 55, 56, 57, 57, 58, 59, 60, 60, 61, 62, 63
        !byte 64, 65, 66, 67, 68, 69, 70, 72, 73, 74, 75, 76, 78, 79, 80, 81
        !byte 83, 84, 85, 87, 88, 90, 91, 93, 94, 95, 97, 98, 100, 101, 103, 104
        !byte 106, 107, 109, 110
xlo     !byte 64, 64, 64, 64, 63, 63, 62, 62, 61, 61, 60, 59, 58, 57, 56, 54
        !byte 53, 52, 50, 49, 47, 45, 44, 42, 40, 38, 36, 34, 31, 29, 27, 24
        !byte 22, 19, 17, 14, 11, 9, 6, 3, 0, 253, 250, 247, 244, 241, 238, 234
        !byte 231, 228, 225, 221, 218, 214, 211, 208, 204, 201, 197, 194, 190, 187
        !byte 183, 180, 176, 172, 169, 165, 162, 158, 155, 151, 148, 144, 141, 138
        !byte 134, 131, 127, 124, 121, 118, 114, 111, 108, 105, 102, 99, 96, 93
        !byte 90, 87, 85, 82, 79, 77, 74, 72, 69, 67, 65, 62, 60, 58, 56, 54
        !byte 52, 51, 49, 47, 46, 44, 43, 42, 40, 39, 38, 37, 36, 35, 35, 34
        !byte 34, 33, 33, 32, 32, 32, 32, 32, 32, 32, 33, 33, 34, 34, 35, 35
        !byte 36, 37, 38, 39, 40, 42, 43, 44, 46, 47, 49, 51, 52, 54, 56, 58
        !byte 60, 62, 65, 67, 69, 72, 74, 77, 79, 82, 85, 87, 90, 93, 96, 99
        !byte 102, 105, 108, 111, 114, 118, 121, 124, 127, 131, 134, 138, 141, 144
        !byte 148, 151, 155, 158, 162, 165, 169, 172, 176, 180, 183, 187, 190, 194
        !byte 197, 201, 204, 208, 211, 214, 218, 221, 225, 228, 231, 234, 238, 241
        !byte 244, 247, 250, 253, 0, 3, 6, 9, 11, 14, 17, 19, 22, 24, 27, 29
        !byte 31, 34, 36, 38, 40, 42, 44, 45, 47, 49, 50, 52, 53, 54, 56, 57
        !byte 58, 59, 60, 61, 61, 62, 62, 63, 63, 64, 64, 64
xhi     !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
list0   !fill 256, 0            ; the two lists of records
list1   !fill 256, 0

!if * > $2fff { !error "the code reaches the character set" }
; ---- the character set at $3000: the panel's X and Y at $18-$19, a space
; at $20, the digits at $30-$39, the tiles at $40-$52; the rest empty
        * = $3000
        !fill $0c0, 0
        !binary "panel.bin"     ; X and Y
        !fill $3180 - *, 0
        !binary "digits.bin"    ; 0-9
        !fill $3200 - *, 0
        !binary "mctiles.bin"   ; 19 glyphs
        !fill $3800 - *, 0
        !fill $400, 32          ; SCREEN_B: spaces, until the first copy
        !fill $3c00 - *, 0
        !binary "shapes.bin"    ; orb, ring, diamond, star, ship
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte: idle lines show black

; ---- the map: 64 x 64 cells, row after row, made by gen28.py from its
; 32 x 32 tiles
        * = $4000
        !binary "mine.bin"      ; 4,096 bytes
