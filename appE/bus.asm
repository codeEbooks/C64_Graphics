; bus.asm -- appendix E: the 199 tests of tests.inc, with the screen on: a bad
; line on every eighth line, falling on each cycle of each instruction
!cpu 6510
VIEW    = $1b                   ; CTRL1: the screen on, 25 rows
!source "tests.inc"
