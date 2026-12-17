; view_dd.asm -- appendix G: COLOURS.DD, a file of Doodle, from the disk
; pictures.d64 with the KERNAL's LOAD to its own address, $5c00, and shown: the
; screen and the bitmap where the file put them, bank 1, the hires bitmap. The
; monitor saves the memory at `done` and after
!cpu 6510
!source "vic.inc"
!source "stub.inc"
FSCREEN = $5c00                 ; in the file: the screen bytes
BITMAP  = $6000                 ; in the file: the bitmap
SETLFS  = $ffba                 ; the KERNAL: file, device, secondary address
SETNAM  = $ffbd                 ; the file's name: A its length, X/Y where it is
LOAD    = $ffd5                 ; A = 0: load; carry set on an error, code in A
start   sei                     ; no interrupts from the processor's side...
        lda #$7f                ; ...nor from the CIAs
        sta CIA1ICR
        sta $dd0d
        lda CIA1ICR             ; forget any that were waiting
        lda $dd0d
        lda #0                  ; no sprites
        sta SPENA
        lda #$0b                ; the screen off while the file loads
        sta CTRL1
        lda #10                 ; "COLOURS.DD"
        ldx #<name
        ldy #>name
        jsr SETNAM
        lda #1                  ; file 1...
        ldx #8                  ; ...drive 8...
        ldy #1                  ; ...to the address in the file
        jsr SETLFS
load    lda #0                  ; load, not verify
        jsr LOAD
load_end bcs fail
        lda #0                  ; the border: black, the file has none
        sta BORDER
        lda CIA2PRA
        and #%11111100
        ora #%00000010          ; bank 1: $4000-$7fff
        sta CIA2PRA
        lda #$78                ; the screen at $5c00, the bitmap at $6000
        sta MEMPTR
        lda #$c8                ; MCM off
        sta CTRL2
        lda #$3b                ; BMM and DEN on
        sta CTRL1
done    nop                     ; the monitor saves the RAM here...
done_io nop                     ; ...looks at the I/O...
done_col nop                    ; ...saves Color RAM...
done_vic nop                    ; ...the VIC-II's registers...
done_cia nop                    ; ...and CIA 2's ports: the bank
hang    jmp hang                ; the picture stays on the screen
fail    sta $02                 ; an error: its code in $02
        jmp hang
name    !text "COLOURS.DD"
