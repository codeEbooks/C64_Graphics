; raster.asm -- chapter 5: reading the line, in two halves.
; RASTER ($D012) holds the low eight bits of the line, bit 7 of CTRL1
; ($D011) the ninth. The program reads CTRL1, RASTER, CTRL1, over and
; over. When the two reads of CTRL1 agree, the line is known. When they
; do not, the line changed in between: from 255 to 256, or from the
; last line to 0. RASTER then tells which side of the change it was
; read on (a new line has low bits 0), and so which of the two orders
; of two reads, RASTER then CTRL1 or CTRL1 then RASTER, would have been
; wrong. It counts the four cases, and keeps a map of the 512 values a
; line could have: the lines it saw, and any value RASTER then CTRL1
; gave that is no line at all.
!cpu 6510
!source "vic.inc"
!source "stub.inc"

truelo  = $4000                 ; 256 flags: line n seen (n < 256)
truehi  = $4100                 ; 256 flags: line 256 + n seen
naivelo = $4200                 ; the same for the value RASTER then CTRL1 gave
naivehi = $4300
cnt     = $4400                 ; counters, high byte first:
reads   = cnt                   ;   3 bytes: the readings
up_old  = cnt+3                 ;   2: 255 -> 256, RASTER read before
up_new  = cnt+5                 ;   2: 255 -> 256, RASTER read after
end_old = cnt+7                 ;   2: last line -> 0, RASTER read before
end_new = cnt+9                 ;   2: last line -> 0, RASTER read after
after   = $fa                   ; the second read of CTRL1
seed    = $f9                   ; the shift register: never 0

start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #1
        sta seed
        ldx #0                  ; every flag and counter to 0
        txa
-       sta truelo,x
        sta truehi,x
        sta naivelo,x
        sta naivehi,x
        sta cnt,x
        inx
        bne -
loop    ldx CTRL1               ; the ninth bit, before
        ldy RASTER              ; the low eight bits
        lda CTRL1               ; the ninth bit, after
        sta after
        bmi n_hi                ; the value RASTER then CTRL1 gives: Y and this bit
        lda #1
        sta naivelo,y
        jmp n_done
n_hi    lda #1
        sta naivehi,y
n_done  txa
        eor after               ; bit 7: did the ninth bit change in between?
        bmi moved
same    txa                     ; no: the line is Y and this bit
        bmi t_hi
t_lo    lda #1
        sta truelo,y
        jmp counted
t_hi    lda #1
        sta truehi,y
        jmp counted
moved   lda after               ; yes: which change, and which side of it?
        bmi up                  ; the bit went 0 -> 1: line 255 -> 256
        cpy #0                  ; 1 -> 0: the last line -> line 0
        beq +
        ldx #end_old-cnt+1      ; RASTER before: the line was Y, ninth bit 1
        jsr bump
        jmp t_hi
+       ldx #end_new-cnt+1      ; RASTER after: the line is 0
        jsr bump
        jmp t_lo
up      cpy #0
        beq +
        ldx #up_old-cnt+1       ; RASTER before: the line was 255
        jsr bump
        jmp t_lo
+       ldx #up_new-cnt+1       ; RASTER after: the line is 256
        jsr bump
        jmp t_hi
counted inc reads+2             ; one more reading
        bne dither
        inc reads+1
        bne dither
        inc reads
        lda reads
        cmp #8                  ; 524,288 readings
        beq report
dither  lda seed                ; a wait of 1-8 turns of DEX/BPL, drawn from a
        asl                     ; shift register that repeats only every 255
        bcc +                   ; draws: the readings fall all over the line
        eor #$1d
+       sta seed
        and #7
        tax
-       dex
        bpl -
        jmp loop
bump    inc cnt,x               ; a two-byte counter: X is its low byte
        bne +
        dex
        inc cnt,x
+       rts
report  jsr page                ; the report
; the map: 16 rows of 32 values; on the left, the first of the row
        lda #<(SCREEN+80)       ; ($fd): the row's first cell
        sta $fd
        lda #>(SCREEN+80)
        sta $fe
        ldx #0                  ; X: the value, low eight bits
        lda #0
        sta $02                 ; $02: the ninth bit (0 or 1)
mrow    lda $02                 ; the label: three hex digits
        tay
        lda hexdig,y
        ldy #0
        sta ($fd),y
        txa
        lsr
        lsr
        lsr
        lsr
        tay
        lda hexdig,y
        ldy #1
        sta ($fd),y
        txa
        and #$0f
        tay
        lda hexdig,y
        ldy #2
        sta ($fd),y
        ldy #4                  ; the 32 cells, from column 4
mcell   lda #$2e                ; '.': never seen
        sta $03
        lda $02
        bne m_hi
        lda naivelo,x
        beq +
        lda #$18                ; 'x': only RASTER then CTRL1 gave it
        sta $03
+       lda truelo,x
        jmp m_put
m_hi    lda naivehi,x
        beq +
        lda #$18
        sta $03
+       lda truehi,x
m_put   beq +
        lda #$a0                ; a reverse space: a line it saw
        sta $03
+       lda $03
        sta ($fd),y
        inx
        bne +
        inc $02                 ; past 255: the ninth bit is 1
+       iny
        cpy #36
        bne mcell
        clc                     ; the next row
        lda $fd
        adc #40
        sta $fd
        bcc +
        inc $fe
+       lda $02
        cmp #2
        bne mrow
        lda #<(cnt+0)
        sta $fb
        lda #>(cnt+0)
        sta $fc
        lda #<(SCREEN+790)
        sta $fd
        lda #>(SCREEN+790)
        sta $fe
        lda #<3
        sta $02
        lda #>3
        sta $03
        jsr hexout
        lda #<(cnt+3)
        sta $fb
        lda #>(cnt+3)
        sta $fc
        lda #<(SCREEN+830)
        sta $fd
        lda #>(SCREEN+830)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(cnt+5)
        sta $fb
        lda #>(cnt+5)
        sta $fc
        lda #<(SCREEN+870)
        sta $fd
        lda #>(SCREEN+870)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(cnt+7)
        sta $fb
        lda #>(cnt+7)
        sta $fc
        lda #<(SCREEN+910)
        sta $fd
        lda #>(SCREEN+910)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        lda #<(cnt+9)
        sta $fb
        lda #>(cnt+9)
        sta $fc
        lda #<(SCREEN+950)
        sta $fd
        lda #>(SCREEN+950)
        sta $fe
        lda #<2
        sta $02
        lda #>2
        sta $03
        jsr hexout
        ldx #0                  ; the labels
-       lda labels,x
        beq done
        sta $fd
        inx
        lda labels,x
        sta $fe
        inx
        ldy #0
--      lda labels,x
        inx
        cmp #$ff
        beq -
        sta ($fd),y
        iny
        jmp --
done    jmp done

; ---- page: the screen of a report. Black on white, a grey border, every
; ---- cell a space, and on row 0 the key that tools/screen.py reads
page    lda #0
        sta SPENA
        lda #$1b                ; the screen on: 25 rows, YSCROLL 3
        sta CTRL1
        lda #$c8                ; 40 columns, XSCROLL 0
        sta CTRL2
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
        ldx #keyend-key-1       ; row 0: the key
-       lda key,x
        sta SCREEN,x
        dex
        bpl -
        rts

; ---- hexout: ($02/$03) bytes from ($fb/$fc) as two hexadecimal digits
; ---- each, one after the other from the cell ($fd/$fe): 20 to a row
hexout  ldy #0
        lda ($fb),y
        pha
        lsr
        lsr
        lsr
        lsr
        tax
        lda hexdig,x            ; the high four bits...
        sta ($fd),y
        pla
        and #$0f
        tax
        lda hexdig,x            ; ...and the low four
        iny
        sta ($fd),y
        inc $fb                 ; the next byte
        bne +
        inc $fc
+       clc                     ; two cells further on
        lda $fd
        adc #2
        sta $fd
        bcc +
        inc $fe
+       lda $02                 ; one fewer to print
        bne +
        dec $03
+       dec $02
        lda $02
        ora $03
        bne hexout
        rts

key                             ; the key: these characters, in this order
hexdig  !scr "0123456789abcdef"
        !byte $20, $a0          ; a space, a reverse space
        !scr ".x"
keyend

labels                          ; where, then the letters, then $ff
        !word SCREEN+760
        !scr "readings"
        !byte $ff
        !word SCREEN+800
        !scr "255 to 256, raster before"
        !byte $ff
        !word SCREEN+840
        !scr "255 to 256, raster after"
        !byte $ff
        !word SCREEN+880
        !scr "end to 0, raster before"
        !byte $ff
        !word SCREEN+920
        !scr "end to 0, raster after"
        !byte $ff
        !byte 0
