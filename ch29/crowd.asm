; crowd.asm -- chapter 29: eleven objects in one band, seven sprites shared
; and sprite 7 kept for the player: the objects chosen from the top one frame
; and from the bottom the next
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BORDER_COLOUR = 15              ; light grey
frames  = $02                   ; one more each frame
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
tmp     = $36
rec     = $50                   ; the list the interrupts read
wrec    = $52                   ; the list being built
turn    = $30                   ; crowd.asm: 0 from the top, 1 from the bottom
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
        lda #$1b                ; screen on, YSCROLL 3; bit 7, the ninth bit
        sta CTRL1               ; of the interrupt's line, 0
        lda #$18                ; SCREEN, and an empty set at $2000
        sta MEMPTR
        lda #BORDER_COLOUR
        sta BORDER
        lda #0
        sta BACKGROUND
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
        lda #0
        sta turn
        lda #1                  ; the main program starts at once
        sta tick
        lda #116                ; sprite 7: the player, never shared
        sta SP0Y+14
        lda #1
        sta SP0COL+7
        lda #244
        sta SCREEN+$3ff
        lda #$80
        sta masks
        sta masks+1
        lda #<irq               ; the frame's interrupt
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
        lda #1
        sta IMR
        sta IRR
        cli
        jmp main

; ---- the main program: a frame's work each time the lists swap
main    lda tick
        beq main
        lda #0
        sta tick
        jsr move                ; the objects' new places
        jsr isort               ; insertion: the order kept from the frame before
        lda turn                ; from the top one frame, from the bottom the next
        eor #1
        sta turn
        bne +
        jsr chooseup
        jmp ++
+       jsr choosedn
++      nop
        jsr build               ; their records, in the list behind
        lda #1
        sta ready
        jmp main
nmi     rti

; ---- line 251, below every object: once a frame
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
        ldx frames              ; the player: sprite 7, X from the frame
        lda playerx,x
        sta SP0X+14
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
        sta SCREEN+$3f8,x       ; the pointer
        iny
        jmp first
firstx  sty next
        lda (rec),y             ; the next object's line
        sta RASTER
        lda #<mux
        sta $fffe
        lda #>mux
        sta $ffff
        jmp idle
idle    pla
        tay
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
        sta SCREEN+$3f8,x       ; the pointer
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
mdone   lda #<irq               ; the frame's last object: then
        sta $fffe
        lda #>irq
        sta $ffff
        lda #251
        sta RASTER
mout    pla
        tay
        pla
        tax
        pla
        rti

; ---- each object a step along its two waves
move    ldx #17
-       lda py,x
        clc
        adc sy,x
        sta py,x
        tay
        cpx #11                 ; the band's objects: a Y of their own
        bcs +
        lda bandy,y
        jmp ++
+       lda ysin,y
++      sta objy,x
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
        cpx #18
        bne inext
isorted rts

; ---- the objects that get a sprite, from the top: an object takes the
; sprite of the one 7 places before it, if that one is 28 lines or more
; above it; acc holds them, top first
chooseup ldx #0                 ; chosen so far
        ldy #0                  ; the place in order
cu      sty k
        lda order,y
        sta acc,x
        cpx #7
        bcc cuyes               ; the first 7: a sprite each
        tay
        lda objy,y
        sta yy
        ldy acc-7,x             ; the one whose sprite it would take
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
        cpy #18
        bne cu
        stx nacc
chosen  rts

; ---- the same from the bottom: an object takes the sprite of the one
; 7 places below it; acc filled from its end, then moved to its start
choosedn ldx #18                ; acc's places x to n-1 are chosen
        ldy #17
cd      sty k
        lda order,y
        sta acc-1,x
        cpx #12
        bcs cdyes               ; the last 7: a sprite each
        tay
        lda objy,y
        clc
        adc #28
        bcs cdno
        sta yy
        ldy acc-1+7,x           ; the one whose sprite it would give up
        lda objy,y
        cmp yy
        bcc cdno                ; too close
cdyes   dex
cdno    ldy k
        dey
        bpl cd
        ldy #0                  ; to the start of acc
-       cpx #18
        beq +
        lda acc,x
        sta acc,y
        inx
        iny
        bne -
+       sty nacc
chosendn rts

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
        cpx #7
        bcc +
        lda acc-7,x             ; the object before it in its sprite...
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
        cpy #7
        bcc +
        ldy #7
+       lda spenas,y
        sta masks,x
built   rts

; ---- the objects: their phases and speeds, made by gen29.py
py      !byte 0, 23, 46, 69, 92, 115, 138, 161, 184, 207, 230, 162 ; Y: a phase...
        !byte 174, 190, 202, 218, 229, 244
sy      !byte 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2 ; ...and how fast it turns
        !byte 2, 3, 2, 1
px      !byte 0, 23, 46, 69, 93, 116, 139, 162, 186, 209, 232, 243 ; X: the same
        !byte 171, 111, 59, 203, 155, 230
sx      !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2
        !byte 2, 1
objptr  !byte 240, 241, 242, 243, 240, 241, 242, 243, 240, 241, 242, 243 ; shapes
        !byte 240, 241, 242, 243, 240, 241
objcol  !byte 1, 7, 3, 13, 10, 14, 15, 5, 8, 12, 4, 1, 7, 3, 13, 10 ; colours
        !byte 14, 15
objy    !fill 18, 0             ; Y, X and the ninth bit of X, each frame
objxl   !fill 18, 0
objxh   !fill 18, 0
order   !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 ; the order by Y, kept
        !byte 14, 15, 16, 17
rorder  !fill 18, 0             ; the radix sort's order
rtmp    !fill 18, 0             ; its first pass
cnt     !fill 16, 0             ; its counts, then each digit's next place
acc     !fill 18, 0             ; the objects chosen
slots   !byte 0, 1, 2, 3, 4, 5, 6, 0, 1, 2 ; the sprite of the j-th chosen object
        !byte 3, 4, 5, 6, 0, 1, 2, 3
slot2s  !byte 0, 2, 4, 6, 8, 10, 12, 0, 2, 4, 6, 8, 10, 12, 0, 2
        !byte 4, 6
andms   !byte 254, 253, 251, 247, 239, 223, 191, 254, 253, 251 ; its bit in $D010
        !byte 247, 239, 223, 191, 254, 253, 251, 247
orms    !byte 1, 2, 4, 8, 16, 32, 64, 1, 2, 4, 8, 16, 32, 64, 1, 2
        !byte 4, 8
spenas  !byte 128, 129, 131, 135, 143, 159, 191 ; $D015 for 0-8 objects chosen
        !byte 255
listhi  !byte >list0, >list1    ; the two lists' pages

; ---- tables: Y and X of each phase
        !align 255, 0
ysin    !byte 139, 141, 143, 146, 148, 150, 152, 154, 156, 159, 161, 163, 165, 167
        !byte 169, 171, 173, 175, 177, 179, 181, 183, 185, 187, 188, 190, 192, 194
        !byte 195, 197, 199, 200, 202, 203, 205, 206, 208, 209, 210, 212, 213, 214
        !byte 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 224, 225, 225, 226
        !byte 226, 227, 227, 227, 228, 228, 228, 228, 228, 228, 228, 228, 228, 227
        !byte 227, 227, 226, 226, 225, 225, 224, 224, 223, 222, 221, 220, 219, 218
        !byte 217, 216, 215, 214, 213, 212, 210, 209, 208, 206, 205, 203, 202, 200
        !byte 199, 197, 195, 194, 192, 190, 188, 187, 185, 183, 181, 179, 177, 175
        !byte 173, 171, 169, 167, 165, 163, 161, 159, 156, 154, 152, 150, 148, 146
        !byte 143, 141, 139, 137, 135, 132, 130, 128, 126, 124, 122, 119, 117, 115
        !byte 113, 111, 109, 107, 105, 103, 101, 99, 97, 95, 93, 91, 90, 88, 86
        !byte 84, 83, 81, 79, 78, 76, 75, 73, 72, 70, 69, 68, 66, 65, 64, 63
        !byte 62, 61, 60, 59, 58, 57, 56, 55, 54, 54, 53, 53, 52, 52, 51, 51
        !byte 51, 50, 50, 50, 50, 50, 50, 50, 50, 50, 51, 51, 51, 52, 52, 53
        !byte 53, 54, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 68
        !byte 69, 70, 72, 73, 75, 76, 78, 79, 81, 83, 84, 86, 88, 90, 91, 93
        !byte 95, 97, 99, 101, 103, 105, 107, 109, 111, 113, 115, 117, 119, 122
        !byte 124, 126, 128, 130, 132, 135, 137
xlo     !byte 64, 64, 64, 64, 63, 63, 62, 62, 61, 60, 60, 59, 58, 57, 55, 54
        !byte 53, 51, 50, 48, 47, 45, 43, 41, 39, 37, 35, 33, 30, 28, 26, 23
        !byte 21, 18, 15, 13, 10, 7, 4, 1, 254, 251, 248, 245, 242, 239, 235, 232
        !byte 229, 225, 222, 218, 215, 211, 208, 204, 201, 197, 194, 190, 187, 183
        !byte 179, 176, 172, 168, 165, 161, 157, 154, 150, 147, 143, 140, 136, 133
        !byte 129, 126, 122, 119, 115, 112, 109, 105, 102, 99, 96, 93, 90, 87, 84
        !byte 81, 78, 75, 73, 70, 67, 65, 62, 60, 58, 55, 53, 51, 49, 47, 45
        !byte 43, 41, 40, 38, 37, 35, 34, 33, 31, 30, 29, 28, 28, 27, 26, 26
        !byte 25, 25, 24, 24, 24, 24, 24, 24, 24, 25, 25, 26, 26, 27, 28, 28
        !byte 29, 30, 31, 33, 34, 35, 37, 38, 40, 41, 43, 45, 47, 49, 51, 53
        !byte 55, 58, 60, 62, 65, 67, 70, 73, 75, 78, 81, 84, 87, 90, 93, 96
        !byte 99, 102, 105, 109, 112, 115, 119, 122, 126, 129, 133, 136, 140, 143
        !byte 147, 150, 154, 157, 161, 165, 168, 172, 176, 179, 183, 187, 190, 194
        !byte 197, 201, 204, 208, 211, 215, 218, 222, 225, 229, 232, 235, 239, 242
        !byte 245, 248, 251, 254, 1, 4, 7, 10, 13, 15, 18, 21, 23, 26, 28, 30
        !byte 33, 35, 37, 39, 41, 43, 45, 47, 48, 50, 51, 53, 54, 55, 57, 58
        !byte 59, 60, 60, 61, 62, 62, 63, 63, 64, 64, 64
xhi     !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0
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
        !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
bandy   !byte 116, 116, 116, 116, 116, 116, 117, 117, 117, 117, 117, 117, 117, 117
        !byte 117, 117, 118, 118, 118, 118, 118, 118, 118, 118, 118, 118, 118, 118
        !byte 119, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119
        !byte 119, 119, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120
        !byte 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120
        !byte 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120
        !byte 120, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119, 119
        !byte 119, 119, 119, 118, 118, 118, 118, 118, 118, 118, 118, 118, 118, 118
        !byte 118, 117, 117, 117, 117, 117, 117, 117, 117, 117, 117, 116, 116, 116
        !byte 116, 116, 116, 116, 116, 116, 116, 116, 115, 115, 115, 115, 115, 115
        !byte 115, 115, 115, 115, 114, 114, 114, 114, 114, 114, 114, 114, 114, 114
        !byte 114, 114, 113, 113, 113, 113, 113, 113, 113, 113, 113, 113, 113, 113
        !byte 113, 113, 113, 113, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112
        !byte 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112
        !byte 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112
        !byte 112, 112, 112, 113, 113, 113, 113, 113, 113, 113, 113, 113, 113, 113
        !byte 113, 113, 113, 113, 113, 114, 114, 114, 114, 114, 114, 114, 114, 114
        !byte 114, 114, 114, 115, 115, 115, 115, 115, 115, 115, 115, 115, 115, 116
        !byte 116, 116, 116, 116
playerx !byte 150, 154, 159, 163, 168, 172, 176, 180, 184, 188, 192, 196, 200, 204
        !byte 207, 210, 214, 217, 220, 222, 225, 227, 229, 231, 233, 235, 236, 237
        !byte 238, 239, 240, 240, 240, 240, 240, 239, 238, 237, 236, 235, 233, 231
        !byte 229, 227, 225, 222, 220, 217, 214, 210, 207, 204, 200, 196, 192, 188
        !byte 184, 180, 176, 172, 168, 163, 159, 154, 150, 146, 141, 137, 132, 128
        !byte 124, 120, 116, 112, 108, 104, 100, 96, 93, 90, 86, 83, 80, 78, 75
        !byte 73, 71, 69, 67, 65, 64, 63, 62, 61, 60, 60, 60, 60, 60, 61, 62
        !byte 63, 64, 65, 67, 69, 71, 73, 75, 78, 80, 83, 86, 90, 93, 96, 100
        !byte 104, 108, 112, 116, 120, 124, 128, 132, 137, 141, 146, 150, 154, 159
        !byte 163, 168, 172, 176, 180, 184, 188, 192, 196, 200, 204, 207, 210, 214
        !byte 217, 220, 222, 225, 227, 229, 231, 233, 235, 236, 237, 238, 239, 240
        !byte 240, 240, 240, 240, 239, 238, 237, 236, 235, 233, 231, 229, 227, 225
        !byte 222, 220, 217, 214, 210, 207, 204, 200, 196, 192, 188, 184, 180, 176
        !byte 172, 168, 163, 159, 154, 150, 146, 141, 137, 132, 128, 124, 120, 116
        !byte 112, 108, 104, 100, 96, 93, 90, 86, 83, 80, 78, 75, 73, 71, 69, 67
        !byte 65, 64, 63, 62, 61, 60, 60, 60, 60, 60, 61, 62, 63, 64, 65, 67
        !byte 69, 71, 73, 75, 78, 80, 83, 86, 90, 93, 96, 100, 104, 108, 112, 116
        !byte 120, 124, 128, 132, 137, 141, 146
list0   !fill 256, 0            ; the two lists of records
list1   !fill 256, 0

!if * > $1fff { !error "the code reaches the character set" }
; ---- the character set at $2000: empty, so every cell shows the background
        * = $2000
        !fill $800, 0

; ---- the shapes, blocks 240-244
        * = $3c00
        !binary "shapes.bin"    ; orb, ring, diamond, star, ship
        !fill $3fff - *, 0
        !byte 0                 ; the ghost byte: idle lines black
