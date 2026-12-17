; sink.asm -- chapter 31: game.asm reading the floor from the screen in front,
; its cell worked out as if the screen did not scroll (Where it breaks)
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
pxl     = $40                   ; the player: X in the world, 0-511
pxh     = $41
py      = $42                   ; Y in the world, 0-255
face    = $43                   ; 0 right, 1 left
climb   = $44                   ; 1: on a ladder, moving
joy     = $45                   ; what is held: up 1, down 2, left 4, right 8, fire 16
demo    = $46                   ; 1: the demonstration's joystick
tpos    = $47                   ; its next entry
tleft   = $49                   ; frames left in this entry
tbits   = $4a                   ; what it holds
energy  = $4b                   ; 0-192
score   = $4c                   ; two bytes
gems    = $4e                   ; gems picked
hit     = $4f                   ; 1: an enemy touches
qxl     = $54                   ; a point of the world: X
qxh     = $55
qy      = $56                   ; Y
ax      = $57                   ; the camera after the next move:
ay      = $58                   ; X and Y in the world
wdx     = $59                   ; the move this pass plans
wdy     = $5a
pdx     = $5b                   ; the move the next frame makes
pdy     = $5c
go      = $5d                   ; 1: the frame moved; copy for the next move
pnx     = $5e                   ; the player's sprite for the next frame: X
pny     = $5f                   ; Y
pnptr   = $60                   ; shape
pmsb    = $61                   ; $80 if X is 256 or more
fk      = $62                   ; what is under the feet
bk      = $63                   ; what is at the feet, a row up
hurt    = $64                   ; 1: fire or water underfoot
gc      = $65                   ; a gem's tile: column and row of
gr      = $66                   ; its top left cell
mt0     = $67                   ; the main program's own
mt1     = $68                   ; workspace: the interrupts use
mt2     = $69                   ; tmp, ptr and dst
mptr    = $6a
mdst    = $6c
nm0     = $6e                   ; a number to print
nm1     = $6f
passes  = $71                   ; the main program's passes
shown   = $72                   ; the energy the bar shows
shgems  = $73                   ; the gems the panel shows
GAP     = 28                    ; a sprite's next object: this far below, or none
UP      = 1                     ; the joystick's bits, set when held
DOWN    = 2
LEFT    = 4
RIGHT   = 8
SOLID   = 1                     ; what a cell is: a bit each
FLOOR   = 2
LADDER  = 4
GEMBIT  = 8
HURT    = 16
PLAYER  = 244                   ; the player's first shape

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
        lda #<140               ; the player at X 140, Y 75
        sta pxl
        lda #>140
        sta pxh
        lda #75
        sta py
        lda #0
        sta face
        sta climb
        sta tleft
        sta score
        sta score+1
        sta gems
        sta pdx
        sta pdy
        sta wdx
        sta wdy
        sta cdx
        sta cdy
        sta go
        sta passes
        sta shgems
        lda #192                ; the panel as the setup writes it
        sta shown
        lda #1                  ; the demonstration, until a joystick moves
        sta demo
        lda #<tape
        sta tpos
        lda #>tape
        sta tpos+1
        lda #192
        sta energy
        lda #1                  ; sprite 7: the player, white
        sta SP0COL+7
        lda #0
        sta cur
        sta ends
        sta ends+1
        sta MSIGX
        sta rec
        lda #>list0
        sta rec+1
        sta masks               ; no sprites until the first list is built
        sta masks+1
        jsr camera0             ; the player's sprite for the first frame
        jsr place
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
        jmp main
nmi     rti

; ---- the main program: a pass each time the frame's interrupt has moved
main    lda tick
        beq main
        lda #0
        sta tick
m_input jsr input               ; the joystick: the demonstration's or a real one
m_camera0 jsr camera0           ; the camera after the next move
m_player jsr player             ; the player: a step, a ladder, a fall; a gem
m_camera jsr camera             ; the move after it: the player out of the zone?
m_enemies jsr enemies           ; each enemy a step on its round
m_place jsr place               ; the sprites' places for the next frame; the hits
m_damage jsr damage             ; the energy
m_isort jsr isort               ; insertion: the order kept from the pass before
m_chooseup jsr chooseup         ; the objects that get a sprite
m_build jsr build               ; their records, in the list behind
m_panel jsr panel               ; the score, the gems, the energy
m_ready inc passes              ; one pass more
        lda #1                  ; the pass done
        sta ready
        jmp main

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
        lda ready               ; the pass done?
        bne +
        jsr regs                ; no: nothing moves; the registers as they were
        lda #0
        sta go
        jmp group
+       lda #0
        sta ready
        lda cur                 ; the lists swap
        eor #1
        sta cur
        lda #1                  ; the main program's next pass
        sta tick
        lda pnx                 ; the player's sprite
        sta SP0X+14
        lda pny
        sta SP0Y+14
        lda pmsb
        sta MSIGX
        lda pnptr
        sta SCREEN+$3f8+7
        sta SCREEN_B+$3f8+7
        lda pdx                 ; the move planned a pass ago, now
        sta mdx
        lda pdy
        sta mdy
        lda wdx                 ; the move just planned: the next
        sta pdx
        lda wdy
        sta pdy
        jsr shift               ; XSCROLL, YSCROLL and the map's corner
        lda cdx
        ora cdy
        beq +                   ; no coarse step
swap    jsr flip                ; a coarse step: the screen behind is ready
+       jsr regs                ; the registers for the next frame
        lda #1
        sta go
group   nop
        ldx cur                 ; the list the interrupts read
        lda listhi,x
        sta rec+1
        lda ends,x
        sta last
        lda masks,x             ; the sprites in use
        sta SPENA
        ldy #0                  ; the first 7 objects, one in each sprite
first   cpy last
        beq idle                ; no more objects
        cpy #56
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
        lda go
        beq +
        jsr ahead               ; the next move: a step? the copy now
+       nop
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

; ---- the joystick in port 2, bits set when held; until it first moves, the
; demonstration's: (frames, bits) entries, a 0 to start again
input   lda CIA1PRA
        eor #$ff
        and #$1f
        sta joy
        lda demo
        beq inputx              ; a real joystick: done
        lda joy
        beq tapein              ; nothing held: the demonstration
        lda #0                  ; the joystick moved: it plays from now
        sta demo
        rts
tapein  lda tleft
        bne +                   ; frames left in this entry
        ldy #0
        lda (tpos),y
        bne ++
        lda #<tape              ; the end: from the start again
        sta tpos
        lda #>tape
        sta tpos+1
        lda (tpos),y
++      sta tleft
        iny
        lda (tpos),y
        sta tbits
        lda tpos
        clc
        adc #2
        sta tpos
        bcc +
        inc tpos+1
+       dec tleft
        lda tbits
        sta joy
inputx  rts

; ---- the camera after the move the next frame makes: 8 mx + 7 - XSCROLL
; + pdx across, and the same down
camera0 lda mx
        asl
        asl
        asl
        ora #7
        sec
        sbc xs
        clc
        adc pdx
        sta ax
        lda my
        asl
        asl
        asl
        ora #7
        sec
        sbc ys
        clc
        adc pdy
        sta ay
        rts

; ---- the move after it: the player's place in that camera, kept between 120 and
; 160 across and 48 and 80 down; the camera inside the map
camera  lda #0
        sta wdx
        sta wdy
        lda pxl                 ; across: X - ax
        sec
        sbc ax
        sta mt0
        lda pxh
        sbc #0
        bne right               ; 256 or more
        lda mt0
        cmp #161
        bcs right
        cmp #120
        bcs cvert               ; in the zone
        lda ax                  ; left of it: left, unless at the map's edge
        beq cvert
        lda #$ff
        sta wdx
        jmp cvert
right   lda ax                  ; right of it: right, unless at the edge
        cmp #199
        bcs cvert
        lda #1
        sta wdx
cvert   lda py                  ; down: Y - ay
        sec
        sbc ay
        cmp #81
        bcs down
        cmp #48
        bcs vdone               ; in the zone
        lda ay
        beq vdone
        lda #$ff
        sta wdy
        rts
down    lda ay
        cmp #111
        bcs vdone
        lda #1
        sta wdy
vdone   rts

; ---- the cell of the map under the point qx, qy of the world: its code in A,
; and mptr, y pointing at it. 64 cells a row: the row times 64, the column
cellm   lda qy
        and #$18                ; (qy / 8) mod 4, times 64
        asl
        asl
        asl
        sta mptr
        lda qy                  ; qy / 32: the page
        lsr
        lsr
        lsr
        lsr
        lsr
        ora #>MAP
        sta mptr+1
        lda qxh                 ; qx / 8: the column, 0-63
        lsr
        lda qxl
        ror
        lsr
        lsr
        tay
        lda (mptr),y
        rts

; ---- what the cell at qx, qy is, read from the screen in front: the
; point's place on the screen, and from it a cell, worked out as if XSCROLL
; were 0 and YSCROLL 3. Wrong by the scroll: the mistake of the chapter
look    lda mx                  ; the camera now: 8 mx + 7 - XSCROLL
        asl
        asl
        asl
        ora #7
        sec
        sbc xs
        sta mt0
        lda qxl                 ; X on the screen: qx - camera + 31;
        sec
        sbc mt0
        sta mt1
        lda qxh
        sbc #0
        sta mt2
        lda mt1                 ; its column (X - 24) / 8: + 7, / 8
        clc
        adc #7
        sta mt1
        lda mt2
        adc #0
        lsr
        ror mt1
        lsr
        ror mt1
        lsr
        ror mt1
        lda my                  ; the line: qy - camera + 55; its row
        asl
        asl
        asl
        ora #7
        sec
        sbc ys
        sta mt0
        lda qy
        sec
        sbc mt0
        clc
        adc #4                  ; (line - 51) / 8
        lsr
        lsr
        lsr
        tax
        ldy front
        lda row40lo,x
        clc
        adc mt1
        sta mptr
        lda row40hi,x
        adc screens,y
        sta mptr+1
        ldy #0
        lda (mptr),y
        tax
        lda kinds,x
        rts

; ---- the player's pass: up or down a ladder, a fall, or a step; then what
; is underfoot and a gem. The figure: X + 12 its middle, Y + 21 under its feet
player  jsr middle              ; qx: X + 12; qy: Y + 21
        jsr look                ; under the feet
        sta fk
        dec qy
        jsr look                ; at the feet
        sta bk
        lda joy
        and #UP
        beq +
        lda bk                  ; up: a ladder at the feet
        and #LADDER
        beq +
        dec py
        lda #1
        sta climb
        jmp pdone
+       lda joy
        and #DOWN
        beq +
        lda fk                  ; down: a ladder under the feet
        and #LADDER
        beq +
        inc py
        lda #1
        sta climb
        jmp pdone
+       lda #0
        sta climb
        lda fk
        and #FLOOR|LADDER
        bne stand
        inc py                  ; nothing underfoot: a pixel down
        jmp pdone
stand   lda joy
        and #RIGHT
        beq +
        lda #0
        sta face
        lda #18                 ; a wall at the right?
        jsr wall
        bne pdone
        inc pxl
        bne pdone
        inc pxh
        jmp pdone
+       lda joy
        and #LEFT
        beq pdone
        lda #1
        sta face
        lda #5                  ; a wall at the left?
        jsr wall
        bne pdone
        lda pxl
        bne +
        dec pxh
+       dec pxl
pdone   jsr middle              ; fire or water underfoot?
        jsr look
        and #HURT
        beq +
        lda #1
+       sta hurt
        lda qy                  ; a gem at the middle: Y + 13
        sec
        sbc #8
        sta qy
        jsr cellm
        tax
        lda kinds,x
        and #GEMBIT
        beq +
        jsr pick
+       rts

; ---- qx = X + 12, qy = Y + 21
middle  lda pxl
        clc
        adc #12
        sta qxl
        lda pxh
        adc #0
        sta qxh
        lda py
        clc
        adc #21
        sta qy
        rts

; ---- a wall at column X + A of the figure, at its feet or its head:
; not 0 if so
wall    clc
        adc pxl
        sta qxl
        lda pxh
        adc #0
        sta qxh
        lda py
        clc
        adc #20
        sta qy
        jsr look
        sta mt2
        lda py
        clc
        adc #5
        sta qy
        jsr look
        ora mt2
        and #SOLID
        rts

; ---- a gem picked: its tile's four cells cleared in the map, and on the
; two screens where they show: the one in front with the corner mx, my, the
; one behind with the corner it gets at the coarse step it holds
pick    lda qxh                 ; the tile's top left cell: an even column...
        lsr
        lda qxl
        ror
        lsr
        lsr
        and #$fe
        sta gc
        lda qy                  ; ...and an even row
        lsr
        lsr
        lsr
        and #$fe
        sta gr
        lda #0                  ; the map: row gr times 64
        sta mptr
        lda gr
        lsr
        ror mptr
        lsr
        ror mptr
        ora #>MAP
        sta mptr+1
        ldy gc
        lda #$20                ; four spaces
        sta (mptr),y
        iny
        sta (mptr),y
        tya
        clc
        adc #63
        tay
        lda #$20
        sta (mptr),y
        iny
        sta (mptr),y
        lda score               ; 10 points
        clc
        adc #10
        sta score
        bcc +
        inc score+1
+       inc gems
        ldx front               ; the screen in front
        lda mx
        sta mt0
        lda my
        sta mt1
        jsr blank4
        lda front               ; the screen behind
        eor #1
        tax
        lda mx
        clc
        adc cdx
        sta mt0
        lda my
        clc
        adc cdy
        sta mt1
; ---- the four cells on screen x, whose corner is mt0, mt1
blank4  lda gr
        sec
        sbc mt1
        sta mt2
        jsr blank2              ; the tile's top row...
        inc mt2
; ---- two cells in row mt2, if it is on the screen
blank2  ldy mt2                 ; ...then its bottom row
        cpy #19
        bcs blankx              ; off the screen, above or below
        lda row40lo,y
        sta mdst
        lda row40hi,y
        clc
        adc screens,x
        sta mdst+1
        lda gc
        sec
        sbc mt0
        tay
        lda #$20
        cpy #40
        bcs +                   ; off the screen at the left or right
        sta (mdst),y
+       iny
        cpy #40
        bcs blankx
        sta (mdst),y
blankx  rts

; ---- each enemy a pixel along its round, turning at either end; across or
; up and down. Its X or its Y moves with it, by the same pixel
enemies ldx #15
-       ldy ed,x                ; the way it goes: 1 or -1
        tya
        clc
        adc ep,x
        sta ep,x
        beq eturn               ; at either end...
        cmp erng,x
        bne +
eturn   tya                     ; ...it turns, after this step
        eor #$fe
        sta ed,x
+       lda eaxis,x
        bne evert
        tya                     ; across: X, a pixel
        bmi eleft
        inc exl,x
        bne enext
        inc exh,x
        jmp enext
eleft   lda exl,x
        bne +
        dec exh,x
+       dec exl,x
        jmp enext
evert   tya                     ; up and down: Y, a pixel
        clc
        adc ey,x
        sta ey,x
enext   dex
        bpl -
emoved  rts

; ---- enemy x within 15 pixels across and 18 down of the player: a hit.
; Only a drawn enemy can be that near: the player is always on the screen
touch   lda exl,x               ; X - player's X + 15: 0-30?
        sec
        sbc pxl
        sta nm0
        lda exh,x
        sbc pxh
        sta nm1
        lda nm0
        clc
        adc #15
        sta nm0
        lda nm1
        adc #0
        bne tno
        lda nm0
        cmp #31
        bcs tno
        lda ey,x                ; Y - player's Y: -18 to 18?
        sec
        sbc py
        bcs +
        cmp #256-18             ; below 0: -18 or more
        bcc tno
        jmp tyes
+       cmp #19
        bcs tno
tyes    lda #1
        sta hit
tno     rts

; ---- the energy: one less for fire or water, one less for a hit, never below 0
damage  lda hurt
        clc
        adc hit
        sta mt0
        lda energy
        sec
        sbc mt0
        bcs +
        lda #0
+       sta energy
        rts

; ---- the sprites' places in the camera of the next frame: X = world X -
; (ax - 31), Y = world Y - ay + 54. The player's first
place   lda ax                  ; ax - 31: two bytes, in qxl, qxh
        sec
        sbc #31
        sta qxl
        lda #0
        sbc #0
        sta qxh
        lda pxl
        sec
        sbc qxl
        sta pnx
        lda pxh
        sbc qxh
        beq +
        lda #$80
+       sta pmsb                ; the ninth bit: sprite 7's
        lda py
        sec
        sbc ay
        clc
        adc #54
        sta pny
        lda climb               ; the shape: climbing...
        beq +
        lda py                  ; ...a hand up every four lines
        lsr
        lsr
        and #1
        ora #PLAYER+4
        sta pnptr
        jmp ++
+       lda pxl                 ; ...or walking, legs apart every four pixels
        lsr
        lsr
        and #1
        sta mt0
        lda face                ; and the way it faces
        asl
        ora mt0
        clc
        adc #PLAYER
        sta pnptr
++      nop
        lda #0                  ; no hit yet
        sta hit
        ldx #15                 ; the enemies: drawn if X is 8-334 and Y 34-175
-       lda exl,x
        sec
        sbc qxl
        sta mt0
        lda exh,x
        sbc qxh
        sta mt1
        bmi cull                ; left of the screen
        beq +
        cmp #1
        bne cull                ; 512 or more
        lda mt0
        cmp #79
        bcs cull
        jmp ++
+       lda mt0
        cmp #8
        bcc cull
++      lda ey,x                ; Y - ay
        sec
        sbc ay
        bcs +
        cmp #236                ; above the camera: a little
        bcc cull
        jmp ++
+       cmp #122
        bcs cull
++      clc
        adc #54
        sta objy,x
        lda mt0
        sta objxl,x
        lda mt1
        sta objxh,x
        jsr touch               ; drawn: near enough to touch?
        jmp +
cull    lda #255                ; not drawn: last in the order
        sta objy,x
+       dex
        bpl -
placed  rts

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
; sprite of the one 7 places before it, if that one is 28 lines or more
; above it. The enemies not drawn come last. x: 8 x the chosen so far
chooseup ldx #0                 ; none chosen
        ldy #0                  ; the place in order
cu      sty k
        lda order,y
        sta jobj,x              ; the object
        tay
        lda objy,y
        cmp #255
        beq cdone               ; not drawn: neither are the rest
        sta jy,x                ; its Y
        sta yy
        cpx #56
        bcc cuyes               ; the first 7: a sprite each
        lda jy-56,x             ; the Y of the one whose sprite it would take
        clc
        adc #28
        bcs cuno
        cmp yy
        beq cuyes
        bcs cuno                ; too close: no sprite this frame
cuyes   txa                     ; chosen: eight on
        clc
        adc #8
        tax
cuno    ldy k
        iny
        cpy #16
        bne cu
cdone   stx nacc                ; 8 x the chosen
chosen  rts

; ---- the records of the chosen objects, top first, in the list behind:
; line, 2 x sprite, Y, X, $D010, sprite, colour, shape. A routine for each list
build   lda pmsb                ; the player's ninth bit, in every record
        sta msb
        ldx #0
        lda cur                 ; the list the interrupts read...
        bne build0
        jmp build1              ; ...so this one
build0  cpx nacc
        beq bdone0
        ldy jobj,x              ; the object
        lda #0                  ; the first ones need no line
        cpx #56
        bcc +
        lda jy-56,x             ; the object before it in its sprite...
        clc
        adc #23                 ; ...last drawn at Y + 21; a line spare
+       sta list0,x
        lda j2s,x
        sta list0+1,x
        lda objy,y
        sta list0+2,x
        lda objxl,y
        sta list0+3,x
        lda msb                 ; $D010: this sprite's bit...
        and jand,x
        sta msb
        lda objxh,y
        beq +
        lda msb                 ; ...set if X is 256 or more
        ora jor,x
        sta msb
+       lda msb
        sta list0+4,x
        lda js,x
        sta list0+5,x
        lda objcol,y
        sta list0+6,x
        lda objptr,y
        sta list0+7,x
        txa
        clc
        adc #8
        tax
        jmp build0
bdone0  ldy #0                  ; the list's end and its sprites
        jmp bdone
build1  cpx nacc
        beq bdone1
        ldy jobj,x              ; the object
        lda #0                  ; the first ones need no line
        cpx #56
        bcc +
        lda jy-56,x             ; the object before it in its sprite...
        clc
        adc #23                 ; ...last drawn at Y + 21; a line spare
+       sta list1,x
        lda j2s,x
        sta list1+1,x
        lda objy,y
        sta list1+2,x
        lda objxl,y
        sta list1+3,x
        lda msb                 ; $D010: this sprite's bit...
        and jand,x
        sta msb
        lda objxh,y
        beq +
        lda msb                 ; ...set if X is 256 or more
        ora jor,x
        sta msb
+       lda msb
        sta list1+4,x
        lda js,x
        sta list1+5,x
        lda objcol,y
        sta list1+6,x
        lda objptr,y
        sta list1+7,x
        txa
        clc
        adc #8
        tax
        jmp build1
bdone1  ldy #1                  ; the list's end and its sprites
        jmp bdone
bdone   txa
        sta ends,y              ; 8 x the objects
        lsr
        lsr
        lsr
        tax
        cpx #7
        bcc +
        ldx #7
+       lda spenas,x
        sta masks,y
built   rts

; ---- the panel of both screens, where it changed. The energy only goes down:
; the bar's cell that holds its end, and the cell after it, empty
panel   lda energy
        cmp shown
        beq pgems               ; the same
        sta shown
        lsr                     ; the cell: energy / 8
        lsr
        lsr
        tax
        lda energy              ; in it: energy mod 8 columns
        and #7
        ora #$58
        sta SCREEN+889,x
        sta SCREEN_B+889,x
        cpx #23
        bcs pgems               ; the last cell: none after it
        lda #$58                ; the cell after it: empty
        sta SCREEN+890,x
        sta SCREEN_B+890,x
pgems   lda gems                ; a gem picked?
        cmp shgems
        beq paneled             ; no: the score has not changed either
        sta shgems
        ldy #0                  ; the gems: tens, units
-       cmp #10
        bcc +
        sbc #10
        iny
        jmp -
+       ora #$30
        sta SCREEN+830
        sta SCREEN_B+830
        tya
        ora #$30
        sta SCREEN+829
        sta SCREEN_B+829
        lda score               ; the score in five digits
        sta nm0
        lda score+1
        sta nm1
        ldx #0                  ; ten thousands, thousands, hundreds, tens
--      ldy #0
-       lda nm0
        sec
        sbc p10lo,x
        sta mt0
        lda nm1
        sbc p10hi,x
        bcc +                   ; below: this digit done
        sta nm1
        lda mt0
        sta nm0
        iny
        jmp -
+       tya
        ora #$30                ; a digit's screen code
        sta SCREEN+808,x
        sta SCREEN_B+808,x
        inx
        cpx #4
        bne --
        lda nm0                 ; the units
        ora #$30
        sta SCREEN+812
        sta SCREEN_B+812
paneled rts
p10lo   !byte <10000, <1000, <100, <10
p10hi   !byte >10000, >1000, >100, >10

; ---- the panel's words, digits and bar: codes, and their places from row 20
panel_text !byte 19, 3, 15, 18, 5, 7, 5, 13, 19, 5, 14, 5, 18, 7, 25, 48
        !byte 48, 48, 48, 48, 48, 48, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96
        !byte 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96, 96
panel_end
panel_where !byte 2, 3, 4, 5, 6, 24, 25, 26, 27, 82, 83, 84, 85, 86, 87, 8
        !byte 9, 10, 11, 12, 29, 30, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98
        !byte 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112

; ---- what each code is: solid 1, a floor 2, a ladder 4, a gem 8, it hurts 16
        !align 255, 0
kinds   !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 3, 3, 3, 18, 18, 0, 2, 0, 18, 3, 4, 4, 2, 8, 8, 8
        !byte 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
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

; ---- the demonstration's joystick: frames, then what is held; 0 to start again
tape    !byte 6, 0, 12, 8, 48, 2, 114, 8, 48, 2, 40, 4, 20, 0, 60, 8
        !byte 60, 4, 0

; ---- the 16 enemies: axis (0 across, 1 up and down), the round's length,
; the place on it and the way it goes; made by world31.py
eaxis   !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1
erng    !byte 120, 160, 100, 90, 140, 80, 60, 130, 120, 140, 110, 170, 200, 120
        !byte 150, 130
ep      !byte 30, 90, 10, 60, 20, 70, 0, 100, 50, 120, 40, 160, 80, 20, 100, 64
ed      !byte 1, 255, 1, 255, 1, 255, 1, 1, 255, 1, 1, 255, 1, 1, 255, 1
exl     !byte 54, 114, 114, 160, 220, 114 ; X and Y in the world, where they start
        !byte 164, 140, 240, 194, 100, 154, 200, 84, 236, 124
exh     !byte 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 0, 1, 0, 0, 0, 1
ey      !byte 27, 27, 27, 75, 75, 75, 75, 123, 123, 123, 171, 171, 219, 60, 130
        !byte 124
objptr  !byte 240, 241, 242, 243, 240, 241, 242, 243, 240, 241, 242, 243 ; shapes
        !byte 240, 241, 242, 243
objcol  !byte 7, 3, 13, 10, 14, 15, 5, 8, 12, 4, 1, 3, 7, 3, 13, 10 ; colours
objy    !fill 16, 0             ; the sprites' Y, X and ninth bit
objxl   !fill 16, 0
objxh   !fill 16, 0
order   !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 ; the order by Y, kept
        !byte 14, 15
; the chosen objects: eight bytes each, for the j-th chosen the object, its Y,
; its sprite twice, its bit in $D010 to clear and to set, and its sprite
jobj    = jtab
jy      = jtab+1
j2s     = jtab+2
jand    = jtab+3
jor     = jtab+4
js      = jtab+5
jtab    !byte 0, 0, 0, 254, 1, 0, 0, 0
        !byte 0, 0, 2, 253, 2, 1, 0, 0
        !byte 0, 0, 4, 251, 4, 2, 0, 0
        !byte 0, 0, 6, 247, 8, 3, 0, 0
        !byte 0, 0, 8, 239, 16, 4, 0, 0
        !byte 0, 0, 10, 223, 32, 5, 0, 0
        !byte 0, 0, 12, 191, 64, 6, 0, 0
        !byte 0, 0, 0, 254, 1, 0, 0, 0
        !byte 0, 0, 2, 253, 2, 1, 0, 0
        !byte 0, 0, 4, 251, 4, 2, 0, 0
        !byte 0, 0, 6, 247, 8, 3, 0, 0
        !byte 0, 0, 8, 239, 16, 4, 0, 0
        !byte 0, 0, 10, 223, 32, 5, 0, 0
        !byte 0, 0, 12, 191, 64, 6, 0, 0
        !byte 0, 0, 0, 254, 1, 0, 0, 0
        !byte 0, 0, 2, 253, 2, 1, 0, 0
spenas  !byte 128, 129, 131, 135, 143, 159, 191 ; $D015 for 0-7 objects chosen
        !byte 255
listhi  !byte >list0, >list1    ; the two lists' pages
        !align 255, 0
list0   !fill 256, 0            ; the two lists of records
list1   !fill 256, 0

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
