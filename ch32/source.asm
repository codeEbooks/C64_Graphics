; source.asm -- chapter 32: variation 3, the editor with one more key: W
; writes the frames to the disk as ACME source
!cpu 6510
!source "vic.inc"
!source "stub.inc"
GETIN   = $ffe4                 ; the KERNAL: a key from the buffer, or 0
SETLFS  = $ffba                 ; file, device, secondary address
SETNAM  = $ffbd                 ; the name: A its length, X/Y where it is
OPEN    = $ffc0
CLOSE   = $ffc3
CHKIN   = $ffc6                 ; input from file X
CHKOUT  = $ffc9                 ; output to file X
CLRCHN  = $ffcc                 ; the keyboard and the screen again
CHRIN   = $ffcf                 ; a byte from the input
LOAD    = $ffd5                 ; A = 0: load; carry set on an error
SAVE    = $ffd8                 ; A: where the start is; X/Y: the end + 1
KIRQ    = $ea31                 ; the KERNAL's interrupt: clock, keyboard
KEXIT   = $ea81                 ; ...and its end: Y, X, A back, RTI
IRQVEC  = $0314                 ; where the KERNAL's IRQ jumps
BLNSW   = $cc                   ; not 0: the KERNAL's cursor does not blink
FRAMES  = $3000                 ; 8 frames of 64 bytes: blocks 192-199
BLOCK0  = 192
SETUP   = $3200                 ; saved with the frames: count, multi,
                                ; colour, shared1, shared2, back, two spare
SETUP_END = $3208
CURSOR  = $3240                 ; the cursor's shape: block 201
CHARS   = $3800                 ; the ROM's characters, five glyphs changed
frames  = $02                   ; one more each frame: the interrupt
cx      = $03                   ; the cursor: its column, 0-23...
cy      = $04                   ; ...and its row, 0-20
pen     = $05                   ; 0-1, or 0-3 in multicolour
cur     = $06                   ; the frame in the grid, 0-7
anim    = $07                   ; the preview: 0 still, 1 animated
atick   = $08                   ; passes before the next picture
shown   = $09                   ; the frame the animation shows
jlast   = $0a                   ; the directions held last pass
jwait   = $0b                   ; passes before the cursor moves again
jnow    = $0c                   ; the joystick this pass: 1 = pressed
mode    = $0d                   ; 0; or S or L while a name is typed
nlen    = $0e                   ; the name's length
tmp     = $0f
step    = $10                   ; 1, or 2 in multicolour: a pixel's cells
row     = $11                   ; drawbyte: the row...
col     = $12                   ; ...and the byte, 0-2
bits    = $13                   ; the byte, shifted out
pair    = $14                   ; paint: the bit or the pair
ptr     = $15                   ; a cell of the screen (2 bytes)
cptr    = $17                   ; ...and of Color RAM (2 bytes)
data    = $19                   ; the frame in the grid (2 bytes)
end     = $1b                   ; LOAD: one past the last byte (2 bytes)

start   sei
        lda #$7f                ; no interrupts from CIA 1's timer...
        sta $dc0d
        lda $dc0d
        lda #<irq               ; ...but ours, once a frame
        sta IRQVEC
        lda #>irq
        sta IRQVEC+1
        lda #251
        sta RASTER
        lda #$1b                ; text, 25 rows; bit 8 of the line 0
        sta CTRL1
        lda #1
        sta IMR                 ; the raster interrupt on
        sta IRR
        sta BLNSW               ; no cursor of the KERNAL's
        jsr copyset
        lda #$1e                ; the screen at $0400, the characters at CHARS
        sta MEMPTR
        lda #14
        sta BORDER
        jsr fresh               ; one empty frame, hires, the colours
        jsr sprites             ; the cursor and the two previews
        jsr layout              ; the box round the grid, the labels
        jsr redraw              ; the registers, the grid
        cli
main    lda frames              ; once a frame...
wait    cmp frames
        beq wait
pass    jsr joy                 ; ...the joystick,
        jsr key                 ; a key,
        jsr animate             ; the preview's frame,
        jsr show                ; the sprites and the panel
idle    jmp main

irq     lda #1
        sta IRR                 ; acknowledged
        inc frames
        jmp KIRQ                ; the KERNAL's clock and keyboard, then RTI

; copyset: the ROM's 256 characters to CHARS, then the grid's glyphs
copyset lda #$33                ; the character ROM in, the I/O out
        sta $01                 ; (the interrupts are off)
        ldx #0
cs_page lda $d000,x
        sta CHARS+$000,x
        lda $d100,x
        sta CHARS+$100,x
        lda $d200,x
        sta CHARS+$200,x
        lda $d300,x
        sta CHARS+$300,x
        lda $d400,x
        sta CHARS+$400,x
        lda $d500,x
        sta CHARS+$500,x
        lda $d600,x
        sta CHARS+$600,x
        lda $d700,x
        sta CHARS+$700,x
        inx
        bne cs_page
        lda #$37
        sta $01
        ldx #39
cs_gl   lda glyphs,x
        sta CHARS+8*$41,x
        dex
        bpl cs_gl
        rts

; fresh: the frames cleared, the settings and the state from the start
fresh   lda #0
        tax
fr_clr  sta FRAMES,x
        sta FRAMES+$100,x
        inx
        bne fr_clr
        ldx #7
fr_set  lda defaults,x
        sta SETUP,x
        dex
        bpl fr_set
        lda #0
        sta cx
        sta cy
        sta cur
        sta anim
        sta shown
        sta jlast
        sta mode
        sta nlen
        lda #1
        sta pen
        sta atick
        jmp help_msg

; sprites: the cursor's shape and the sprites that never move
sprites lda #%00000111          ; the cursor, and the two previews
        sta SPENA
        lda #%00000100          ; the big preview twice as tall
        sta SPEXPY
        lda #0                  ; all in front of the characters
        sta SPPRIO
        lda #7
        sta SP0COL
        lda #240
        sta SP0X+2
        lda #146
        sta SP0Y+2
        lda #16                 ; X = 272: the ninth bit in MSIGX
        sta SP0X+4
        lda #146
        sta SP0Y+4
        lda #%00000100
        sta MSIGX
        ldx #63
        lda #0
sp_clr  sta CURSOR,x
        dex
        bpl sp_clr
        lda #$ff                ; a box of 8 x 8: the top and bottom rows...
        sta CURSOR
        sta CURSOR+21
        lda #$81                ; ...and the sides of rows 1-6
        ldx #18
sp_side sta CURSOR,x
        dex
        dex
        dex
        bne sp_side
        rts

; layout: the screen cleared, the box round the grid, the labels
layout  ldx #0
ly_clr  lda #$20
        sta SCREEN+$000,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$300,x
        lda #14
        sta COLRAM+$000,x
        sta COLRAM+$100,x
        sta COLRAM+$200,x
        sta COLRAM+$300,x
        inx
        bne ly_clr
        ldx #24                 ; the box: its top and bottom...
        lda #$40
ly_h    sta $0428,x
        sta $0798,x
        dex
        bne ly_h
        lda #$70
        sta $0428
        lda #$6e
        sta $0441
        lda #$6d
        sta $0798
        lda #$7d
        sta $07b1
        ldx #20                 ; ...and its sides, row by row
ly_v    lda rowlo,x             ; the row's first cell, less one: the box
        sec
        sbc #1
        sta ptr
        lda rowhi,x
        sbc #0
        sta ptr+1
        lda #$5d
        ldy #0                  ; the column left of the grid...
        sta (ptr),y
        ldy #25                 ; ...and the one right of it
        sta (ptr),y
        dex
        bpl ly_v
        ldx #0                  ; the labels: an address, a length, the text
ly_lab  lda labels,x
        sta ptr
        lda labels+1,x
        beq ly_sw               ; the address 0: the end
        sta ptr+1
        lda labels+2,x
        sta tmp
        inx
        inx
        inx
        ldy #0
ly_ch   lda labels,x
        sta (ptr),y
        inx
        iny
        cpy tmp
        bne ly_ch
        beq ly_lab
ly_sw   lda #$a0                ; the four swatches
        sta $053f
        sta $0567
        sta $058f
        sta $05b7
        rts

; joy: joystick 2, once a pass. Fire puts the pen into the pixel; a direction
; moves the cursor at once, again after 12 passes, then every 3
joy     lda mode                ; while a name is typed, the joystick waits
        bne jy_out
jread   lda CIA1PRA             ; port 2: a 0 for each line pressed
        eor #$ff
        and #$1f
        sta jnow                ; 1 for each line pressed
        and #$10                ; fire
        beq jy_dir
        jsr paint
jy_dir  lda jnow
        and #$0f                ; up, down, left, right: bits 0-3
        bne jy_held
        sta jlast               ; nothing held
jy_out  rts
jy_held cmp jlast
        beq jy_again
        sta jlast               ; a new direction: a step now...
        ldx #12
        stx jwait
        jmp move
jy_again dec jwait              ; ...then after the wait
        bne jy_out
        ldx #3
        stx jwait
        jmp move

; move: the cursor one pixel the ways A's bits say (bit 0 up, 1 down,
; 2 left, 3 right), never off the grid; a pixel is two cells in multicolour
move    sta tmp
        lsr tmp                 ; up
        bcc mv_down
        lda cy
        beq mv_down
        dec cy
mv_down lsr tmp                 ; down
        bcc mv_left
        lda cy
        cmp #20
        bcs mv_left
        inc cy
mv_left lsr tmp                 ; left
        bcc mv_right
        lda cx
        sec
        sbc step
        bcc mv_right            ; not past the left edge
        sta cx
mv_right lsr tmp                ; right
        bcc mv_out
        lda cx
        clc
        adc step
        cmp #24
        bcs mv_out              ; not past the right edge
        sta cx
mv_out  rts

; key: a key from the KERNAL's buffer, and its routine from the table
key     jsr GETIN
kgot    tax                     ; 0: no key
        beq k_none
        ldy mode                ; a name being typed takes every key
        beq k_cmd
        jmp typing
k_cmd   ldy #NKEYS-1
k_find  cmp keys,y
        beq k_found
        dey
        bpl k_find
k_none  rts                     ; not one of ours
k_found lda khi,y               ; the routine's address, less one...
        pha
        lda klo,y
        pha
        txa                     ; (the key in A)
        rts                     ; ...is where RTS goes
k_up    lda #1
        jmp move
k_down  lda #2
        jmp move
k_left  lda #4
        jmp move
k_right lda #8
        jmp move
k_pen   sec                     ; 0-3: the pen
        sbc #$30
        ldx SETUP+1
        bne kp_set              ; multicolour: any
        cmp #2                  ; hires: 0 or 1
        bcs kp_out
kp_set  sta pen
kp_out  rts
k_mode  lda SETUP+1             ; hires and multicolour, in turn
        eor #1
        sta SETUP+1
        beq km_hi
        lda cx                  ; multicolour: the cursor on a pair
        and #$fe
        sta cx
        jmp redraw
km_hi   lda pen                 ; hires: pens 0 and 1
        cmp #2
        bcc km_ok
        lda #1
        sta pen
km_ok   jmp redraw
k_f1    ldx #2                  ; the sprite's colour...
        bne colour
k_f3    ldx #3                  ; shared colour 1...
        bne colour
k_f5    ldx #4                  ; shared colour 2...
        bne colour
k_f7    ldx #5                  ; the background...
colour  inc SETUP,x             ; ...one more, 0-15
        lda SETUP,x
        and #15
        sta SETUP,x
        jmp redraw
k_next  ldx cur                 ; the frame after, round to the first
        inx
        cpx SETUP
        bcc kn_set
        ldx #0
kn_set  stx cur
        jmp redraw
k_prev  ldx cur                 ; the frame before, round to the last
        dex
        bpl kn_set
        ldx SETUP
        dex
        jmp kn_set
k_add   lda SETUP               ; a new frame after the last, a copy of this
        cmp #8
        bcs ka_out
        jsr setdata
        lda SETUP               ; the new frame: FRAMES + 64 x count
        lsr
        lsr
        clc
        adc #>FRAMES
        sta ptr+1
        lda SETUP
        asl
        asl
        asl
        asl
        asl
        asl
        sta ptr
        ldy #63
ka_copy lda (data),y
        sta (ptr),y
        dey
        bpl ka_copy
        lda SETUP
        sta cur
        inc SETUP
        jmp redraw
ka_out  rts
k_drop  lda SETUP               ; the last frame dropped, not the only one
        cmp #2
        bcc ka_out
        dec SETUP
        lda #0
        sta shown
        lda cur
        cmp SETUP
        bcc kd_ok
        ldx SETUP
        dex
        stx cur
kd_ok   jmp redraw
k_anim  lda anim                ; the preview animated, or still
        eor #1
        sta anim
        lda #8
        sta atick
        lda cur
        sta shown
        rts
k_clear jsr setdata             ; the frame cleared
        lda #0
        ldy #63
kc_loop sta (data),y
        dey
        bpl kc_loop
        jmp repaint
k_save  lda #$53                ; S: save, once a name is typed
        bne k_name
k_load  lda #$4c                ; L: load
k_name  sta mode
        lda #0
        sta nlen
        jmp prompt

; typing: the keys of a name. RETURN does it, RUN/STOP gives up, DEL
; takes a letter back
typing  cmp #13
        beq t_go
        cmp #3
        beq t_stop
        cmp #$14
        beq t_del
        cmp #$20                ; letters, digits and signs: $20-$5f
        bcc t_out
        cmp #$60
        bcs t_out
        ldy nlen
        cpy #16
        bcs t_out
        sta name,y
        inc nlen
        jmp prompt
t_del   lda nlen
        beq t_out
        dec nlen
        jmp prompt
t_out   rts
t_stop  lda #0
        sta mode
        jmp help_msg
t_go    lda mode
        ldx #0
        stx mode
        cmp #$53
        bne t_load
        jmp save
t_load  cmp #$57                ; W: the frames written as source
        bne t_ld
        jmp write
t_ld    jmp load

; prompt: the message line: SAVE AS: or LOAD:, the name, a cursor
prompt  ldx #0
        lda mode
        cmp #$57
        bne pm_sl
pm_wr   lda pr_w,x
        sta msgbuf,x
        inx
        cpx #10
        bne pm_wr
        beq pm_name
pm_sl   cmp #$53
        bne pm_load
pm_save lda pr_s,x
        sta msgbuf,x
        inx
        cpx #9
        bne pm_save
        beq pm_name
pm_load lda pr_l,x
        sta msgbuf,x
        inx
        cpx #6
        bne pm_load
pm_name ldy #0                  ; the name, in screen codes
pm_ch   cpy nlen
        beq pm_cur
        lda name,y
        jsr toscreen
        sta msgbuf,x
        inx
        iny
        bne pm_ch
pm_cur  lda #$a0                ; a reversed space: the cursor
        sta msgbuf,x
        inx
        jmp fill                ; spaces to the end of the line

; help_msg: the help on the message line
help_msg ldx #0
hm_ch   lda help,x
        sta msgbuf,x
        inx
        cpx #40
        bne hm_ch
fill    lda #$20                ; spaces from X to the end of the line
fl_sp   cpx #40
        beq fl_out
        sta msgbuf,x
        inx
        bne fl_sp
fl_out  rts

; toscreen: a PETSCII letter, digit or sign in A as a screen code
toscreen cmp #$40
        bcc ts_out              ; $20-$3f: the same
        sec
        sbc #$40                ; $40-$5f: less $40
ts_out  rts

; paint: the pen into the pixel under the cursor, then its byte drawn
paint   jsr setdata
        ldx cy
        stx row
        lda cx
        lsr
        lsr
        lsr
        sta col                 ; the byte under the cursor: 0-2
        clc
        adc rowoff,x
        tay                     ; Y: its place in the frame
        lda cx
        and #7
        tax                     ; X: the pixel's bit, from the left
        lda SETUP+1
        bne pt_mc
        lda hmask,x             ; hires: one bit...
        ldx pen
        bne pt_set
        eor #$ff                ; ...cleared, pen 0
        and (data),y
        jmp pt_put
pt_set  ora (data),y            ; ...or set, pen 1
        jmp pt_put
pt_mc   txa                     ; multicolour: a pair
        lsr
        sta pair                ; 0-3
        tax
        lda (data),y
        and pclear,x            ; the pair cleared...
        sta bits
        lda pen                 ; ...and the pen put in: pshift + 4 x pen + pair
        asl
        asl
        ora pair
        tax
        lda pshift,x
        ora bits
pt_put  sta (data),y

; drawbyte: the eight cells of byte `col` (0-2) of row `row` (0-20):
; in hires a glyph a bit, in multicolour two cells a pair
drawbyte ldy row
        ldx col
        lda rowlo,y
        clc
        adc eight,x
        sta ptr                 ; the byte's first cell...
        sta cptr                ; ...and its Color RAM
        lda rowhi,y
        adc #0
        sta ptr+1
        clc
        adc #>(COLRAM-SCREEN)
        sta cptr+1
        lda rowoff,y
        clc
        adc col
        tay
        lda (data),y
        sta bits
        ldy #0
        lda SETUP+1
        bne db_mc
db_hi   asl bits                ; hires: bit 7 first
        bcc db_off
        lda #$42                ; 1: the full glyph...
        sta (ptr),y
        lda pcol+2              ; ...in the sprite's colour
        jmp db_put
db_off  lda #$41                ; 0: a dot...
        sta (ptr),y
        lda pcol                ; ...in the dots' colour
db_put  sta (cptr),y
        iny
        cpy #8
        bne db_hi
        rts
db_mc   lda #0                  ; multicolour: the pair's two bits...
        asl bits
        rol
        asl bits
        rol
        tax                     ; ...0-3
        lda lglyph,x            ; the left cell
        sta (ptr),y
        lda pcol,x
        sta (cptr),y
        iny
        lda rglyph,x            ; the right cell
        sta (ptr),y
        lda pcol,x
        sta (cptr),y
        iny
        cpy #8
        bne db_mc
        rts

; redraw: the registers, then the whole grid; repaint: the grid alone
redraw  jsr regs
repaint jsr setdata
        lda #0
        sta row
rp_row  lda #0
        sta col
rp_byte jsr drawbyte
        inc col
        lda col
        cmp #3
        bne rp_byte
        inc row
        lda row
        cmp #21
        bne rp_row
        rts

; setdata: data = FRAMES + 64 x cur
setdata lda cur
        lsr
        lsr
        clc
        adc #>FRAMES
        sta data+1
        lda cur
        and #3
        lsr
        ror
        ror                     ; (cur and 3) x 64
        sta data
        rts

; regs: the colours and the mode from SETUP into the VIC-II, and the
; colours the grid draws a pixel's value in
regs    lda SETUP+5             ; the background
        sta BACKGROUND
        lda SETUP+2             ; the sprite's colour: both previews
        sta SP0COL+1
        sta SP0COL+2
        sta pcol+2
        lda SETUP+3
        sta SPMC0
        sta pcol+1
        lda SETUP+4
        sta SPMC1
        sta pcol+3
        lda #14
        sta pcol
        ldx SETUP+1
        lda #%00000100          ; the big preview twice as wide...
        cpx #0
        beq rg_wide
        ora #%00000001          ; ...and the cursor too, in multicolour
rg_wide sta SPEXPX
        lda #0
        cpx #0
        beq rg_mc
        lda #%00000110          ; the previews multicolour
rg_mc   sta SPMC
        inx
        stx step                ; a pixel: 1 cell, or 2
        rts

; animate: in turn, each frame for a few passes
animate lda anim
        beq an_out
        dec atick
        bne an_out
        lda #8
        sta atick
        inc shown
        lda shown
        cmp SETUP
        bcc an_out
        lda #0
        sta shown
an_out  rts

; show: the cursor over its cell, the previews' frame, then the panel
show    lda cx
        asl
        asl
        asl
        clc
        adc #32
        sta SP0X
        lda cy
        asl
        asl
        asl
        clc
        adc #66
        sta SP0Y
        lda #201
        sta SCREEN+$3f8
        lda cur                 ; the frame in the grid...
        ldx anim
        beq sh_still
        lda shown               ; ...or the animation's
sh_still clc
        adc #BLOCK0
        sta SCREEN+$3f9
        sta SCREEN+$3fa

; panel: the frame, the mode, the pen, the cursor's place, the colours,
; the animation, the message line
panel   ldx cur
        inx
        txa
        ora #$30
        sta $0471
        lda SETUP
        ora #$30
        sta $0473
        lda SETUP+1             ; HIRES or MULTI: five letters from modetx
        asl
        asl
        adc SETUP+1
        tax
        ldy #0
pn_mode lda modetx,x
        sta $0493,y
        inx
        iny
        cpy #5
        bne pn_mode
        lda pen
        ora #$30
        sta $04bf
        lda cx                  ; the pixel's column: in multicolour, the pair's
        ldx SETUP+1
        beq pn_x
        lsr
pn_x    jsr two
        stx $04e5
        sta $04e6
        lda cy
        jsr two
        stx $04ea
        sta $04eb
        lda SETUP+2             ; the swatches: the four colours
        sta $d93f
        lda SETUP+3
        sta $d967
        lda SETUP+4
        sta $d98f
        lda SETUP+5
        sta $d9b7
        lda anim                ; OFF or ON
        asl
        adc anim
        tax
        ldy #0
pn_anim lda animtx,x
        sta $0718,y
        inx
        iny
        cpy #3
        bne pn_anim
        ldx #39                 ; the message line
pn_msg  lda msgbuf,x
        sta $07c0,x
        dex
        bpl pn_msg
        rts

; two: A (0-99) as two digits: X the tens, A the units, screen codes
two     ldx #$30
tw_ten  cmp #10
        bcc tw_out
        sbc #10
        inx
        bne tw_ten
tw_out  ora #$30
        rts

; save: the frames and SETUP to the file named, on drive 8
save    jsr setname
        lda #<FRAMES            ; the start, in two bytes of zero page...
        sta ptr
        lda #>FRAMES
        sta ptr+1
        lda #ptr                ; ...which A names
        ldx #<SETUP_END         ; the end, one past the last byte
        ldy #>SETUP_END
dsave   jsr SAVE
        jmp status              ; what the drive says

; load: the file named into FRAMES, whatever address its first two bytes
; give (secondary address 0); then SETUP, if the file was long enough
load    jsr setname
        lda #0                  ; load, not verify...
        ldx #<FRAMES            ; ...here
        ldy #>FRAMES
dload   jsr LOAD
        bcs status              ; no file: the drive says why
        stx end                 ; one past the last byte loaded
        sty end+1
        jsr status
        lda end+1               ; SETUP loaded too?
        cmp #>SETUP_END
        bcc ld_count
        lda end
        cmp #<SETUP_END
        bcs ld_setup
ld_count lda end                ; no: as many frames as the file has bytes for...
        clc
        adc #63
        sta end
        lda end+1
        adc #0
        sec
        sbc #>FRAMES
        asl end                 ; ...(end - FRAMES + 63) / 64: the top two bits
        rol
        asl end                 ; of the low byte under the high byte
        rol
        sta SETUP
ld_setup lda SETUP              ; the count, 1-8
        bne ld_max
        lda #1
ld_max  cmp #9
        bcc ld_ok
        lda #8
ld_ok   sta SETUP
        lda SETUP+1             ; the mode, 0 or 1
        and #1
        sta SETUP+1
        beq ld_cur
        lda cx
        and #$fe
        sta cx
        lda pen                 ; (any pen in multicolour; in hires 0-1)
ld_cur  lda #0                  ; the first frame, still
        sta cur
        sta anim
        sta shown
        lda SETUP+1
        bne ld_draw
        lda pen
        cmp #2
        bcc ld_draw
        lda #1
        sta pen
ld_draw jmp redraw

; setname: the name typed, file 1 on drive 8, secondary address 0
setname lda nlen
        ldx #<name
        ldy #>name
        jsr SETNAM
        lda #1
        ldx #8
        ldy #0
        jmp SETLFS

; status: the drive's message, from its command channel (15), on the
; message line: 00, OK,00,00 or what went wrong
status  lda #0                  ; no name
        jsr SETNAM
        lda #15
        ldx #8
        ldy #15
        jsr SETLFS
        jsr OPEN
        ldx #15
        jsr CHKIN
        lda #0
        sta tmp                 ; where the next letter goes
st_ch   jsr CHRIN
        cmp #13                 ; the message ends with a RETURN
        beq st_end
        jsr toscreen
        ldx tmp
        sta msgbuf,x
        inc tmp
        cpx #39
        bcc st_ch
st_end  jsr CLRCHN
        lda #15
        jsr CLOSE
        ldx tmp
        jmp fill

; k_write: W, a name, then RETURN
k_write lda #$57
        jmp k_name

; write: the frames as ACME source, in a sequential file: for each frame a
; comment, a line of !BYTE for each of its 21 rows, the bits as . and #,
; and the 64th byte, 0. The text is PETSCII, which is ASCII here
write   ldx nlen                ; the name, then ,S,W: sequential, to be written
        ldy #0
wr_sfx  lda suffix,y
        sta name,x
        inx
        iny
        cpy #4
        bne wr_sfx
        txa                     ; the name's length, with the suffix
        ldx #<name
        ldy #>name
        jsr SETNAM
        lda #2
        ldx #8
        ldy #2                  ; secondary address 2: a channel for data
        jsr SETLFS
        jsr OPEN
        ldx #2
        jsr CHKOUT              ; CHROUT now writes to the file
        lda #<FRAMES
        sta ptr
        lda #>FRAMES
        sta ptr+1
        lda #0
        sta end                 ; the frame, 0 first
wr_frame ldx #wt_frame-wtexts
        jsr wtext
        lda end
        clc
        adc #$31                ; its number, 1-8
        jsr CHROUT
        lda #13
        jsr CHROUT
        lda #0
        sta row
wr_row  ldx #wt_byte-wtexts
        jsr wtext
        lda #0
        sta col
wr_byte lda #$25                ; %
        jsr CHROUT
        ldy col
        lda (ptr),y
        sta bits
        lda #8
        sta pair                ; eight bits
wr_bit  asl bits
        lda #$2e                ; . for a 0...
        bcc wr_put
        lda #$23                ; ...# for a 1
wr_put  jsr CHROUT
        dec pair
        bne wr_bit
        inc col
        lda col
        cmp #3
        beq wr_eol
        lda #$2c                ; a comma between the three
        jsr CHROUT
        jmp wr_byte
wr_eol  lda #13
        jsr CHROUT
        lda ptr                 ; the next row: three bytes on
        clc
        adc #3
        sta ptr
        bcc wr_nc
        inc ptr+1
wr_nc   inc row
        lda row
        cmp #21
        bne wr_row
        ldx #wt_pad-wtexts      ; the 64th byte...
        jsr wtext
        inc ptr                 ; ...which the next frame starts after
        bne wr_nf
        inc ptr+1
wr_nf   inc end
        lda end
        cmp SETUP               ; every frame
        bne wr_frame
        jsr CLRCHN
        lda #2
        jsr CLOSE
        jmp status              ; what the drive says

; wtext: one of the texts, from X to its 0
wtext   stx tmp
wt_ch   ldx tmp
        lda wtexts,x
        beq wt_out
        jsr CHROUT
        inc tmp
        bne wt_ch
wt_out  rts
wtexts                          ; PETSCII's capitals are ASCII's; 13 is RETURN
wt_frame !text "; FRAME ", 0
wt_byte !text "!BYTE ", 0
wt_pad  !text "!BYTE 0", 13, 0

; ---- tables
glyphs                          ; the grid's five glyphs, $41, $42, $43, $44, $45
        !byte %00000000         ; dot
        !byte %00000000
        !byte %00000000
        !byte %00011000
        !byte %00011000
        !byte %00000000
        !byte %00000000
        !byte %00000000
        !byte %11111110         ; full
        !byte %11111110
        !byte %11111110
        !byte %11111110
        !byte %11111110
        !byte %11111110
        !byte %11111110
        !byte %00000000
        !byte %11111111         ; wide
        !byte %11111111
        !byte %11111111
        !byte %11111111
        !byte %11111111
        !byte %11111111
        !byte %11111111
        !byte %00000000
        !byte %00000000         ; dotl
        !byte %00000000
        !byte %00000000
        !byte %00000001
        !byte %00000001
        !byte %00000000
        !byte %00000000
        !byte %00000000
        !byte %00000000         ; dotr
        !byte %00000000
        !byte %00000000
        !byte %10000000
        !byte %10000000
        !byte %00000000
        !byte %00000000
        !byte %00000000
rowlo                           ; the grid's rows on the screen
        !byte 81, 121, 161, 201, 241, 25, 65
        !byte 105, 145, 185, 225, 9, 49, 89
        !byte 129, 169, 209, 249, 33, 73, 113
rowhi
        !byte 4, 4, 4, 4, 4, 5, 5
        !byte 5, 5, 5, 5, 6, 6, 6
        !byte 6, 6, 6, 6, 7, 7, 7
rowoff                          ; a row's first byte: 3 x row
        !byte 0, 3, 6, 9, 12, 15, 18
        !byte 21, 24, 27, 30, 33, 36, 39
        !byte 42, 45, 48, 51, 54, 57, 60
eight   !byte 0, 8, 16          ; a byte's first cell in the row
hmask   !byte $80, $40, $20, $10, $08, $04, $02, $01
pclear  !byte $3f, $cf, $f3, $fc ; a pair cleared
pshift                          ; pen p in pair k: p shifted to the pair
        !byte $00, $00, $00, $00 ; pen 0
        !byte $40, $10, $04, $01 ; pen 1
        !byte $80, $20, $08, $02 ; pen 2
        !byte $c0, $30, $0c, $03 ; pen 3
lglyph  !byte $44, $43, $43, $43 ; a pair's left cell, by its value
rglyph  !byte $45, $42, $42, $42 ; ...and its right cell
pcol    !byte 0, 0, 0, 0        ; a pair's colour, by its value: regs
defaults !byte 1, 0, 1, 0, 12, 6, 0, 0 ; count, hires, colours
keys                            ; the keys, in PETSCII...
        !byte $91, $11, $9d, $1d, $20, $30, $31, $32
        !byte $33, $4d, $85, $86, $87, $88, $2c, $2e
        !byte $2b, $2d, $41, $93, $53, $4c, $57
klo                             ; ...and their routines, less one: RTS jumps
        !byte <(k_up-1), <(k_down-1), <(k_left-1), <(k_right-1)
        !byte <(paint-1), <(k_pen-1), <(k_pen-1), <(k_pen-1)
        !byte <(k_pen-1), <(k_mode-1), <(k_f1-1), <(k_f3-1)
        !byte <(k_f5-1), <(k_f7-1), <(k_prev-1), <(k_next-1)
        !byte <(k_add-1), <(k_drop-1), <(k_anim-1), <(k_clear-1)
        !byte <(k_save-1), <(k_load-1), <(k_write-1)
khi
        !byte >(k_up-1), >(k_down-1), >(k_left-1), >(k_right-1)
        !byte >(paint-1), >(k_pen-1), >(k_pen-1), >(k_pen-1)
        !byte >(k_pen-1), >(k_mode-1), >(k_f1-1), >(k_f3-1)
        !byte >(k_f5-1), >(k_f7-1), >(k_prev-1), >(k_next-1)
        !byte >(k_add-1), >(k_drop-1), >(k_anim-1), >(k_clear-1)
        !byte >(k_save-1), >(k_load-1), >(k_write-1)
NKEYS   = 23
labels                          ; the panel: where, how long, what; !scr makes
                                ; lower-case letters the letters of the screen
        !word $0401
        !byte 13
        !scr "sprite editor"
        !word $046b
        !byte 5
        !scr "frame"
        !word $0472
        !byte 1
        !scr "/"
        !word $04bb
        !byte 3
        !scr "pen"
        !word $04e3
        !byte 1
        !scr "x"
        !word $04e8
        !byte 1
        !scr "y"
        !word $0533
        !byte 9
        !scr "f1 sprite"
        !word $055b
        !byte 11
        !scr "f3 shared 1"
        !word $0583
        !byte 11
        !scr "f5 shared 2"
        !word $05ab
        !byte 7
        !scr "f7 back"
        !word $0713
        !byte 4
        !scr "anim"
        !word 0
modetx  !scr "hiresmulti"       ; hires, multi
animtx  !scr "offon "           ; off, on
help    !scr "m mode  a anim  + - , . frames  s l disk"
pr_s    !scr "save as: "
pr_l    !scr "load: "
pr_w    !scr "write as: "
suffix  !text ",S,W"            ; PETSCII's capitals are ASCII's
name    !fill 20, 0             ; the name typed, PETSCII, and room for ,S,W
msgbuf  !fill 40, $20           ; the message line, in screen codes
