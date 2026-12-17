; stub.inc -- the one-line BASIC program that starts the machine code:
;     2026 SYS2064
; RUN executes it, and SYS jumps to `start`, which every program places at
; $0810. The digits are text, so the assembler checks them against `start`.
* = $0801
        !word stub_end          ; link to the next BASIC line
        !word 2026              ; the line number
        !byte $9e               ; the token for SYS
        !text "2064"
        !byte 0                 ; end of the line
stub_end
        !word 0                 ; end of the program
        !fill $0810 - *, 0
!if * != 2064 { !error "the SYS address in stub.inc is not where the code starts" }
