; view_ocp.asm -- appendix G: LANDSCAPE.OCP, a file of Advanced OCP Art Studio,
; from the disk pictures.d64 with the KERNAL's LOAD to its own address, $2000,
; and shown: the screen bytes copied to $0400 and the colours to Color RAM, bank
; 0, the multicolour bitmap. The monitor saves the memory at `done` and after
!cpu 6510
!source "vic.inc"
!source "stub.inc"
BITMAP  = $2000                 ; in the file: the bitmap
FSCREEN = $3f40                 ; in the file: the screen bytes
FBORDER = $4328                 ; in the file: the border
FBACK   = $4329                 ; in the file: the background
FCOLOUR = $4338                 ; in the file: the colours for Color RAM
VSCREEN = $0400                 ; the screen the VIC-II reads, bank 0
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
        lda #13                 ; "LANDSCAPE.OCP"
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
copy    ldx #0                  ; 1,000 screen bytes and 1,000 colours
cploop  lda FSCREEN,x
        sta VSCREEN,x
        lda FCOLOUR,x
        sta COLRAM,x
        lda FSCREEN+$100,x
        sta VSCREEN+$100,x
        lda FCOLOUR+$100,x
        sta COLRAM+$100,x
        lda FSCREEN+$200,x
        sta VSCREEN+$200,x
        lda FCOLOUR+$200,x
        sta COLRAM+$200,x
        lda FSCREEN+$2e8,x
        sta VSCREEN+$2e8,x
        lda FCOLOUR+$2e8,x
        sta COLRAM+$2e8,x
        inx
        bne cploop
copy_end lda FBACK              ; the background
        sta BACKGROUND
        lda FBORDER             ; the border, from the file
        sta BORDER
        lda CIA2PRA
        and #%11111100
        ora #%00000011          ; bank 0: $0000-$3fff
        sta CIA2PRA
        lda #$18                ; the screen at $0400, the bitmap at $2000
        sta MEMPTR
        lda #$d8                ; MCM on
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
name    !text "LANDSCAPE.OCP"
