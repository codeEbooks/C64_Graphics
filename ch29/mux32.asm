; mux32.asm -- chapter 29: 32 objects on eight sprites: sorted by Y by
; insertion and by radix, each sprite given to the next object as soon as it
; is free, the interrupts grouped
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
bad     = $2f                   ; places where the two sorts differ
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
        lda #1                  ; the main program starts at once
        sta tick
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
        jsr rsort               ; radix: the same objects again, from nothing
        jsr check               ; the two orders, Y by Y
        jsr chooseup            ; the objects that get a sprite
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
move    ldx #31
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
        cpx #32
        bne inext
isorted rts

; ---- radix sort into rorder: by the low four bits of Y into rtmp, then
; by the high four into rorder; each pass counts, adds up, places
rsort   ldx #15
        lda #0
-       sta cnt,x
        dex
        bpl -
        ldy #31                 ; count each digit
-       ldx objy,y
        lda low16,x
        tax
        inc cnt,x
        dey
        bpl -
        lda #0                  ; each digit's first place
        ldx #0
-       ldy cnt,x
        sta cnt,x
        sty tmp
        clc
        adc tmp
        inx
        cpx #16
        bne -
        ldy #0                  ; each object to its digit's next place
-       ldx objy,y
        lda low16,x
        tax
        lda cnt,x
        inc cnt,x
        tax
        tya
        sta rtmp,x
        iny
        cpy #32
        bne -
rpass2  ldx #15
        lda #0
-       sta cnt,x
        dex
        bpl -
        ldy #31                 ; count each digit
-       ldx objy,y
        lda high16,x
        tax
        inc cnt,x
        dey
        bpl -
        lda #0                  ; each digit's first place
        ldx #0
-       ldy cnt,x
        sta cnt,x
        sty tmp
        clc
        adc tmp
        inx
        cpx #16
        bne -
        ldy #0                  ; each object to its digit's next place
-       ldx rtmp,y
        lda objy,x
        tax
        lda high16,x
        tax
        lda cnt,x
        inc cnt,x
        tax
        lda rtmp,y
        sta rorder,x
        iny
        cpy #32
        bne -
rsorted rts

; ---- the two orders, Y by Y: bad counts the places where they differ
check   lda #0
        sta bad
        ldx #31
-       ldy order,x
        lda objy,y
        ldy rorder,x
        cmp objy,y
        beq +
        inc bad
+       dex
        bpl -
checked rts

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
        cpy #32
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
py      !byte 0, 9, 17, 29, 33, 41, 49, 60, 71, 77, 84, 94, 96 ; Y: a phase...
        !byte 110, 115, 125, 134, 138, 151, 159, 167, 171, 182, 189, 196, 207, 210
        !byte 216, 230, 232, 241, 254
sy      !byte 3, 2, 1, 1, 3, 2, 3, 1, 3, 3, 3, 1, 1, 1 ; ...and how fast it turns
        !byte 1, 3, 1, 1, 3, 2, 1, 2, 2, 2, 3, 3, 2, 1, 3, 1
        !byte 2, 3
px      !byte 148, 130, 36, 25, 187, 40, 57, 141, 126, 41, 106, 221 ; X: the same
        !byte 221, 135, 183, 9, 216, 65, 32, 17, 111, 87, 165, 245, 162, 201, 70
        !byte 181, 113, 151, 3, 81
sx      !byte 1, 2, 2, 2, 1, 1, 2, 2, 2, 1, 2, 1, 2, 2, 2, 2
        !byte 2, 1, 1, 1, 2, 2, 1, 2, 2, 1, 1, 1, 1, 1, 1, 1
objptr  !byte 240, 241, 242, 243, 240, 241, 242, 243, 240, 241, 242, 243 ; shapes
        !byte 240, 241, 242, 243, 240, 241, 242, 243, 240, 241, 242, 243, 240, 241
        !byte 242, 243, 240, 241, 242, 243
objcol  !byte 1, 7, 3, 13, 10, 14, 15, 5, 8, 12, 4, 1, 7, 3, 13, 10 ; colours
        !byte 14, 15, 5, 8, 12, 4, 1, 7, 3, 13, 10, 14, 15, 5, 8, 12
objy    !fill 32, 0             ; Y, X and the ninth bit of X, each frame
objxl   !fill 32, 0
objxh   !fill 32, 0
order   !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 ; the order by Y, kept
        !byte 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29
        !byte 30, 31
rorder  !fill 32, 0             ; the radix sort's order
rtmp    !fill 32, 0             ; its first pass
cnt     !fill 16, 0             ; its counts, then each digit's next place
acc     !fill 32, 0             ; the objects chosen
slots   !byte 0, 1, 2, 3, 4, 5, 6, 7, 0, 1 ; the sprite of the j-th chosen object
        !byte 2, 3, 4, 5, 6, 7, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1
        !byte 2, 3, 4, 5, 6, 7
slot2s  !byte 0, 2, 4, 6, 8, 10, 12, 14, 0, 2, 4, 6, 8, 10, 12, 14
        !byte 0, 2, 4, 6, 8, 10, 12, 14, 0, 2, 4, 6, 8, 10, 12, 14
andms   !byte 254, 253, 251, 247, 239, 223, 191, 127, 254, 253 ; its bit in $D010
        !byte 251, 247, 239, 223, 191, 127, 254, 253, 251, 247, 239, 223, 191, 127
        !byte 254, 253, 251, 247, 239, 223, 191, 127
orms    !byte 1, 2, 4, 8, 16, 32, 64, 128, 1, 2, 4, 8, 16, 32, 64, 128
        !byte 1, 2, 4, 8, 16, 32, 64, 128, 1, 2, 4, 8, 16, 32, 64, 128
spenas  !byte 0, 1, 3, 7, 15, 31, 63, 127, 255 ; $D015 for 0-8 objects chosen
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
low16   !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        !byte 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
high16  !byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        !byte 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
        !byte 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2
        !byte 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3
        !byte 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4
        !byte 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5
        !byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6
        !byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
        !byte 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8
        !byte 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9
        !byte 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10
        !byte 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11
        !byte 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12
        !byte 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13
        !byte 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14
        !byte 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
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
