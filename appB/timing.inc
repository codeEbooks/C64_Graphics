; timing.inc -- appendix B: the timing tables, for a program that runs on any
; of the four timings. Made by genB.py from measB.json, the numbers the
; appendix measured on VICE's seven machines. Every table has four entries, in
; detect.inc's order: the 6569, the 6567R8, the 6567R56A and the 6572; X is
; the number detect returns in A (chapter 25).
;
;   !source "timing.inc"   anywhere: it holds only symbols and tables
;   lda tmcycles,x         the cycles of a line, with X from detect
;   lda tmlinelo,x         two-byte numbers: a table of low bytes...
;   lda tmlinehi,x         ...and one of high bytes
;   tmsprite + 8 * X       eight bytes for each chip
BAD_FIRST = $30                 ; a bad line falls only from this line...
BAD_LAST = $f7                  ; ...to this one
WIN_FIRST = 51                  ; the window's first line, 25 rows...
WIN_LAST = 250                  ; ...and its last
BAD_COST = 43                   ; cycles a bad line takes from the processor
SPRITE_COST = 5                 ; cycles a sprite alone takes, on each line
SPRITE_LINES = 21               ; the lines it takes them on
BAD_LINES = 25                  ; bad lines in a frame: YSCROLL 3, 25 rows
tmlinelo  !byte <312, <263, <262, <312          ; lines a frame
tmlinehi  !byte >312, >263, >262, >312
tmlastlo  !byte <311, <262, <261, <311          ; the last line
tmlasthi  !byte >311, >262, >261, >311
tmcycles  !byte 63, 65, 64, 65                  ; cycles a line
tmofflo   !byte <19656, <17095, <16768, <20280  ; cycles a frame: the screen off
tmoffhi   !byte >19656, >17095, >16768, >20280
tmonlo    !byte <18581, <16020, <15693, <19205  ; the screen on, no sprites
tmonhi    !byte >18581, >16020, >15693, >19205
tmeightlo !byte <18182, <15621, <15294, <18806  ; the screen on, eight sprites
tmeighthi !byte >18182, >15621, >15294, >18806
tmoutlo   !byte <7056, <4095, <3968, <7280      ; the lines outside the window
tmouthi   !byte >7056, >4095, >3968, >7280
tmfbad    !byte 20, 22, 21, 22                  ; cycles a line leaves: a bad line
tmf8      !byte 44, 46, 45, 46                  ; the eight sprites
tmfboth   !byte 1, 3, 2, 3                      ; a bad line and the eight
; the first cycle each sprite takes, sprites 0 to 7, cycles from 1
tmsprite  !byte 55, 57, 59, 61, 63, 2, 4, 6     ; the 6569
          !byte 56, 58, 60, 62, 64, 1, 3, 5     ; the 6567R8
          !byte 56, 58, 60, 62, 64, 2, 4, 6     ; the 6567R56A
          !byte 56, 58, 60, 62, 64, 1, 3, 5     ; the 6572
