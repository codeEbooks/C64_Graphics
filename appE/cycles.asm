; cycles.asm -- appendix E: the 199 tests of tests.inc, with the screen off:
; every instruction's own cycles
!cpu 6510
VIEW    = $0b                   ; CTRL1: the screen off
!source "tests.inc"
